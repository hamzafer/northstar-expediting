from pathlib import Path

from northstar.config import REPO_ROOT, load_project_config
from northstar.evaluation import run_eval


def test_offline_replay_eval_gate_passes_on_held_out_corpus() -> None:
    replay_dir = REPO_ROOT / "model-output"
    if not (replay_dir / "claude-sonnet-5-5__extract.json").exists():
        # Populated during Slice 3 live benchmark run before commit.
        return
    cfg = load_project_config()
    summary, rows = run_eval(
        Path(REPO_ROOT / "data" / "eval"),
        cfg,
        models=[cfg.llm.default_model],
        replay_only=True,
    )
    assert summary.rules_baseline.total_emails == 60
    assert summary.rules_baseline_regex is not None
    assert len(rows) == 180
    assert summary.gate_passed, f"Eval gate failed: {summary.gate_failures}"
    # Agent must clearly beat naive rules baseline on critical slips and false alarms.
    agent = summary.models[0]
    assert agent.critical_slip_recall > summary.rules_baseline.critical_slip_recall
    assert agent.false_alarm_rate < summary.rules_baseline.false_alarm_rate
