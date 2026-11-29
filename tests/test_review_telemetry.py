from pathlib import Path

import pytest

from northstar.review import load_workspace
from northstar.telemetry import TelemetrySink


def test_workspace_loads_demo_offline_and_routes_hero_orders(tmp_path: Path) -> None:
    sink = TelemetrySink(log_path=tmp_path / "telemetry.jsonl")
    ws = load_workspace(telemetry=sink, decisions_log_path=tmp_path / "decisions.jsonl")

    assert len(ws.orders) == 33
    assert ws.orders["PO-4471"].schedule.action == "escalate"
    assert ws.orders["PO-4471"].draft is not None
    assert ws.orders["PO-4502"].schedule.action == "escalate"
    assert ws.orders["PO-4533"].schedule.action == "chase_vendor"
    # PO-4605 has +14d activity float -> must stay quiet!
    assert ws.orders["PO-4605"].schedule.action == "do_nothing"
    assert ws.orders["PO-4605"].lifecycle_state == "closed_no_action"


def test_record_decision_appends_audit_diff_and_updates_health_metrics(tmp_path: Path) -> None:
    sink = TelemetrySink(log_path=tmp_path / "telemetry.jsonl")
    decisions_log = tmp_path / "decisions.jsonl"
    ws = load_workspace(telemetry=sink, decisions_log_path=decisions_log)

    d1 = ws.record_decision("PO-4471", "approved_as_is")
    assert d1.decision == "approved_as_is"
    assert ws.orders["PO-4471"].lifecycle_state == "decided"

    d2 = ws.record_decision("PO-4502", "edited", edited_body="Updated partial shipment request.")
    assert "draft.body" in d2.field_diff
    assert ws.orders["PO-4502"].draft is not None
    assert ws.orders["PO-4502"].draft.body == "Updated partial shipment request."

    with pytest.raises(ValueError, match="reject_reason"):
        ws.record_decision("PO-4533", "rejected")

    d3 = ws.record_decision("PO-4533", "rejected", reject_reason="already_handled_offline")
    assert d3.reject_reason == "already_handled_offline"

    # Append-only log persisted cleanly
    lines = decisions_log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3

    health = sink.health_snapshot()
    assert health["total_decisions"] == 3
    assert health["approved_as_is"] == 1
    assert health["edited"] == 1
    assert health["rejected"] == 1
    assert health["acceptance_rate"] == pytest.approx(2 / 3, rel=1e-3)
    assert health["reject_reasons"]["already_handled_offline"] == 1


def test_run_next_day_ingests_round2_replies_and_recovers_po4471(tmp_path: Path) -> None:
    sink = TelemetrySink(log_path=tmp_path / "telemetry.jsonl")
    ws = load_workspace(telemetry=sink)

    assert ws.orders["PO-4471"].schedule.action == "escalate"
    assert ws.orders["PO-4471"].schedule.remaining_float_days < 0

    res = ws.run_next_day()
    assert res["round"] == 2
    assert res["updated_orders"] >= 5

    # Round 2 reply from Voltaro confirms expedited arrival 9 Jun (before 10 Jun need-by!)
    po4471 = ws.orders["PO-4471"]
    assert po4471.lifecycle_state == "round2_updated"
    assert po4471.schedule.action == "do_nothing"
    assert po4471.schedule.remaining_float_days >= 0


def test_state_guards_reject_closed_and_repeat_decisions_and_reset_resets_session(
    tmp_path: Path,
) -> None:
    sink = TelemetrySink(log_path=tmp_path / "telemetry.jsonl")
    ws = load_workspace(telemetry=sink)
    spans_before = sink.health_snapshot()["llm_spans"]

    # Closed PO (no action / no draft) cannot be edited or decided
    with pytest.raises(ValueError, match="closed_no_action"):
        ws.record_decision("PO-4605", "edited", edited_body="Should fail")

    # Approve once -> repeat decision must fail
    ws.record_decision("PO-4471", "approved_as_is")
    with pytest.raises(ValueError, match="decided"):
        ws.record_decision("PO-4471", "rejected", reject_reason="false_alarm")

    # Round 2 preserves append-only decision history
    ws.run_next_day()
    assert len(ws.orders["PO-4471"].decision_history) == 1

    # Reset starts a new telemetry session so span/cost counts do not double
    ws.reset()
    health_after = sink.health_snapshot()
    assert health_after["llm_spans"] == spans_before
    assert health_after["total_decisions"] == 0
