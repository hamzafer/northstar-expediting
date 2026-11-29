"""Deterministic 4-step domino schedule engine, routing policy, and rules-only baseline."""

from datetime import date, timedelta
from typing import Literal

from northstar.config import ProjectConfig
from northstar.schemas import (
    ActionKind,
    DateConfidence,
    EmailExtraction,
    PurchaseOrder,
    ScheduleAssessment,
    VendorEmail,
)

RecipientKind = Literal["none", "vendor", "internal_engineer", "project_manager", "expediter"]

_STEP_LABEL = {
    "drawing_approval": "drawing approval",
    "manufacture": "manufacture",
    "inspection": "inspection",
    "shipping": "shipping",
    "delivered": "delivery",
}

# Generic, vocabulary-level keyword lists for the non-LLM regex baseline. These are written
# from general expediting language, never from eval emails (tests/test_eval_set.py checks).
_REGEX_NOISE_RE = r"\b(automatic reply|auto-reply|autoreply|out of (the )?office|read receipt)\b"
_REGEX_VAGUE_RE = r"\b(next month|end of (the )?(month|quarter)|q[1-4]|few weeks|asap|soon|tbc)\b"
_REGEX_LATE_RE = r"\b(late|delay\w*|slip\w*|behind|postpon\w*|reschedul\w*|hold|stuck)\b"


def _d(value: date) -> str:
    """Human date for traces, e.g. '21 Jun'."""
    return f"{value.day} {value.strftime('%b')}"


def recompute_schedule(
    po: PurchaseOrder,
    extraction: EmailExtraction,
    today: date,
    config: ProjectConfig,
    *,
    last_heard: date | None = None,
) -> ScheduleAssessment:
    """Compute projected arrival, remaining float, and deterministic action from email facts.

    ``last_heard`` is the sent date of the email being read; the supplier is not "quiet" if they
    just wrote, even when the ERP's last-contact field is stale.
    """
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
            date_confidence="erp_only",
            math_trace=[
                "Automatic reply, skipped before any AI call (no cost).",
                f"Kept the system date: arrives {_d(po.promised_date)}, "
                f"needed {_d(po.need_by_date)}.",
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
            date_confidence="erp_only",
            math_trace=[
                "The AI's quote was not found word for word in the email.",
                "Held for a person to read; no draft written.",
            ],
            rules_baseline_action=baseline_action,
        )

    projected, trace, confidence = _project_arrival(po, extraction, today)
    remaining_float = (po.need_by_date - projected).days + po.activity_float_days
    gap = (po.need_by_date - projected).days
    when = "after" if gap < 0 else "before"
    float_note = (
        f", plus {po.activity_float_days} days of schedule float" if po.activity_float_days else ""
    )
    earliest = "At the earliest it arrives" if confidence == "vague" else "Arrives"
    trace.append(
        f"{earliest} {_d(projected)}, {abs(gap)} days {when} it is needed on "
        f"{_d(po.need_by_date)}{float_note}: {remaining_float:+d} spare days."
    )

    action, recipient = _route_action(
        po=po,
        extraction=extraction,
        remaining_float=remaining_float,
        today=today,
        last_heard=max(po.last_contact_date, last_heard or po.last_contact_date),
        escalation_threshold=region_cfg.escalation_float_days,
        chase_quiet_days=region_cfg.chase_quiet_days,
    )
    trace.append(_ROUTE_TEXT[action])

    return ScheduleAssessment(
        po_id=po.po_id,
        projected_arrival_date=projected,
        remaining_float_days=remaining_float,
        action=action,
        recipient=recipient,
        date_confidence=confidence,
        vague_phrase=extraction.vague_phrase if confidence == "vague" else None,
        math_trace=trace,
        rules_baseline_action=baseline_action,
    )


def assess_without_email(
    po: PurchaseOrder, today: date, config: ProjectConfig
) -> ScheduleAssessment:
    """No new supplier email this round: keep the system date and chase if the supplier is quiet."""
    region_cfg = config.regions[po.region]
    arrival = max(po.promised_date, today)  # a promised date already past is overdue, not met
    remaining_float = (po.need_by_date - arrival).days + po.activity_float_days
    quiet_days = (today - po.last_contact_date).days
    trace = [
        f"No new email. Last heard {_d(po.last_contact_date)} ({quiet_days} days ago).",
        (
            f"Kept the system date: arrives {_d(po.promised_date)}, needed "
            f"{_d(po.need_by_date)}: {remaining_float:+d} spare days."
            if arrival == po.promised_date
            else f"Promised {_d(po.promised_date)} but not delivered: overdue, counted from "
            f"today. {remaining_float:+d} spare days."
        ),
    ]
    action: ActionKind
    recipient: RecipientKind
    if remaining_float < region_cfg.escalation_float_days:
        action, recipient = "escalate", "project_manager"
    elif quiet_days > region_cfg.chase_quiet_days:
        action, recipient = "chase_vendor", "vendor"
        trace.append(
            f"Quiet for more than {region_cfg.chase_quiet_days} days: ask the supplier for news."
        )
    else:
        action, recipient = "do_nothing", "none"
    if action != "chase_vendor":
        trace.append(_ROUTE_TEXT[action])
    return ScheduleAssessment(
        po_id=po.po_id,
        projected_arrival_date=arrival,
        remaining_float_days=remaining_float,
        date_confidence="erp_only",
        action=action,
        recipient=recipient,
        math_trace=trace,
        rules_baseline_action=rules_baseline(po, today, config),
    )


_ROUTE_TEXT: dict[str, str] = {
    "escalate": "Below zero spare days, so it goes to the project manager.",
    "nudge_internal": "Our own team is holding it, with days to spare: nudge the engineer.",
    "chase_vendor": "No firm date (or the supplier has gone quiet): ask the supplier for one.",
    "do_nothing": "Enough spare days and a firm date: no action needed.",
}


def rules_baseline(po: PurchaseOrder, today: date, config: ProjectConfig) -> ActionKind:
    """Best non-AI rule: ERP promised date vs need-by date plus schedule float, and quiet days.

    This is what a careful expediter can do from structured systems alone, without reading
    supplier emails. It ignores email content entirely.
    """
    arrival = max(po.promised_date, today)
    spare = (po.need_by_date - arrival).days + po.activity_float_days
    if spare < config.regions[po.region].escalation_float_days:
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
    """Keyword baseline: the date rule plus generic delay/vague/auto-reply keywords in the email.

    The keyword lists are general expediting vocabulary, not tuned to the eval set.
    """
    import re

    text = f"{email.subject}\n{email.body}".lower()
    if re.search(_REGEX_NOISE_RE, text):
        return "do_nothing"
    if re.search(_REGEX_LATE_RE, text):
        return "escalate"
    if re.search(_REGEX_VAGUE_RE, text):
        return "chase_vendor"
    return rules_baseline(po, today, config)


def _project_arrival(
    po: PurchaseOrder,
    extraction: EmailExtraction,
    today: date,
) -> tuple[date, list[str], DateConfidence]:
    """Project site arrival from the email's facts: (date, plain-language trace, confidence).

    Vague timing ("late next month") never becomes a firm date. If the AI read a calendar window,
    code uses its earliest day as the best case, so a window that starts after the need-by date is
    still a provable slip; otherwise the date stays unknown and the supplier is asked for one.
    """
    steps = po.step_durations
    step = extraction.current_step
    label = _STEP_LABEL.get(step, step)
    state = "stuck" if extraction.step_blocked else "in progress"
    trace: list[str] = [f"Now at {label}, {state}."]

    if extraction.date_precision == "vague":
        phrase = extraction.vague_phrase or "a vague date"
        if extraction.vague_window_start is not None:
            start = max(today, extraction.vague_window_start)
            trace.append(
                f'Supplier gave no firm date, only "{phrase}". Earliest that can mean is '
                f"{_d(start)}."
            )
            if extraction.step_expected_done_date is not None:
                rem = steps.remaining_after(step, include_current=False)
                floor = max(today, extraction.step_expected_done_date) + timedelta(days=rem)
                if floor > start:
                    trace.append(
                        f"{label.capitalize()} ends {_d(extraction.step_expected_done_date)}, "
                        f"then {rem} days for the remaining steps: no earlier than {_d(floor)}."
                    )
                    start = floor
            return start, trace, "vague"
        if extraction.step_blocked:
            rem_incl = steps.remaining_after(step, include_current=True)
            trace.append(
                f'Supplier gave no firm date, only "{phrase}", and {label} is still open: '
                f"at least {rem_incl} days from today."
            )
            return today + timedelta(days=rem_incl), trace, "vague"
        trace.append(f'Supplier gave no firm date, only "{phrase}". Kept the system date for now.')
        return po.promised_date, trace, "vague"

    if extraction.step_blocked:
        if extraction.step_expected_done_date is not None:
            step_done = max(today, extraction.step_expected_done_date)
            rem = steps.remaining_after(step, include_current=False)
            projected = step_done + timedelta(days=rem)
            trace.append(
                f"{label.capitalize()} should be done {_d(step_done)}, then {rem} days "
                "for the remaining steps."
            )
            claimed = extraction.claimed_delivery_date
            if claimed is not None and extraction.date_precision == "exact" and claimed > projected:
                trace.append(f"The supplier's own date, {_d(claimed)}, is later: using it.")
                projected = claimed
            return projected, trace, "firm"

        if extraction.blocked_until_date is not None:
            resume = max(today, extraction.blocked_until_date)
            rem_incl = steps.remaining_after(step, include_current=True)
            projected = resume + timedelta(days=rem_incl)
            claimed = extraction.claimed_delivery_date
            if claimed is not None and claimed > projected:
                projected = claimed
            trace.append(
                f"Blocked until {_d(resume)}; {label} and the steps after it then take "
                f"{rem_incl} days."
            )
            if claimed is not None and claimed < projected:
                trace.append(f"The supplier's {_d(claimed)} is not reachable from there.")
            return projected, trace, "firm"

        if (
            extraction.claimed_delivery_date is not None
            and extraction.date_precision == "exact"
            and extraction.blocker_owner != "northstar_internal"
        ):
            rem = steps.remaining_after(step, include_current=False)
            floor_date = today + timedelta(days=rem)
            projected = max(extraction.claimed_delivery_date, floor_date)
            trace.append(
                f"Supplier's new date is {_d(extraction.claimed_delivery_date)}; the remaining "
                f"steps need at least {rem} days from today."
            )
            return projected, trace, "firm"

        rem_incl = steps.remaining_after(step, include_current=True)
        projected = today + timedelta(days=rem_incl)
        trace.append(
            f"Still open today ({_d(today)}). {label.capitalize()} and the steps after it "
            f"take {rem_incl} days."
        )
        return projected, trace, "firm"

    if extraction.claimed_delivery_date is not None and extraction.date_precision == "exact":
        projected = extraction.claimed_delivery_date
        if extraction.step_expected_done_date is not None:
            rem = steps.remaining_after(step, include_current=False)
            step_floor = extraction.step_expected_done_date + timedelta(days=rem)
            if step_floor > projected:
                trace.append(
                    f"Supplier says {_d(projected)}, but {label} ends "
                    f"{_d(extraction.step_expected_done_date)} and the next steps take {rem} days."
                )
                return step_floor, trace, "firm"
        trace.append(f"Supplier confirmed delivery on {_d(projected)}.")
        return projected, trace, "firm"

    if extraction.step_expected_done_date is not None:
        rem = steps.remaining_after(step, include_current=False)
        projected = extraction.step_expected_done_date + timedelta(days=rem)
        trace.append(
            f"{label.capitalize()} ends {_d(extraction.step_expected_done_date)}, then {rem} days "
            "for the remaining steps."
        )
        return projected, trace, "firm"

    trace.append(f"No date in the email; kept the system date {_d(po.promised_date)}.")
    return po.promised_date, trace, "erp_only"


def _route_action(
    *,
    po: PurchaseOrder,
    extraction: EmailExtraction,
    remaining_float: int,
    today: date,
    last_heard: date,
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
    if (today - last_heard).days > chase_quiet_days:
        return "chase_vendor", "vendor"

    return "do_nothing", "none"
