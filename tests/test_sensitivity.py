"""Threshold sensitivity tests: small config shifts must not flip clear decisions."""

from datetime import date

from northstar.config import StepDurations, load_project_config
from northstar.schedule import recompute_schedule
from northstar.schemas import EmailExtraction, PurchaseOrder


def test_clear_routing_decisions_are_stable_under_small_threshold_nudges() -> None:
    base_cfg = load_project_config()
    today = date(2026, 5, 15)

    escalate_po = PurchaseOrder(
        po_id="PO-4471",
        item="Switchgear panels",
        vendor="Voltaro Electric",
        region="EU",
        equipment_type="switchgear",
        promised_date=date(2026, 6, 7),
        need_by_date=date(2026, 6, 10),
        activity_float_days=0,
        last_contact_date=date(2026, 5, 13),
        plan_start_date=date(2026, 5, 1),
        step_durations=StepDurations(drawing_approval=12, manufacture=18, inspection=3, shipping=4),
    )
    escalate_ext = EmailExtraction(
        po_id="PO-4471",
        current_step="drawing_approval",
        step_blocked=True,
        blocker_owner="northstar_internal",
        date_precision="exact",
        evidence_quote="Drawings are still waiting",
        confidence=0.92,
        quote_verified=True,
    )

    quiet_po = PurchaseOrder(
        po_id="PO-4605",
        item="Air handling units",
        vendor="Boreal Thermal",
        region="NA",
        equipment_type="hvac",
        promised_date=date(2026, 6, 12),
        need_by_date=date(2026, 6, 14),
        activity_float_days=14,
        last_contact_date=date(2026, 5, 13),
        plan_start_date=date(2026, 5, 1),
        step_durations=StepDurations(drawing_approval=7, manufacture=16, inspection=3, shipping=6),
    )
    quiet_ext = EmailExtraction(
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

    for float_delta in (-2, -1, 0, 1, 2):
        for quiet_delta in (-2, -1, 0, 1, 2):
            cfg = base_cfg.model_copy(deep=True)
            for reg in cfg.regions.values():
                reg.escalation_float_days += float_delta
                reg.chase_quiet_days = max(3, reg.chase_quiet_days + quiet_delta)

            assert recompute_schedule(escalate_po, escalate_ext, today, cfg).action == "escalate"
            assert recompute_schedule(quiet_po, quiet_ext, today, cfg).action == "do_nothing"
