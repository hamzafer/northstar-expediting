# Plan: NorthStar Procurement Expediting Agent

5-slice build plan executing [SPEC.md](../SPEC.md) under [docs/workflow.md](workflow.md).

## Slice 1 — Config, Schemas, Data Generators & Cleaner (`config/`, `ingestion/`)

- Typed `config/project.json` (`ProjectConfig`: regional date formats, float thresholds, default 4-step lead times, model list, `$50` spend cap, eval gates).
- Pydantic discriminated unions for PO lifecycle states and action outcomes (`do_nothing | chase_vendor | nudge_internal | escalate | manual_review`).
- Strictly separate deterministic generators:
  - `data/demo/` (~32 POs across NA/EU/ME/APAC, ~50 emails with Round 1 + Round 2 replies, `PO-4471` / `PO-4502` / supplier-side slips).
  - `data/eval/` (~60 held-out labeled emails across 5 buckets + OOO noise, including supplier-side slips that live only in email).
- `ingestion.clean_pos()` + per-field audit report + contract tests.
- Review: `make verify` + Claude Opus 5.5 + Codex (`gpt-6-luna`).

## Slice 2 — Deterministic Schedule Engine & Rules Baseline (`schedule/`)

- `schedule.recompute_schedule(po, extraction, today)`: 4-step domino math (`drawing_approval -> manufacture -> inspection -> shipping`), `remaining_float_days = (need_by_date - projected_arrival_date).days + activity_float_days`.
- Routing policy: `remaining_float_days < 0` always routes to `escalate`; `northstar_internal` with buffer -> `nudge_internal`; vague date / quiet vendor -> `chase_vendor`; otherwise `do_nothing`.
- `schedule.rules_baseline(po, today)` + `pytest` contract & threshold sensitivity tests (`test_sensitivity.py`).
- Review: `make verify` + Claude Opus 5.5 + Codex (`gpt-6-luna`).

## Slice 3 — LLM Harness, Live Claude Benchmark & Offline Replay (`extraction/`, `evaluation/`)

- Versioned Markdown prompts (`prompts/`), cost-gating (OOO/receipts -> 0 tokens), `extract_email` + deterministic quote check (`quote in email_body`, failed check -> `manual_review`), `draft_message` *after* routing (skipped for `do_nothing`).
- Provider protocol with Anthropic (active), OpenAI (in code, unused), and Offline Replay keyed by `(email_id, call_kind, model_name, prompt_hash)`.
- Live benchmark under hard **`$50.00` `SpendCap`** comparing:
  - **Rules Baseline**
  - **`claude-haiku-5-5`**
  - **`claude-sonnet-5-5`**
  - **`claude-opus-5-5`**
  - **`claude-fable-5-2`**
- Commit `model-output/` replay caches and `runs/` eval outputs; enforce strict offline eval gate in `make verify`.
- Review: `make verify` + Claude Opus 5.5 + Codex (`gpt-6-luna`).

## Slice 4 — Review State, Round 2 Loop & Live Telemetry (`review/`, `telemetry/`)

- `review.record_decision()` (append-only `approved_as_is | edited | rejected` + reason code + diff) and Round 2 reply ingestion ("Run checks now").
- Live telemetry: OTel GenAI spans, Mixpanel-style anonymized events, Sentry-safe error hook (local JSONL + env-gated live forwarding), `$50` `SpendCap` wired into every live LLM call.
- Review: `make verify` + Claude Opus 5.5 + Codex (`gpt-6-luna`).

## Slice 5 — FastAPI + All 5 UI Screens (`docs/design/`) + Vercel Deploy + Final Gate

- FastAPI serving all 5 screens matching `docs/design/` in build order (`Needs you`, `Activity`, `Accuracy`, `All orders`, `Health`) populated with real eval & ops numbers.
- Add FastAPI `TestClient` smoke tests across all 5 screens into `make verify`; capture UI screenshots to `runs/ui/`.
- Deploy live to Vercel (`hamzafer`) in zero-key offline replay mode and verify all 5 screens live.
- Final gate: **`hiring-cto`** (`claude-opus-5-5`) review once before handoff. (README, Technical Design Doc, and Executive Summary wait for Hamza.)
