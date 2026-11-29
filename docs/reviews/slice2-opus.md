# Slice 2 review (Opus): schedule engine + rules baseline

**Scope:** `src/northstar/schedule/engine.py`, `src/northstar/schedule/__init__.py`, `tests/test_schedule.py`, `tests/test_sensitivity.py`, checked against `SPEC.md`, `GLOSSARY.md`, `src/northstar/schemas.py`, `src/northstar/config.py`, `config/project.json`, `data/eval/ground_truth.json`.
**Mode:** read-only correctness review. Style and formatting skipped.
**Date:** 2026-11-29

## Verdict: NO-GO (1 must-fix; small, one-line fix)

## `make verify`

Passes: `ruff format --check` OK, `ruff check` OK, `pyright` 0 errors, `pytest` 17 passed. Eval gate skipped (runner not built yet, expected at this stage).

## What is correct

- **Float formula** matches SPEC and GLOSSARY exactly: `(need_by_date - projected).days + activity_float_days` (`engine.py:66`).
- **Domino math** in the tests checks out by hand:
  - PO-4471: 2026-05-15 + 37d = 2026-06-21, float -11.
  - PO-4560: 2026-06-14 + 15d = 2026-06-29, float -9 + 1 = -8.
  - PO-4625: 2026-05-22 + 25d = 2026-06-16, float 9 + 10 = +19.
  - PO-4605: (06-14 - 06-19) + 14 = +9.
- **`remaining_after`** sums the right slices for `include_current` True/False and returns 0 for `delivered`.
- **Routing precedence** (escalate, then internal nudge, then vague/quiet chase, then do nothing) fits the ground-truth buckets, including `late_with_float -> nudge_internal`.
- **Rules baseline** uses only ERP dates and quiet days, as GLOSSARY says, and the tests prove it misses hidden slips and false-alarms on `late_with_float`.
- **No clock reads**: `today` is passed in everywhere.
- **Noise check runs before quote check**, so OOO emails (default `quote_verified=False`) are not sent to manual review.

## Findings

### F1. `must-fix`: unblocked email trusts the vendor's delivery date over a later step date (hidden slip missed)

- **Where:** `engine.py:146-156`.
- **Problem:** when `step_blocked=False` and the email has both an exact `claimed_delivery_date` and a `step_expected_done_date`, the claimed date wins outright. The step math is never compared.
- **Repro (run against the current code):** PO need-by 2026-06-10, today 2026-05-15, `current_step=inspection`, `step_blocked=False`, `step_expected_done_date=2026-06-20` (FAT slot moved), vendor still claims 2026-06-07. Result: projected 2026-06-07, float +3, `do_nothing`. Correct: 2026-06-20 + 4d shipping = 2026-06-24, float -14, `escalate`.
- **Why it matters:** this is the textbook `hidden_step_slip` ("vendor says on time, a moved FAT slot says no"), and the bucket that drives `critical_slip_recall >= 0.85`. Whether the LLM sets `step_blocked=True` for a moved slot is not guaranteed by the schema or the prompt contract, so code must not depend on it.
- **Fix:** when both dates are present, use `max(claimed_delivery_date, step_expected_done_date + downstream)`. Add a test for it.

### F2. `should`: blocked branch with a step date ignores a later vendor claim

- **Where:** `engine.py:114-121`.
- **Repro:** blocked at `inspection`, `step_expected_done_date=2026-06-08`, vendor claims 2026-06-30. Result: projected 2026-06-12, float -2. The vendor's own date gives float -20.
- **Impact:** the action is still `escalate`, but the float shown in the UI, the math trace and the draft is too low by 18 days.
- **Fix:** same `max(...)` rule as F1.

### F3. `should`: unblocked exact claim has no physical floor

- **Where:** `engine.py:146-148`.
- **Repro:** `current_step=drawing_approval`, not blocked, vendor claims delivery 2026-05-16 (tomorrow). Accepted as is: float +25, `do_nothing`. Four steps (37d) cannot finish in one day.
- **Note:** the blocked branch already applies a floor (`engine.py:129-130`). Apply the same floor here, `max(claimed, today + remaining_after(current, include_current=False))`. Past claims for an undelivered step also slip through today.

### F4. `should`: OOO/noise email silences an openly late PO

- **Where:** `engine.py:32-48`.
- **Repro:** ERP promised 2026-06-30, need-by 2026-06-10, noise email. Result: float -20, action `do_nothing`, while `rules_baseline_action` is `escalate`.
- **Impact on eval:** none today (all 4 `ooo_noise` ground-truth rows expect `do_nothing`, not critical). In production, an auto-reply would mark a known critical slip as nothing to do.
- **Fix options:** route the noise path on ERP float (escalate when negative), or return a "no new info" marker that the pipeline keeps from overwriting the previous action. Record the choice in SPEC.

### F5. `should`: no guard that `extraction.po_id == po.po_id`

- **Where:** `recompute_schedule`, top.
- **Repro:** extraction for `OTHER` applied to PO `P` returns an assessment for `P` with no error.
- **Fix:** raise `ValueError` on mismatch (matches the "validate at boundaries, no illegal states" rule in AGENTS.md).

### F6. `should`: spec conflicts to record (not override silently)

AGENTS.md says to flag spec conflicts explicitly. These are not called out anywhere:

- **Signatures:** SPEC says `recompute_schedule(po, extraction, today)` and `rules_baseline(po, today)`. Code adds a required `config` argument to both.
- **Action set:** SPEC and GLOSSARY "Action Policy" list 4 actions. Code and `ActionKind` add a fifth, `manual_review` (recipient `expediter`). GLOSSARY "Evidence Quote" says "held for review", which fits, but the Action Policy entry should list it.
- **Field names:** SPEC lists `revised_date`. The schema has `claimed_delivery_date` and `step_expected_done_date`. GLOSSARY has neither.

Fix: update SPEC and GLOSSARY to match the code (the code choices look right).

### F7. `should`: test gaps on the branches that carry risk

Untested in `recompute_schedule`:

- Unblocked with both dates (F1) and unblocked with only `step_expected_done_date`.
- Blocked, vendor blocker, exact claim, no step date (the downstream-floor branch, `engine.py:123-135`).
- ERP fallback with no dates (`engine.py:158-159`).
- Noise path (F4).
- Quiet-vendor chase through `recompute_schedule` (only `rules_baseline` covers it).
- Boundary: `remaining_float == 0` must be `do_nothing`, `-1` must be `escalate`.
- `current_step="delivered"`.

### F8. `fyi`: sensitivity test has wide margins

`test_sensitivity.py` nudges thresholds by +-2 days, but the cases sit at float -11 and +9, and the quiet PO has 2 quiet days against a minimum threshold of 3. It cannot fail for any plausible bug. A case near the threshold (float -1 or quiet days = threshold + 1) would make it a real guard. Also, the `quiet_po` has promised 2026-06-12 but the email claims 2026-06-19; harmless, but it reads like a copy slip.

### F9. `fyi`: open blocker restarts the full step from `today`

`engine.py:137-144` adds the whole current-step duration from `today`, ignoring progress since `plan_start_date`. PO-4471 drawing started 2026-05-01 (12d plan) and still gets 12 more days. Conservative, which favors recall, but it can push near-threshold `on_track` or `late_with_float` POs into false alarms. Watch `false_alarm_rate` once the eval runs.

### F10. `fyi`: rule comment vs threshold

`engine.py:171` says "Negative spare days ALWAYS escalate", but the code uses `remaining_float < escalation_threshold`. With a negative threshold (the sensitivity test uses -2), float -1 does not escalate. Fine as config, but the comment and GLOSSARY ("negative = critical slip") should say "below the region threshold".

### F11. `fyi`: `date_precision` applies to which date?

`step_expected_done_date` is used regardless of `date_precision` (`engine.py:114`, `150`). If precision is `vague`, the step date may be a guess. Define in the extraction contract which date `date_precision` describes.

### F12. `fyi`: action and recipient can disagree

`ScheduleAssessment` accepts any `(action, recipient)` pair, for example `escalate` + `vendor`. `RecipientKind` in `engine.py:19` also repeats the Literal in `schemas.py:92`, so the two can drift. A mapping from action to recipient, or one shared Literal, would close both.

## Must-fix summary

1. **F1:** unblocked email with both dates must take the later of vendor claim and step math (`engine.py:146-156`), plus a test.
