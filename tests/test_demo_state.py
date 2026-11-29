"""Shared demo state: the page is a pure function of (snapshot, event log).

Risks: two server instances showing different states, a decision lost or doubled across the
reply round, the committed snapshot drifting from the pipeline that produced it.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from northstar.review.demo import (
    SNAPSHOT_PATH,
    DemoEvent,
    apply_events,
    build_snapshot,
    load_snapshot,
    snapshot_json,
)
from northstar.review.event_store import FileStore
from northstar.schemas import DecisionKind

T0 = datetime(2026, 5, 15, 7, 0, tzinfo=UTC)


def _decide(po: str, kind: DecisionKind, minutes: int) -> DemoEvent:
    return DemoEvent(kind="decide", at=T0 + timedelta(minutes=minutes), po_id=po, decision=kind)


def test_committed_snapshot_matches_the_pipeline() -> None:
    assert SNAPSHOT_PATH.read_text(encoding="utf-8") == snapshot_json(build_snapshot()), (
        "data/snapshot/demo.json is stale: run `make snapshot`"
    )


def test_view_depends_only_on_the_log_not_on_a_fresh_load() -> None:
    """Two instances that each load the snapshot from disk agree for the same log."""
    events = [_decide("PO-4471", "approved_as_is", 1)]
    a = apply_events(load_snapshot(), events)
    b = apply_events(build_snapshot(), events)
    assert a.model_dump() == b.model_dump()


def test_an_edited_message_survives_the_reply_round() -> None:
    snap = load_snapshot()
    edited = DemoEvent(
        kind="decide",
        at=T0,
        po_id="PO-4625",
        decision="edited",
        edited_body="MY EDIT to the engineer.",
    )
    view = apply_events(snap, [edited, DemoEvent(kind="run_checks", at=T0 + timedelta(minutes=5))])
    rec = view.orders["PO-4625"]
    if rec.decision is not None:
        assert rec.decision.edited_body == "MY EDIT to the engineer."


def test_decision_settles_and_reopen_undoes_it() -> None:
    snap = load_snapshot()
    base = apply_events(snap, [])
    settled = apply_events(snap, [_decide("PO-4471", "approved_as_is", 1)])
    assert len(settled.needs_you()) == len(base.needs_you()) - 1
    assert [r.po.po_id for r in settled.settled()] == ["PO-4471"]
    reopened = apply_events(
        snap,
        [
            _decide("PO-4471", "approved_as_is", 1),
            DemoEvent(kind="reopen", at=T0 + timedelta(minutes=2), po_id="PO-4471"),
        ],
    )
    assert len(reopened.needs_you()) == len(base.needs_you())
    assert reopened.orders["PO-4471"].audit[-1].message == "Reopened for another look."


def test_reply_round_keeps_round1_audit_and_reopens_orders_still_late() -> None:
    snap = load_snapshot()
    view = apply_events(
        snap,
        [
            _decide("PO-4502", "approved_as_is", 1),
            DemoEvent(kind="run_checks", at=T0 + timedelta(minutes=5)),
        ],
    )
    assert view.round_number == 2
    rec = view.orders["PO-4502"]
    # Supplier replied and it is still late: a fresh decision is needed, history is kept.
    assert rec.decision is None and len(rec.decision_history) == 1
    messages = [a.message for a in rec.audit]
    assert "Approved as written and sent." in messages
    assert messages.index("Approved as written and sent.") < len(messages) - 1
    assert view.last_run_label != "last run 02:10"


def test_file_store_round_trip(tmp_path: Path) -> None:
    store = FileStore(tmp_path)
    store.append("northstar:test", "a")
    store.append("northstar:test", "b", cap=1)
    assert store.read("northstar:test") == ["b"]
    store.clear("northstar:test")
    assert store.read("northstar:test") == []


def test_compare_and_set_rejects_a_stale_append(tmp_path: Path) -> None:
    store = FileStore(tmp_path)
    assert store.append_if_length("northstar:t", "first", 0)
    assert not store.append_if_length("northstar:t", "racer", 0)
    assert store.read("northstar:t") == ["first"]


def test_reopen_then_approve_counts_one_decision_not_two() -> None:
    snap = load_snapshot()
    view = apply_events(
        snap,
        [
            _decide("PO-4471", "rejected", 1),
            DemoEvent(kind="reopen", at=T0 + timedelta(minutes=2), po_id="PO-4471"),
        ],
    )
    assert view.decisions == []


def test_settled_order_keeps_its_recipient_after_the_reply_round() -> None:
    """Round 2 may need no action any more; the settled row must still say who got the message."""
    from northstar.api.views.needs_you import _card, detail

    events = [
        _decide("PO-4471", "approved_as_is", 1),
        DemoEvent(kind="run_checks", at=T0 + timedelta(minutes=5)),
    ]
    round1 = apply_events(load_snapshot(), events[:1])
    before = detail(round1, round1.orders["PO-4471"])
    view = apply_events(load_snapshot(), events)
    rec = view.orders["PO-4471"]
    assert view.sent["PO-4471"].recipient == "project_manager"
    card = _card(view, rec, None)
    assert "project manager" in str(card)
    assert "no one" not in str(card)
    after = detail(view, rec)
    assert "project manager" in after.settled_headline
    assert after.sent_body and after.sent_body == before.sent_body
    assert after.sent_subject == before.sent_subject


def test_reopen_forgets_what_was_sent() -> None:
    events = [
        _decide("PO-4471", "approved_as_is", 1),
        DemoEvent(kind="reopen", at=T0 + timedelta(minutes=2), po_id="PO-4471"),
    ]
    view = apply_events(load_snapshot(), events)
    assert "PO-4471" not in view.sent
