"""Demo state: a prebuilt snapshot of both rounds plus a shared, append-only event log.

The pipeline output never changes at runtime, so it is computed once (``make snapshot``) and
loaded from one JSON file. Everything a person does (approve, edit, dismiss, reopen, run checks)
is an event. The page is ``apply_events(snapshot, events)``: a pure function, so every server
instance shows the same thing for the same log. The log lives in Redis on Vercel and in a local
JSON file otherwise.
"""

import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from northstar.config import REPO_ROOT, ProjectConfig, load_project_config
from northstar.review.store import (
    REJECT_REASON_TEXT,
    AuditEntry,
    LLMSpan,
    OrderRecord,
    PipelineStepLog,
    ReviewWorkspace,
    RoundStats,
    UnmatchedEmail,
)
from northstar.schemas import CleaningReport, DecisionKind, HumanDecision, RejectReason

SNAPSHOT_PATH = REPO_ROOT / "data" / "snapshot" / "demo.json"
DEMO_DIR = REPO_ROOT / "data" / "demo"
REPLAY_DIR = REPO_ROOT / "model-output"
REVIEWER = "Mara K."


class RoundSnapshot(BaseModel):
    round_number: int
    current_date: date
    stats: RoundStats
    activity: list[PipelineStepLog]
    orders: dict[str, OrderRecord]


class Snapshot(BaseModel):
    project_name: str
    default_model: str
    round1: RoundSnapshot
    round2: RoundSnapshot
    cleaning_report: CleaningReport
    raw_rows: list[dict[str, object]]
    unmatched: list[UnmatchedEmail]
    llm_calls: list[LLMSpan]


class DemoEvent(BaseModel):
    kind: Literal["decide", "reopen", "run_checks"]
    at: datetime
    po_id: str | None = None
    decision: DecisionKind | None = None
    edited_body: str | None = None
    reject_reason: RejectReason | None = None


class SentMessage(BaseModel):
    """What went out when the decision was made; the reply round may no longer need a message."""

    recipient: str
    subject: str
    body: str


class DemoView(BaseModel):
    """What every screen renders: the snapshot with the event log applied."""

    round_number: int
    current_date: date
    last_run_label: str
    orders: dict[str, OrderRecord]
    activity: list[PipelineStepLog]
    stats: RoundStats
    settled_at: dict[str, datetime] = Field(default_factory=dict)
    sent: dict[str, SentMessage] = Field(default_factory=dict)
    decisions: list[HumanDecision] = Field(default_factory=list)

    def needs_you(self) -> list[OrderRecord]:
        items = [r for r in self.orders.values() if _needs_decision(r)]
        return sorted(items, key=lambda r: r.schedule.remaining_float_days)

    def settled(self) -> list[OrderRecord]:
        items = [
            r
            for r in self.orders.values()
            if r.decision is not None and r.po.po_id in self.settled_at
        ]
        return sorted(items, key=lambda r: self.settled_at[r.po.po_id])

    def fine(self) -> list[OrderRecord]:
        items = [
            r
            for r in self.orders.values()
            if not _needs_decision(r) and r.po.po_id not in self.settled_at
        ]
        return sorted(items, key=lambda r: r.schedule.remaining_float_days)

    def all_sorted(self) -> list[OrderRecord]:
        return sorted(self.orders.values(), key=lambda r: r.schedule.remaining_float_days)


def _needs_decision(rec: OrderRecord) -> bool:
    return rec.decision is None and rec.schedule.action != "do_nothing"


# --- Snapshot -------------------------------------------------------------------------------


def build_snapshot(
    config: ProjectConfig | None = None,
    *,
    demo_dir: Path = DEMO_DIR,
    replay_dir: Path = REPLAY_DIR,
) -> Snapshot:
    """Run the full pipeline offline (replay) for both rounds. Deterministic."""
    cfg = config or load_project_config()
    ws = ReviewWorkspace(config=cfg, demo_dir=demo_dir, replay_dir=replay_dir)
    r1 = RoundSnapshot(
        round_number=1,
        current_date=ws.current_date,
        stats=ws.round_stats[1],
        activity=list(ws.activity_steps),
        orders={k: v.model_copy(deep=True) for k, v in ws.orders.items()},
    )
    ws.run_next_day()
    r2 = RoundSnapshot(
        round_number=2,
        current_date=ws.current_date,
        stats=ws.round_stats[2],
        activity=list(ws.activity_steps),
        orders={k: v.model_copy(deep=True) for k, v in ws.orders.items()},
    )
    raw = json.loads((demo_dir / "raw_pos.json").read_text(encoding="utf-8"))
    assert ws.cleaning_report is not None
    return Snapshot(
        project_name=cfg.project_name,
        default_model=cfg.llm.default_model,
        round1=r1,
        round2=r2,
        cleaning_report=ws.cleaning_report,
        raw_rows=raw,
        unmatched=ws.unmatched_emails,
        llm_calls=ws.llm_calls,
    )


def snapshot_json(snapshot: Snapshot) -> str:
    return snapshot.model_dump_json(indent=1) + "\n"


def write_snapshot(path: Path = SNAPSHOT_PATH) -> Snapshot:
    snap = build_snapshot()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(snapshot_json(snap), encoding="utf-8")
    return snap


def load_snapshot(path: Path = SNAPSHOT_PATH) -> Snapshot:
    return Snapshot.model_validate_json(path.read_text(encoding="utf-8"))


# --- Events -> view -------------------------------------------------------------------------


def _decision_audit(event: DemoEvent, label: str) -> AuditEntry:
    text = {
        "approved_as_is": "Approved as written and sent.",
        "edited": "Edited the draft and sent it.",
        "rejected": (
            f"Dismissed: {REJECT_REASON_TEXT.get(event.reject_reason or '', 'no reason')}."
        ),
    }[event.decision or "approved_as_is"]
    return AuditEntry(date_label=label, actor="You", message=text)


def _day(value: date) -> str:
    return f"{value.day} {value.strftime('%b')}"


def validate_event(view: DemoView, event: DemoEvent) -> None:
    """Reject events that would create an illegal state. Raises KeyError/ValueError."""
    if event.kind == "run_checks":
        return
    if event.po_id is None or event.po_id not in view.orders:
        raise KeyError(f"Unknown PO: {event.po_id}")
    rec = view.orders[event.po_id]
    if event.kind == "reopen":
        if rec.decision is None:
            raise ValueError(f"{event.po_id} has no decision to reopen")
        return
    if not _needs_decision(rec):
        raise ValueError(f"{event.po_id} does not need a decision")
    if event.decision == "edited" and not (event.edited_body and event.edited_body.strip()):
        raise ValueError("An edit needs the edited message text")
    if event.decision == "rejected" and event.reject_reason is None:
        raise ValueError("Dismissing needs a reason")
    no_draft = rec.draft is None or rec.draft.failure_reason is not None
    if event.decision == "approved_as_is" and no_draft:
        raise ValueError(f"{event.po_id} has no draft to approve; write the message instead")


def apply_events(snapshot: Snapshot, events: list[DemoEvent]) -> DemoView:
    """Pure: replay the event log on top of the snapshot."""
    run_event = next((e for e in events if e.kind == "run_checks"), None)
    in_round2 = False
    r1_lines = {k: len(v.audit) for k, v in snapshot.round1.orders.items()}

    orders = {k: v.model_copy(deep=True) for k, v in snapshot.round1.orders.items()}
    settled_at: dict[str, datetime] = {}
    sent: dict[str, SentMessage] = {}
    decisions: list[HumanDecision] = []
    r1_extra: dict[str, list[AuditEntry]] = {}

    for event in events:
        current = snapshot.round2 if in_round2 else snapshot.round1
        label = _day(current.current_date)
        if event.kind == "run_checks":
            if in_round2:
                continue
            in_round2 = True
            new_orders = {k: v.model_copy(deep=True) for k, v in snapshot.round2.orders.items()}
            for po_id, rec in new_orders.items():
                old = orders.get(po_id)
                extra = r1_extra.get(po_id, [])
                cut = r1_lines.get(po_id, 0)
                rec.audit = rec.audit[:cut] + extra + rec.audit[cut:]
                if old is None:
                    continue
                rec.decision_history = list(old.decision_history)
                updated = rec.lifecycle_state == "round2_updated"
                if old.decision is not None and not (
                    updated and rec.schedule.action != "do_nothing"
                ):
                    rec.decision = old.decision
                    rec.lifecycle_state = "decided"
                else:
                    settled_at.pop(po_id, None)
                    sent.pop(po_id, None)
            orders = new_orders
            continue

        if event.po_id is None or event.po_id not in orders:
            continue
        rec = orders[event.po_id]
        if event.kind == "reopen":
            if rec.decision is None:
                continue
            if rec.decision in decisions:
                decisions.remove(rec.decision)  # superseded: Health counts current decisions only
            rec.decision = None
            r2 = snapshot.round2.orders.get(event.po_id)
            rec.lifecycle_state = (
                "round2_updated"
                if in_round2 and r2 is not None and r2.lifecycle_state == "round2_updated"
                else "queued"
            )
            settled_at.pop(event.po_id, None)
            sent.pop(event.po_id, None)
            entry = AuditEntry(date_label=label, actor="You", message="Reopened for another look.")
            rec.audit.append(entry)
            if not in_round2:
                r1_extra.setdefault(event.po_id, []).append(entry)
            continue

        if not _needs_decision(rec) or event.decision is None:
            continue
        body = event.edited_body.strip() if event.edited_body else None
        decision = HumanDecision(
            po_id=event.po_id,
            decision=event.decision,
            reviewer=REVIEWER,
            decided_at=event.at,
            edited_body=body,
            reject_reason=event.reject_reason,
        )
        if event.decision == "edited" and rec.draft is not None and body:
            rec.draft = rec.draft.model_copy(update={"body": body, "failure_reason": None})
        rec.decision = decision
        rec.decision_history.append(decision)
        rec.lifecycle_state = "decided"
        settled_at[event.po_id] = event.at
        if event.decision != "rejected":
            sent[event.po_id] = SentMessage(
                recipient=rec.schedule.recipient,
                subject=rec.draft.subject if rec.draft else f"{rec.po.po_id} ({rec.po.item})",
                body=body or (rec.draft.body if rec.draft else ""),
            )
        decisions.append(decision)
        entry = _decision_audit(event, label)
        rec.audit.append(entry)
        if not in_round2:
            r1_extra.setdefault(event.po_id, []).append(entry)

    current = snapshot.round2 if in_round2 else snapshot.round1
    stats = current.stats
    last_run = "last run 02:10"
    if run_event is not None and in_round2:
        last_run = f"last run {local_time(run_event.at)}"
    return DemoView(
        round_number=2 if in_round2 else 1,
        current_date=current.current_date,
        last_run_label=last_run,
        orders=orders,
        activity=current.activity,
        stats=stats,
        settled_at=settled_at,
        sent=sent,
        decisions=decisions,
    )


def local_time(value: datetime) -> str:
    """Wall-clock HH:MM for the project site (Europe/Oslo, where the demo is run)."""
    from zoneinfo import ZoneInfo

    return value.astimezone(ZoneInfo("Europe/Oslo")).strftime("%H:%M")


def now() -> datetime:
    return datetime.now(UTC)
