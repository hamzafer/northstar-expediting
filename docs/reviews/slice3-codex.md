# Slice 3 correctness review

**Verdict: NO-GO**  
**Scope:** Correctness, spend-cap enforcement, quote verification, prompt-caching cost math, eval metrics, and spec alignment only. Style and formatting were skipped as requested.

## Findings

### must-fix — The live spend cap can be exceeded by a single call

[src/northstar/extraction/providers.py:279-292](../../src/northstar/extraction/providers.py) estimates every request as 800 input tokens plus the requested output limit, then records actual usage only after the provider returns. The email body is unbounded and is part of the user prompt, so a request can cost more than the fixed estimate and more than the remaining budget. `SpendCap.record()` detects that only after the provider has already billed the request. This does not uphold the spec's hard `$50` cap. Estimate from the actual request size using a conservative upper bound and ensure the amount reserved before dispatch cannot exceed the remaining cap; account for cached input rates as well.

### must-fix — Prompt-cache usage is priced as ordinary input, so reported costs are wrong

[src/northstar/extraction/providers.py:288-304](../../src/northstar/extraction/providers.py) adds uncached, cache-write, and cache-read tokens together and prices the entire sum at the ordinary input rate through `estimate_cost_usd()`. Anthropic prices cache writes and reads separately (5-minute writes at 1.25x base input; cache reads at a discounted, model-specific multiplier), so `LLMCallResult.cost_usd`, cumulative spend, and the per-model costs in `runs/latest.json` do not reflect billed usage. See [Anthropic prompt-caching pricing](https://platform.claude.com/docs/en/build-with-claude/prompt-caching). Add cache-write/read rates or multipliers per model and calculate each usage category separately. This also feeds the cap accounting above.

### should — `runs/latest.json` is not refreshed by the strict verification command

[Makefile:23-26](../../Makefile) runs the evaluator with `--replay --gate`, while the CLI saves artifacts only when passed `--save-run` ([runner.py:540, 560-568](../../src/northstar/evaluation/runner.py)). The checked-in `runs/latest.json` is timestamped `2026-11-29T10:15:19Z`; the verification run completed at about 10:19Z and did not save a new artifact. Its metrics happen to match the current replay output, but it is not evidence of the most recent strict-gate run and can silently go stale when inputs or replay outputs change.

## Checks that passed

- `make verify` completed successfully: Ruff format check, Ruff lint, Pyright (0 errors), pytest (24 passed), and offline replay gate (`GATE: PASS`).
- The gate metrics for default Sonnet replay were critical-slip recall 100%, quote-match rate 100%, and false-alarm rate 0% against configured thresholds 85%, 95%, and 15%.
- Extraction verifies quotes as substrings of the raw email body and flags invalid quotes; the tested fabricated-quote path routes to `manual_review`. The replay eval includes two Haiku quote failures and still reports an aggregate quote-match rate above the configured threshold.
- The eval aggregate computes critical-slip recall on ground-truth critical cases, false alarms over `on_track` plus `late_with_float`, and quote-match rate excluding ground-truth OOO cases. These match the stated acceptance metrics for the current 60-record corpus.
