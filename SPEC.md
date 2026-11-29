# Spec: NorthStar Procurement Expediting Agent

## Problem

On major NorthStar infrastructure projects, Purchase Orders (POs), schedule float, and vendor email threads live in separate silos. The ERP only shows an outdated promised date, so a PO looks "on time" while an upstream step (sub-supplier hold, moved FAT inspection, rework, or open drawing approval) has already slipped. The human expediter is the glue; when busy or rotating off a project, critical slips go silent until they hit the opening date.

## Solution

An expediting agent that ingests messy regional PO exports and vendor emails, extracts step status and blocker owner with verbatim quotes via LLM, recomputes 4-step delivery dates and schedule float in deterministic Python, drafts the right action for human approval, and updates PO state when the vendor replies.

## Core Deep-Module Seams (5 Public Entrypoints)

1. **`ingestion.clean_pos(raw_pos)`** — normalizes mixed dates, region aliases (NA/EU/ME/APAC), duplicates, and missing step durations (`estimated_fallback` flag), returning clean `PO` records + per-field `CleaningReport`.
2. **`extraction.extract_email(email, po, provider)`** — deterministic cost gate (skips OOO/receipts -> 0 tokens), then LLM structured extraction (`current_step`, `blocker_owner`, `revised_date`, `date_precision`, `evidence_quote`) + deterministic quote check (`quote in email.body`).
3. **`schedule.recompute_schedule(po, extraction, today)`** — pure Python 4-step domino math (`drawing_approval -> manufacture -> inspection -> shipping`), remaining `float_days`, and deterministic action (`do_nothing | chase_vendor | nudge_internal | escalate`). Includes `rules_baseline(po, today)` for side-by-side evals.
4. **`evaluation.run_eval(eval_dir, models, today)`** — runs Rules Baseline vs. frontier LLMs (OpenAI `gpt-5.4` / `gpt-5.4-mini` + Claude frontier) on a **held-out synthetic dataset** (`data/eval/`, strictly separate from `data/demo/`), enforcing a `$10` hard spend cap and writing committed replay caches (`model-output/`).
5. **`review.record_decision(po_id, decision)`** — append-only human decision store (`approved_as_is | edited | rejected` + reason code) with Round 2 reply ingestion and live telemetry (`telemetry/`: OTel GenAI spans, Mixpanel-style adoption events, Sentry-safe error capture).

## Acceptance Criteria

- **Separate datasets:** `data/demo/` (~32 POs, ~50 emails with Round 1 + Round 2) and `data/eval/` (~60 held-out labeled emails across 5 buckets + OOO noise, including supplier-side slips that live only in email).
- **Zero-key offline replay:** Default mode replays committed `model-output/` caches keyed by `(email_id, model_name, prompt_hash)`.
- **UI matches `docs/design/`:** FastAPI serves the 5 screens in build order (`Needs you`, `Activity`, `Accuracy`, `All orders`, `Health`), populated with real eval and live ops numbers (no sample numbers).
- **Single verification gate (`make verify`):** Runs `ruff format --check`, `ruff check`, `pyright`, `pytest` (cleaner, domino math, quote-fabrication rejection, routing, threshold sensitivity, API/UI smoke), and the offline CI eval gate.
- **Hosted access:** Deployed live to Vercel in offline replay mode.

## Out of Scope (Phase 2)

Live SAP/Oracle/Primavera connectors, external shipping-news triggers, PDF packing-list OCR, vendor history scoring, Slack webhooks, and production DB hosting (Supabase/Postgres).
