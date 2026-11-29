# SPEC: NorthStar Procurement Expediting Agent (`PRO`)

## Problem & Solution

On major NorthStar infrastructure projects, Purchase Order (PO) status is split across siloed ERPs, project schedules, and supplier email threads. An ERP often shows a PO as "on time" while an email reveals an upstream step is stuck (sub-supplier delay, moved FAT inspection slot, rework, or pending drawing approval). The human expediter is the glue, and slips go silent during overload or handovers.

This agent ingests POs and supplier emails, cleans regional messiness, uses an LLM to read messy emails (with verbatim quotes), uses deterministic Python to recompute 4-step delivery dates, float, and action routing, uses an LLM to draft the routed message (skipped for `do_nothing`), and queues exceptions for human approval with Round 2 state updates.

## Deep-Module Seams (Public Entrypoints)

1. **`ingestion.clean_pos(raw_pos)`** — normalizes 4-region messy POs (NA, EU, ME, APAC: mixed dates, region aliases, duplicates, missing step durations with `estimated_fallback` flag) and emits a per-field audit report.
2. **`extraction.extract_email(email, po)`** — cost-gates OOO/noise emails (0 tokens), extracts structured Pydantic facts (`current_step`, `blocker_owner`, `revised_date`, `date_precision`: `exact | vague | none`, `evidence_quote`), and verifies `quote in email_body` deterministically.
3. **`schedule.recompute_schedule(po, extraction, today)`** — pure Python 4-step domino calculator (`drawing_approval -> manufacture -> inspection -> shipping`), `remaining_float_days = (need_by_date - projected_arrival_date).days + activity_float_days`, and deterministic action router (`do_nothing | chase_vendor | nudge_internal | escalate`) + `rules_baseline(po, today)`.
4. **`extraction.draft_message(po, extraction, schedule_result)`** — runs **after** routing (skipped for `do_nothing`) so the LLM only drafts for the code-chosen action, recipient, and recomputed dates. Both LLM calls use committed `model-output/` offline replay keyed by `(email_id, call_kind, model_name, prompt_hash)`.
5. **`evaluation.run_eval(dataset, models)`** — evaluates the date and float rule and a keyword rule vs. Claude frontier models (`claude-haiku-5-5`, `claude-sonnet-5-5`, `claude-opus-5-5`, `claude-fable-5-2`; OpenAI adapter kept in code, unused; hard `$50` spend cap) on a **separate held-out `data/eval/` ground-truth set** (100 emails, written by an isolated author who never saw the prompts or code; a test fails if prompts or keyword rules share wording with it) across 6 buckets (`on_track`, `openly_late`, `hidden_step_slip`, `late_with_float`, `vague_date`, `ooo_noise` for auto-replies and noise).
6. **`review.record_decision(po_id, decision)`** — append-only human decision store (`approved_as_is`, `edited`, `rejected` with reason code + field diff), Round 2 reply ingestion (separate email IDs), and live telemetry (`telemetry/`: OTel GenAI spans, Mixpanel-style anonymized events, Sentry safe error hook). AI calls are recorded locally with OpenTelemetry GenAI names (local JSONL); nothing is exported yet.

## UI Screens (Matching `docs/design/` Build Order)

Server-rendered by FastAPI with Jinja templates and htmx (zero frontend build step), wired to real backend + eval numbers. Pages are built from a prebuilt snapshot plus a shared append-only event log (Upstash Redis on Vercel, local file otherwise), so every server instance shows the same state:
1. **`Needs you`** (`Main.dc.html`) — exception queue, selected PO detail, 4-step timeline, highlighted quote, domino math, editable draft, Approve/Edit/Reject, Run checks.
2. **`Activity`** (`Pipeline.dc.html`) — step-by-step run trace & cleaning audit. In production a run starts on each new email or data change; the demo runs it on demand (Run checks).
3. **`Accuracy`** (`Eval.dc.html`) — real Rules Baseline vs. frontier LLM metrics by bucket + observed failure cases.
4. **`All orders`** (`AllOrders.dc.html`) — every open order sorted by spare days (`remaining_float_days`).
5. **`Health`** (`Ops.dc.html`) — live draft acceptance rate, reject reasons, cost/PO, p50/p95 latency, kill line.

## Acceptance Criteria

- **`make verify` (offline, zero API key):** `ruff format --check`, `ruff check`, `pyright`, `pytest` (cleaner, domino math, fabricated-quote rejection, routing, threshold sensitivity, FastAPI `TestClient` smoke across all 5 screens), and offline replay eval gate (`critical_slip_recall >= 0.85` on true critical slips, `quote_match_rate >= 0.95` on extracted emails, `false_alarm_rate <= 0.15` on `on_track + late_with_float` POs).
- **Deploy check (separate from offline `make verify`):** Live Vercel deployment verified against all 5 screens in offline replay mode.

## Out of Scope (Phase 2)

Live SAP/Oracle write-back, PDF packing-list OCR, external shipping-news triggers, pre-PO vendor history scoring, and external Slack bot wiring.
