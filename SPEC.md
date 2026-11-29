# SPEC: NorthStar Procurement Expediting Agent (`PRO`)

## Problem & Solution

On major NorthStar infrastructure projects, Purchase Order (PO) status is split across siloed ERPs, project schedules, and supplier email threads. An ERP often shows a PO as "on time" while an email reveals an upstream step is stuck (sub-supplier delay, moved FAT inspection slot, rework, or pending drawing approval). The human expediter is the glue, and slips go silent during overload or handovers.

This agent ingests POs and supplier emails, cleans regional messiness, uses an LLM only to read messy emails (with verbatim quotes) and draft messages, uses deterministic Python to recompute 4-step delivery dates and schedule float, and queues exceptions for human approval with Round 2 state updates.

## Deep-Module Seams (The 5 Public Entrypoints)

1. **`ingestion.clean_pos(raw_pos)`** — normalizes 4-region messy POs (NA, EU, ME, APAC: mixed dates, region aliases, duplicates, missing step durations with `estimated_fallback` flag) and emits a per-field audit report.
2. **`extraction.extract_email(email, po)`** — cost-gates OOO/noise emails (0 tokens), extracts structured Pydantic facts (`current_step`, `blocker_owner`, `revised_date`, `date_precision`, `evidence_quote`), verifies `quote in email_body` deterministically, and drafts the tailored follow-up. Uses committed `model-output/` offline replay by default (`(email_id, model_name, prompt_hash)`).
3. **`schedule.recompute_schedule(po, extraction, today)`** — pure Python 4-step domino calculator (`drawing_approval -> manufacture -> inspection -> shipping`), remaining `float_days`, and deterministic action router (`do_nothing | chase_vendor | nudge_internal | escalate`) + `rules_baseline(po, today)`.
4. **`evaluation.run_eval(dataset, models)`** — evaluates Rules Baseline vs. frontier LLMs (OpenAI `gpt-5.4` / `gpt-5.4-mini` + Claude via personal Anthropic key, hard `$10` spend cap) on a **separate held-out `data/eval/` ground-truth set** across 5 buckets (`on_track`, `openly_late`, `hidden_step_slip`, `late_with_float`, `vague_date`), outputting per-bucket accuracy, critical-slip recall, false-alarm rate, quote-match rate, latency, and cost/PO.
5. **`review.record_decision(po_id, decision)`** — append-only human decision store (`approved_as_is`, `edited`, `rejected` with reason code + field diff), Round 2 reply ingestion ("Run checks now / next day"), and live telemetry (`telemetry/`: OTel GenAI spans, Mixpanel-style anonymized events, Sentry safe error hook; local JSONL by default, env-gated live forwarding).

## UI Screens (Matching `docs/design/` Build Order)

Served by FastAPI with zero frontend build step, wired to real backend + eval numbers:
1. **`Needs you`** (`Main.dc.html`) — exception queue, selected PO detail, 4-step timeline, highlighted quote, domino math, editable draft, Approve/Edit/Reject, Run checks.
2. **`Activity`** (`Pipeline.dc.html`) — step-by-step overnight run trace & cleaning audit.
3. **`Accuracy`** (`Eval.dc.html`) — real Rules Baseline vs. frontier LLM metrics by bucket + observed failure cases.
4. **`All orders`** (`AllOrders.dc.html`) — every open order sorted by spare days (`float_days`).
5. **`Health`** (`Ops.dc.html`) — live draft acceptance rate, reject reasons, cost/PO, p50/p95 latency, kill line.

## Acceptance Criteria (`make verify`)

- `ruff format --check`, `ruff check`, `pyright`, and `pytest` all pass with zero API key.
- Contract tests prove: cleaner fixes every injected defect; 4-step domino math & float are exact for passed-in `today`; fabricated quotes are rejected and held; routing handles all 5 buckets; threshold sensitivity test passes.
- Offline replay eval gate passes (`critical_slip_recall >= 0.85`, `quote_match_rate >= 0.95`, `false_alarm_rate <= 0.15`).
- FastAPI app + all 5 UI screens boot cleanly and pass smoke checks; live Vercel deployment verified.

## Out of Scope (Phase 2)

Live SAP/Oracle write-back, PDF packing-list OCR, external shipping-news triggers, pre-PO vendor history scoring, and external Slack bot wiring.
