"""App contract: every screen renders filled, and actions go through the shared event log."""

from pathlib import Path

from fastapi.testclient import TestClient

from northstar.api import create_app
from northstar.review.event_store import FileStore


def _client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(store=FileStore(tmp_path)))


def test_all_five_screens_render_server_side(tmp_path: Path) -> None:
    client = _client(tmp_path)
    for path, title in [
        ("/needs-you", "Needs you"),
        ("/activity", "Activity"),
        ("/accuracy", "Accuracy"),
        ("/all-orders", "All orders"),
        ("/health", "Health"),
    ]:
        res = client.get(path)
        assert res.status_code == 200, path
        assert title in res.text
        assert "Loading" not in res.text


def test_needs_you_shows_money_at_risk_and_summary_tiles(tmp_path: Path) -> None:
    client = _client(tmp_path)
    page = client.get("/needs-you").text
    assert (
        "7 orders need you, $4.4M of equipment, 4 will delay the project (no spare days left)."
        in page
    )
    for label, value in [
        ("Open orders", 33),
        ("Will delay the project", 4),
        ("Needs escalation", 4),
        ("Unmatched or stale", 2),
    ]:
        assert (
            f'<span class="muted kpi-label">{label}</span><span class="kpi-val">{value}</span>'
            in page
        )
    assert client.post("/api/orders/PO-4471/decide", json={"decision": "approved_as_is"}).is_success
    after = client.get("/needs-you").text
    assert (
        "6 orders need you, $3.6M of equipment, 3 will delay the project (no spare days left)."
        in after
    )


def test_decide_reopen_round2_and_reset_flow(tmp_path: Path) -> None:
    client = _client(tmp_path)
    state = client.get("/api/state").json()
    assert any(o["po"]["po_id"] == "PO-4471" for o in state["needs_you"])

    assert client.post("/api/orders/PO-4471/decide", json={"decision": "approved_as_is"}).is_success
    assert (
        client.post("/api/orders/PO-4471/decide", json={"decision": "approved_as_is"}).status_code
        == 400
    )
    assert client.post("/api/orders/PO-4471/reopen").is_success
    assert client.post("/api/orders/PO-9999/reopen").status_code == 404
    rejected = client.post("/api/orders/PO-4502/decide", json={"decision": "rejected"})
    assert rejected.status_code == 400  # a dismissal needs a reason

    assert client.post("/api/run-checks").json()["round"] == 2
    r2 = client.get("/api/state").json()
    po4471 = next(o for o in r2["all_orders"] if o["po"]["po_id"] == "PO-4471")
    assert po4471["schedule"]["action"] == "do_nothing"
    assert client.post("/api/orders/PO-4502/decide", json={"decision": "approved_as_is"}).is_success

    assert client.post("/api/reset").is_success
    assert client.get("/api/state").json()["round_number"] == 1


def test_form_actions_redirect_back_with_a_toast(tmp_path: Path) -> None:
    client = _client(tmp_path)
    res = client.post(
        "/actions/decide",
        data={"po_id": "PO-4471", "decision": "approved_as_is"},
        follow_redirects=False,
    )
    assert res.status_code == 303
    assert res.headers["location"] == "/needs-you?po=PO-4471&done=approved_as_is"
    page = client.get(res.headers["location"]).text
    assert "Settled today (1)" in page
    assert "Recorded as sent (demo: not emailed). The order moved to Settled today." in page


def test_a_stale_double_click_redirects_with_a_message_not_an_error(tmp_path: Path) -> None:
    client = _client(tmp_path)
    form = {"po_id": "PO-4471", "decision": "approved_as_is"}
    assert client.post("/actions/decide", data=form, follow_redirects=False).status_code == 303
    again = client.post("/actions/decide", data=form, follow_redirects=False)
    assert again.status_code == 303
    assert "done=stale" in again.headers["location"]
    empty = client.post(
        "/actions/decide",
        data={"po_id": "PO-4502", "decision": "edited", "edited_body": "  "},
        follow_redirects=False,
    )
    assert "done=need_text" in empty.headers["location"]


def test_quiet_supplier_send_my_message_shows_what_was_sent(tmp_path: Path) -> None:
    client = _client(tmp_path)
    form = {"po_id": "PO-4540", "decision": "edited", "edited_body": "Any news on the fire pumps?"}
    res = client.post("/actions/decide", data=form)
    assert "Any news on the fire pumps?" in res.text


def test_approve_with_changed_text_sends_the_changed_text(tmp_path: Path) -> None:
    client = _client(tmp_path)
    form = {
        "po_id": "PO-4471",
        "decision": "approved_as_is",
        "edited_body": "Changed before approve.",
    }
    res = client.post("/actions/decide", data=form)
    assert "Changed before approve." in res.text
    assert "Edited the draft and sent it." in res.text


def test_store_down_shows_a_message_and_changes_nothing(tmp_path: Path) -> None:
    from northstar.review.event_store import StoreError

    class DownStore(FileStore):
        def read(self, key: str) -> list[str]:
            raise StoreError("Shared store unreachable: test")

    client = TestClient(create_app(store=DownStore(tmp_path)))
    page = client.get("/needs-you")
    assert page.status_code == 200 and "Shared store unreachable" in page.text
    res = client.post(
        "/actions/decide",
        data={"po_id": "PO-4471", "decision": "approved_as_is"},
        follow_redirects=False,
    )
    assert "done=store_down" in res.headers["location"]


def test_crlf_from_a_browser_form_still_counts_as_approved(tmp_path: Path) -> None:
    client = _client(tmp_path)
    draft = next(
        o for o in client.get("/api/state").json()["needs_you"] if o["po"]["po_id"] == "PO-4471"
    )["draft"]["body"]
    form = {
        "po_id": "PO-4471",
        "decision": "approved_as_is",
        "edited_body": draft.replace("\n", "\r\n") + "\r\n",
    }
    res = client.post("/actions/decide", data=form)
    assert "Approved as written and sent." in res.text


def test_read_step_counts_only_the_replies_in_the_reply_round(tmp_path: Path) -> None:
    """After Run checks the Read step card and its panel must agree (8 replies, not 32)."""
    client = _client(tmp_path)
    assert "Read 32 emails. 32 of 32" in client.get("/activity?step=read").text
    assert client.post("/api/run-checks").json()["round"] == 2
    page = client.get("/activity?step=read").text
    assert "8 read" in page
    assert "Read 8 emails. 8 of 8 quotes were found word for word." in page
    # A decision after the run must not change what the run read.
    assert client.post("/api/orders/PO-4502/decide", json={"decision": "approved_as_is"}).is_success
    assert (
        "Read 8 emails. 8 of 8 quotes were found word for word."
        in client.get("/activity?step=read").text
    )
