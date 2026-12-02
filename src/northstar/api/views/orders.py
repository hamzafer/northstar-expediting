"""All orders: one row per order, sortable and filterable."""

from dataclasses import dataclass

from northstar.api.views.common import STATUS_SHORT, STEP_LABEL, day, is_vague, signed_days
from northstar.review.demo import DemoView
from northstar.review.store import OrderRecord


@dataclass
class OrderRowVM:
    po_id: str
    item: str
    vendor: str
    region: str
    step: str
    step_key: str
    needed: str
    projected: str
    projected_tone: str
    spare: str
    spare_tone: str
    status: str
    status_tone: str
    last_heard: str
    last_heard_tone: str
    needs_you: bool
    quiet: bool
    late: bool = False
    escalate: bool = False
    spare_note: str = ""


def _spare_note(rec: OrderRecord) -> str:
    po, sched = rec.po, rec.schedule
    gap = (po.need_by_date - sched.projected_arrival_date).days
    if gap < 0 <= sched.remaining_float_days:
        return (
            f"Arrives {-gap} days after the need-by date, but {po.activity_float_days} days "
            "of schedule float absorb it."
        )
    return ""


def order_rows(view: DemoView, quiet_days: dict[str, int]) -> list[OrderRowVM]:
    rows: list[OrderRowVM] = []
    for rec in view.all_sorted():
        sched, po, ext = rec.schedule, rec.po, rec.extraction
        vague = is_vague(rec)
        quiet_for = (view.current_date - po.last_contact_date).days
        quiet = quiet_for > quiet_days.get(po.region, 7)
        pending = rec.decision is None and sched.action != "do_nothing"
        if rec.decision is not None and po.po_id in view.settled_at:
            status, tone = "Settled", "good"
        else:
            status, tone = STATUS_SHORT[sched.action], sched.action
        rows.append(
            OrderRowVM(
                po_id=po.po_id,
                item=po.item,
                vendor=po.vendor,
                region=po.region,
                step=STEP_LABEL[ext.current_step] if ext else "No update",
                step_key=ext.current_step if ext else "",
                needed=day(po.need_by_date),
                projected=f'"{sched.vague_phrase}"'
                if (vague and sched.vague_phrase)
                else day(sched.projected_arrival_date),
                projected_tone="warn" if vague else "",
                spare="?" if vague else signed_days(sched.remaining_float_days, unit=False),
                spare_tone="warn" if vague else ("neg" if sched.remaining_float_days < 0 else ""),
                status=status,
                status_tone=tone,
                last_heard=(
                    f"{day(po.last_contact_date)} · quiet {quiet_for} days"
                    if quiet
                    else day(po.last_contact_date)
                ),
                last_heard_tone="warn" if quiet else "muted",
                needs_you=pending,
                quiet=quiet,
                late=sched.remaining_float_days < 0,
                escalate=pending and sched.action == "escalate",
                spare_note=_spare_note(rec),
            )
        )
    vague_first = sorted(
        rows, key=lambda r: 0 if r.spare_tone == "neg" else (1 if r.spare == "?" else 2)
    )
    return vague_first
