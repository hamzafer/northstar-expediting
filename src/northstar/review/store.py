"""Review deep module: human-in-the-loop state machine, append-only decisions, and Round 2 loop."""

import json
import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from northstar.config import REPO_ROOT, ProjectConfig, load_project_config
from northstar.extraction import (
    LLMCallResult,
    LLMProvider,
    ReplayStore,
    draft_message,
    extract_email,
    is_ooo_noise,
)
from northstar.extraction.service import (
    DRAFT_PROMPT,
    EXTRACT_PROMPT,
    draft_user_prompt,
    extract_user_prompt,
)
from northstar.ingestion import clean_pos
from northstar.schedule import assess_without_email, recompute_schedule
from northstar.schemas import (
    CleaningReport,
    DecisionKind,
    DraftMessage,
    EmailExtraction,
    HumanDecision,
    PurchaseOrder,
    RejectReason,
    ScheduleAssessment,
    VendorEmail,
)
from northstar.telemetry.budget import SpendCap
from northstar.telemetry.events import TelemetrySink

REJECT_REASON_TEXT: dict[str, str] = {
    "false_alarm": "not actually late, false alarm",
    "wrong_step_or_date": "wrong date or step read",
    "wrong_recipient": "wrong recipient",
    "already_handled_offline": "already handled offline",
    "quote_misread": "quote misread",
}

OrderLifecycle = Literal["queued", "decided", "closed_no_action", "round2_updated"]

DEFAULT_DEMO_DIR = REPO_ROOT / "data" / "demo"
DEFAULT_REPLAY_DIR = REPO_ROOT / "model-output"


class AuditEntry(BaseModel):
    date_label: str
    actor: str  # "Code" | "AI" | "Human"
    message: str


class LLMSpan(BaseModel):
    """One model call, named with OpenTelemetry GenAI semantic-convention attributes."""

    email_id: str
    gen_ai_operation_name: str
    gen_ai_request_model: str
    gen_ai_usage_input_tokens: int
    gen_ai_usage_output_tokens: int
    gen_ai_usage_cache_read_tokens: int
    latency_ms: float
    cost_usd: float
    quote_verified: bool | None
    from_replay: bool
    prompt_file: str = ""
    input_text: str = ""
    output_text: str = ""
    stop_reason: str = ""


class OrderRecord(BaseModel):
    """Unified view of one PO's current state across extraction, schedule, draft, and decision."""

    po: PurchaseOrder
    latest_email: VendorEmail | None = None
    extraction: EmailExtraction | None = None
    schedule: ScheduleAssessment
    draft: DraftMessage | None = None
    lifecycle_state: OrderLifecycle
    decision: HumanDecision | None = None
    decision_history: list[HumanDecision] = Field(default_factory=list)
    audit: list[AuditEntry] = Field(default_factory=list)
    llm_calls: list[LLMSpan] = Field(default_factory=list)


class PipelineStepLog(BaseModel):
    key: str = ""
    step: str
    actor: str
    detail: str
    count: int


class UnmatchedEmail(BaseModel):
    """An email that names no order and fits more than one: held for a person to match."""

    email: VendorEmail
    candidate_po_ids: list[str]


class RoundStats(BaseModel):
    round_number: int
    orders: int
    new_emails: int
    matched_emails: int
    unmatched_emails: int
    noise_skipped: int
    sent_to_ai: int
    quotes_verified: int
    drafts: int
    flagged: int
    updated_orders: int = 0


_RECIPIENT_TEXT = {
    "project_manager": "the project manager",
    "vendor": "the supplier",
    "internal_engineer": "our engineer",
    "expediter": "the expediter",
    "none": "nobody",
}
_STEP_TEXT = {
    "drawing_approval": "drawing approval",
    "manufacture": "manufacture",
    "inspection": "inspection",
    "shipping": "shipping",
    "delivered": "delivered",
}
_BLOCKER_TEXT = {
    "vendor": "the supplier",
    "vendor_sub_supplier": "the supplier's sub-supplier",
    "third_party_inspector": "the outside inspector",
    "northstar_internal": "us (NorthStar)",
    "external_customs": "customs",
    "none": "nobody",
}
_ACTION_TEXT = {
    "escalate": "escalate to the project manager",
    "chase_vendor": "ask the supplier for a date",
    "nudge_internal": "nudge our engineer",
    "do_nothing": "no action",
    "manual_review": "hold for a person",
}
_PO_REF_RE = re.compile(r"\bPO[-\s]?(\d{4,6})\b", re.IGNORECASE)


def _day_label(value: date) -> str:
    return f"{value.day} {value.strftime('%b')}"


def _match_po_id(email: VendorEmail, pos: list[PurchaseOrder]) -> str | None:
    known = {po.po_id for po in pos}
    found = {f"PO-{m}" for m in _PO_REF_RE.findall(f"{email.subject} {email.body}")}
    hits = sorted(found & known)
    return hits[0] if len(hits) == 1 else None


def _sender_domain(address: str) -> str:
    return address.rsplit("@", 1)[-1].lower()


def _vendor_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _candidate_po_ids(email: VendorEmail, pos: list[PurchaseOrder]) -> list[str]:
    domain = _sender_domain(email.sender).split(".")[0]
    return sorted(po.po_id for po in pos if _vendor_slug(po.vendor) == domain)


def _span(
    call: LLMCallResult,
    email_id: str,
    quote_verified: bool | None,
    *,
    prompt_file: str,
    input_text: str,
) -> LLMSpan:
    return LLMSpan(
        prompt_file=prompt_file,
        input_text=input_text,
        output_text=call.raw_text,
        stop_reason=call.stop_reason,
        email_id=email_id,
        gen_ai_operation_name=call.call_kind,
        gen_ai_request_model=call.model,
        gen_ai_usage_input_tokens=call.input_tokens,
        gen_ai_usage_output_tokens=call.output_tokens,
        gen_ai_usage_cache_read_tokens=call.cache_read_input_tokens,
        latency_ms=call.latency_ms,
        cost_usd=call.cost_usd,
        quote_verified=quote_verified,
        from_replay=call.from_cache,
    )


def _read_message(email: VendorEmail, ext: EmailExtraction, round_num: int) -> str:
    if not ext.quote_verified:
        return f"Read {email.email_id}, but its quote was not found in the email; held for you."
    state = "stuck" if ext.step_blocked else "moving"
    blocker = ""
    if ext.step_blocked:
        blocker = f", waiting on {_BLOCKER_TEXT[ext.blocker_owner]}"
    reply = " (supplier's reply)" if round_num == 2 else ""
    return (
        f"Read the email{reply}: {_STEP_TEXT[ext.current_step]} is {state}{blocker}. "
        "Quote found in the email."
    )


def _code_message(sched: ScheduleAssessment) -> str:
    arrival = _day_label(sched.projected_arrival_date)
    if sched.date_confidence == "vague":
        arrival = f"at the earliest {arrival}"
    return (
        f"Worked out arrival {arrival}, {sched.remaining_float_days:+d} spare days: "
        f"{_ACTION_TEXT[sched.action]}."
    )


def _activity_steps(stats: RoundStats, report: CleaningReport | None) -> list[PipelineStepLog]:
    fixes = len(report.issues) if report else 0
    return [
        PipelineStepLog(
            key="ingest",
            step="Ingest",
            actor="Code",
            detail=f"{stats.orders} orders, {stats.new_emails} emails",
            count=stats.orders,
        ),
        PipelineStepLog(
            key="clean",
            step="Clean and filter",
            actor="Code",
            detail=f"{fixes} fixes, {stats.noise_skipped} skipped",
            count=fixes,
        ),
        PipelineStepLog(
            key="read",
            step="Read emails",
            actor="AI",
            detail=f"{stats.sent_to_ai} read, {stats.quotes_verified} quotes ✓",
            count=stats.sent_to_ai,
        ),
        PipelineStepLog(
            key="recompute",
            step="Recompute dates",
            actor="Code",
            detail=f"{stats.orders} orders, {stats.flagged} flagged",
            count=stats.orders,
        ),
        PipelineStepLog(
            key="draft",
            step="Draft messages",
            actor="AI",
            detail=f"{stats.drafts} drafts, 0 sent",
            count=stats.drafts,
        ),
        PipelineStepLog(
            key="approve",
            step="Approve",
            actor="You",
            detail=f"{stats.flagged} waiting",
            count=stats.flagged,
        ),
    ]


class ReviewWorkspace:
    """In-memory + append-only JSONL workspace powering the interactive expediter review loop."""

    def __init__(
        self,
        *,
        config: ProjectConfig,
        demo_dir: Path = DEFAULT_DEMO_DIR,
        replay_dir: Path = DEFAULT_REPLAY_DIR,
        telemetry: TelemetrySink | None = None,
        decisions_log_path: Path | None = None,
        provider: LLMProvider | None = None,
        spend_cap: SpendCap | None = None,
        llm_log_path: Path | None = None,
    ) -> None:
        self.provider = provider
        self.replay_only = provider is None
        self.spend_cap = spend_cap
        self.llm_log_path = llm_log_path
        self.config = config
        self.demo_dir = demo_dir
        self.replay_store = ReplayStore(replay_dir)
        self.telemetry = telemetry or TelemetrySink()
        self.decisions_log_path = decisions_log_path
        self.current_date: date = config.reference_today
        self.round_number: int = 1
        self.cleaning_report: CleaningReport | None = None
        self.orders: dict[str, OrderRecord] = {}
        self.decisions: list[HumanDecision] = []
        self.activity_steps: list[PipelineStepLog] = []
        self.unmatched_emails: list[UnmatchedEmail] = []
        self.round_stats: dict[int, RoundStats] = {}
        self.llm_calls: list[LLMSpan] = []
        self._emails_by_round: dict[int, list[VendorEmail]] = {1: [], 2: []}
        self._load_initial()

    def _load_initial(self) -> None:
        raw_pos = json.loads((self.demo_dir / "raw_pos.json").read_text(encoding="utf-8"))
        clean_res = clean_pos(raw_pos, self.config)
        self.cleaning_report = clean_res.report

        all_emails = [
            VendorEmail.model_validate(e)
            for e in json.loads((self.demo_dir / "emails.json").read_text(encoding="utf-8"))
        ]
        self._emails_by_round = {1: [], 2: []}
        for em in all_emails:
            self._emails_by_round[em.round].append(em)

        self.orders = {}
        self.llm_calls = []
        self.round_stats = {}
        self._process_round(clean_res.cleaned, self._emails_by_round[1], round_num=1)

    def _process_round(
        self,
        pos: list[PurchaseOrder],
        emails: list[VendorEmail],
        *,
        round_num: int,
    ) -> int:
        po_map = {po.po_id: po for po in pos}
        email_by_po: dict[str, list[VendorEmail]] = {}
        unmatched: list[UnmatchedEmail] = []
        for em in emails:
            po_id = em.po_id or _match_po_id(em, pos)
            if po_id and po_id in po_map:
                email_by_po.setdefault(po_id, []).append(
                    em if em.po_id else em.model_copy(update={"po_id": po_id})
                )
            else:
                unmatched.append(
                    UnmatchedEmail(email=em, candidate_po_ids=_candidate_po_ids(em, pos))
                )
        if round_num == 1:
            self.unmatched_emails = unmatched

        noise_emails = [em for ems in email_by_po.values() for em in ems if is_ooo_noise(em)]
        llm_extracted = 0
        quotes_verified = 0
        drafted_count = 0
        updated_count = 0
        d_label = _day_label(self.current_date)

        for po in pos:
            po_emails = [em for em in email_by_po.get(po.po_id, []) if not is_ooo_noise(em)]
            if round_num == 2 and not po_emails:
                continue
            existing = self.orders.get(po.po_id)
            audit = list(existing.audit) if existing else []

            if not po_emails:
                sched = assess_without_email(po, self.current_date, self.config)
                audit.append(
                    AuditEntry(date_label=d_label, actor="Code", message=sched.math_trace[0])
                )
                self.orders[po.po_id] = OrderRecord(
                    po=po,
                    latest_email=None,
                    extraction=None,
                    schedule=sched,
                    draft=None,
                    lifecycle_state="closed_no_action"
                    if sched.action == "do_nothing"
                    else "queued",
                    audit=audit,
                )
                continue

            chosen_email = max(po_emails, key=lambda em: em.sent_date)
            order_calls: list[LLMSpan] = []
            ext, ext_call = extract_email(
                chosen_email,
                po,
                self.config,
                replay_store=self.replay_store,
                replay_only=self.replay_only,
                provider=self.provider,
                spend_cap=self.spend_cap,
                llm_log_path=self.llm_log_path,
            )
            if ext_call is not None:
                llm_extracted += 1
                order_calls.append(
                    _span(
                        ext_call,
                        chosen_email.email_id,
                        ext.quote_verified,
                        prompt_file=EXTRACT_PROMPT,
                        input_text=extract_user_prompt(chosen_email, po, self.config),
                    )
                )
                self.telemetry.record_genai_span(
                    model=ext_call.model,
                    call_kind="extract",
                    email_id=chosen_email.email_id,
                    input_tokens=ext_call.input_tokens,
                    output_tokens=ext_call.output_tokens,
                    cache_read_tokens=ext_call.cache_read_input_tokens,
                    cost_usd=ext_call.cost_usd,
                    latency_ms=ext_call.latency_ms,
                    quote_verified=ext.quote_verified,
                    from_cache=ext_call.from_cache,
                )
            if ext.quote_verified:
                quotes_verified += 1

            sched = recompute_schedule(
                po, ext, self.current_date, self.config, last_heard=chosen_email.sent_date
            )
            draft, draft_call = draft_message(
                po,
                ext,
                sched,
                self.config,
                email_id=chosen_email.email_id,
                replay_store=self.replay_store,
                replay_only=self.replay_only,
                provider=self.provider,
                spend_cap=self.spend_cap,
                llm_log_path=self.llm_log_path,
            )
            if draft_call is not None:
                drafted_count += 1
                order_calls.append(
                    _span(
                        draft_call,
                        chosen_email.email_id,
                        None,
                        prompt_file=DRAFT_PROMPT,
                        input_text=draft_user_prompt(po, ext, sched),
                    )
                )
                self.telemetry.record_genai_span(
                    model=draft_call.model,
                    call_kind="draft",
                    email_id=chosen_email.email_id,
                    input_tokens=draft_call.input_tokens,
                    output_tokens=draft_call.output_tokens,
                    cache_read_tokens=draft_call.cache_read_input_tokens,
                    cost_usd=draft_call.cost_usd,
                    latency_ms=draft_call.latency_ms,
                    quote_verified=None,
                    from_cache=draft_call.from_cache,
                )

            audit.append(
                AuditEntry(
                    date_label=d_label,
                    actor="AI",
                    message=_read_message(chosen_email, ext, round_num),
                )
            )
            audit.append(AuditEntry(date_label=d_label, actor="Code", message=_code_message(sched)))
            if draft is not None:
                audit.append(
                    AuditEntry(
                        date_label=d_label,
                        actor="AI",
                        message=(
                            "Draft failed; write this one yourself."
                            if draft.failure_reason
                            else f"Drafted a message to {_RECIPIENT_TEXT[draft.recipient]}."
                        ),
                    )
                )

            if round_num == 2:
                lifecycle: OrderLifecycle = "round2_updated"
                updated_count += 1
            elif sched.action == "do_nothing":
                lifecycle = "closed_no_action"
            else:
                lifecycle = "queued"

            current_decision = (
                None
                if (round_num == 2 and sched.action != "do_nothing")
                else (existing.decision if existing else None)
            )
            self.orders[po.po_id] = OrderRecord(
                po=po,
                latest_email=chosen_email,
                extraction=ext,
                schedule=sched,
                draft=draft,
                lifecycle_state=lifecycle,
                decision=current_decision,
                decision_history=list(existing.decision_history) if existing else [],
                audit=audit,
                llm_calls=[*(existing.llm_calls if existing else []), *order_calls],
            )
            self.llm_calls.extend(order_calls)

        flagged = len(self.needs_you_orders())
        self.round_stats[round_num] = RoundStats(
            round_number=round_num,
            orders=len(self.orders),
            new_emails=len(emails),
            matched_emails=len(emails) - len(unmatched),
            unmatched_emails=len(unmatched),
            noise_skipped=len(noise_emails),
            sent_to_ai=llm_extracted,
            quotes_verified=quotes_verified,
            drafts=drafted_count,
            flagged=flagged,
            updated_orders=updated_count,
        )
        self.activity_steps = _activity_steps(self.round_stats[round_num], self.cleaning_report)
        return updated_count

    def needs_you_orders(self) -> list[OrderRecord]:
        """Orders currently requiring human review (sorted most urgent float first)."""
        items = [
            rec
            for rec in self.orders.values()
            if rec.schedule.action != "do_nothing" or rec.lifecycle_state == "round2_updated"
        ]
        return sorted(
            items, key=lambda r: (r.decision is not None, r.schedule.remaining_float_days)
        )

    def all_orders_sorted(self) -> list[OrderRecord]:
        """Every open order sorted by spare days (remaining_float_days ascending)."""
        return sorted(self.orders.values(), key=lambda r: r.schedule.remaining_float_days)

    def record_decision(
        self,
        po_id: str,
        decision: DecisionKind,
        *,
        edited_body: str | None = None,
        reject_reason: RejectReason | None = None,
        reviewer: str = "Mara K.",
        decided_at: datetime | None = None,
    ) -> HumanDecision:
        """Append-only human decision with field diff and telemetry emission."""
        rec = self.orders.get(po_id)
        if rec is None:
            raise KeyError(f"Unknown PO: {po_id}")
        can_decide = rec.lifecycle_state == "queued" or (
            rec.lifecycle_state == "round2_updated" and rec.schedule.action != "do_nothing"
        )
        if not can_decide:
            raise ValueError(
                f"PO {po_id} is in state '{rec.lifecycle_state}' and cannot accept a new decision"
            )

        if decision == "edited":
            if rec.draft is None:
                raise ValueError(f"PO {po_id} has no draft to edit")
            if not (edited_body and edited_body.strip()):
                raise ValueError("edited decision requires non-empty edited_body")
        if decision == "rejected" and reject_reason is None:
            raise ValueError("rejected decision requires a reject_reason")

        diff: dict[str, tuple[str, str]] = {}
        if decision == "edited" and rec.draft is not None and edited_body is not None:
            diff["draft.body"] = (rec.draft.body, edited_body.strip())
            rec.draft = rec.draft.model_copy(update={"body": edited_body.strip()})

        entry = HumanDecision(
            po_id=po_id,
            decision=decision,
            reviewer=reviewer,
            decided_at=decided_at or datetime.now(UTC),
            edited_body=edited_body.strip() if edited_body else None,
            reject_reason=reject_reason,
            field_diff=diff,
        )
        self.decisions.append(entry)
        rec.decision = entry
        rec.decision_history.append(entry)
        rec.lifecycle_state = "decided"
        msg_map = {
            "approved_as_is": "Approved as written and sent.",
            "edited": "Edited the draft and sent it.",
            "rejected": f"Dismissed: {REJECT_REASON_TEXT.get(reject_reason or '', 'no reason')}.",
        }
        rec.audit.append(
            AuditEntry(
                date_label=_day_label(self.current_date),
                actor="You",
                message=msg_map[decision],
            )
        )

        if self.decisions_log_path is not None:
            try:
                self.decisions_log_path.parent.mkdir(parents=True, exist_ok=True)
                with self.decisions_log_path.open("a", encoding="utf-8") as f:
                    f.write(entry.model_dump_json() + "\n")
            except OSError:
                pass

        self.telemetry.record_ui_event(
            screen="needs_you",
            action=decision,
            po_id=po_id,
            metadata={"reject_reason": reject_reason, "action_kind": rec.schedule.action},
        )
        return entry

    def reopen_decision(self, po_id: str, *, reviewer: str = "Mara K.") -> OrderRecord:
        """Reopen a settled PO so the expediter (or demo presenter) can review it again."""
        rec = self.orders.get(po_id)
        if rec is None:
            raise KeyError(f"Unknown PO: {po_id}")
        if rec.decision is None:
            raise ValueError(f"PO {po_id} has no settled decision to reopen")

        rec.decision = None
        rec.lifecycle_state = "queued" if self.round_number == 1 else "round2_updated"
        rec.audit.append(
            AuditEntry(
                date_label=_day_label(self.current_date),
                actor="You",
                message="Reopened for another look.",
            )
        )
        self.telemetry.record_ui_event(screen="needs_you", action="reopened", po_id=po_id)
        return rec

    def run_next_day(self) -> dict[str, Any]:
        """Advance one day and ingest Round 2 vendor replies to close the loop."""
        if self.round_number >= 2:
            self.telemetry.record_ui_event(
                screen="needs_you", action="run_checks", metadata={"round": self.round_number}
            )
            return {
                "round": self.round_number,
                "updated_orders": 0,
                "date": self.current_date.isoformat(),
            }

        self.round_number = 2
        self.current_date = self.current_date + timedelta(days=1)
        pos = [rec.po for rec in self.orders.values()]
        updated = self._process_round(pos, self._emails_by_round[2], round_num=2)
        self.telemetry.record_ui_event(
            screen="needs_you",
            action="run_checks",
            metadata={"round": 2, "updated_orders": updated},
        )
        return {
            "round": self.round_number,
            "updated_orders": updated,
            "date": self.current_date.isoformat(),
        }

    def reset(self) -> None:
        self.telemetry.start_new_session()
        self.current_date = self.config.reference_today
        self.round_number = 1
        self.decisions = []
        self._load_initial()
        self.telemetry.record_ui_event(screen="needs_you", action="reset")


def load_workspace(
    *,
    config: ProjectConfig | None = None,
    demo_dir: Path = DEFAULT_DEMO_DIR,
    replay_dir: Path = DEFAULT_REPLAY_DIR,
    telemetry: TelemetrySink | None = None,
    decisions_log_path: Path | None = None,
) -> ReviewWorkspace:
    """Create a ready-to-use ReviewWorkspace backed by offline replay."""
    cfg = config or load_project_config()
    return ReviewWorkspace(
        config=cfg,
        demo_dir=demo_dir,
        replay_dir=replay_dir,
        telemetry=telemetry,
        decisions_log_path=decisions_log_path,
    )
