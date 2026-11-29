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
