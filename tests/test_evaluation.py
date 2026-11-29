"""Offline replay eval gate on the held-out set. Fails (never skips) if replay is missing."""

from pathlib import Path

from northstar.config import REPO_ROOT, load_project_config
from northstar.evaluation import run_eval
from northstar.evaluation.runner import select_default_model


def test_offline_replay_eval_gate_passes_on_held_out_corpus() -> None:
    cfg = load_project_config()
    summary, rows = run_eval(
        Path(REPO_ROOT / "data" / "eval"),
        cfg,
        models=[cfg.llm.default_model],
        replay_only=True,
    )
    n = summary.rules_baseline.total_emails
    assert n == 100
    assert len(rows) == 3 * n
    assert summary.gate_passed, f"Eval gate failed: {summary.gate_failures}"
    agent = summary.models[0]
    rule = summary.rules_baseline
    assert agent.critical_slip_recall > rule.critical_slip_recall


def test_configured_default_model_follows_the_selection_rule() -> None:
    """The default model is whatever the last full benchmark's rule picked, not a hunch."""
    import json

    cfg = load_project_config()
    latest = json.loads((REPO_ROOT / "runs" / "latest.json").read_text(encoding="utf-8"))
    from northstar.evaluation.runner import ModelEvalSummary

    models = [ModelEvalSummary.model_validate(m) for m in latest["models"]]
    assert select_default_model(models) == cfg.llm.default_model
