import json
from datetime import date
from pathlib import Path

from northstar.config import StepDurations, load_project_config
from northstar.extraction import (
    ProviderResponse,
    ReplayStore,
    draft_message,
    extract_email,
    is_ooo_noise,
    verify_quote,
)
from northstar.schedule import recompute_schedule
from northstar.schemas import PurchaseOrder, VendorEmail
from northstar.telemetry.budget import SpendCap


class _FakeProvider:
    def __init__(self, payload: dict[str, object] | str, stop_reason: str = "end_turn") -> None:
        self.payload = payload
        self.stop_reason = stop_reason
        self.calls = 0

    def complete(
        self, *, system_prompt: str, user_prompt: str, model: str, max_tokens: int
    ) -> ProviderResponse:
        self.calls += 1
        text = self.payload if isinstance(self.payload, str) else json.dumps(self.payload)
        return ProviderResponse(
            raw_text=text,
            input_tokens=250,
            output_tokens=90,
            cache_read_input_tokens=100,
            cache_creation_input_tokens=0,
            latency_ms=120.0,
            stop_reason=self.stop_reason,
        )


def _sample_po() -> PurchaseOrder:
    return PurchaseOrder(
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


def test_ooo_cost_gate_skips_llm_with_zero_calls(tmp_path: Path) -> None:
    cfg = load_project_config()
    po = _sample_po()
    email = VendorEmail(
        email_id="EM-OOO",
        po_id="PO-4471",
        sender="noreply@voltaro.com",
        sent_date=date(2026, 5, 15),
        subject="Automatic reply: Out of Office",
        body="I am out of the office until Monday.",
    )
    provider = _FakeProvider({})
    assert is_ooo_noise(email)

    ext, call = extract_email(
        email,
        po,
        cfg,
        replay_store=ReplayStore(tmp_path),
        provider=provider,
        spend_cap=SpendCap(50.0),
        replay_only=False,
    )
    assert ext.is_noise_skipped is True
    assert call is None
    assert provider.calls == 0


def test_fabricated_quote_fails_verification_and_routes_to_manual_review(tmp_path: Path) -> None:
    cfg = load_project_config()
    po = _sample_po()
    email = VendorEmail(
        email_id="EM-FAB",
        po_id="PO-4471",
        sender="ops@voltaro.com",
        sent_date=date(2026, 5, 14),
        subject="Update PO-4471",
        body="Drawings are still waiting on your comments before fabrication starts.",
    )
    provider = _FakeProvider(
        {
            "po_id": "PO-4471",
            "current_step": "drawing_approval",
            "step_blocked": True,
            "blocker_owner": "northstar_internal",
            "claimed_delivery_date": None,
            "step_expected_done_date": None,
            "date_precision": "exact",
            "evidence_quote": "This quote was invented by the model",
            "confidence": 0.95,
        }
    )

    ext, _ = extract_email(
        email,
        po,
        cfg,
        replay_store=ReplayStore(tmp_path),
        provider=provider,
        spend_cap=SpendCap(50.0),
        replay_only=False,
    )
    assert verify_quote(ext.evidence_quote, email.body) is False
    assert ext.quote_verified is False

    sched = recompute_schedule(po, ext, date(2026, 5, 15), cfg)
    assert sched.action == "manual_review"

    # Drafting must be skipped for manual_review
    draft, draft_call = draft_message(
        po,
        ext,
        sched,
        cfg,
        email_id=email.email_id,
        replay_store=ReplayStore(tmp_path),
        provider=provider,
        replay_only=False,
    )
    assert draft is None
    assert draft_call is None
    assert provider.calls == 1


def test_extract_and_draft_replay_offline_without_provider(tmp_path: Path) -> None:
    cfg = load_project_config()
    po = _sample_po()
    email = VendorEmail(
        email_id="EM-LIVE-1",
        po_id="PO-4471",
        sender="ops@voltaro.com",
        sent_date=date(2026, 5, 13),
        subject="Update PO-4471",
        body="Hi team, Drawings are still waiting on your comments, we start build once approved.",
    )
    store = ReplayStore(tmp_path)
    ext_provider = _FakeProvider(
        {
            "po_id": "PO-4471",
            "current_step": "drawing_approval",
            "step_blocked": True,
            "blocker_owner": "northstar_internal",
            "claimed_delivery_date": "2026-06-07",
            "step_expected_done_date": None,
            "date_precision": "exact",
            "evidence_quote": "Drawings are still waiting on your comments",
            "confidence": 0.93,
        }
    )
    ext1, call1 = extract_email(
        email,
        po,
        cfg,
        replay_store=store,
        provider=ext_provider,
        spend_cap=SpendCap(50.0),
        replay_only=False,
    )
    assert ext1.quote_verified is True
    assert call1 is not None and call1.from_cache is False

    # Second call with replay_only=True and provider=None must succeed from cache!
    ext2, call2 = extract_email(email, po, cfg, replay_store=store, provider=None, replay_only=True)
    assert ext2 == ext1
    assert call2 is not None and call2.from_cache is True

    sched = recompute_schedule(po, ext2, date(2026, 5, 15), cfg)
    assert sched.action == "escalate"

    draft_provider = _FakeProvider(
        {
            "subject": "Escalation: PO-4471 switchgear (-11d float)",
            "body": "Voltaro is waiting on our drawing comments; projected arrival is 21 Jun.",
        }
    )
    draft, d_call = draft_message(
        po,
        ext2,
        sched,
        cfg,
        email_id=email.email_id,
        replay_store=store,
        provider=draft_provider,
        spend_cap=SpendCap(50.0),
        replay_only=False,
    )
    assert draft is not None
    assert draft.action == "escalate"
    assert d_call is not None


def test_spend_cap_exceeded_propagates_and_is_never_swallowed(tmp_path: Path) -> None:
    import pytest

    from northstar.telemetry.budget import SpendCapExceededError

    cfg = load_project_config()
    po = _sample_po()
    email = VendorEmail(
        email_id="EM-CAP",
        po_id="PO-4471",
        sender="ops@voltaro.com",
        sent_date=date(2026, 5, 14),
        subject="Update PO-4471",
        body="Drawings are still waiting on your comments.",
    )
    tiny_cap = SpendCap(limit_usd=0.0001)
    with pytest.raises(SpendCapExceededError):
        extract_email(
            email,
            po,
            cfg,
            replay_store=ReplayStore(tmp_path),
            provider=_FakeProvider({}),
            spend_cap=tiny_cap,
            replay_only=False,
        )


def test_truncated_response_logs_failure_and_routes_to_manual_review(tmp_path: Path) -> None:
    cfg = load_project_config()
    po = _sample_po()
    email = VendorEmail(
        email_id="EM-TRUNC",
        po_id="PO-4471",
        sender="ops@voltaro.com",
        sent_date=date(2026, 5, 14),
        subject="Update PO-4471",
        body="Drawings are still waiting on your comments.",
    )
    log_path = tmp_path / "llm_calls.jsonl"
    ext, call = extract_email(
        email,
        po,
        cfg,
        replay_store=ReplayStore(tmp_path / "cache"),
        provider=_FakeProvider('{"po_id": "PO-4471", "current_step":', stop_reason="max_tokens"),
        spend_cap=SpendCap(50.0),
        replay_only=False,
        llm_log_path=log_path,
    )
    assert ext.quote_verified is False
    assert ext.failure_reason == "truncated_max_tokens"
    assert call is not None and call.stop_reason == "max_tokens"
    assert recompute_schedule(po, ext, date(2026, 5, 15), cfg).action == "manual_review"

    entries = [json.loads(line) for line in log_path.read_text().splitlines()]
    assert len(entries) == 1
    assert entries[0]["error_type"] == "truncated_max_tokens"
    assert entries[0]["stop_reason"] == "max_tokens"
    assert entries[0]["output"].startswith('{"po_id":')


def test_prompt_cache_pricing_applies_anthropic_multipliers() -> None:
    cfg = load_project_config()
    # Sonnet 5.5 is $2/1M input, $10/1M output; cache read = 0.1x, cache write = 1.25x
    cost = cfg.llm.estimate_cost_usd(
        "claude-sonnet-5-5",
        input_tokens=1_000_000,
        output_tokens=0,
        cache_read_input_tokens=1_000_000,
        cache_creation_input_tokens=1_000_000,
    )
    # 2.0 + 0.2 + 2.5 = 4.7
    assert round(cost, 4) == 4.7


def test_replay_cache_key_invalidates_when_email_body_changes(tmp_path: Path) -> None:
    import pytest

    cfg = load_project_config()
    po = _sample_po()
    email_v1 = VendorEmail(
        email_id="EM-CHANGE",
        po_id="PO-4471",
        sender="ops@voltaro.com",
        sent_date=date(2026, 5, 13),
        subject="Update PO-4471",
        body="Drawings are still waiting on your comments.",
    )
    store = ReplayStore(tmp_path)
    prov = _FakeProvider(
        {
            "po_id": "PO-4471",
            "current_step": "drawing_approval",
            "step_blocked": True,
            "blocker_owner": "northstar_internal",
            "claimed_delivery_date": None,
            "step_expected_done_date": None,
            "date_precision": "exact",
            "evidence_quote": "Drawings are still waiting on your comments.",
            "confidence": 0.9,
        }
    )
    extract_email(email_v1, po, cfg, replay_store=store, provider=prov, replay_only=False)

    # Same email_id with edited body must NOT return stale cached extraction in replay_only mode!
    email_v2 = email_v1.model_copy(update={"body": "All drawings approved; shipping tomorrow."})
    with pytest.raises(KeyError, match="Replay cache miss"):
        extract_email(email_v2, po, cfg, replay_store=store, provider=None, replay_only=True)
