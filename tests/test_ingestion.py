import json
from datetime import date
from pathlib import Path

from northstar.config import load_project_config
from northstar.ingestion import clean_pos, generate_demo_dataset, generate_eval_dataset
from northstar.schemas import GroundTruthRecord, VendorEmail


def test_project_config_loads_with_fifty_dollar_cap_and_four_claude_models() -> None:
    cfg = load_project_config()
    assert cfg.project_id == "harbor-terminal"
    assert cfg.llm.max_run_cost_usd == 50.0
    assert cfg.llm.benchmark_models == [
        "claude-haiku-5-5",
        "claude-sonnet-5-5",
        "claude-opus-5-5",
        "claude-fable-5-2",
    ]
    assert set(cfg.regions.keys()) == {"NA", "EU", "ME", "APAC"}


def test_clean_pos_disambiguates_regional_dates_and_fixes_messiness() -> None:
    cfg = load_project_config()
    raw = [
        {
            "po_id": "4471",
            "item": "Switchgear",
            "vendor": "Voltaro",
            "region": "Europe",
            "equipment_type": "switchgear",
            "promised_date": "04/05/2026",  # EU DMY -> 2026-05-04
            "need_by_date": "10/06/2026",
            "activity_float_days": 0,
            "last_contact_date": "2026-05-13",
            "step_durations": None,  # triggers estimated_fallback
        },
        {
            "po_id": "PO-4472",
            "item": "Pumps",
            "vendor": "Nordflo",
            "region": "NOAM",
            "equipment_type": "pumps",
            "promised_date": "04/05/2026",  # NA MDY -> 2026-04-05
            "need_by_date": "06/20/2026",
            "activity_float_days": 4,
            "last_contact_date": "2026-05-14",
        },
        # Duplicate of PO-4471
        {
            "po_id": "PO-4471",
            "item": "Switchgear",
            "vendor": "Voltaro",
            "region": "EU",
            "equipment_type": "switchgear",
            "promised_date": "2026-05-04",
            "need_by_date": "2026-06-10",
        },
        # Invalid row (missing po_id) -> dropped
        {
            "po_id": None,
            "item": "Broken",
            "region": "EU",
            "promised_date": "2026-06-01",
            "need_by_date": "2026-06-10",
        },
    ]

    result = clean_pos(raw, cfg)
    assert result.report.total_raw == 4
    assert result.report.accepted == 2
    assert result.report.dropped == 2

    by_id = {po.po_id: po for po in result.cleaned}
    assert by_id["PO-4471"].region == "EU"
    assert by_id["PO-4471"].promised_date == date(2026, 5, 4)
    assert by_id["PO-4471"].lead_time_source == "estimated_fallback"

    assert by_id["PO-4472"].region == "NA"
    assert by_id["PO-4472"].promised_date == date(2026, 4, 5)
    assert result.report.summary_by_type()["duplicate"] == 1


def test_demo_and_eval_generators_are_deterministic_and_strictly_disjoint(tmp_path: Path) -> None:
    cfg = load_project_config()
    demo_a = tmp_path / "demo_a"
    demo_b = tmp_path / "demo_b"
    eval_dir = tmp_path / "eval"

    generate_demo_dataset(demo_a, cfg)
    generate_demo_dataset(demo_b, cfg)
    generate_eval_dataset(eval_dir, cfg)

    # Byte-identical determinism
    assert (demo_a / "raw_pos.json").read_text() == (demo_b / "raw_pos.json").read_text()
    assert (demo_a / "emails.json").read_text() == (demo_b / "emails.json").read_text()

    demo_clean = clean_pos(json.loads((demo_a / "raw_pos.json").read_text()), cfg)
    eval_clean = clean_pos(json.loads((eval_dir / "raw_pos.json").read_text()), cfg)
    assert len(demo_clean.cleaned) == 32
    assert len(eval_clean.cleaned) == 60

    demo_po_ids = {p.po_id for p in demo_clean.cleaned}
    eval_po_ids = {p.po_id for p in eval_clean.cleaned}
    assert demo_po_ids.isdisjoint(eval_po_ids)
    assert {"PO-4471", "PO-4502", "PO-4533"}.issubset(demo_po_ids)

    eval_emails = [
        VendorEmail.model_validate(e) for e in json.loads((eval_dir / "emails.json").read_text())
    ]
    eval_gt = [
        GroundTruthRecord.model_validate(g)
        for g in json.loads((eval_dir / "ground_truth.json").read_text())
    ]
    assert len(eval_emails) == 60
    assert len(eval_gt) == 60
    email_ids = {e.email_id for e in eval_emails}
    assert all(g.email_id in email_ids and g.po_id in eval_po_ids for g in eval_gt)

    # Regression check (Opus M1): shipping emails must be labeled expected_step="shipping"
    email_by_id = {e.email_id: e for e in eval_emails}
    for g in eval_gt:
        body = email_by_id[g.email_id].body.lower()
        if "shipping will slip" in body or "carrier space" in body:
            assert g.expected_step == "shipping"


def test_clean_pos_drops_invalid_activity_float_days() -> None:
    cfg = load_project_config()
    base = {
        "item": "Switchgear",
        "vendor": "Voltaro",
        "region": "EU",
        "equipment_type": "switchgear",
        "promised_date": "2026-06-07",
        "need_by_date": "2026-06-10",
    }
    raw = [
        {**base, "po_id": "PO-9001", "activity_float_days": "unknown"},
        {**base, "po_id": "PO-9002", "activity_float_days": 2.8},
        {**base, "po_id": "PO-9003", "activity_float_days": -3},
        {**base, "po_id": "PO-9004", "activity_float_days": True},
        {**base, "po_id": "PO-9005", "activity_float_days": 4},
    ]
    res = clean_pos(raw, cfg)
    assert [po.po_id for po in res.cleaned] == ["PO-9005"]
    assert res.report.dropped == 4


def test_estimate_cost_rejects_unknown_model() -> None:
    import pytest

    cfg = load_project_config()
    with pytest.raises(ValueError, match="Unknown model pricing"):
        cfg.llm.estimate_cost_usd("nonexistent-model", 1000, 500)
