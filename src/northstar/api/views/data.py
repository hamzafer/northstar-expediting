"""Data screen: plain counts and charts over the raw demo and eval inputs (no AI)."""

from __future__ import annotations

import contextlib
import json
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from northstar.review.demo import DemoView


@dataclass
class Bars:
    title: str
    note: str
    rows: list[tuple[str, int, int, str]] = field(default_factory=list)  # label, n, pct, extra


def _bars(
    title: str, note: str, counts: list[tuple[str, int]], extra: dict[str, str] | None = None
) -> Bars:
    top = max((n for _, n in counts), default=1) or 1
    return Bars(
        title, note, [(k, n, round(n / top * 100), (extra or {}).get(k, "")) for k, n in counts]
    )


def _load(path: Path) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    return data if isinstance(data, list) else []


REGION_CLEAN = {"Europe": "EU", "GCC": "ME", "AP": "APAC", "Asia-Pacific": "APAC"}
ACTION_LABEL = {
    "do_nothing": "Do nothing",
    "escalate": "Escalate",
    "chase_vendor": "Ask supplier",
    "nudge_internal": "Nudge our engineer",
}
FIX_LABEL = {
    "need_by_date": "Needed-on-site date reformatted",
    "promised_date": "Promised date reformatted",
    "region": "Region name standardized",
    "po_id": "Broken PO number repaired",
    "step_durations": "Missing step times, default used",
}


def data_screen(view: DemoView, repo_root: Path) -> dict[str, Any]:
    demo, ev = repo_root / "data" / "demo", repo_root / "data" / "eval"
    raw = _load(demo / "raw_pos.json")
    emails = _load(demo / "emails.json")
    snap: dict[str, Any] = {}
    with contextlib.suppress(OSError, ValueError):
        snap = json.loads((repo_root / "data" / "snapshot" / "demo.json").read_text())
    report = snap.get("cleaning_report", {}) or {}
    issues = report.get("issues", []) or []

    orders = list(view.orders.values())
    total_value = sum(int(r.po.order_value_usd or 0) for r in orders)

    raw_regions = Counter(str(r.get("region")) for r in raw)
    clean_regions: Counter[str] = Counter()
    value_by_region: Counter[str] = Counter()
    for r in orders:
        clean_regions[r.po.region] += 1
        value_by_region[r.po.region] += int(getattr(r.po, "order_value_usd", 0) or 0)

    fixes: Counter[str] = Counter()
    for i in issues:
        if i.get("issue_type") == "duplicate":
            fixes["Duplicate row removed"] += 1
        else:
            fld = str(i.get("field") or "other")
            fixes[FIX_LABEL.get(fld, fld)] += 1

    actions = Counter(ACTION_LABEL.get(r.schedule.action, r.schedule.action) for r in orders)
    spare_buckets = [
        ("Below 0 (late)", sum(1 for r in orders if r.schedule.remaining_float_days < 0)),
        ("0 to 7", sum(1 for r in orders if 0 <= r.schedule.remaining_float_days <= 7)),
        ("8 to 14", sum(1 for r in orders if 8 <= r.schedule.remaining_float_days <= 14)),
        ("15 to 30", sum(1 for r in orders if 15 <= r.schedule.remaining_float_days <= 30)),
        ("Over 30", sum(1 for r in orders if r.schedule.remaining_float_days > 30)),
    ]
    equipment = Counter(str(r.get("equipment_type", "other")).replace("_", " ") for r in raw)
    vendors = Counter(r.po.vendor for r in orders)
    rounds = Counter(int(e.get("round", 1)) for e in emails)
    by_day = Counter(str(e.get("sent_date", ""))[:10] for e in emails if e.get("round", 1) == 1)

    gt = _load(ev / "ground_truth.json")
    bucket_label = {
        "on_track": "On track",
        "openly_late": "Openly late",
        "hidden_step_slip": "Hidden trouble",
        "late_with_float": "Late but fine",
        "vague_date": "Vague date",
        "ooo_noise": "Auto-replies and receipts",
    }
    buckets = Counter(bucket_label.get(str(g.get("bucket")), str(g.get("bucket"))) for g in gt)
    ev_actions = Counter(ACTION_LABEL.get(g.get("expected_action", ""), "") for g in gt)

    order = ["NA", "EU", "ME", "APAC"]
    return {
        "tiles": [
            ("Raw order rows", len(raw), "from 4 regional systems"),
            ("Clean orders", len(orders), f"{len(raw) - len(orders)} duplicates removed"),
            ("Equipment value", f"${total_value / 1e6:.1f}M", "all open orders"),
            ("Suppliers", len(vendors), f"{len(equipment)} kinds of equipment"),
            (
                "Supplier emails",
                len(emails),
                f"{rounds.get(1, 0)} round 1 · {rounds.get(2, 0)} round 2",
            ),
            ("Fixes in cleaning", len(issues), "dates, regions, IDs, gaps"),
        ],
        "charts_demo": [
            _bars(
                "Region names, as the systems sent them",
                "8 spellings for 4 regions. Cleaning maps them to NA, EU, ME, APAC.",
                raw_regions.most_common(),
                {k: f"→ {REGION_CLEAN.get(k, k)}" for k in raw_regions},
            ),
            _bars(
                "Orders by region, after cleaning",
                "Value of equipment shown on the right.",
                [(k, clean_regions.get(k, 0)) for k in order],
                {k: f"${value_by_region.get(k, 0) / 1e6:.1f}M" for k in order},
            ),
            _bars(
                "What cleaning fixed",
                f"{len(issues)} fixes across {len(raw)} rows.",
                fixes.most_common(),
            ),
            _bars(
                "Spare days per order",
                "Worked out by code from the latest email and step times.",
                spare_buckets,
            ),
            _bars(
                "Action picked by code",
                "Only orders that are not 'do nothing' reach a person.",
                actions.most_common(),
            ),
            _bars("Kinds of equipment", "From the raw rows.", equipment.most_common()),
            _bars(
                "Round 1 emails by day sent",
                "Overnight run reads everything new since the last run.",
                sorted(by_day.items()),
            ),
        ],
        "charts_eval": [
            _bars(
                "Held-out test: kinds of email",
                f"{len(gt)} emails, each with a known right answer.",
                buckets.most_common(),
            ),
            _bars(
                "Held-out test: the right action",
                "What a careful expediter would do.",
                ev_actions.most_common(),
            ),
        ],
        "eval_counts": (
            len(_load(ev / "emails.json")),
            len(_load(ev / "raw_pos.json")),
            sum(1 for g in gt if g.get("is_critical_slip")),
        ),
    }
