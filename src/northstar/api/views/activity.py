"""Activity: each run of checks, step by step."""

from dataclasses import dataclass, field
from datetime import date

from northstar.api.views.common import (
    ACTION_SHORT,
    BLOCKER,
    RECIPIENT,
    STEP_LABEL,
    day,
    is_vague,
    plural,
    signed_days,
)
from northstar.review.demo import DemoView, Snapshot

# --- Activity -------------------------------------------------------------------------------

BUCKET_LABEL = {
    "on_track": "On track",
    "openly_late": "Openly late",
    "hidden_step_slip": "Hidden trouble",
    "late_with_float": "Late but fine",
    "vague_date": "Vague date",
    "ooo_noise": "Auto-replies and receipts",
}
RUN_TIMES = {
    "ingest": "02:00",
    "clean": "02:03",
    "read": "02:05",
    "recompute": "02:07",
    "draft": "02:09",
    "approve": "02:10",
}


@dataclass
class TableVM:
    head: list[str]
    rows: list[list[str]]


@dataclass
class HeldVM:
    subject: str
    count: int
    vendor_q: str


@dataclass
class PipelineStepVM:
    key: str
    actor: str
    actor_class: str
    step: str
    detail: str


@dataclass
class ActivityVM:
    subtitle: str
    steps: list[PipelineStepVM]
    selected: str
    panel_title: str
    panel_meta: str
    panel_lead: str
    fixes: list[tuple[str, str, str]] = field(default_factory=list)
    fixes_note: str = ""
    match_stats: list[tuple[str, int, bool]] = field(default_factory=list)
    held: list[HeldVM] = field(default_factory=list)
    raw_lines: str = ""
    table: TableVM | None = None
    run_log: list[tuple[str, str, str]] = field(default_factory=list)


def _clean_value(value: str | None) -> str:
    if value is None:
        return "dropped"
    try:
        d = date.fromisoformat(value)
    except ValueError:
        return value
    return f"{d.day} {d.strftime('%b %Y')}"


def _messiness(row: dict[str, object]) -> int:
    score = 0
    for key in ("promised_date", "need_by_date"):
        value = str(row.get(key, ""))
        if len(value) != 10 or value[4:5] != "-":
            score += 1
    if str(row.get("region", "")) not in ("NA", "EU", "ME", "APAC"):
        score += 1
    if not str(row.get("po_id", "")).startswith("PO-"):
        score += 1
    if not row.get("step_durations"):
        score += 1
    return score


def _raw_lines(rows: list[dict[str, object]], limit: int = 7) -> str:
    out: list[str] = []
    ordered = sorted(rows, key=lambda r: -_messiness(r))
    for r in ordered[:limit]:
        out.append(
            f"{str(r.get('region', '??')):<14}{str(r.get('po_id', '')):<10}"
            f"{str(r.get('vendor', ''))[:20]:<22}promised {r.get('promised_date')!s:<12}"
            f"need_by {r.get('need_by_date')}"
        )
    return "\n".join(out)


def activity(view: DemoView, snapshot: Snapshot, selected: str | None) -> ActivityVM:
    stats = view.stats
    keys = [s.key for s in view.activity]
    sel = selected if selected in keys else "ingest"
    steps = [
        PipelineStepVM(
            key=s.key,
            actor=s.actor,
            actor_class="AI" if "AI" in s.actor else ("You" if s.actor == "You" else "Code"),
            step=s.step,
            detail=s.detail,
        )
        for s in view.activity
    ]
    when = (
        "in this demo's run, 14 to 15 May" if view.round_number == 1 else "on the replies, 16 May"
    )
    subtitle = (
        f"What the agent did {when}. Every order rechecked, every new email read. "
        "This demo replays recorded model answers."
    )
    report = snapshot.cleaning_report
    fixes = [
        (i.original_value or "missing", _clean_value(i.resolved_value), i.po_id)
        for i in report.issues
        if i.issue_type in ("normalized", "missing_fallback", "duplicate")
    ]
    orders = list(view.orders.values())
    title, meta, lead = "", "", ""
    table: TableVM | None = None
    match_stats: list[tuple[str, int, bool]] = []
    held: list[HeldVM] = []
    if sel == "ingest":
        title, meta = "Ingest", "02:00 · plain code, no AI"
        lead = (
            f"Pulled 4 regional order exports ({report.total_raw} rows), the schedule and "
            f"{stats.new_emails} new emails from the read-only mailbox."
        )
    elif sel == "clean":
        title, meta = "Clean and filter", "02:03 to 02:04 · plain code, no AI"
        lead = (
            f"Fixed {len(fixes)} fields, removed {report.dropped} duplicate rows, matched "
            f"{stats.matched_emails} of {stats.new_emails} emails, held {stats.unmatched_emails} "
            f"for you, and skipped {stats.noise_skipped} auto-replies before any AI call."
        )
        match_stats = [
            ("New emails", stats.new_emails, False),
            ("Matched to an order", stats.matched_emails, False),
            ("Skipped: auto-replies and receipts", stats.noise_skipped, False),
            ("Held: no order number", stats.unmatched_emails, False),
            ("Sent to the AI", stats.sent_to_ai, True),
        ]
        if view.round_number == 1:
            for u in snapshot.unmatched:
                first = view.orders.get(u.candidate_po_ids[0]) if u.candidate_po_ids else None
                held.append(
                    HeldVM(
                        subject=u.email.subject,
                        count=len(u.candidate_po_ids),
                        vendor_q=first.po.vendor if first else "",
                    )
                )
    elif sel == "read":
        title, meta = "Read emails", "02:05 · AI reads, code checks every quote"
        read = [r for r in orders if r.extraction is not None and r.latest_email is not None]
        if view.round_number == 2:  # the reply round reads only the new replies
            replied = snapshot.round2.orders
            read = [
                r
                for r in read
                if r.po.po_id in replied and replied[r.po.po_id].lifecycle_state == "round2_updated"
            ]
        ok = sum(1 for r in read if r.extraction and r.extraction.quote_verified)
        lead = f"Read {len(read)} emails. {ok} of {len(read)} quotes were found word for word."
        table = TableVM(
            ["Order", "Step read", "Stuck?", "Waiting on", "Quote found"],
            [
                [
                    r.po.po_id,
                    STEP_LABEL[r.extraction.current_step],
                    "Yes" if r.extraction.step_blocked else "No",
                    BLOCKER[r.extraction.blocker_owner] if r.extraction.step_blocked else "–",
                    "✓" if r.extraction.quote_verified else "✗ held",
                ]
                for r in sorted(read, key=lambda x: x.po.po_id)
                if r.extraction is not None
            ],
        )
    elif sel == "recompute":
        title, meta = "Recompute dates", "02:07 · plain code, no AI"
        flagged = [r for r in orders if r.schedule.action != "do_nothing"]
        lead = f"Recomputed {len(orders)} orders from the 4-step chain. {len(flagged)} need action."
        table = TableVM(
            ["Order", "System date", "Worked out", "Needed", "Spare days", "Action"],
            [
                [
                    r.po.po_id,
                    day(r.po.promised_date),
                    ("?" if is_vague(r) else day(r.schedule.projected_arrival_date)),
                    day(r.po.need_by_date),
                    "?" if is_vague(r) else signed_days(r.schedule.remaining_float_days, False),
                    ACTION_SHORT[r.schedule.action],
                ]
                for r in sorted(flagged, key=lambda x: x.schedule.remaining_float_days)
            ],
        )
    elif sel == "draft":
        title, meta = "Draft messages", "02:09 · AI writes, only after code picks the action"
        drafted = [r for r in orders if r.draft is not None]
        failed = [r for r in drafted if r.draft and r.draft.failure_reason]
        lead = (
            f"Wrote {len(drafted) - len(failed)} drafts. {len(failed)} failed and "
            "{'is' if len(failed) == 1 else 'are'} left for you to write. Nothing was sent."
        )
        lead = lead.replace(
            "{'is' if len(failed) == 1 else 'are'}", "is" if len(failed) == 1 else "are"
        )
        table = TableVM(
            ["Order", "To", "Subject", "Status"],
            [
                [
                    r.po.po_id,
                    RECIPIENT[r.draft.recipient] if r.draft else "",
                    (r.draft.subject if r.draft else ""),
                    "Failed, write it yourself"
                    if (r.draft and r.draft.failure_reason)
                    else "Ready",
                ]
                for r in drafted
            ],
        )
    else:
        title, meta = "Approve", "You decide. Nothing is sent without you."
        waiting = view.needs_you()
        lead = f"{plural(len(waiting), 'order is', 'orders are')} waiting for you."
        table = TableVM(
            ["Order", "Supplier", "Action", "Spare days"],
            [
                [
                    r.po.po_id,
                    r.po.vendor,
                    ACTION_SHORT[r.schedule.action],
                    "?" if is_vague(r) else signed_days(r.schedule.remaining_float_days, False),
                ]
                for r in waiting
            ],
        )
    run_log = [(RUN_TIMES.get(s.key, ""), s.step, s.detail + ".") for s in view.activity]
    return ActivityVM(
        subtitle=subtitle,
        steps=steps,
        selected=sel,
        panel_title=title,
        panel_meta=meta,
        panel_lead=lead,
        fixes=fixes[:6],
        fixes_note=(
            f"Plus {max(0, len(fixes) - 6)} more. Orders with no step times use the "
            "equipment defaults and are marked as estimated."
        ),
        match_stats=match_stats,
        held=held,
        raw_lines=_raw_lines(snapshot.raw_rows),
        table=table,
        run_log=run_log,
    )
