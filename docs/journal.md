# Engineering Journal

## Goal Run Summary (All 5 Slices Complete)

- **Live Vercel URL (offline replay, zero API key):** `https://northstar-expediting.vercel.app` (verified HTTP 200 on `/needs-you`, `/activity`, `/accuracy`, `/all-orders`, `/health`, `/api/state`).
- **GitHub Repo:** `https://github.com/hamzafer/northstar-expediting` (private, branch `main`, CI green).
- **Commits:**
  - `a01ac32` — `chore: Pin Python 3.12, add SpendCap guard, and add docs/plan.md`
  - `da2823d` — `ingestion: Add project config, schemas, demo/eval generators, and PO cleaner`
  - `48c4fdf` — `schedule: Add 4-step domino float engine, routing policy, and rules baseline`
  - `cb5ac75` — `evaluation: Add LLM harness, realistic eval set, 4-model Claude benchmark, and strict verify gate`
  - `76b483b` — `review: Add append-only decision store, Round 2 loop, and session-scoped telemetry`
  - `c9b836c` — `api: Add FastAPI app, 5 design screens, smoke tests, and Vercel deploy`
- **Total Live LLM Spend:** **~$3.80** total across initial debugging + clean 4-model Claude benchmark (`$2.33` for the 224 held-out eval calls across all 4 Claude models + ~$0.18 for demo extraction/draft cache), well under the **$50.00** `SpendCap`.
- **Held-Out Eval Table (`runs/20261129-102226`, 60 multi-paragraph emails, 4 OOO skipped, 98.2% prompt-cache hit rate, 0 truncations, 0 parse errors):**

| Model | Calls | Acc | CritRec | FalseAl | QuoteOK | p50 / p95 ms | Avg In / Out | CacheHit | Cost $ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `rules_baseline` (ERP) | 0 | 46.7% | 41.7% | 25.0% | 100.0% | 0 / 0 | 0 / 0 | 0.0% | $0.0000 |
| `rules_baseline_regex` | 0 | 58.3% | 79.2% | 83.3% | 100.0% | 0 / 0 | 0 / 0 | 0.0% | $0.0000 |
| `claude-haiku-5-5` | 56 | 95.0% | 91.7% | 4.2% | 96.4% | 2905 / 3881 | 326 / 588 | 98.2% | $0.0189 |
| `claude-sonnet-5-5` (default) | 56 | 100.0% | 100.0% | 0.0% | 100.0% | 3108 / 5965 | 326 / 362 | 98.2% | $0.2510 |
| `claude-opus-5-5` | 56 | 100.0% | 100.0% | 0.0% | 100.0% | 4799 / 9343 | 326 / 497 | 98.2% | $0.6526 |
| `claude-fable-5-2` | 56 | 100.0% | 100.0% | 0.0% | 100.0% | 4880 / 8012 | 326 / 545 | 98.2% | $1.4122 |

- **What you should check first:**
  1. Open `https://northstar-expediting.vercel.app/needs-you` -> click `PO-4471`, click **Approve & send**, then click **Run checks now (Round 2)** and watch `PO-4471` recover while `PO-4502` stays actionable.
  2. Open `/accuracy` and `/health` to see the real 4-model benchmark table and live telemetry.
  3. Read `docs/reviews/final-hiring-cto.md` (Verdict: **GO**) for the exact Q&A questions the hiring CTO would ask you.
  4. Write your `README.md`, Technical Design Doc, and Executive Summary in your own voice (intentionally left for you).

---

## Slice 1 — Config, Schemas, Data Generators & Cleaner

- **Built:** `config/project.json`, `src/northstar/config.py`, `src/northstar/schemas.py` (Pydantic discriminated unions for PO lifecycle states and action outcomes), `src/northstar/ingestion/{cleaner,generator}.py`, `data/demo/` (32 clean POs + 2 duplicates, 44 emails incl. Round 2 & OOO), `data/eval/` (60 held-out POs + 2 duplicates, 60 labeled emails across 6 buckets), and `tests/test_ingestion.py`.
- **Decisions:** Separated `data/demo/` (`PO-4xxx`) and `data/eval/` (`PO-8xxx`) with independent seeds (`42` vs `1042`) so eval metrics never leak demo data. Disambiguated `DD/MM/YYYY` vs `MM/DD/YYYY` by region (`NA` = MDY; `EU/ME/APAC` = DMY).
- **Review fixes (Opus 5.5 + Codex `gpt-6-luna`, reports in `docs/reviews/slice1-*.md`):**
  - Fixed `clean_pos` to reject malformed/fractional/boolean/negative `activity_float_days` at the row boundary and added `ge=0` to `PurchaseOrder`.
  - Fixed 5 `openly_late`/`vague_date` shipping emails in `data/eval/ground_truth.json` that had been labeled `manufacture` instead of `shipping`.
  - Made `LLMConfig.estimate_cost_usd()` raise `ValueError` on unknown models instead of returning `$0`.
  - Updated Anthropic model pricing in `config/project.json` to current rates (Haiku 5.5 `$0.10/$0.50`, Sonnet 5.5 `$2/$10`, Opus 5.5 `$4/$20`, Fable 5.2 `$8/$40`).
- **Verification:** `make verify` green (9/9 pytest, 0 ruff, 0 pyright).

## Slice 2 — Deterministic Schedule Engine & Rules Baseline

- **Built:** `src/northstar/schedule/engine.py` (`recompute_schedule`, `rules_baseline`), `tests/test_schedule.py`, and `tests/test_sensitivity.py`.
- **Decisions:** Enforced Q1 routing (`remaining_float_days < escalation_float_days` always escalates; `northstar_internal` with spare float routes to `nudge_internal`) and Q2 fail-safe (`quote_verified=False` -> `manual_review`). `rules_baseline` intentionally ignores email prose and activity float to represent a naive ERP date-only check.
- **Review fixes (Opus 5.5 + Codex `gpt-6-luna`, reports in `docs/reviews/slice2-*.md`):**
  - Fixed Opus F1: when `step_blocked=False` and both `claimed_delivery_date` and `step_expected_done_date` are present, projected arrival now takes `max(claimed_delivery_date, step_expected_done_date + downstream)` so optimistic vendor claims cannot mask a late upstream step. Added regression test.
- **Verification:** `make verify` green (18/18 pytest, 0 ruff, 0 pyright).

## Slice 3 — LLM Harness, Live 4-Model Claude Benchmark & Offline Replay

- **Built:** Versioned prompts (`prompts/extract_v1.md`, `prompts/draft_v1.md`), `src/northstar/extraction/{providers,service}.py` (Anthropic live w/ prompt caching, unused OpenAI adapter, ReplayStore, cost-gating, verbatim quote check, post-routing drafting), `src/northstar/evaluation/runner.py`, realistic held-out `src/northstar/ingestion/eval_generator.py` (60 multi-paragraph emails with median 73 words, quoted threads, multi-PO traps, bare PO IDs, 9 internal-blocker cases), `rules_baseline_regex` second baseline, committed `model-output/` caches, `runs/20261129-102226/` + `runs/latest.json`, and strict `make verify` offline eval gate.
- **Bug caught & fixed mid-slice:** Initial run with `max_tokens=512` silently truncated adaptive-thinking responses (`haiku` 55/56, `sonnet` 33/56, `opus` 47/56) and bare `except Exception` risked swallowing `SpendCapExceededError` without logging failures. Fixed by: (1) raising `effective_max >= 2048` and capturing `stop_reason`, (2) logging every call including failures/truncations + `cache_read_input_tokens` / `cache_creation_input_tokens` to `data/runtime/llm_calls.jsonl`, (3) letting `SpendCapExceededError` propagate, (4) adding `truncated_calls` / `parse_errors` / `p95_latency_ms` / `cache_hit_rate` to `ModelEvalSummary`, and (5) adding regression tests in `tests/test_extraction.py`.
- **Review fixes (Opus 5.5 + Codex `gpt-6-luna`, reports in `docs/reviews/slice3-*.md`):**
  - Hashed both `system_prompt` and `user_prompt` into the replay cache key so edits to email text, PO dates, or schedule invalidate stale entries.
  - Applied Anthropic's prompt-cache pricing multipliers (`0.1x` cache read, `1.25x` cache write) in `LLMConfig.estimate_cost_usd` and updated pre-flight spend-cap input estimation to scale with actual prompt size.
- **Verification:** `make verify` green (26/26 pytest, 0 ruff, 0 pyright, offline replay eval gate PASS).

## Slice 4 — Review State, Round 2 Loop & Live Telemetry

- **Built:** `src/northstar/review/store.py` (`ReviewWorkspace`, `load_workspace`, `record_decision`, `run_next_day`, `reset`), `src/northstar/telemetry/events.py` (`TelemetrySink` with OTel GenAI spans, Mixpanel-style UI/decision events, Sentry-safe errors, and live `health_snapshot()`), and `tests/test_review_telemetry.py`.
- **Review fixes (Opus 5.5 + Codex `gpt-6-luna`, reports in `docs/reviews/slice4-*.md`):**
  - Enforced strict state guards on `record_decision`: only `queued` POs can be decided (rejects `closed_no_action` and repeat decisions), `edited` requires an existing draft, and `decision_history` is preserved across Round 2 updates.
  - Typed `OrderLifecycle` as `Literal["queued", "decided", "closed_no_action", "round2_updated"]`.
  - Scoped `TelemetrySink.health_snapshot()` to the active `session_id` (deduplicating spans per `(email_id, call_kind)` and counting latest decision per PO) so `reset()` never double-counts spans or cost.
  - Renamed external flags to `otlp_configured` / `mixpanel_configured` / `sentry_configured` so telemetry never claims external forwarding occurred when running local JSONL.
- **Verification:** `make verify` green (30/30 pytest, 0 ruff, 0 pyright, offline replay eval gate PASS).

## Slice 5 — FastAPI, All 5 UI Screens, Vercel Deploy & Final `hiring-cto` Gate

- **Built:** `src/northstar/api/{app,ui}.py`, `api/index.py`, `vercel.json`, `.vercelignore`, `requirements.txt`, `tests/test_api.py`, and 5 browser screenshots in `runs/ui/20261129-1032/` (`needs-you.png`, `activity.png`, `accuracy.png`, `all-orders.png`, `health.png`).
- **Review fixes (Opus 5.5 + Codex `gpt-6-luna` + `hiring-cto`, reports in `docs/reviews/slice5-*.md` and `docs/reviews/final-hiring-cto.md`):**
  - Allowed `record_decision` on `round2_updated` POs whose Round 2 action still requires human review (unblocking `PO-4502` after Round 2) while preserving append-only `decision_history`; added regression test in `tests/test_api.py`.
  - Replaced inline `onclick` PO string interpolation with `data-po-id` / `data-decision` event delegation in `ui.py`.
  - Surfaced `storage_mode` (`ephemeral_serverless` on Vercel vs. `local_jsonl` locally) explicitly on the `Health` screen.
- **Verification:** `make verify` green (32/32 pytest, 0 ruff, 0 pyright, offline replay eval gate PASS); all 5 screens + `/api/state` verified HTTP 200 on `https://northstar-expediting.vercel.app`; `hiring-cto` verdict **GO**.
