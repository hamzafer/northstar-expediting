import pytest

from northstar.telemetry import SpendCap, SpendCapExceededError


def test_spend_cap_defaults_to_fifty_dollars() -> None:
    cap = SpendCap()
    assert cap.limit_usd == 50.0
    assert cap.remaining_usd == 50.0


def test_spend_cap_stops_run_before_exceeding_limit() -> None:
    cap = SpendCap(limit_usd=50.0)
    cap.check_before_call(estimated_cost_usd=20.0)
    cap.record("claude-sonnet-5-5", 20.0)
    cap.record("claude-opus-5-5", 29.5)

    assert cap.remaining_usd == pytest.approx(0.5)
    assert cap.calls == 2

    with pytest.raises(SpendCapExceededError, match="Spend cap hit"):
        cap.check_before_call(estimated_cost_usd=0.6)


def test_spend_cap_raises_if_actual_cost_crosses_limit() -> None:
    cap = SpendCap(limit_usd=50.0)
    cap.record("claude-fable-5-2", 49.0)

    with pytest.raises(SpendCapExceededError, match="Spend cap exceeded"):
        cap.record("claude-fable-5-2", 1.5)
