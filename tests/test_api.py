"""FastAPI TestClient smoke tests covering all 5 docs/design/ screens and interactive APIs."""

from pathlib import Path

from fastapi.testclient import TestClient

from northstar.api import create_app


def test_all_five_ui_screens_render_200(tmp_path: Path) -> None:
    app = create_app(
        telemetry_log_path=tmp_path / "telemetry.jsonl",
        decisions_log_path=tmp_path / "decisions.jsonl",
    )
    client = TestClient(app)

    screens = [
        ("/needs-you", "Needs you"),
        ("/activity", "Activity"),
        ("/accuracy", "Accuracy"),
        ("/all-orders", "All orders"),
        ("/health", "Health"),
    ]
    for path, title in screens:
        res = client.get(path)
        assert res.status_code == 200, f"{path} returned {res.status_code}"
        assert title in res.text
        assert "NorthStar" in res.text


def test_api_state_decision_round2_and_telemetry_flow(tmp_path: Path) -> None:
    tel_log = tmp_path / "telemetry.jsonl"
    app = create_app(
        telemetry_log_path=tel_log,
        decisions_log_path=tmp_path / "decisions.jsonl",
    )
    client = TestClient(app)

    # 1. Initial state has real eval summary and queued hero PO-4471
    state = client.get("/api/state").json()
    assert len(state["all_orders"]) == 32
    assert state["eval_summary"]["gate_passed"] is True
    assert any(o["po"]["po_id"] == "PO-4471" for o in state["needs_you"])

    # 2. Approve PO-4471 -> then Reopen -> then Approve again (demo undo flow)
    dec = client.post("/api/orders/PO-4471/decide", json={"decision": "approved_as_is"})
    assert dec.status_code == 200
    reopen = client.post("/api/orders/PO-4471/reopen")
    assert reopen.status_code == 200
    assert reopen.json()["decision"] is None
    assert reopen.json()["lifecycle_state"] == "queued"
    dec2 = client.post("/api/orders/PO-4471/decide", json={"decision": "approved_as_is"})
    assert dec2.status_code == 200

    # 3. Log UI page view -> persisted to telemetry JSONL
    ui = client.post("/api/telemetry/ui", json={"screen": "needs_you", "action": "page_view"})
    assert ui.status_code == 200
    assert tel_log.exists()

    # 4. Run Round 2 checks -> PO-4471 recovers to do_nothing, and PO-4502 remains actionable
    r2 = client.post("/api/run-checks")
    assert r2.status_code == 200
    assert r2.json()["round"] == 2
    state_r2 = client.get("/api/state").json()
    po4471 = next(o for o in state_r2["all_orders"] if o["po"]["po_id"] == "PO-4471")
    assert po4471["schedule"]["action"] == "do_nothing"

    # Regression (Opus/hiring-cto M1): round2_updated PO still needing action can be decided
    r2_dec = client.post("/api/orders/PO-4502/decide", json={"decision": "approved_as_is"})
    assert r2_dec.status_code == 200
