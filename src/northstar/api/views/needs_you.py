"""Needs you: the queue, the order detail, the Gantt chart and the decision panel."""

from dataclasses import dataclass, field
from datetime import date, timedelta

from northstar.api.views.common import (
    ACTION_PILL,
    ACTION_SHORT,
    BLOCKER,
    RECIPIENT,
    REJECT_LABEL,
    REJECT_OPTIONS,
    STEP_LABEL,
    STEPS,
    day,
    is_vague,
    plural,
    signed_days,
)
from northstar.api.views.orders import order_rows
from northstar.review.demo import DemoView, local_time
from northstar.review.store import OrderRecord


@dataclass
class CardVM:
    po_id: str
    title: str
    subtitle: str
    right: str
    right_tone: str
    stripe: str
    settled: bool
    selected: bool


@dataclass
class GanttRow:
    label: str
    plan_left: float
    plan_width: float
    proj_left: float
    proj_width: float
    stuck: bool


@dataclass
class GanttVM:
    ticks: list[tuple[float, str, str]]
    rows: list[GanttRow]
    tone: str
    today_pct: float
    need_pct: float
    need_label: str


@dataclass
class TraceVM:
    """One model call as the person (and a reviewer) can inspect it."""

    title: str
    model: str
    prompt_file: str
    tokens: str
    cache: str
    latency: str
    cost: str
    check: str
    check_tone: str
    input_text: str
    output_text: str
    source: str


@dataclass
class DetailVM:
    po_id: str
    title: str
    meta: str
    pill_text: str
    pill_tone: str
    facts: list[tuple[str, str, str]]
    gantt: GanttVM
    email_from: str
    email_parts: list[tuple[str, bool]]
    agent_read: list[tuple[str, str, str]]
    worked_out: list[str]
    rule_chip: str
    rule_tone: str
    agent_chip: str
    can_decide: bool
    draft_to: str
    draft_subject: str
    draft_body: str
    draft_failed: bool
    settled: bool
    settled_headline: str
    settled_tone: str
    settled_note: str
    sent_subject: str
    sent_body: str
    no_draft_note: str
    audit: list[tuple[str, str, str]]
    traces: list[TraceVM]
    trace_total: str
    draft_check: str
    draft_check_tone: str
    reject_options: list[tuple[str, str]] = field(default_factory=lambda: REJECT_OPTIONS)


def _card(view: DemoView, rec: OrderRecord, selected_id: str | None) -> CardVM:
    sched = rec.schedule
    po = rec.po
    if rec.decision is not None and po.po_id in view.settled_at:
        at = local_time(view.settled_at[po.po_id])
        if rec.decision.decision == "rejected":
            sub = f"Dismissed · {at}"
            right, tone, stripe = "–", "muted", "dismissed"
        else:
            sent = view.sent.get(po.po_id)
            sub = f"Sent to {RECIPIENT[sent.recipient if sent else sched.recipient]} · {at}"
            right, tone, stripe = "✓", "pos", "do_nothing"
        return CardVM(
            po.po_id,
            f"{po.po_id} · {po.item}",
            sub,
            right,
            tone,
            stripe,
            True,
            po.po_id == selected_id,
        )
    if is_vague(rec):
        right, tone = "Unclear", "warn"
    else:
        right = signed_days(sched.remaining_float_days)
        tone = "neg" if sched.remaining_float_days < 0 else "pos"
    word = ACTION_SHORT[sched.action]
    if sched.action == "chase_vendor" and rec.latest_email is None:
        word = f"Quiet {(view.current_date - po.last_contact_date).days} days, ask for news"
    if rec.lifecycle_state == "round2_updated" and sched.action == "do_nothing":
        word = "Recovered after reply"
    elif rec.decision is not None:
        word = "Settled earlier"
    return CardVM(
        po.po_id,
        f"{po.po_id} · {po.item}",
        f"{po.vendor} · {word}",
        right,
        tone,
        sched.action,
        False,
        po.po_id == selected_id,
    )


def _gantt(rec: OrderRecord, today: date) -> GanttVM:
    po = rec.po
    sched = rec.schedule
    ext = rec.extraction
    durations = {s: getattr(po.step_durations, s) for s in STEPS}
    plan_start = po.plan_start_date
    plan_bars: dict[str, tuple[date, date]] = {}
    cursor = plan_start
    for s in STEPS:
        plan_bars[s] = (cursor, cursor + timedelta(days=durations[s]))
        cursor += timedelta(days=durations[s])
    plan_end = cursor
    proj_end = sched.projected_arrival_date
    shift = (proj_end - plan_end).days
    cur = ext.current_step if ext is not None else "shipping"
    cur_idx = STEPS.index(cur) if cur in STEPS else len(STEPS) - 1
    proj_bars: dict[str, tuple[date, date]] = {}
    for i, s in enumerate(STEPS):
        a, b = plan_bars[s]
        if i < cur_idx:
            proj_bars[s] = (a, b)
        elif i == cur_idx:
            proj_bars[s] = (a, b + timedelta(days=max(0, shift)))
        else:
            off = timedelta(days=max(0, shift))
            proj_bars[s] = (a + off, b + off)

    win_start = min(plan_start, today - timedelta(days=4))
    win_end = max(plan_end, proj_end, po.need_by_date) + timedelta(days=5)
    span = max(20, (win_end - win_start).days)

    def pct(d: date) -> float:
        return round(max(0.0, min(100.0, (d - win_start).days / span * 100)), 2)

    ticks: list[tuple[float, str, str]] = []
    for i, frac in enumerate([0, 0.25, 0.5, 0.75, 1]):
        d = win_start + timedelta(days=round(span * frac))
        align = "start" if i == 0 else ("end" if i == 4 else "mid")
        ticks.append((round(frac * 100, 2), day(d), align))
    rows: list[GanttRow] = []
    for s in STEPS:
        pa, pb = plan_bars[s]
        ra, rb = proj_bars[s]
        rows.append(
            GanttRow(
                label=STEP_LABEL[s],
                plan_left=pct(pa),
                plan_width=max(1.5, pct(pb) - pct(pa)),
                proj_left=pct(ra),
                proj_width=max(1.5, pct(rb) - pct(ra)),
                stuck=bool(ext and ext.step_blocked and ext.current_step == s),
            )
        )
    tone = (
        "late"
        if sched.remaining_float_days < 0
        else ("amber" if sched.action != "do_nothing" else "ok")
    )
    return GanttVM(
        ticks, rows, tone, pct(today), pct(po.need_by_date), f"Needed {day(po.need_by_date)}"
    )


def _email_parts(body: str, quote: str) -> list[tuple[str, bool]]:
    q = quote.strip()
    if not q or q not in body:
        return [(body, False)]
    i = body.index(q)
    return [(body[:i], False), (q, True), (body[i + len(q) :], False)]


def _pretty(text: str) -> str:
    import json

    try:
        return json.dumps(json.loads(text), indent=2, ensure_ascii=False)
    except ValueError:
        return text


def draft_fact_check(rec: OrderRecord) -> tuple[str, str]:
    """Code checks the AI draft against the computed facts: quote, dates, spare days."""
    draft, sched, ext = rec.draft, rec.schedule, rec.extraction
    if draft is None or draft.failure_reason or not draft.body:
        return "", ""
    body = draft.body
    missing: list[str] = []
    if ext is not None and ext.evidence_quote.strip() and ext.evidence_quote.strip() not in body:
        missing.append("the supplier's quote")
    if sched.date_confidence != "vague" and day(sched.projected_arrival_date) not in body:
        missing.append(f"arrival {day(sched.projected_arrival_date)}")
    if day(rec.po.need_by_date) not in body:
        missing.append(f"need-by {day(rec.po.need_by_date)}")
    if sched.date_confidence != "vague" and str(abs(sched.remaining_float_days)) not in body:
        missing.append(f"{abs(sched.remaining_float_days)} spare days")
    if missing:
        return f"Code check: draft is missing {', '.join(missing)}. Read before sending.", "bad"
    return "Code check: quote, dates and spare days match the facts ✓", "good"


def _traces(rec: OrderRecord) -> tuple[list[TraceVM], str]:
    out: list[TraceVM] = []
    for i, c in enumerate(rec.llm_calls):
        reply = " (reply)" if i >= 2 and c.gen_ai_operation_name == "extract" else ""
        if c.gen_ai_operation_name == "extract":
            title = f"1 · Read the email{reply}"
            if c.quote_verified is False:
                check, tone = "Quote not found in email: held", "bad"
            else:
                check, tone = "Quote found word for word ✓", "good"
        else:
            title = "2 · Draft the message (after code chose the action)"
            failed = rec.draft is not None and rec.draft.failure_reason is not None
            check, tone = (
                ("Output broken: you write it", "bad") if failed else ("Draft ready", "good")
            )
        cached = c.gen_ai_usage_cache_read_tokens
        out.append(
            TraceVM(
                title=title,
                model=c.gen_ai_request_model,
                prompt_file=c.prompt_file or "prompt",
                tokens=f"{c.gen_ai_usage_input_tokens:,} in · {c.gen_ai_usage_output_tokens:,} out",
                cache=f"{cached:,} cached" if cached else "no cache hit",
                latency=f"{c.latency_ms / 1000:.1f} s",
                cost=f"${c.cost_usd:.4f}",
                check=check,
                check_tone=tone,
                input_text=c.input_text,
                output_text=_pretty(c.output_text),
                source="Recorded answer, replayed offline" if c.from_replay else "Live call",
            )
        )
    total = sum(c.cost_usd for c in rec.llm_calls)
    secs = sum(c.latency_ms for c in rec.llm_calls) / 1000
    summary = (
        f"{len(rec.llm_calls)} model calls · ${total:.4f} · {secs:.1f} s"
        if rec.llm_calls
        else "No model calls: code handled this order alone."
    )
    return out, summary


def _sent_body(rec: OrderRecord) -> str:
    if rec.decision is not None and rec.decision.edited_body:
        return rec.decision.edited_body
    return rec.draft.body if rec.draft else ""


def detail(view: DemoView, rec: OrderRecord) -> DetailVM:
    po, sched, ext = rec.po, rec.schedule, rec.extraction
    fl = sched.remaining_float_days
    vague = is_vague(rec)
    settled = rec.decision is not None and po.po_id in view.settled_at
    rejected = settled and rec.decision is not None and rec.decision.decision == "rejected"
    at = local_time(view.settled_at[po.po_id]) if settled else ""
    sent = view.sent.get(po.po_id) if settled else None
    if settled:
        pill_text = f"Dismissed · {at}" if rejected else f"Settled · sent {at}"
        pill_tone = "neutral" if rejected else "good"
    else:
        pill_text, pill_tone = ACTION_PILL[sched.action], sched.action
        if sched.action == "chase_vendor" and rec.latest_email is None:
            pill_text = "Ask supplier for news"

    arrival = day(sched.projected_arrival_date)
    float_txt = signed_days(fl)
    if vague:
        arrival = f'"{sched.vague_phrase}"' if sched.vague_phrase else "Unclear"
        float_txt = "?"
    elif sched.date_confidence == "vague":
        arrival = f"After {day(sched.projected_arrival_date)}"
    blocker = BLOCKER[ext.blocker_owner] if (ext and ext.step_blocked) else "No blocker"
    facts = [
        ("Needed on site", day(po.need_by_date), ""),
        ("Projected arrival", arrival, "warn" if vague else ""),
        ("Spare days (float)", float_txt, "warn" if vague else ("neg" if fl < 0 else "pos")),
        ("Blocked by", blocker, ""),
    ]

    email = rec.latest_email
    if email is not None:
        email_from = f"From {po.vendor} · {day(email.sent_date)}"
        parts = _email_parts(email.body, ext.evidence_quote if ext else "")
    else:
        email_from = f"No new email from {po.vendor}"
        parts = [(f"Last heard from the supplier on {day(po.last_contact_date)}.", False)]

    if ext is not None:
        if ext.date_precision == "vague":
            given = (
                f'"{ext.vague_phrase}" (no firm date)'
                if ext.vague_phrase
                else "Vague, no firm date"
            )
        elif ext.claimed_delivery_date:
            given = f"{day(ext.claimed_delivery_date)} (claimed)"
        elif ext.step_expected_done_date:
            given = f"{STEP_LABEL[ext.current_step]} done {day(ext.step_expected_done_date)}"
        else:
            given = "None stated"
        status = (
            f"Blocked · {BLOCKER[ext.blocker_owner]}"
            if ext.step_blocked
            else "Progressing normally"
        )
        agent_read = [
            ("Step", STEP_LABEL[ext.current_step], ""),
            ("Status", status, ""),
            ("Date given", given, ""),
            (
                "Quote check",
                "Found in email ✓" if ext.quote_verified else "Not found, held for you",
                "good" if ext.quote_verified else "bad",
            ),
        ]
    else:
        agent_read = [
            ("Email", "None this round", ""),
            ("Last heard", day(po.last_contact_date), ""),
        ]

    rule = sched.rules_baseline_action
    rule_right = rule == sched.action
    can_decide = rec.decision is None and sched.action not in ("do_nothing",)
    draft = rec.draft
    draft_failed = bool(draft and draft.failure_reason)
    settled_headline = ""
    settled_note = (
        "The agent rechecks this order when the next update arrives and flags it again "
        "if the issue stays open."
    )
    if settled and rec.decision is not None:
        if rejected:
            reason = REJECT_LABEL.get(rec.decision.reject_reason or "", "no reason")
            settled_headline = f"Dismissed at {at}. Reason: {reason}. Nothing was sent."
            settled_note = (
                "The reason is logged and added to the test set for the next prompt change."
            )
        else:
            to = RECIPIENT[sent.recipient if sent else sched.recipient]
            settled_headline = f"Settled. Sent to the {to} at {at}."
            settled_note = (
                "The agent rechecks this order when the next update arrives and flags it again "
                "if the issue stays open. (Demo: the message is recorded here, not emailed.)"
            )
    no_draft = ""
    if sched.action == "do_nothing":
        no_draft = "No message needed. This order is tracked quietly."
    elif draft is None:
        no_draft = "No draft for this order: read the email and decide."

    traces, trace_total = _traces(rec)
    draft_check, draft_check_tone = draft_fact_check(rec)
    return DetailVM(
        po_id=po.po_id,
        title=f"{po.po_id} · {po.item}",
        meta=(
            f"{po.vendor} · Region {po.region} · Lead times: "
            + (
                "equipment defaults (estimated)"
                if po.lead_time_source == "estimated_fallback"
                else "from PO schedule"
            )
        ),
        pill_text=pill_text,
        pill_tone=pill_tone,
        facts=facts,
        gantt=_gantt(rec, view.current_date),
        email_from=email_from,
        email_parts=parts,
        agent_read=agent_read,
        worked_out=list(sched.math_trace),
        rule_chip=f"Date-only rule: {ACTION_SHORT[rule]}",
        rule_tone="good" if rule_right else "bad",
        agent_chip=f"Agent: {ACTION_SHORT[sched.action]}",
        can_decide=can_decide,
        draft_to=f"Draft to {RECIPIENT[sched.recipient]}",
        draft_subject=draft.subject if draft else "",
        draft_body=draft.body if draft else "",
        draft_failed=draft_failed,
        settled=settled,
        settled_headline=settled_headline,
        settled_tone="neutral" if rejected else "good",
        settled_note=settled_note,
        sent_subject=(
            sent.subject if sent else (draft.subject if draft else f"{po.po_id} ({po.item})")
        )
        if (settled and not rejected)
        else "",
        sent_body=(sent.body if sent else _sent_body(rec)) if (settled and not rejected) else "",
        no_draft_note=no_draft,
        audit=[(a.date_label, a.actor, a.message) for a in rec.audit],
        traces=traces,
        trace_total=trace_total,
        draft_check=draft_check,
        draft_check_tone=draft_check_tone,
    )


def _money(usd: int) -> str:
    if usd >= 1_000_000:
        return f"${usd / 1_000_000:.1f}M"
    return f"${round(usd / 1000)}k"


def money_line(needs: list[OrderRecord]) -> str:
    """One sentence an exec can read in five seconds: how much equipment is waiting on us."""
    if not needs:
        return "No orders need you right now."
    value = sum(r.po.order_value_usd or 0 for r in needs)
    late = sum(1 for r in needs if r.schedule.remaining_float_days < 0)
    return (
        f"{plural(len(needs), 'order needs', 'orders need')} you, "
        f"{_money(value)} of equipment, {late} will delay the project (no spare days left)."
    )


def tiles(
    view: DemoView, needs: list[OrderRecord], quiet_days: dict[str, int]
) -> list[tuple[str, int, str]]:
    quiet = sum(1 for row in order_rows(view, quiet_days) if row.quiet)
    return [
        ("Open orders", len(view.orders), "/all-orders?view=all"),
        (
            "Will delay the project",
            sum(1 for r in view.orders.values() if r.schedule.remaining_float_days < 0),
            "/all-orders?view=late",
        ),
        (
            "Needs escalation",
            sum(1 for r in needs if r.schedule.action == "escalate"),
            "/all-orders?view=escalate",
        ),
        ("Unmatched or stale", view.stats.unmatched_emails + quiet, "/activity?step=clean"),
    ]


@dataclass
class NeedsYouVM:
    summary: str
    money: str
    tiles: list[tuple[str, int, str]]
    needs: list[CardVM]
    settled: list[CardVM]
    fine_preview: list[CardVM]
    fine_count: int
    detail: DetailVM | None


def needs_you(view: DemoView, selected: str | None, quiet_days: dict[str, int]) -> NeedsYouVM:
    needs = view.needs_you()
    settled = view.settled()
    fine = view.fine()
    hero = "PO-4471"
    pool = {r.po.po_id: r for r in view.orders.values()}
    if selected not in pool:
        if hero in pool and (pool[hero] in needs or not needs):
            selected = hero
        elif needs:
            selected = needs[0].po.po_id
        else:
            selected = hero if hero in pool else next(iter(pool), None)
    parts: list[str] = []
    if settled:
        parts.append(f"{len(settled)} settled today.")
    parts.append(
        f"{len(fine)} {'was' if len(fine) == 1 else 'were'} checked in this run and "
        f"{'is' if len(fine) == 1 else 'are'} fine."
    )
    preview = fine[:3]
    if selected and selected not in {r.po.po_id for r in needs + settled + preview}:
        sel_rec = pool.get(selected)
        if sel_rec is not None and sel_rec in fine:
            preview = [sel_rec, *[r for r in fine[:3] if r is not sel_rec]][:3]
    return NeedsYouVM(
        summary=" ".join(parts),
        money=money_line(needs),
        tiles=tiles(view, needs, quiet_days),
        needs=[_card(view, r, selected) for r in needs],
        settled=[_card(view, r, selected) for r in settled],
        fine_preview=[_card(view, r, selected) for r in preview],
        fine_count=len(fine),
        detail=detail(view, pool[selected]) if selected in pool else None,
    )
