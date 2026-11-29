# Engineering Journal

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

- **Built:** Versioned prompts (`prompts/extract_v1.md`, `prompts/draft_v1.md`), `src/northstar/extraction/{providers,service}.py` (Anthropic live w/ prompt caching, unused OpenAI adapter, ReplayStore, cost-gating, verbatim quote check, post-routing drafting), `src/northstar/evaluation/runner.py`, realistic held-out `src/northstar/ingestion/eval_generator.py` (60 multi-paragraph emails with median 73 words, quoted threads, multi-PO traps, bare PO IDs, 9 internal-blocker cases), `rules_baseline_regex` second baseline, committed `model-output/` caches, `runs/20261129-101519/` + `runs/latest.json`, and strict `make verify` offline eval gate.
- **Bug caught & fixed mid-slice:** Initial run with `max_tokens=512` silently truncated adaptive-thinking responses (`haiku` 55/56, `sonnet` 33/56, `opus` 47/56) and bare `except Exception` risked swallowing `SpendCapExceededError` without logging failures. Fixed by: (1) raising `effective_max >= 2048` and capturing `stop_reason`, (2) logging every call including failures/truncations + `cache_read_input_tokens` / `cache_creation_input_tokens` to `data/runtime/llm_calls.jsonl`, (3) letting `SpendCapExceededError` propagate, (4) adding `truncated_calls` / `parse_errors` / `p95_latency_ms` / `cache_hit_rate` to `ModelEvalSummary`, and (5) adding regression tests in `tests/test_extraction.py`.
- **Live 4-model benchmark (`runs/20261129-102226`, 60 held-out emails, 4 OOO skipped, 56 LLM calls/model, 98.2% prompt-cache hit rate, total eval spend $2.33 under $50 cap):**
  - `rules_baseline` (ERP date-only): 46.7% Acc, 41.7% CritRec, 25.0% FalseAl, $0.00
  - `rules_baseline_regex` (keyword + regex): 58.3% Acc, 79.2% CritRec, 83.3% FalseAl, $0.00
  - `claude-haiku-5-5`: 95.0% Acc, 91.7% CritRec, 4.2% FalseAl, 96.4% QuoteOK, p50/p95 2905/3881 ms, $0.0189
  - `claude-sonnet-5-5` (default): 100.0% Acc, 100.0% CritRec, 0.0% FalseAl, 100.0% QuoteOK, p50/p95 3108/5965 ms, $0.2510
  - `claude-opus-5-5`: 100.0% Acc, 100.0% CritRec, 0.0% FalseAl, 100.0% QuoteOK, p50/p95 4799/9343 ms, $0.6526
  - `claude-fable-5-2`: 100.0% Acc, 100.0% CritRec, 0.0% FalseAl, 100.0% QuoteOK, p50/p95 4880/8012 ms, $1.4122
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
