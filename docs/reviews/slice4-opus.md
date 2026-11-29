# Slice 4 review (Opus): review workspace, decisions, Round 2, telemetry

**Scope:** `src/northstar/review/store.py`, `src/northstar/telemetry/events.py`, `tests/test_review_telemetry.py` (plus `telemetry/__init__.py` export).
**Focus:** correctness, state transitions, PII safety, telemetry math, spec alignment. Style skipped.
**Date:** 2026-11-29

## Verdict: NO-GO (3 must-fix)

`make verify` passes (ruff format, ruff check, pyright 0 errors, pytest 29 passed, eval gate PASS). The happy path in the tests is right. The problems show up as soon as the demo does what the UI invites: decide twice, press reset, restart the server, or set an env var.

All findings below were checked with a probe script (scratchpad only, no repo edits) against the real demo data.

## Must-fix

### M1. Health numbers drift: event stream counted, not current state
`events.py:132-188`, `store.py:202-238, 412-417, 447-452`

- `health_snapshot()` counts every decision **event**, not the current decision per PO. Probe: approve PO-4471, then reject PO-4471 → `total_decisions` 3 (with one other), `approved_as_is` 1 and `rejected` 1 for the same PO. Acceptance rate is wrong.
- `reset()` clears `ws.decisions` but not the sink. Probe: after reset, `ws.decisions` = 0, Health still says 3 decisions.
- Every `_process_round` re-emits GenAI spans, so reset doubles spend and span counts. Probe: 37 spans / $0.153 at load, 74 / $0.307 after one reset.
- `_load_existing()` reloads the JSONL on every process start, and `load_workspace` re-emits round 1 spans on top. Probe: a fresh sink + workspace on the same log reported 120 spans.
- **Fix:** compute decision metrics from the latest decision per `po_id` (or from `ws.decisions`), and either key spans by `(email_id, call_kind, run_id)` and dedupe, or scope Health to a run/session id. Reset should start a new run id.

### M2. `record_decision` has no state guards ("No illegal states")
`store.py:355-418`

- Any PO can be decided, including `closed_no_action` / `do_nothing` POs with no draft. Probe: `record_decision("PO-4605", "edited", edited_body="x")` succeeds on the +14d quiet PO, stores `edited_body`, `field_diff` is `{}`, lifecycle becomes `decided`. The "stay quiet" PO now looks human-edited.
- A decided PO can be decided again with no error; combined with M1 this corrupts metrics.
- `edited` with an unchanged body records an edit with an identical diff.
- `lifecycle_state` is a free `str`, bypassing the `POLifecycleState` discriminated union in `schemas.py:153-237` that AGENTS.md requires.
- **Fix:** allow decisions only from `queued` / `round2_updated` with a draft (or `manual_review`); reject re-decisions (or model them explicitly as a superseding entry); type `lifecycle_state` as a `Literal` of the union's states at minimum.

### M3. `*_forwarded` flags claim forwarding that never happens
`events.py:78, 104, 125, 183-187`

- `otlp_forwarded`, `mixpanel_forwarded`, `sentry_forwarded` and `integrations.*` are `True` whenever the env var is set, but there is no exporter, HTTP call or SDK init anywhere. SPEC.md:16 promises "env-gated live forwarding". With `SENTRY_DSN` set, Health would say Sentry is live while nothing is sent. A reviewer who sets the var will catch this.
- **Fix:** either implement the forwarding (OTel SDK `OTLPSpanExporter`, Mixpanel `track`, `sentry_sdk.init(send_default_pii=False)`), or rename to `*_configured` and say "local JSONL only; forwarding not wired" in Health and docs.

## Should

- **S1. Corrupt log line crashes startup.** `events.py:26-34` catches only `OSError`; a truncated last line (crash mid-write) raises `JSONDecodeError` and the app will not boot. Probe confirmed. Skip bad lines and count them.
- **S2. Append-only decision log fails silently.** `store.py:404-410` swallows `OSError`; on Vercel's read-only FS every decision is silently lost from the "append-only store". At least `telemetry.record_error(...)` and expose a `persisted: bool` flag.
- **S3. Replay cost shown as spend.** All 37 spans at load are `from_cache=True`, yet Health reports $0.153. Offline replay spends $0. Split `live_cost_usd` vs `replayed_cost_usd` (or label it "cost per call at recorded prices").
- **S4. Spec says "cost/PO", code gives cost per call.** `events.py:178` divides by span count (extract + draft calls), not by POs processed. SPEC.md:25 and the Ops design ask for cost/PO.
- **S5. p95 is off by one, and zeros are dropped.** `events.py:156-159`: `int(n*0.95)` gives the max for n=20 (probe: p95 of 1..20 = 20, nearest-rank is 19). Use `ceil(0.95*n) - 1`. The `if s.get("latency_ms")` filter also drops genuine 0 ms values.
- **S6. Round 2 floods Needs you with quiet POs.** `store.py:273-275, 340-349`: every Round 2 PO becomes `round2_updated` regardless of action, and `needs_you_orders` includes all of them. Probe: 7 of 8 Round 2 POs are `do_nothing` (PO-4471, 4533, 4560, 4588, 4610, 4625, 4634) and all land in Needs you, decidable with no draft (see M2). Route `do_nothing` Round 2 results to `closed_no_action` with an audit row, or show them as informational only.
- **S7. Round 2 state drops what the schema requires.** `Round2UpdatedState` (`schemas.py:219-224`) carries `previous_action` and `round2_email_id`; the store keeps neither on the record, and clears `rec.decision` (`store.py:288`), so the UI cannot show "was escalate, now do_nothing" or the round 1 decision. Keep `previous_action` and the prior decision.
- **S8. Activity screen loses round 1.** `store.py:292-337` overwrites `activity_steps` with Round 2-only counts (probe: step 2 = 0, step 3 = 8, step 5 = 1). Append per-round logs or accumulate.
- **S9. PII filtering is a denylist.** `record_ui_event` drops 4 known keys; any new key (`draft`, `quote`, `evidence_quote`, `vendor_contact`) passes through. `record_error` only truncates `message` to 240 chars, so an exception that stringifies an email body ships it. Switch metadata to an allowlist and scrub/omit free-text error messages.
- **S10. Test gaps for the risky paths.** No tests for: re-decision, deciding a `do_nothing` PO, reset vs Health, restart reload, corrupt JSONL, PII key filter, OOO-preference selection, p95 math, `run_next_day` second call (idempotent branch).

## FYI

- **F1.** `decided_at` defaults to `datetime.now(UTC)` (`store.py:384`). Fine for the review layer, but it means the decisions log is not reproducible; the API layer should pass the timestamp in.
- **F2.** Extraction runs twice for the chosen email (candidate loop at `store.py:141-153`, then again at 193). Harmless under replay, double cost under live mode. Keep the first result.
- **F3.** OTel names: `gen_ai.system` is deprecated in recent GenAI semconv in favor of `gen_ai.provider.name`, and the cache attribute is `gen_ai.usage.cache_read.input_tokens`. The `"claude" in model` heuristic labels any non-Claude model "openai". Check against the semconv version you cite.
- **F4.** Step 6 "Orders needing a decision" count includes already-decided orders (`needs_you_orders` sorts them last but keeps them).
- **F5.** `_emails_by_round` only has keys 1 and 2; an email with `round=3` raises `KeyError` at load. Fine for the demo data; validate `round` as `Literal[1, 2]` in the schema.
- **F6.** Non-updated POs keep their round 1 schedule after the day advance. Probe found no action or float change for any of them on this data, so no bug today, but it is an implicit assumption.
- **F7.** `data/runtime/` is gitignored, so `edited_body` in `decisions.jsonl` and the telemetry log stay local. Good.
