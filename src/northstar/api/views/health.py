"""Health: acceptance, cost, latency and errors, as built-in dashboards."""

from dataclasses import dataclass

from northstar.api.views.common import REJECT_LABEL, KpiVM
from northstar.api.views.common import pct as _pct
from northstar.review.demo import DemoView, Snapshot

# --- Health ---------------------------------------------------------------------------------


@dataclass
class BarVM:
    label: str
    height: int
    sample: bool
    title: str


@dataclass
class HealthModelVM:
    model: str
    calls: int
    tokens: str
    cache: str
    latency: str
    errors: int
    cost: str
    chosen: bool


@dataclass
class HealthVM:
    live_label: str
    bars: list[BarVM]
    approved: int
    edited: int
    rejected: int
    sample_note: str
    reasons: list[tuple[str, int, int]]
    kpis: list[KpiVM]
    run_id: str
    eval_total: int
    models: list[HealthModelVM]
    error_kinds: list[tuple[str, int]]
    alerts: list[tuple[str, str]]
    data_goes: list[tuple[str, str]]


SAMPLE_WEEKS = [62, 66, 70, 68, 73, 75, 72]


def health(
    view: DemoView,
    snapshot: Snapshot,
    summary: dict | None,
    ui_event_count: int,
    store_backend: str,
) -> HealthVM:
    decisions = view.decisions
    approved = sum(1 for d in decisions if d.decision == "approved_as_is")
    edited = sum(1 for d in decisions if d.decision == "edited")
    rejected = sum(1 for d in decisions if d.decision == "rejected")
    total = approved + edited + rejected
    accepted = approved + edited
    live = round(accepted / total * 100) if total else None
    bars = [
        BarVM(f"W{i + 1}", v, True, f"Sample week {i + 1}: {v}%")
        for i, v in enumerate(SAMPLE_WEEKS)
    ]
    bars.append(
        BarVM(
            "Now",
            live if live is not None else 2,
            False,
            f"This week (live): {live}%"
            if live is not None
            else "This week (live): no decisions yet",
        )
    )
    reasons_count: dict[str, int] = {}
    for d in decisions:
        if d.reject_reason:
            label = REJECT_LABEL.get(d.reject_reason, d.reject_reason)
            reasons_count[label] = reasons_count.get(label, 0) + 1
    top = max(reasons_count.values(), default=1)
    reasons = [
        (k, v, round(v / top * 100))
        for k, v in sorted(reasons_count.items(), key=lambda kv: -kv[1])
    ]

    calls = snapshot.llm_calls
    n_orders = len(view.orders)
    cost = sum(c.cost_usd for c in calls)
    lat = sorted(c.latency_ms for c in calls if c.gen_ai_operation_name == "extract")
    p50 = lat[len(lat) // 2] / 1000 if lat else 0.0
    p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))] / 1000 if lat else 0.0
    toks = sum(c.gen_ai_usage_input_tokens + c.gen_ai_usage_output_tokens for c in calls)
    draft_fail = sum(1 for r in view.orders.values() if r.draft and r.draft.failure_reason)
    quote_fail = sum(
        1 for r in view.orders.values() if r.extraction and not r.extraction.quote_verified
    )
    kpis = [
        KpiVM(
            "AI calls in this demo",
            str(len(calls)),
            f"Both runs · {snapshot.round1.stats.noise_skipped} junk skipped · {toks:,} tokens",
        ),
        KpiVM(
            "Cost per order checked",
            f"${cost / n_orders:.4f}" if n_orders else "$0",
            f"Total ${cost:.3f} for {n_orders} orders",
        ),
        KpiVM("Time per email", f"{p50:.1f} s", f"Slowest 5%: {p95:.1f} s"),
        KpiVM(
            "Held or failed",
            str(draft_fail + quote_fail),
            f"{quote_fail} quote not found · {draft_fail} draft failed",
        ),
    ]
    models: list[HealthModelVM] = []
    error_kinds: list[tuple[str, int]] = []
    run_id, eval_total = "none", 0
    if summary:
        run_id = summary["run_id"]
        chosen_name = summary.get("selected_model") or summary["default_model"]
        trunc = parse = quote = 0
        for m in summary["models"]:
            eval_total = m["total_emails"]
            errs = m["truncated_calls"] + m["parse_errors"] + m["quote_failures"]
            trunc += m["truncated_calls"]
            parse += m["parse_errors"]
            quote += m["quote_failures"]
            models.append(
                HealthModelVM(
                    model=m["model"],
                    calls=m["llm_calls_made"],
                    tokens=f"{m['avg_input_tokens']:,.0f} / {m['avg_output_tokens']:,.0f}",
                    cache=_pct(m["cache_hit_rate"]),
                    latency=(
                        f"{m['p50_latency_ms'] / 1000:.1f} / {m['p95_latency_ms'] / 1000:.1f} s"
                    ),
                    errors=errs,
                    cost=f"${m['total_cost_usd']:.3f}",
                    chosen=m["model"] == chosen_name,
                )
            )
        error_kinds = [
            ("Cut off at max tokens", trunc),
            ("Broken model output", parse),
            ("Quote not found", quote),
            ("Draft failed (demo)", draft_fail),
        ]
    store_text = (
        "Shared event log in Redis (Upstash), keys under northstar:. Append-only."
        if store_backend == "upstash"
        else "Append-only event log in a local file (data/runtime/)."
    )
    return HealthVM(
        live_label=f"{live}%" if live is not None else "no decisions yet",
        bars=bars,
        approved=approved,
        edited=edited,
        rejected=rejected,
        sample_note=(
            "W1 to W7 are sample numbers for illustration (striped). 'Now' is measured live "
            "from this demo's decisions."
        ),
        reasons=reasons,
        kpis=kpis,
        run_id=run_id,
        eval_total=eval_total,
        models=models,
        error_kinds=error_kinds,
        alerts=[
            ("Drafts accepted below 50% in 4 of 6 live weeks", "Alerts the owner"),
            ("Test score drops after a prompt or model change", "Blocks the release (CI)"),
            ("A quote is not found in its email", "Held for a person"),
            ("Live spend reaches the $50 run cap", "Run stops in code"),
            (f"UI events logged this demo: {ui_event_count}", "Clicks and timings only"),
        ],
        data_goes=[
            ("Audit log, inside NorthStar", store_text),
            ("Usage analytics", "Clicks and timings only. No email text, no names."),
            (
                "Traces (OpenTelemetry-ready)",
                "Every model call is recorded with OpenTelemetry GenAI names "
                "(gen_ai.request.model, gen_ai.usage.input_tokens) and shown on this page. "
                "Nothing is exported yet: production adds an OTLP exporter to send the same "
                "spans to Grafana or Honeycomb.",
            ),
        ],
    )
