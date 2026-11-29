# Slice 3 review (Opus): LLM harness, eval runner, eval set, replay cache, verify gate

Reviewer: Claude Opus 5.5 (read-only correctness review; style skipped)
Date: 2026-11-29
Scope: `prompts/extract_v1.md`, `prompts/draft_v1.md`, `src/northstar/extraction/{providers,service}.py`, `src/northstar/evaluation/runner.py`, `src/northstar/ingestion/eval_generator.py`, `tests/test_extraction.py`, `tests/test_evaluation.py`, `Makefile`, `runs/latest.json`

## Verdict: NO-GO (2 must-fix, both small)

## `make verify` (offline, no API key)

Passes: format, ruff, pyright (0 errors), pytest 24/24, eval gate `GATE: PASS` (default `claude-sonnet-5-5`: acc 100%, crit recall 100%, false alarm 0%, quote 100%). The metrics in `runs/latest.json` (run `20261129-101519`) match the fresh replay output exactly.

## Must-fix

### M1. Replay cache key ignores the user prompt, so stale outputs come back silently
`providers.py:266` `p_hash = prompt_sha(system_prompt)`, and the key is `f"{email_id}:{prompt_hash}"` (`providers.py:238`).
- The user prompt holds the email body, PO dates, `reference_today` and, for drafts, the **recomputed arrival date, float and action** (`service.py:244-257`). None of these are in the key.
- Failure: change the schedule engine, `reference_today`, a PO date or a regenerated eval email, and replay still returns the old output. For drafts the result is a `DraftMessage` whose `action`/`recipient` come from the new schedule but whose `body` cites the **old** date and float. That breaks "Numbers -> code" and the AGENTS.md promise "same inputs + replay cache = identical output". For extraction, the quote check only catches a stale quote if the quote text itself changed. It does not catch changed dates.
- This matters now: `data/eval/*.json` are modified in the working tree, and nothing checks that the cache matches them.
- Fix: hash `system_prompt + "\n---\n" + user_prompt` (plus `max_tokens`). The SPEC key shape `(email_id, call_kind, model_name, prompt_hash)` stays the same. Re-key the committed cache offline (the inputs can be rebuilt; no API calls needed), and add a test that changing the user prompt causes a replay miss (`KeyError`).

### M2. Prompt-caching cost math bills cache reads and writes at the full input price
`providers.py:288-291`: `total_billable_in = input + cache_creation + cache_read`, all priced at `pricing.input`.
- Per the official Anthropic pricing (claude-api skill, cached 2026-11-03), `usage.input_tokens` is the uncached part only. Cache reads are about 0.1x (Sonnet 5.5 $0.10/M against $2.00/M input; Opus 5.5 and Fable 5.2 $0.20/M). 5-minute cache writes are about 1.25x.
- Effect on the published numbers (each model has 55 reads of 858 tokens in replay):

| Model | Reported | Approx. correct | Overstated by |
|---|---|---|---|
| sonnet-5-5 | $0.3354 | ~$0.246 | ~36% |
| opus-5-5 | $0.8217 | ~$0.643 | ~22% |
| fable-5-2 | $1.7502 | ~$1.382 | ~21% |
| haiku-5-5 | $0.0231 | ~$0.019 | ~18% |

- The spend cap is safe (it overstates, so it errs on the safe side). But `cost_per_po_usd`, the model cost comparison and the "98.2% cache hit" story are all wrong, and per `docs/design/README.md` these numbers go into the UI and the write-up.
- Fix: add `cache_read` and `cache_write` prices per model in `config/project.json` (or multipliers) and price the three token buckets separately. Recompute the replay `cost_usd` from the stored token counts (offline). Add a unit test that checks the price of one call with a cache hit.

## Should

### S1. The OOO cost gate drops real updates that contain an OOO phrase
`service.py:29-42` does a substring match on subject + body for `out of the office`, `automatic reply`, and similar. Example: "I'll be out of the office Friday; FAT moved to 12 Jun" is skipped with 0 tokens and routed to `do_nothing`, a silent missed critical slip. The eval set only has pure auto-replies, so the eval cannot catch this. Gate on the subject prefix, `sender` (noreply), or auto-reply headers, and/or require a short body with no PO-status keywords. Add an adversarial eval case.

### S2. Quote check accepts quotes taken from quoted older replies and other-PO lines
`verify_quote` is a plain `quote in email_body`. The eval set deliberately contains `>` quoted threads ("Hearing rumours of a 10-day delay ...") and multi-PO traps. A quote lifted from the stale or other-PO line passes as "verified" and backs a wrong routing. Very short quotes (for example `"delay"`) also pass. Suggested deterministic hardening: match against the body with `>` lines removed, require a minimum length (for example >= 20 characters), and optionally require the quote's sentence to mention the target PO number. Keep the gate fail-safe (unverified goes to `manual_review`), as it is now.

### S3. The extract prompt is tuned to the eval set's exact wording, so "held-out" is overstated
`extract_v1.md` rules 1, 2 and the vague examples quote the generator's own phrases: "NorthStar engineering" / "sitting with" (hidden-slip template), "NorthStar civil review" (nudge template), "late next month" / "end of Q2" / "a few weeks" (vague template). `_REGEX_ESCALATE_RE` / `_REGEX_VAGUE_RE` are tuned the same way (`porosity`, `sitting with`). The 100% scores for sonnet, opus and fable partly measure template matching. Either write the prompt rules generically and re-run, or add a paraphrased held-out split generated from different templates. At minimum, state the limitation next to the numbers.

### S4. The draft is never checked against the code-computed numbers
`draft_message` (`service.py:207-214`) accepts any `body`. Nothing checks that it contains the recomputed arrival date, contains no other date, or quotes the verified evidence. Per "Numbers -> code", add a deterministic post-check: the body must contain `projected_arrival_date` in some format and no other ISO or explicit date. On failure, fall back to a template or flag it in the review queue.

### S5. `draft_message` has no failure handling
A parse error or provider error in the draft (`service.py:194-207`) raises, and that aborts `populate_demo_replay` and any API path. A truncated draft (`stop_reason == "max_tokens"`) is accepted silently. Mirror the extraction pattern: log it, return `None` with a reason, and keep the PO in the queue without a draft.

### S6. The eval test passes without running if the replay cache is missing
`tests/test_evaluation.py:9-11` returns early (counts as PASS) when `model-output/claude-sonnet-5-5__extract.json` is missing. `model-output/` is currently untracked (`??`). Commit the cache and turn the early return into a failure (or `pytest.fail`), so the gate cannot pass on an empty cache. `make eval` would still fail loudly with a `KeyError`, which is good.

## FYI

- **F1. Spend-cap estimate.** `call_with_replay_and_cap` estimates 800 input tokens (`providers.py:279`). Actual input is about 1,184 including cache tokens, but the 2,048 `max_tokens` output term dominates, so the estimate errs high. That is fine.
- **F2. Paid result lost on cap overrun.** When `SpendCap.record` raises after an overrun, the paid result is not written to the replay store (`put` comes after `record`). Consider writing to the store first, then raising.
- **F3. Retries stack.** Tenacity (3 attempts) sits on top of the Anthropic SDK's default `max_retries=2`, so one call can make up to 9 HTTP attempts. 5xx/529 errors are only retried by the SDK. Set `max_retries=0` on the client, or drop tenacity.
- **F4. Model's PO ID is overwritten.** `parsed["po_id"] = po.po_id` (`service.py:110`) replaces the PO the model actually extracted. A mismatch is a useful multi-PO confusion signal. Log it, or route it to `manual_review`.
- **F5. Year rollover.** Prompt rule 4 assumes the reference year, so a date like "05 Jan" in a December email lands in the wrong year. That is fine for this dataset, but the risk is real for production.
- **F6. Baseline quote rate is fake.** The rules baselines report `quote_match_rate` 100% by construction. Show N/A in the table and UI.
- **F7. Bucket count differs from SPEC.** SPEC lists 5 buckets, while the eval set has 6 (`ooo_noise` added). SPEC also names a `revised_date` field, while the schema uses `claimed_delivery_date` and `step_expected_done_date`. Align SPEC.
- **F8. Dead branch.** `eval_generator.py`: `"sent_date": "Automatic reply: Out of Office" if False else ...` can never take its first value. Remove it.
- **F9. Runner imported twice.** `python -m northstar.evaluation.runner` prints a runpy `RuntimeWarning` because `evaluation/__init__.py` imports `runner`. It is harmless. A `northstar.evaluation.__main__` would avoid it.
- **F10. Haiku failures are expected.** EM-E031 and EM-E034 (quote capitalization "rev-C" vs "Rev-C") route to `manual_review`, so the gate works as designed. EM-E046 (no `step_expected_done_date` returned, routed to `escalate` instead of `nudge_internal`) is engine behavior from Slice 2, not this slice.
- **F11. Metrics and gate logic checked, no issues.** Checked: critical recall (escalate only), false-alarm pool (`on_track + late_with_float`, matches SPEC), quote rate denominator (non-noise emails), p95 nearest-rank index, cost per PO, and the gate running on `default_model`. The truncation path (`max_tokens`) correctly routes to `manual_review`, and the test covers it.
- **F12. Pricing table is correct.** `config/project.json` prices (haiku 0.10/0.50, sonnet 2/10, opus 4/20, fable 8/40) match the official table. Cache hits really happen: the replay shows 858 cache-read tokens on 55/56 calls per model.
