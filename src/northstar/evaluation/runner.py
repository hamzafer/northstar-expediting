"""Evaluation harness & multi-model benchmark runner (Rules Baseline vs Claude frontier models)."""

import argparse
import hashlib
import json
import math
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from typing import Any

from pydantic import BaseModel, Field

from northstar.config import REPO_ROOT, ProjectConfig, load_project_config
from northstar.extraction import (
    AnthropicProvider,
    LLMProvider,
    ReplayStore,
    extract_email,
    load_dotenv_into_env,
)
from northstar.extraction.service import DRAFT_PROMPT, EXTRACT_PROMPT
from northstar.ingestion import clean_pos
from northstar.schedule import recompute_schedule, rules_baseline, rules_baseline_regex
from northstar.schemas import GroundTruthRecord, PurchaseOrder, VendorEmail
from northstar.telemetry.budget import SpendCap

DEFAULT_EVAL_DIR = REPO_ROOT / "data" / "eval"
DEFAULT_DEMO_DIR = REPO_ROOT / "data" / "demo"
DEFAULT_RUNS_DIR = REPO_ROOT / "runs"
DEFAULT_REPLAY_DIR = REPO_ROOT / "model-output"
DEFAULT_LLM_LOG = REPO_ROOT / "data" / "runtime" / "llm_calls.jsonl"


class BucketScore(BaseModel):
    bucket: str
    total: int
    correct: int
    accuracy: float


class FailureCase(BaseModel):
    email_id: str
    po_id: str
    bucket: str
    expected_action: str
    actual_action: str
    quote_verified: bool
    note: str


class ModelEvalSummary(BaseModel):
    model: str
    total_emails: int
    ooo_skipped: int
    llm_calls_made: int = 0
    truncated_calls: int = 0
    parse_errors: int = 0
    quote_failures: int = 0
    action_accuracy: float
    critical_slip_recall: float
    critical_slips_missed: int
    critical_slips_total: int
    false_alarm_rate: float
    quote_match_rate: float
    p50_latency_ms: float
    p95_latency_ms: float = 0.0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    avg_input_tokens: float = 0.0
    avg_output_tokens: float = 0.0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    cache_hit_rate: float = 0.0
    total_cost_usd: float
    cost_per_po_usd: float
    by_bucket: list[BucketScore]
    failure_cases: list[FailureCase] = Field(default_factory=list)
    critical_slip_recall_ci95: tuple[float, float] = (0.0, 1.0)
    false_alarm_rate_ci95: tuple[float, float] = (0.0, 1.0)
    false_alarms: int = 0
    false_alarm_pool: int = 0
    draft_failures: int = 0


SELECTION_RULE = (
    "Highest critical-slip recall, then lowest false-alarm rate, then highest action accuracy; "
    "the cheaper model wins any remaining tie."
)


def select_default_model(models: list["ModelEvalSummary"]) -> str | None:
    """Pick the default model: best accuracy regardless of cost, cheaper wins a tie."""
    if not models:
        return None
    best = min(
        models,
        key=lambda m: (
            -m.critical_slip_recall,
            m.false_alarm_rate,
            -m.action_accuracy,
            m.total_cost_usd,
        ),
    )
    return best.model


def wilson_ci95(successes: int, total: int) -> tuple[float, float]:
    """95% Wilson score interval for a proportion (honest error bars on small eval sets)."""
    if total == 0:
        return (0.0, 1.0)
    z = 1.96
    phat = successes / total
    denom = 1 + z * z / total
    centre = (phat + z * z / (2 * total)) / denom
    half = z * math.sqrt(phat * (1 - phat) / total + z * z / (4 * total * total)) / denom
    return (round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4))


def _git_sha() -> str | None:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--", "src", "prompts", "config", "data/eval"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        return f"{sha}+uncommitted" if dirty else (sha or None)
    except (OSError, subprocess.CalledProcessError):
        return None


def _dir_sha(directory: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(directory.glob("*.json")):
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


class EvalRunSummary(BaseModel):
    run_id: str
    created_at: str
    eval_dir: str
    default_model: str
    gate_passed: bool
    gate_failures: list[str]
    rules_baseline: ModelEvalSummary
    rules_baseline_regex: ModelEvalSummary | None = None
    models: list[ModelEvalSummary]
    selected_model: str | None = None
    selection_rule: str = SELECTION_RULE
    git_sha: str | None = None
    eval_set_sha: str | None = None
    prompt_files: dict[str, str] = Field(default_factory=dict)


def run_eval(
    eval_dir: Path | None = None,
    config: ProjectConfig | None = None,
    *,
    models: list[str] | None = None,
    replay_only: bool = True,
    replay_dir: Path | None = None,
    provider: LLMProvider | None = None,
    spend_cap: SpendCap | None = None,
    save_run_dir: Path | None = None,
    llm_log_path: Path | None = None,
) -> tuple[EvalRunSummary, list[dict[str, Any]]]:
    """Evaluate Rules Baseline vs configured LLM models on the held-out eval corpus."""
    cfg = config or load_project_config()
    target_dir = eval_dir or DEFAULT_EVAL_DIR
    store = ReplayStore(replay_dir or DEFAULT_REPLAY_DIR)
    cap = spend_cap or SpendCap(limit_usd=cfg.llm.max_run_cost_usd)
    active_models = models if models is not None else list(cfg.llm.benchmark_models)

    raw_pos = json.loads((target_dir / "raw_pos.json").read_text(encoding="utf-8"))
    clean_res = clean_pos(raw_pos, cfg)
    po_by_id: dict[str, PurchaseOrder] = {po.po_id: po for po in clean_res.cleaned}
    emails = [
        VendorEmail.model_validate(e)
        for e in json.loads((target_dir / "emails.json").read_text(encoding="utf-8"))
    ]
    email_by_id = {e.email_id: e for e in emails}
    ground_truth = [
        GroundTruthRecord.model_validate(g)
        for g in json.loads((target_dir / "ground_truth.json").read_text(encoding="utf-8"))
    ]

    per_email_rows: list[dict[str, Any]] = []
    rules_summary = _eval_rules_baseline(ground_truth, po_by_id, cfg, per_email_rows)
    regex_summary = _eval_regex_baseline(ground_truth, po_by_id, email_by_id, cfg, per_email_rows)

    model_summaries: list[ModelEvalSummary] = []
    for model_name in active_models:
        summary = _eval_llm_model(
            model_name=model_name,
            ground_truth=ground_truth,
            po_by_id=po_by_id,
            email_by_id=email_by_id,
            config=cfg,
            replay_store=store,
            provider=provider,
            spend_cap=cap,
            replay_only=replay_only,
            llm_log_path=llm_log_path,
            per_email_rows=per_email_rows,
        )
        model_summaries.append(summary)

    # Gate checks apply to default_model (or first evaluated model if default not in list).
    gate_target = next(
        (m for m in model_summaries if m.model == cfg.llm.default_model),
        model_summaries[0] if model_summaries else rules_summary,
    )
    gate_failures = _check_gates(gate_target, cfg)

    run_id = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    run_summary = EvalRunSummary(
        run_id=run_id,
        created_at=datetime.now(UTC).isoformat(),
        eval_dir=str(target_dir),
        default_model=cfg.llm.default_model,
        gate_passed=len(gate_failures) == 0,
        gate_failures=gate_failures,
        rules_baseline=rules_summary,
        rules_baseline_regex=regex_summary,
        models=model_summaries,
        selected_model=select_default_model(model_summaries),
        git_sha=_git_sha(),
        eval_set_sha=_dir_sha(target_dir),
        prompt_files={"extract": EXTRACT_PROMPT, "draft": DRAFT_PROMPT},
    )

    if save_run_dir is not None:
        out = save_run_dir / run_id
        out.mkdir(parents=True, exist_ok=True)
        (out / "config.json").write_text(cfg.model_dump_json(indent=2), encoding="utf-8")
        (out / "summary.json").write_text(run_summary.model_dump_json(indent=2), encoding="utf-8")
        (out / "per_email.json").write_text(json.dumps(per_email_rows, indent=2), encoding="utf-8")
        (save_run_dir / "latest.json").write_text(
            run_summary.model_dump_json(indent=2), encoding="utf-8"
        )

    return run_summary, per_email_rows


def populate_demo_replay(
    *,
    config: ProjectConfig,
    provider: LLMProvider,
    spend_cap: SpendCap,
    replay_dir: Path = DEFAULT_REPLAY_DIR,
    demo_dir: Path = DEFAULT_DEMO_DIR,
    llm_log_path: Path = DEFAULT_LLM_LOG,
) -> dict[str, int]:
    """Run the demo workspace live (both rounds) so the replay cache holds exactly its prompts."""
    from northstar.review.store import ReviewWorkspace

    ws = ReviewWorkspace(
        config=config,
        demo_dir=demo_dir,
        replay_dir=replay_dir,
        provider=provider,
        spend_cap=spend_cap,
        llm_log_path=llm_log_path,
    )
    ws.run_next_day()
    calls = ws.llm_calls
    return {
        "extracted": sum(1 for c in calls if c.gen_ai_operation_name == "extract"),
        "drafted": sum(1 for c in calls if c.gen_ai_operation_name == "draft"),
    }


def _eval_rules_baseline(
    ground_truth: list[GroundTruthRecord],
    po_by_id: dict[str, PurchaseOrder],
    config: ProjectConfig,
    per_email_rows: list[dict[str, Any]],
) -> ModelEvalSummary:
    outcomes: list[tuple[GroundTruthRecord, str, bool, float, float, str | None]] = []
    for gt in ground_truth:
        po = po_by_id[gt.po_id]
        action = rules_baseline(po, config.reference_today, config)
        outcomes.append((gt, action, True, 0.0, 0.0, None))
        per_email_rows.append(
            {
                "model": "rules_baseline",
                "email_id": gt.email_id,
                "po_id": gt.po_id,
                "bucket": gt.bucket,
                "expected_action": gt.expected_action,
                "actual_action": action,
                "correct": action == gt.expected_action,
                "quote_verified": True,
                "failure_reason": None,
                "cost_usd": 0.0,
                "latency_ms": 0.0,
            }
        )
    return _aggregate_metrics("rules_baseline", outcomes, ooo_skipped=0, llm_calls_made=0)


def _eval_regex_baseline(
    ground_truth: list[GroundTruthRecord],
    po_by_id: dict[str, PurchaseOrder],
    email_by_id: dict[str, VendorEmail],
    config: ProjectConfig,
    per_email_rows: list[dict[str, Any]],
) -> ModelEvalSummary:
    outcomes: list[tuple[GroundTruthRecord, str, bool, float, float, str | None]] = []
    for gt in ground_truth:
        po = po_by_id[gt.po_id]
        email = email_by_id[gt.email_id]
        action = rules_baseline_regex(po, email, config.reference_today, config)
        outcomes.append((gt, action, True, 0.0, 0.0, None))
        per_email_rows.append(
            {
                "model": "rules_baseline_regex",
                "email_id": gt.email_id,
                "po_id": gt.po_id,
                "bucket": gt.bucket,
                "expected_action": gt.expected_action,
                "actual_action": action,
                "correct": action == gt.expected_action,
                "quote_verified": True,
                "failure_reason": None,
                "cost_usd": 0.0,
                "latency_ms": 0.0,
            }
        )
    return _aggregate_metrics("rules_baseline_regex", outcomes, ooo_skipped=0, llm_calls_made=0)


def _eval_llm_model(
    *,
    model_name: str,
    ground_truth: list[GroundTruthRecord],
    po_by_id: dict[str, PurchaseOrder],
    email_by_id: dict[str, VendorEmail],
    config: ProjectConfig,
    replay_store: ReplayStore,
    provider: LLMProvider | None,
    spend_cap: SpendCap,
    replay_only: bool,
    llm_log_path: Path | None,
    per_email_rows: list[dict[str, Any]],
) -> ModelEvalSummary:
    outcomes: list[tuple[GroundTruthRecord, str, bool, float, float, str | None]] = []
    ooo_skipped = 0
    llm_calls_made = 0
    token_stats: list[tuple[int, int, int, int]] = []

    for gt in ground_truth:
        po = po_by_id[gt.po_id]
        email = email_by_id[gt.email_id]
        ext, call_res = extract_email(
            email,
            po,
            config,
            model=model_name,
            replay_store=replay_store,
            provider=provider,
            spend_cap=spend_cap,
            replay_only=replay_only,
            llm_log_path=llm_log_path,
        )
        if ext.is_noise_skipped:
            ooo_skipped += 1
        elif call_res is not None:
            llm_calls_made += 1
            token_stats.append(
                (
                    call_res.input_tokens,
                    call_res.output_tokens,
                    call_res.cache_read_input_tokens,
                    call_res.cache_creation_input_tokens,
                )
            )
        sched = recompute_schedule(
            po, ext, config.reference_today, config, last_heard=email.sent_date
        )
        latency_ms = call_res.latency_ms if call_res else 0.0
        cost_usd = call_res.cost_usd if call_res else 0.0
        outcomes.append(
            (gt, sched.action, ext.quote_verified, latency_ms, cost_usd, ext.failure_reason)
        )
        per_email_rows.append(
            {
                "model": model_name,
                "email_id": gt.email_id,
                "po_id": gt.po_id,
                "bucket": gt.bucket,
                "expected_action": gt.expected_action,
                "actual_action": sched.action,
                "correct": sched.action == gt.expected_action,
                "quote_verified": ext.quote_verified,
                "failure_reason": ext.failure_reason,
                "is_noise_skipped": ext.is_noise_skipped,
                "input_tokens": call_res.input_tokens if call_res else 0,
                "output_tokens": call_res.output_tokens if call_res else 0,
                "cache_read_input_tokens": call_res.cache_read_input_tokens if call_res else 0,
                "cache_creation_input_tokens": (
                    call_res.cache_creation_input_tokens if call_res else 0
                ),
                "cost_usd": cost_usd,
                "latency_ms": latency_ms,
            }
        )

    return _aggregate_metrics(
        model_name,
        outcomes,
        ooo_skipped=ooo_skipped,
        llm_calls_made=llm_calls_made,
        token_stats=token_stats,
    )


def _aggregate_metrics(
    model_name: str,
    outcomes: list[tuple[GroundTruthRecord, str, bool, float, float, str | None]],
    *,
    ooo_skipped: int,
    llm_calls_made: int,
    token_stats: list[tuple[int, int, int, int]] | None = None,
) -> ModelEvalSummary:
    total = len(outcomes)
    correct = sum(1 for gt, act, _, _, _, _ in outcomes if act == gt.expected_action)

    crit_total = sum(1 for gt, _, _, _, _, _ in outcomes if gt.is_critical_slip)
    crit_caught = sum(
        1 for gt, act, _, _, _, _ in outcomes if gt.is_critical_slip and act == "escalate"
    )
    crit_missed = crit_total - crit_caught

    non_crit_pool = [
        (gt, act)
        for gt, act, _, _, _, _ in outcomes
        if gt.bucket in ("on_track", "late_with_float")
    ]
    false_alarms = sum(1 for _, act in non_crit_pool if act == "escalate")
    recall_ci = wilson_ci95(crit_caught, crit_total)
    fa_ci = wilson_ci95(false_alarms, len(non_crit_pool))
    false_alarm_rate = false_alarms / len(non_crit_pool) if non_crit_pool else 0.0

    non_noise = [(gt, qv) for gt, _, qv, _, _, _ in outcomes if not gt.is_ooo_noise]
    quote_match_rate = sum(1 for _, qv in non_noise if qv) / len(non_noise) if non_noise else 1.0

    truncated_calls = sum(1 for _, _, _, _, _, fr in outcomes if fr == "truncated_max_tokens")
    parse_errors = sum(
        1 for _, _, _, _, _, fr in outcomes if fr in ("parse_error", "provider_error")
    )
    quote_failures = sum(1 for _, _, _, _, _, fr in outcomes if fr == "quote_unverified")

    latencies = sorted(lat for _, _, _, lat, _, _ in outcomes if lat > 0)
    p50_lat = round(median(latencies), 1) if latencies else 0.0
    p95_idx = min(len(latencies) - 1, int(len(latencies) * 0.95)) if latencies else 0
    p95_lat = round(latencies[p95_idx], 1) if latencies else 0.0

    stats = token_stats or []
    total_in = sum(t[0] for t in stats)
    total_out = sum(t[1] for t in stats)
    cache_read = sum(t[2] for t in stats)
    cache_create = sum(t[3] for t in stats)
    avg_in = round(total_in / len(stats), 1) if stats else 0.0
    avg_out = round(total_out / len(stats), 1) if stats else 0.0
    cache_hits = sum(1 for t in stats if t[2] > 0)
    cache_hit_rate = round(cache_hits / len(stats), 4) if stats else 0.0

    total_cost = round(sum(c for _, _, _, _, c, _ in outcomes), 4)
    cost_per_po = round(total_cost / total, 6) if total else 0.0

    buckets: dict[str, list[bool]] = {}
    failures: list[FailureCase] = []
    for gt, act, qv, _, _, fr in outcomes:
        buckets.setdefault(gt.bucket, []).append(act == gt.expected_action)
        if act != gt.expected_action:
            note = f"Failure: {fr}" if fr else "Routing mismatch"
            failures.append(
                FailureCase(
                    email_id=gt.email_id,
                    po_id=gt.po_id,
                    bucket=gt.bucket,
                    expected_action=gt.expected_action,
                    actual_action=act,
                    quote_verified=qv,
                    note=note,
                )
            )

    by_bucket = [
        BucketScore(
            bucket=b,
            total=len(vals),
            correct=sum(vals),
            accuracy=round(sum(vals) / len(vals), 4),
        )
        for b, vals in buckets.items()
    ]

    return ModelEvalSummary(
        model=model_name,
        total_emails=total,
        ooo_skipped=ooo_skipped,
        llm_calls_made=llm_calls_made,
        truncated_calls=truncated_calls,
        parse_errors=parse_errors,
        quote_failures=quote_failures,
        action_accuracy=round(correct / total, 4) if total else 0.0,
        critical_slip_recall=round(crit_caught / crit_total, 4) if crit_total else 1.0,
        critical_slips_missed=crit_missed,
        critical_slips_total=crit_total,
        false_alarm_rate=round(false_alarm_rate, 4),
        quote_match_rate=round(quote_match_rate, 4),
        p50_latency_ms=p50_lat,
        p95_latency_ms=p95_lat,
        total_input_tokens=total_in,
        total_output_tokens=total_out,
        avg_input_tokens=avg_in,
        avg_output_tokens=avg_out,
        cache_read_tokens=cache_read,
        cache_creation_tokens=cache_create,
        cache_hit_rate=cache_hit_rate,
        total_cost_usd=total_cost,
        cost_per_po_usd=cost_per_po,
        by_bucket=by_bucket,
        failure_cases=failures,
        critical_slip_recall_ci95=recall_ci,
        false_alarm_rate_ci95=fa_ci,
        false_alarms=false_alarms,
        false_alarm_pool=len(non_crit_pool),
    )


def _check_gates(summary: ModelEvalSummary, config: ProjectConfig) -> list[str]:
    gates = config.eval_gates
    failures: list[str] = []
    if summary.critical_slip_recall < gates.min_critical_slip_recall:
        failures.append(
            f"critical_slip_recall {summary.critical_slip_recall:.1%} < "
            f"{gates.min_critical_slip_recall:.1%}"
        )
    if summary.quote_match_rate < gates.min_quote_match_rate:
        failures.append(
            f"quote_match_rate {summary.quote_match_rate:.1%} < {gates.min_quote_match_rate:.1%}"
        )
    if summary.false_alarm_rate > gates.max_false_alarm_rate:
        failures.append(
            f"false_alarm_rate {summary.false_alarm_rate:.1%} > {gates.max_false_alarm_rate:.1%}"
        )
    return failures


def _print_table(summary: EvalRunSummary) -> None:
    print(f"\nEval run {summary.run_id} (default={summary.default_model})")
    print(
        f"{'Model':<20} | {'Calls':>5} | {'Acc':>6} | {'CritRec':>7} | {'FalseAl':>7} | "
        f"{'QuoteOK':>7} | {'Trunc':>5} | {'Parse':>5} | {'p50/p95 ms':>13} | "
        f"{'AvgIn/Out':>11} | {'CacheHit':>8} | {'Cost $':>7}"
    )
    print("-" * 136)
    rows_to_print = [summary.rules_baseline]
    if summary.rules_baseline_regex is not None:
        rows_to_print.append(summary.rules_baseline_regex)
    rows_to_print.extend(summary.models)
    for row in rows_to_print:
        lat_str = f"{row.p50_latency_ms:.0f}/{row.p95_latency_ms:.0f}"
        tok_str = f"{row.avg_input_tokens:.0f}/{row.avg_output_tokens:.0f}"
        print(
            f"{row.model:<20} | {row.llm_calls_made:>5} | {row.action_accuracy:>5.1%} | "
            f"{row.critical_slip_recall:>6.1%} | {row.false_alarm_rate:>6.1%} | "
            f"{row.quote_match_rate:>6.1%} | {row.truncated_calls:>5} | "
            f"{row.parse_errors:>5} | {lat_str:>13} | {tok_str:>11} | "
            f"{row.cache_hit_rate:>7.1%} | {row.total_cost_usd:>7.4f}"
        )
    if summary.gate_passed:
        print("GATE: PASS")
    else:
        print("GATE: FAIL ->", "; ".join(summary.gate_failures))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NorthStar procurement expediting evals.")
    parser.add_argument("--replay", action="store_true", help="Offline replay only (zero API key).")
    parser.add_argument(
        "--live", action="store_true", help="Call live Anthropic API under $50 cap."
    )
    parser.add_argument("--gate", action="store_true", help="Exit non-zero if eval gates fail.")
    parser.add_argument("--save-run", action="store_true", help="Save run artifact under runs/.")
    parser.add_argument("--populate-demo", action="store_true", help="Populate demo replay cache.")
    parser.add_argument("--demo-only", action="store_true", help="Only populate demo replay.")
    parser.add_argument("--models", type=str, default=None, help="Comma-separated model override.")
    args = parser.parse_args()

    cfg = load_project_config()
    model_list = (
        [m.strip() for m in args.models.split(",") if m.strip()]
        if args.models
        else list(cfg.llm.benchmark_models)
    )

    provider: LLMProvider | None = None
    cap = SpendCap(limit_usd=cfg.llm.max_run_cost_usd)
    replay_only = not args.live

    if args.live:
        load_dotenv_into_env(REPO_ROOT / ".env")
        provider = AnthropicProvider()

    if args.demo_only:
        if provider is None:
            sys.exit("--demo-only needs --live")
        counts = populate_demo_replay(config=cfg, provider=provider, spend_cap=cap)
        print(f"Demo replay populated: {counts} (live spend=${cap.spent_usd:.4f})")
        return

    summary, _ = run_eval(
        DEFAULT_EVAL_DIR,
        cfg,
        models=model_list,
        replay_only=replay_only,
        provider=provider,
        spend_cap=cap,
        save_run_dir=DEFAULT_RUNS_DIR if args.save_run else None,
        llm_log_path=DEFAULT_LLM_LOG if args.live else None,
    )
    _print_table(summary)

    if args.populate_demo and provider is not None:
        counts = populate_demo_replay(config=cfg, provider=provider, spend_cap=cap)
        print(f"Demo replay populated: {counts} (total live spend=${cap.spent_usd:.4f})")

    if args.gate and not summary.gate_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
