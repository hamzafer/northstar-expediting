"""Deterministic 4-step domino schedule engine, routing policy, and rules-only baseline."""

from datetime import date, timedelta
from typing import Literal

from northstar.config import ProjectConfig
from northstar.schemas import (
    ActionKind,
    EmailExtraction,
    PurchaseOrder,
    ScheduleAssessment,
    VendorEmail,
)

RecipientKind = Literal["none", "vendor", "internal_engineer", "project_manager", "expediter"]

_REGEX_ESCALATE_RE = (
    r"\b(delay(?:ed)?|slip(?:ped|s)?|push(?:ed)?|backlog|defect|rework|"
    r"porosity|customs|rescheduled|waiting on|sitting with)\b"
)
_REGEX_VAGUE_RE = r"\b(late next month|end of q2|few weeks|sometime|hoping to)\b"
_REGEX_OOO_RE = r"\b(automatic reply|out of office|out of the office|read receipt)\b"


def recompute_schedule(
    po: PurchaseOrder,
    extraction: EmailExtraction,
    today: date,
    config: ProjectConfig,
) -> ScheduleAssessment:
    """Compute projected arrival, remaining float, and deterministic action from email facts."""
    baseline_action = rules_baseline(po, today, config)
    region_cfg = config.regions[po.region]

    if extraction.is_noise_skipped:
        remaining_float = (po.need_by_date - po.promised_date).days + po.activity_float_days
        return ScheduleAssessment(
            po_id=po.po_id,
            projected_arrival_date=po.promised_date,
            remaining_float_days=remaining_float,
            action="do_nothing",
            recipient="none",
            math_trace=[
                "Automated OOO/receipt skipped by cost gate (0 LLM tokens).",
                (
                    f"ERP promised {po.promised_date.isoformat()} vs "
                    f"need-by {po.need_by_date.isoformat()}."
                ),
            ],
            rules_baseline_action=baseline_action,
        )

    if not extraction.quote_verified:
        remaining_float = (po.need_by_date - po.promised_date).days + po.activity_float_days
        return ScheduleAssessment(
            po_id=po.po_id,
            projected_arrival_date=po.promised_date,
            remaining_float_days=remaining_float,
            action="manual_review",
            recipient="expediter",
            math_trace=[
                "Quote verification failed (quote not found verbatim in email body).",
                "Held for human manual_review; no automated draft generated.",
            ],
            rules_baseline_action=baseline_action,
        )

    projected, trace = _project_arrival(po, extraction, today)
    remaining_float = (po.need_by_date - projected).days + po.activity_float_days
    trace.append(
        f"Projected arrival {projected.isoformat()} vs need-by {po.need_by_date.isoformat()} "
        f"(+{po.activity_float_days}d activity float) -> remaining float {remaining_float:+d} days."
    )

    action, recipient = _route_action(
        po=po,
        extraction=extraction,
        remaining_float=remaining_float,
        today=today,
        escalation_threshold=region_cfg.escalation_float_days,
        chase_quiet_days=region_cfg.chase_quiet_days,
    )
    trace.append(f"Policy decision: {action} (recipient: {recipient}).")

    return ScheduleAssessment(
        po_id=po.po_id,
        projected_arrival_date=projected,
        remaining_float_days=remaining_float,
        action=action,
        recipient=recipient,
        math_trace=trace,
        rules_baseline_action=baseline_action,
    )


def rules_baseline(po: PurchaseOrder, today: date, config: ProjectConfig) -> ActionKind:
    """Naive ERP date-only baseline: compares ERP promised_date vs need_by_date and quiet days."""
    if po.promised_date > po.need_by_date:
        return "escalate"
    quiet_days = (today - po.last_contact_date).days
    if quiet_days > config.regions[po.region].chase_quiet_days:
        return "chase_vendor"
    return "do_nothing"


def rules_baseline_regex(
    po: PurchaseOrder,
    email: VendorEmail,
    today: date,
    config: ProjectConfig,
) -> ActionKind:
    """Stronger non-LLM baseline: ERP dates + keyword/date regex over the email body."""
    import re

    text = f"{email.subject}\n{email.body}".lower()
    if re.search(_REGEX_OOO_RE, text):
        return "do_nothing"
    if re.search(_REGEX_VAGUE_RE, text):
        return "chase_vendor"
    if re.search(_REGEX_ESCALATE_RE, text):
        return "escalate"
    return rules_baseline(po, today, config)


def _project_arrival(
    po: PurchaseOrder,
    extraction: EmailExtraction,
    today: date,
) -> tuple[date, list[str]]:
    steps = po.step_durations
    trace: list[str] = [
        f"Current step: {extraction.current_step} (blocked={extraction.step_blocked})."
    ]

    if extraction.step_blocked:
        if extraction.step_expected_done_date is not None:
            step_done = max(today, extraction.step_expected_done_date)
            rem = steps.remaining_after(extraction.current_step, include_current=False)
            projected = step_done + timedelta(days=rem)
            trace.append(
                f"Step expected done {step_done.isoformat()} + {rem}d remaining downstream steps."
            )
            return projected, trace

        if (
            extraction.claimed_delivery_date is not None
            and extraction.date_precision == "exact"
            and extraction.blocker_owner != "northstar_internal"
        ):
            rem = steps.remaining_after(extraction.current_step, include_current=False)
            floor_date = today + timedelta(days=rem)
            projected = max(extraction.claimed_delivery_date, floor_date)
            trace.append(
                f"Vendor revised date {extraction.claimed_delivery_date.isoformat()} "
                f"(downstream floor {floor_date.isoformat()})."
            )
            return projected, trace

        # Open blocker with no firm step-completion date (e.g., pending internal drawing sign-off)
        rem_incl = steps.remaining_after(extraction.current_step, include_current=True)
        projected = today + timedelta(days=rem_incl)
        trace.append(
            f"Still open on {today.isoformat()}; adding {rem_incl}d for "
            f"{extraction.current_step} + downstream steps."
        )
        return projected, trace

    if extraction.claimed_delivery_date is not None and extraction.date_precision == "exact":
        projected = extraction.claimed_delivery_date
        if extraction.step_expected_done_date is not None:
            rem = steps.remaining_after(extraction.current_step, include_current=False)
            step_floor = extraction.step_expected_done_date + timedelta(days=rem)
            if step_floor > projected:
                trace.append(
                    f"Claimed delivery {projected.isoformat()} overridden by step domino floor "
                    f"{step_floor.isoformat()} ({extraction.step_expected_done_date.isoformat()} "
                    f"+ {rem}d downstream)."
                )
                return step_floor, trace
        trace.append(f"Confirmed delivery date {projected.isoformat()}.")
        return projected, trace

    if extraction.step_expected_done_date is not None:
        rem = steps.remaining_after(extraction.current_step, include_current=False)
        projected = extraction.step_expected_done_date + timedelta(days=rem)
        trace.append(
            f"Step done {extraction.step_expected_done_date.isoformat()} + {rem}d downstream steps."
        )
        return projected, trace

    trace.append(f"No firm date in email; holding ERP baseline {po.promised_date.isoformat()}.")
    return po.promised_date, trace


def _route_action(
    *,
    po: PurchaseOrder,
    extraction: EmailExtraction,
    remaining_float: int,
    today: date,
    escalation_threshold: int,
    chase_quiet_days: int,
) -> tuple[ActionKind, RecipientKind]:
    # Rule 1: Negative spare days ALWAYS escalate (even if internal blocker).
    if remaining_float < escalation_threshold:
        return "escalate", "project_manager"

    # Rule 2: Non-critical internal hold with spare buffer -> nudge NorthStar engineer.
    if extraction.step_blocked and extraction.blocker_owner == "northstar_internal":
        return "nudge_internal", "internal_engineer"

    # Rule 3: Vague date or quiet vendor -> chase for firm commitment.
    if extraction.date_precision == "vague":
        return "chase_vendor", "vendor"
    if (today - po.last_contact_date).days > chase_quiet_days:
        return "chase_vendor", "vendor"

    return "do_nothing", "none"
