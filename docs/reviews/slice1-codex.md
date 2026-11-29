# Slice 1 correctness review

**Verdict: NO-GO**

Scope reviewed: `config/project.json`, `src/northstar/config.py`, `src/northstar/schemas.py`, `src/northstar/ingestion/cleaner.py`, `src/northstar/ingestion/generator.py`, `tests/test_ingestion.py`, `data/demo/`, and `data/eval/`. Style and formatting were intentionally excluded.

## Findings

- **must-fix — `src/northstar/ingestion/cleaner.py:186`; `src/northstar/schemas.py:PurchaseOrder.activity_float_days`**: The cleaner applies `int()` directly to an untrusted field and the schema accepts negative values. A malformed value such as `"unknown"` raises and aborts cleaning of the whole batch instead of being reported/dropped at the row boundary; a fractional value such as `2.8` is silently truncated; a negative value becomes a valid PO and changes schedule routing math. Validate as a non-negative integer at the boundary and route invalid rows through the cleaner's drop/audit result.

- **should — `src/northstar/config.py:62-64`**: `LLMConfig.estimate_cost_usd()` returns `$0` for any model absent from `pricing_per_1m_tokens`. An unsupported or newly configured model can therefore evade the stated hard `$50` run cap if callers rely on this estimate. Reject unknown models or make the missing-price state explicit so it cannot be interpreted as free.

- **fyi — `src/northstar/ingestion/cleaner.py:268-279`**: When `equipment_type` is not in the configured lead-time map and step durations are absent/invalid, the cleaner uses the switchgear fallback but records the resolved value as the unknown equipment type's baseline. This makes the per-field cleaning audit misleading. The supplied demo/eval equipment types are all configured, so current generated data does not trigger it.

## Verification

`make verify` exited successfully: Ruff format check passed, Ruff lint passed, Pyright reported 0 errors, and pytest reported 7 passed. The command printed `[NOTE] Eval gate skipped: src/northstar/evaluation/runner.py not built yet (foundation stage)`, so the SPEC's offline replay evaluation acceptance gate was not exercised by this run.

Data checks: demo has 34 raw PO rows (32 accepted plus the two injected duplicates) and 44 emails; eval has 62 raw PO rows (60 accepted plus two duplicates), 60 emails, and 60 ground-truth records. Eval bucket counts match the generator plan: 14 on-track, 10 openly late, 14 hidden-step-slip, 10 late-with-float, 8 vague-date, and 4 OOO/noise. Cleaned demo/eval PO IDs are disjoint in the ingestion test. The fixtures are explicitly synthetic, with invented supplier names and labeled scenario construction; they should be described as simulated cases.
