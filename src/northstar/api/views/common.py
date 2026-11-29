"""Shared labels and formatting for every screen."""

from dataclasses import dataclass
from datetime import date

from northstar.review.store import OrderRecord

STEPS = ["drawing_approval", "manufacture", "inspection", "shipping"]
STEP_LABEL = {
    "drawing_approval": "Drawing approval",
    "manufacture": "Manufacture",
    "inspection": "Inspection",
    "shipping": "Shipping",
    "delivered": "Delivered",
}
ACTION_SHORT = {
    "escalate": "Escalate",
    "chase_vendor": "Ask for exact date",
    "nudge_internal": "Nudge our engineer",
    "manual_review": "Held for you",
    "do_nothing": "On track",
}
ACTION_PILL = {
    "escalate": "Escalate to project manager",
    "chase_vendor": "Ask supplier for exact date",
    "nudge_internal": "Nudge NorthStar engineer",
    "manual_review": "Held for you to read",
    "do_nothing": "Checked and fine",
}
STATUS_SHORT = {
    "escalate": "Escalate",
    "chase_vendor": "Ask for date",
    "nudge_internal": "Nudge",
    "manual_review": "Held",
    "do_nothing": "Fine",
}
BLOCKER = {
    "northstar_internal": "Us: drawing review",
    "vendor": "Supplier shop floor",
    "vendor_sub_supplier": "Supplier's sub-supplier",
    "third_party_inspector": "Outside inspector",
    "external_customs": "Customs",
    "none": "No blocker",
}
RECIPIENT = {
    "project_manager": "project manager",
    "vendor": "supplier",
    "internal_engineer": "NorthStar engineer",
    "expediter": "expediter",
    "none": "no one",
}
REJECT_OPTIONS = [
    ("false_alarm", "Not actually late"),
    ("wrong_step_or_date", "Wrong date read"),
    ("wrong_recipient", "Wrong recipient"),
    ("already_handled_offline", "Already handled offline"),
    ("quote_misread", "Quote misread"),
]
REJECT_LABEL = dict(REJECT_OPTIONS)


def day(value: date | None) -> str:
    if value is None:
        return "—"
    return f"{value.day} {value.strftime('%b')}"


def weekday_day(value: date) -> str:
    return f"{value.strftime('%a')} {value.day} {value.strftime('%b')}"


def signed_days(n: int, unit: bool = True) -> str:
    sign = "−" if n < 0 else "+"
    return f"{sign}{abs(n)}{' days' if unit else ''}"


def plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def is_vague(rec: OrderRecord) -> bool:
    return rec.schedule.date_confidence == "vague" and rec.schedule.remaining_float_days >= 0


@dataclass
class KpiVM:
    label: str
    value: str
    sub: str
    tone: str = ""


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"
