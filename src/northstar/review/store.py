"""Review deep module: human-in-the-loop state machine, append-only decisions, and Round 2 loop."""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from northstar.config import REPO_ROOT, ProjectConfig, load_project_config
from northstar.extraction import ReplayStore, draft_message, extract_email
from northstar.ingestion import clean_pos
from northstar.schedule import recompute_schedule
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
from northstar.telemetry.events import TelemetrySink

OrderLifecycle = Literal["queued", "decided", "closed_no_action", "round2_updated"]

DEFAULT_DEMO_DIR = REPO_ROOT / "data" / "demo"
DEFAULT_REPLAY_DIR = REPO_ROOT / "model-output"


class AuditEntry(BaseModel):
    date_label: str
    actor: str  # "Code" | "AI" | "Human"
    message: str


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


class PipelineStepLog(BaseModel):
    step: str
    actor: str
    detail: str
    count: int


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
    ) -> None:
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
        for em in emails:
            if em.po_id and em.po_id in po_map:
                email_by_po.setdefault(em.po_id, []).append(em)

        ooo_skipped = 0
        llm_extracted = 0
        drafted_count = 0
        updated_count = 0

        for po in pos:
            po_emails = email_by_po.get(po.po_id, [])
            if round_num == 2 and not po_emails:
                continue

            # Prefer non-OOO email if a PO has both a real update and an OOO auto-reply.
            chosen_email: VendorEmail | None = None
            for candidate in po_emails:
                ext_c, _ = extract_email(
                    candidate,
                    po,
                    self.config,
                    replay_store=self.replay_store,
                    replay_only=True,
                )
                if ext_c.is_noise_skipped:
                    ooo_skipped += 1
                    continue
                chosen_email = candidate
                break

            if chosen_email is None and po_emails:
                chosen_email = po_emails[0]

            if chosen_email is None:
                # PO without email in this round
                sched = recompute_schedule(
                    po,
                    EmailExtraction(
                        po_id=po.po_id,
                        current_step="manufacture",
                        step_blocked=False,
                        blocker_owner="none",
                        date_precision="none",
                        evidence_quote="",
                        confidence=1.0,
                        quote_verified=True,
                        is_noise_skipped=True,
                    ),
                    self.current_date,
                    self.config,
                )
                self.orders[po.po_id] = OrderRecord(
                    po=po,
                    latest_email=None,
                    extraction=None,
                    schedule=sched,
                    draft=None,
                    lifecycle_state="closed_no_action",
                    audit=[
                        AuditEntry(
                            date_label=self.current_date.strftime("%d %b"),
                            actor="Code",
                            message="No new supplier email; held ERP baseline.",
                        )
                    ],
                )
                continue

            ext, ext_call = extract_email(
                chosen_email,
                po,
                self.config,
                replay_store=self.replay_store,
                replay_only=True,
            )
            if ext_call is not None:
                llm_extracted += 1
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

            sched = recompute_schedule(po, ext, self.current_date, self.config)
            draft, draft_call = draft_message(
                po,
                ext,
                sched,
                self.config,
                email_id=chosen_email.email_id,
                replay_store=self.replay_store,
                replay_only=True,
            )
            if draft_call is not None:
                drafted_count += 1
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

            existing = self.orders.get(po.po_id)
            audit = list(existing.audit) if existing else []
            d_label = self.current_date.strftime("%d %b")
            audit.append(
                AuditEntry(
                    date_label=d_label,
                    actor="AI",
                    message=(
                        f"Read {chosen_email.email_id} (round {round_num}): "
                        f"step={ext.current_step}, blocker={ext.blocker_owner}, "
                        f"quote_verified={ext.quote_verified}."
                    ),
                )
            )
            audit.append(
                AuditEntry(
                    date_label=d_label,
                    actor="Code",
                    message=(
                        f"Projected {sched.projected_arrival_date.isoformat()} "
                        f"(float {sched.remaining_float_days:+d}d) -> {sched.action}."
                    ),
                )
            )
            if draft is not None:
                audit.append(
                    AuditEntry(
                        date_label=d_label,
                        actor="AI",
                        message=f"Drafted {draft.action} message for {draft.recipient}.",
                    )
                )

            if round_num == 2:
                lifecycle: OrderLifecycle = "round2_updated"
                updated_count += 1
            elif sched.action == "do_nothing":
                lifecycle = "closed_no_action"
            else:
                lifecycle = "queued"

            # On Round 2, if a PO still requires an action, open a fresh review decision while
            # preserving all prior decisions in append-only decision_history.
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
            )

        self.activity_steps = [
            PipelineStepLog(
                step="1. Ingest & clean POs",
                actor="Code",
                detail=(
                    f"{self.cleaning_report.accepted} accepted, "
                    f"{self.cleaning_report.dropped} dropped, "
                    f"{len(self.cleaning_report.issues)} fixes audited"
                    if self.cleaning_report
                    else ""
                ),
                count=len(self.orders),
            ),
            PipelineStepLog(
                step="2. Cost-gate noise emails",
                actor="Code",
                detail="Skipped automated OOO replies and read receipts (0 tokens)",
                count=ooo_skipped,
            ),
            PipelineStepLog(
                step="3. Extract facts & verify quotes",
                actor="AI + Code",
                detail=(
                    f"Structured JSON read + verbatim quote check ({self.config.llm.default_model})"
                ),
                count=llm_extracted,
            ),
            PipelineStepLog(
                step="4. Recompute 4-step dates & float",
                actor="Code",
                detail="Deterministic domino math + Q1 routing policy",
                count=len(self.orders),
            ),
            PipelineStepLog(
                step="5. Draft routed messages",
                actor="AI",
                detail="Runs strictly after code picks action; skipped for do_nothing",
                count=drafted_count,
            ),
            PipelineStepLog(
                step="6. Queue for human approval",
                actor="Human",
                detail="Orders needing a decision in Needs you",
                count=len(self.needs_you_orders()),
            ),
        ]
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
            "edited": "Edited draft and sent.",
            "rejected": f"Rejected (reason: {reject_reason}).",
        }
        rec.audit.append(
            AuditEntry(
                date_label=self.current_date.strftime("%d %b"),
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
                date_label=self.current_date.strftime("%d %b"),
                actor="You",
                message=f"Reopened order for review ({reviewer}).",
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
