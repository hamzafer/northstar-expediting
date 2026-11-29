# Slice 4 correctness review

**Verdict: NO-GO**

Scope: `src/northstar/review/store.py`, `src/northstar/telemetry/events.py`, and `tests/test_review_telemetry.py`. Reviewed only correctness, lifecycle transitions, PII safety, telemetry math, and alignment with `SPEC.md` / `GLOSSARY.md`; style and formatting were skipped.

## Findings

- **must-fix — Decision state can be overwritten and prior decisions disappear from the live record.** `record_decision()` accepts decisions for any existing PO and does not reject a second decision, including decisions after a prior decision or for a `closed_no_action` order (`store.py:349-374`). A later call replaces `rec.decision` while the JSONL retains both, so the live state and append-only history disagree. In addition, Round 2 replaces each updated record with `decision=None` (`store.py:264-272`), discarding its prior decision from the current workspace. This violates the explicit human decision lifecycle and makes the current view misleading. Restrict decisions to eligible queued/updated states, define how corrections are represented, and preserve decision history across Round 2.

- **must-fix — Edited decision may be accepted without a draft and produce no field diff.** If `rec.draft is None`, `record_decision(..., "edited", edited_body=...)` still emits a valid `HumanDecision` whose `field_diff` is empty (`store.py:353-361`). This admits an impossible “edited draft” transition and fails the spec's required decision field diff. Reject this state or ensure the decision schema captures the field change.

- **must-fix — External telemetry forwards stable order identifiers despite the anonymized-events contract.** Product events include raw `po_id` (`events.py:82-105`); GenAI spans include raw `email_id` (`events.py:50-80`); Sentry-safe errors include raw `po_id` (`events.py:108-126`). These values are passed to Mixpanel/OTLP/Sentry whenever their environment settings are enabled. The spec calls for anonymized Mixpanel-style events, and the Health design says usage analytics contain clicks/timings only and no names. Stable operational IDs can identify supplier/order activity and allow cross-event linkage. Omit them from forwarded telemetry or replace them with non-reversible, appropriately scoped identifiers; retain them only in the internal audit store if needed.

- **should — Decision audit persistence is append-only but silently best-effort.** On `OSError`, the code still mutates in-memory state and returns success (`store.py:387-393`), so callers can believe a decision was recorded even though there is no durable audit entry. Since the spec describes an append-only human decision store, persistence failure should be surfaced or the API should clearly expose that the decision is not durable.

- **should — The edited message body is persisted in the decision log without a demonstrated PII boundary.** `HumanDecision.edited_body` and `field_diff` serialize the full old/new draft bodies into the JSONL (`store.py:358-370, 387-391`). This is the internal decision log, not external telemetry, so the reviewed code does not establish an external disclosure. However, supplier communications can contain personal/contact details, and the spec does not define retention/access controls for this log. Confirm internal storage protections or persist only the required diff in a controlled audit store.

- **fyi — Health telemetry math otherwise follows the current event model.** Acceptance is `(approved_as_is + edited) / decisions`, with rejection reasons counted by category. Token totals include input + output tokens; cost per call divides total cost by span count; latency p50 uses the median and p95 uses the same index convention as the evaluation runner. The test covers decision counts/rate/reason and Round 2 recovery, but does not exercise identifier redaction, persistence failure, duplicate/illegal decisions, edited-without-draft, p95 edge cases, or decision preservation through Round 2.

## Verification

`make verify` passed: Ruff format/check, Pyright, 29 pytest tests, and the offline replay eval gate. The Python runner emitted a `runpy` warning; the eval gate passed.
