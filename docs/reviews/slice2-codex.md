# Slice 2 correctness review: schedule engine and rules baseline

**Verdict: GO**

## Verification

`make verify` completed successfully for the implemented checks:

- Ruff format check: passed
- Ruff lint: passed
- Pyright: 0 errors, 0 warnings, 0 informations
- Pytest: 17 passed

The offline evaluation gate did not run: `make verify` reported that `src/northstar/evaluation/runner.py` is not built yet (foundation stage). Therefore this verifies the schedule slice's available checks, not the SPEC.md offline replay eval acceptance criteria.

## Findings

### should — Public `recompute_schedule` seam requires an undocumented config argument

`SPEC.md` documents `schedule.recompute_schedule(po, extraction, today)`, while `src/northstar/schedule/engine.py` and the package export require a fourth `config: ProjectConfig` argument. This makes the public function contract differ from the stated seam. Either update the spec to include the required config dependency, or provide a documented default/configuration boundary. The implementation and tests consistently pass config, so this is an interface/spec alignment issue rather than a demonstrated schedule calculation error.

### fyi — Offline evaluation acceptance gate is not yet exercised

The requested `make verify` command passes its current foundation-stage checks, but explicitly skips the offline eval gate until `src/northstar/evaluation/runner.py` exists. Record this as outstanding for the later evaluation slice; no claim is made here that its held-out thresholds pass.

## Correctness review

- Domino ordering and remaining-duration calculations match the four-step chain. Blocked open steps include the current step; a dated step completion adds only downstream steps; exact claimed delivery dates are bounded by the downstream floor when a non-internal blocker is open.
- `remaining_float_days` uses `(need_by_date - projected_arrival_date).days + activity_float_days`, matching SPEC.md and GLOSSARY.md. Positive activity float is accepted at the PO boundary; negative values are rejected.
- Routing escalates when float is below the regional escalation threshold, then handles internal holds, vague dates, and stale vendor contact. The rules baseline uses only promised/need-by dates and quiet days, as specified.
- Inspected tests cover hidden internal and supplier-side slips, float offsetting a late promised date, internal nudges, vague-date chase, quote-verification manual review, quiet-vendor baseline behavior, and stability under small threshold changes.
- No must-fix correctness findings identified in the reviewed files.
