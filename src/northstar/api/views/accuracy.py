"""Accuracy: the held-out eval, by bucket, by model, and across prompt versions."""

from dataclasses import dataclass

from northstar.api.views.activity import BUCKET_LABEL
from northstar.api.views.common import ACTION_SHORT, KpiVM
from northstar.api.views.common import pct as _pct

# --- Accuracy -------------------------------------------------------------------------------

MODEL_LABEL = {
    "rules_baseline": "Date and float rule (no AI)",
    "rules_baseline_regex": "Keyword rule (no AI)",
}


@dataclass
class BucketVM:
    label: str
    total: int
    rule_pct: int
    rule_bar: str
    agent_pct: int
    agent_bar: str
    note: str


@dataclass
class ModelRowVM:
    label: str
    missed: str
    false_alarms: str
    cost: str
    latency: str
    chosen: bool


@dataclass
class FailureVM:
    quote: str
    note: str


@dataclass
class AccuracyVM:
    run_id: str
    git_sha: str | None
    total: int
    gate_passed: bool
    chosen: str
    kpis: list[KpiVM]
    buckets: list[BucketVM]
    models: list[ModelRowVM]
    models_note: str
    failures: list[FailureVM]
    failures_note: str


def _ci(ci: tuple[float, float] | list[float]) -> str:
    return f"{ci[0] * 100:.0f} to {ci[1] * 100:.0f}%"


def _bar(pct: int) -> str:
    return "bad-bar" if pct < 50 else ("warn-bar" if pct < 80 else "muted-bar")


def accuracy(summary: dict, emails: dict[str, dict], oracle: dict[str, dict]) -> AccuracyVM:
    models = summary["models"]
    chosen_name = summary.get("selected_model") or summary["default_model"]
    chosen = next((m for m in models if m["model"] == chosen_name), models[0])
    rule = summary["rules_baseline"]
    rule_b = {b["bucket"]: b for b in rule["by_bucket"]}
    order = [
        "on_track",
        "openly_late",
        "hidden_step_slip",
        "late_with_float",
        "vague_date",
        "ooo_noise",
    ]
    fails_by_bucket: dict[str, list[dict]] = {}
    for f in chosen["failure_cases"]:
        fails_by_bucket.setdefault(f["bucket"], []).append(f)
    buckets: list[BucketVM] = []
    for key in order:
        b = next((x for x in chosen["by_bucket"] if x["bucket"] == key), None)
        if b is None:
            continue
        rp = round(rule_b.get(key, {"accuracy": 0})["accuracy"] * 100)
        ap = round(b["accuracy"] * 100)
        fails = fails_by_bucket.get(key, [])
        if not fails:
            note = "No misses on this run."
        else:
            kinds: dict[str, int] = {}
            for f in fails:
                got = str(ACTION_SHORT.get(f["actual_action"], f["actual_action"])).lower()
                k = f"read as {got}"
                kinds[k] = kinds.get(k, 0) + 1
            note = f"{len(fails)} missed: " + ", ".join(f"{n} {k}" for k, n in kinds.items())
        agent_bar = "" if ap >= 80 else _bar(ap)
        buckets.append(BucketVM(BUCKET_LABEL[key], b["total"], rp, _bar(rp), ap, agent_bar, note))

    rows: list[ModelRowVM] = []
    for m in [rule, summary.get("rules_baseline_regex"), *models]:
        if not m:
            continue
        per100 = (m["total_cost_usd"] / m["total_emails"] * 100) if m["total_emails"] else 0.0
        lat = m["p50_latency_ms"] / 1000 if m["p50_latency_ms"] else 0.01
        is_chosen = m["model"] == chosen_name
        label = str(MODEL_LABEL.get(m["model"], m["model"])) + (" (chosen)" if is_chosen else "")
        rows.append(
            ModelRowVM(
                label=label,
                missed=f"{m['critical_slips_missed']} of {m['critical_slips_total']}",
                false_alarms=_pct(m["false_alarm_rate"]),
                cost=f"${per100:.2f}",
                latency=f"{lat:.1f} s",
                chosen=is_chosen,
            )
        )
    total_cost = sum(m["total_cost_usd"] for m in models)
    kpis = [
        KpiVM(
            "Late deliveries missed",
            f"{chosen['critical_slips_missed']} of {chosen['critical_slips_total']}",
            f"No-AI rule missed {rule['critical_slips_missed']} of "
            f"{rule['critical_slips_total']} · "
            f"recall 95% CI {_ci(chosen.get('critical_slip_recall_ci95', (0.0, 1.0)))}",
        ),
        KpiVM(
            "False alarms",
            _pct(chosen["false_alarm_rate"]),
            f"No-AI rule: {_pct(rule['false_alarm_rate'])} · "
            f"95% CI {_ci(chosen.get('false_alarm_rate_ci95', (0.0, 1.0)))}",
        ),
        KpiVM(
            "Quotes found in source",
            _pct(chosen["quote_match_rate"]),
            "The rest held for a person",
        ),
        KpiVM(
            "Release gate",
            "Passing" if summary["gate_passed"] else "Failing",
            "Re-runs offline on every change",
            "pos" if summary["gate_passed"] else "neg",
        ),
    ]
    failures: list[FailureVM] = []
    for f in chosen["failure_cases"][:4]:
        fact = oracle.get(f["email_id"], {})
        quote = fact.get("evidence_quote") or emails.get(f["email_id"], {}).get("subject", "")
        why = {
            "quote_unverified": "its quote was not found in the email, so it was held",
            "parse_error": "the model returned broken output, so it was held",
            "provider_error": "the model call failed, so it was held",
            "truncated_max_tokens": "the answer was cut off, so it was held",
        }.get((f.get("note") or "").replace("Failure: ", ""), "the facts were misread")
        failures.append(
            FailureVM(
                quote=f'"{quote[:140]}{"…" if len(quote) > 140 else ""}"',
                note=(
                    f"{BUCKET_LABEL.get(f['bucket'], f['bucket'])}. Should be "
                    f"{ACTION_SHORT[f['expected_action']].lower()}, got "
                    f"{str(ACTION_SHORT.get(f['actual_action'], f['actual_action'])).lower()}: "
                    f"{why}."
                ),
            )
        )
    noise_llm = chosen.get("llm_calls_made", 0) - (chosen["total_emails"] - chosen["ooo_skipped"])
    gate_note = (
        f"The no-AI filter skipped {chosen['ooo_skipped']} of "
        f"{next((b.total for b in buckets if b.label == BUCKET_LABEL['ooo_noise']), 0)} "
        "auto-replies; the rest reached the AI, which costs a call but routed them correctly."
    )
    return AccuracyVM(
        run_id=summary["run_id"],
        git_sha=summary.get("git_sha"),
        total=chosen["total_emails"],
        gate_passed=summary["gate_passed"],
        chosen=chosen_name,
        kpis=kpis,
        buckets=buckets,
        models=rows,
        models_note=(
            f"Measured live under a $50 spend cap (this run: ${total_cost:.2f} across "
            f"{len(models)} Claude models). Pick rule: {summary.get('selection_rule', '')}"
        ),
        failures=failures,
        failures_note=gate_note if noise_llm >= 0 else gate_note,
    )


@dataclass
class HistoryRowVM:
    run_id: str
    when: str
    prompt: str
    test_set: str
    model: str
    accuracy: str
    caught: str
    false_alarms: str
    rule_caught: str
    note: str
    current: bool


def _run_label(run_id: str) -> str:
    """'20261129-162332' -> '29 Nov 16:23' (UTC)."""
    from datetime import datetime

    stamp = datetime.strptime(run_id, "%Y%m%d-%H%M%S")
    return f"{stamp.day} {stamp.strftime('%b %H:%M')}"


def prompt_history(runs: list[dict]) -> list[HistoryRowVM]:
    """Every saved benchmark run, newest first: what changed, and what the score did."""
    rows: list[HistoryRowVM] = []
    for i, s in enumerate(sorted(runs, key=lambda r: r["run_id"], reverse=True)):
        model = s.get("selected_model") or s["default_model"]
        m = next((x for x in s["models"] if x["model"] == model), s["models"][0])
        rule = s["rules_baseline"]
        prompts = s.get("prompt_files") or {"extract": "extract_v1.md"}
        n = rule["total_emails"]
        if s.get("eval_set_sha"):
            test_set = f"Held-out v2 ({n} emails, built and checked by hand)"
            note = "Honest score: the prompts and code never saw these emails."
        else:
            test_set = f"v1 ({n} emails, same author as the prompt)"
            note = "Inflated: the prompt and keyword rule quoted this set's phrases. Retired."
        rows.append(
            HistoryRowVM(
                run_id=s["run_id"],
                when=_run_label(s["run_id"]),
                prompt=prompts.get("extract", "?").removesuffix(".md"),
                test_set=test_set,
                model=model,
                accuracy=_pct(m["action_accuracy"]),
                caught=f"{m['critical_slips_total'] - m['critical_slips_missed']} of "
                f"{m['critical_slips_total']}",
                false_alarms=_pct(m["false_alarm_rate"]),
                rule_caught=f"{rule['critical_slips_total'] - rule['critical_slips_missed']} of "
                f"{rule['critical_slips_total']}",
                note=note,
                current=i == 0,
            )
        )
    return rows
