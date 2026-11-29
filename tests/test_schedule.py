from datetime import date

from northstar.config import StepDurations, load_project_config
from northstar.schedule import recompute_schedule, rules_baseline
from northstar.schemas import EmailExtraction, PurchaseOrder


def _make_po(**overrides: object) -> PurchaseOrder:
    base: dict[str, object] = {
        "po_id": "PO-4471",
        "item": "Switchgear panels",
        "vendor": "Voltaro Electric",
        "region": "EU",
        "equipment_type": "switchgear",
        "promised_date": date(2026, 6, 7),
        "need_by_date": date(2026, 6, 10),
        "activity_float_days": 0,
        "last_contact_date": date(2026, 5, 13),
        "plan_start_date": date(2026, 5, 1),
        "step_durations": StepDurations(
            drawing_approval=12, manufacture=18, inspection=3, shipping=4
        ),
    }
    base.update(overrides)
    return PurchaseOrder.model_validate(base)


def test_hidden_internal_drawing_slip_escalates_while_rules_baseline_misses() -> None:
    cfg = load_project_config()
    po = _make_po()
    today = date(2026, 5, 15)
    extraction = EmailExtraction(
        po_id="PO-4471",
        current_step="drawing_approval",
        step_blocked=True,
        blocker_owner="northstar_internal",
        claimed_delivery_date=date(2026, 6, 7),
        step_expected_done_date=None,
        date_precision="exact",
        evidence_quote="Drawings are still waiting on your comments",
        confidence=0.92,
        quote_verified=True,
    )

    # 2026-05-15 + 12 + 18 + 3 + 4 = 2026-06-21 -> 11 days past 2026-06-10 need-by
    res = recompute_schedule(po, extraction, today, cfg)
    assert res.projected_arrival_date == date(2026, 6, 21)
    assert res.remaining_float_days == -11
    assert res.action == "escalate"
    assert res.recipient == "project_manager"
    assert res.rules_baseline_action == "do_nothing"


def test_supplier_side_sub_supplier_hold_escalates_while_rules_baseline_misses() -> None:
    cfg = load_project_config()
    po = _make_po(
        po_id="PO-4560",
        promised_date=date(2026, 6, 18),
        need_by_date=date(2026, 6, 20),
        activity_float_days=1,
        step_durations=StepDurations(
            drawing_approval=10, manufacture=20, inspection=5, shipping=10
        ),
    )
    extraction = EmailExtraction(
        po_id="PO-4560",
        current_step="manufacture",
        step_blocked=True,
        blocker_owner="vendor_sub_supplier",
        claimed_delivery_date=date(2026, 6, 18),
        step_expected_done_date=date(2026, 6, 14),  # assembly finishes 14 Jun + 5 inspect + 10 ship
        date_precision="exact",
        evidence_quote="alternator coils are held in customs",
        confidence=0.9,
        quote_verified=True,
    )

    res = recompute_schedule(po, extraction, date(2026, 5, 15), cfg)
    # 2026-06-14 + 15d = 2026-06-29; (20 Jun - 29 Jun) + 1 = -8
    assert res.projected_arrival_date == date(2026, 6, 29)
    assert res.remaining_float_days == -8
    assert res.action == "escalate"
    assert res.rules_baseline_action == "do_nothing"


def test_late_with_float_stays_quiet_while_rules_baseline_false_alarms() -> None:
    cfg = load_project_config()
    po = _make_po(
        po_id="PO-4605",
        promised_date=date(2026, 6, 19),
        need_by_date=date(2026, 6, 14),
        activity_float_days=14,
    )
    extraction = EmailExtraction(
        po_id="PO-4605",
        current_step="shipping",
        step_blocked=False,
        blocker_owner="vendor",
        claimed_delivery_date=date(2026, 6, 19),
        date_precision="exact",
        evidence_quote="expect delivery on 19 Jun",
        confidence=0.95,
        quote_verified=True,
    )

    res = recompute_schedule(po, extraction, date(2026, 5, 15), cfg)
    assert res.remaining_float_days == 9
    assert res.action == "do_nothing"
    # The fair no-AI rule also uses float, so it agrees here (no straw-man baseline).
    assert res.rules_baseline_action == "do_nothing"


def test_internal_hold_with_spare_buffer_routes_to_nudge_internal() -> None:
    cfg = load_project_config()
    po = _make_po(
        po_id="PO-4625",
        need_by_date=date(2026, 6, 25),
        activity_float_days=10,
    )
    extraction = EmailExtraction(
        po_id="PO-4625",
        current_step="drawing_approval",
        step_blocked=True,
        blocker_owner="northstar_internal",
        step_expected_done_date=date(2026, 5, 22),
        date_precision="exact",
        evidence_quote="awaiting NorthStar civil review",
        confidence=0.9,
        quote_verified=True,
    )

    # 22 May + (18 + 3 + 4 = 25d) = 16 Jun; (25 Jun - 16 Jun) + 10 = +19
    res = recompute_schedule(po, extraction, date(2026, 5, 15), cfg)
    assert res.remaining_float_days == 19
    assert res.action == "nudge_internal"
    assert res.recipient == "internal_engineer"


def test_vague_date_routes_to_chase_vendor() -> None:
    cfg = load_project_config()
    po = _make_po(po_id="PO-4533")
    extraction = EmailExtraction(
        po_id="PO-4533",
        current_step="manufacture",
        step_blocked=False,
        blocker_owner="vendor",
        claimed_delivery_date=None,
        date_precision="vague",
        evidence_quote="sometime late next month",
        confidence=0.88,
        quote_verified=True,
    )

    res = recompute_schedule(po, extraction, date(2026, 5, 15), cfg)
    assert res.action == "chase_vendor"
    assert res.recipient == "vendor"


def test_unverified_quote_routes_to_manual_review() -> None:
    cfg = load_project_config()
    po = _make_po()
    extraction = EmailExtraction(
        po_id="PO-4471",
        current_step="manufacture",
        step_blocked=False,
        blocker_owner="none",
        claimed_delivery_date=date(2026, 6, 7),
        date_precision="exact",
        evidence_quote="fabricated quote not in email",
        confidence=0.9,
        quote_verified=False,
    )

    res = recompute_schedule(po, extraction, date(2026, 5, 15), cfg)
    assert res.action == "manual_review"
    assert res.recipient == "expediter"


def test_rules_baseline_chases_quiet_vendor() -> None:
    cfg = load_project_config()
    po = _make_po(last_contact_date=date(2026, 5, 1))
    assert rules_baseline(po, date(2026, 5, 15), cfg) == "chase_vendor"


def test_unblocked_email_with_late_step_date_overrides_optimistic_delivery_claim() -> None:
    cfg = load_project_config()
    po = _make_po(
        po_id="PO-4588",
        promised_date=date(2026, 6, 14),
        need_by_date=date(2026, 6, 16),
        activity_float_days=0,
        step_durations=StepDurations(drawing_approval=12, manufacture=24, inspection=5, shipping=8),
    )
    extraction = EmailExtraction(
        po_id="PO-4588",
        current_step="inspection",
        step_blocked=False,
        blocker_owner="third_party_inspector",
        claimed_delivery_date=date(2026, 6, 14),
        step_expected_done_date=date(2026, 6, 10),
        date_precision="exact",
        evidence_quote="FAT slot out to 10 Jun",
        confidence=0.91,
        quote_verified=True,
    )

    # 10 Jun + 8d shipping = 18 Jun -> overrides optimistic 14 Jun claim -> -2d float -> escalate
    res = recompute_schedule(po, extraction, date(2026, 5, 15), cfg)
    assert res.projected_arrival_date == date(2026, 6, 18)
    assert res.remaining_float_days == -2
    assert res.action == "escalate"


def test_vague_window_already_past_is_counted_from_today() -> None:
    cfg = load_project_config()
    po = _make_po(po_id="PO-V1", need_by_date=date(2026, 6, 1), activity_float_days=0)
    ext = EmailExtraction(
        po_id="PO-V1",
        current_step="shipping",
        step_blocked=False,
        blocker_owner="none",
        date_precision="vague",
        vague_window_start=date(2026, 5, 1),
        vague_window_end=date(2026, 5, 31),
        vague_phrase="this month",
        evidence_quote="this month",
        confidence=0.9,
        quote_verified=True,
    )
    res = recompute_schedule(po, ext, date(2026, 5, 15), cfg)
    assert res.projected_arrival_date == date(2026, 5, 15)
    assert res.date_confidence == "vague"
    assert res.action == "chase_vendor"


def test_supplier_who_just_wrote_is_not_quiet() -> None:
    cfg = load_project_config()
    po = _make_po(po_id="PO-Q1", last_contact_date=date(2026, 4, 1))
    ext = EmailExtraction(
        po_id="PO-Q1",
        current_step="manufacture",
        step_blocked=False,
        blocker_owner="none",
        claimed_delivery_date=po.promised_date,
        date_precision="exact",
        evidence_quote="on track",
        confidence=0.9,
        quote_verified=True,
    )
    stale = recompute_schedule(po, ext, date(2026, 5, 15), cfg)
    fresh = recompute_schedule(po, ext, date(2026, 5, 15), cfg, last_heard=date(2026, 5, 14))
    assert stale.action == "chase_vendor"
    assert fresh.action == "do_nothing"
