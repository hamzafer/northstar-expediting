# Slice 1 review (Claude Opus 5.5): correctness, invariants, data realism, spec alignment

Date: 2026-11-29. Read-only review. Scope: `config/project.json`, `src/northstar/config.py`, `src/northstar/schemas.py`, `src/northstar/ingestion/{cleaner,generator}.py`, `tests/test_ingestion.py`, `data/demo/`, `data/eval/`. Style and formatting were skipped.

## Verdict: GO, with 3 must-fix items

The foundation is sound. `make verify` passes, the generators are deterministic, and the committed data matches the generators byte for byte. The demo and eval PO sets do not overlap, and the hero PO-4471 numbers can be made to match the design (−11 days, arrival 21 Jun). The 3 must-fix items are cheap. They block the eval and spend numbers from being trusted, not the slice's structure.

## What I checked

- `make verify`: **pass** (ruff format, ruff check, pyright 0 errors, pytest 7 passed; eval gate skipped because `runner.py` is not built yet).
- I regenerated `data/demo` and `data/eval` in a temp dir and diffed them against the committed files: **all 5 files identical**.
- I ran `clean_pos` on both datasets. Demo: 34 raw rows, 32 accepted (62 normalized, 4 fallback, 2 duplicates). Eval: 62 raw rows, 60 accepted (136 normalized, 3 fallback, 2 duplicates). All regional dates parsed to the intended ISO values. No email points at a PO that doesn't exist.
- For each of the 60 ground-truth labels I recomputed the ERP float, the days since last contact and the step from the email text, independently of the code.
- I checked the hero PO-4471 against `docs/design/Main.dc.html`. The ERP float is +3 and the design shows −11 days with arrival 21 Jun. That matches if drawing approval restarts at `today` and takes the full 12 days.
- I checked `pricing_per_1m_tokens` against the current Anthropic model table (claude-api skill, cached 2026-11-03).

---

## must-fix

### M1. Wrong step labels in the held-out answer key (5 of 60 records)
`generator.py:494` and `:570` hard-code `expected_step="manufacture"` for every `openly_late` and `vague_date` record. One template in each bucket is about shipping:
- `openly_late` template 3, "shipping will slip and site delivery moves to…": EM-E017, EM-E020, EM-E023.
- `vague_date` template 3, "Still lining up carrier space…": EM-E051, EM-E054.

A correct extractor gets marked wrong on these, and the Accuracy screen would publish bad numbers. **Fix:** store the step per template, as `hidden_templates` already does with its `(step, owner, text)` tuples.

### M2. `estimate_cost_usd` returns $0 for an unknown model (`config.py:59-62`)
If a model id is missing from `pricing_per_1m_tokens` (a typo, a new model, or a fallback model the API routes to), the cost is 0.0. `SpendCap.check_before_call(0.0)` then always passes. That opens a hole in the hard $50 cap, which AGENTS.md treats as a hard rule. **Fix:** raise on unknown models, or validate at config load that every `benchmark_models` and `default_model` id has a pricing entry.

### M3. Model prices in `config/project.json` are out of date
| Model | Config (in/out per 1M) | Current |
|---|---|---|
| claude-haiku-5-5 | 1.0 / 5.0 | **0.10 / 0.50** (≤100K-token prompts; 0.50 / 2.50 above) |
| claude-sonnet-5-5 | 3.0 / 15.0 | **2.00 / 10.00** |
| claude-opus-5-5 | 15.0 / 75.0 | **4.00 / 20.00** |
| claude-fable-5-2 | 15.0 / 75.0 | **8.00 / 40.00** |

Overstating cost keeps the cap on the safe side. But SPEC shows cost/PO on Health and puts cost on the exec summary, and both would be 2 to 10 times too high. **Fix:** update the values and add a `# source + date` note in the docs. Recheck them before the Slice 3 benchmark run.

---

## should

### Cleaner (`cleaner.py`)
- **S1. A missing or unparseable `last_contact_date` defaults to `reference_today` (`:150-161`).** This fails open. A PO with no contact data looks like it was "contacted today", so the quiet-vendor `chase_vendor` rule can never fire. The audit also logs `original_value=None` even when a garbage string was there. Prefer a value that stays visible as unknown (for example, treat the PO as overdue for a chase) and log the raw value.
- **S2. An unknown `equipment_type` silently uses the switchgear durations, and the audit text is wrong (`:296-308`).** The detail says "used crane baseline" while it actually used switchgear. A missing `equipment_type` also defaults to `"switchgear"` with no audit entry (`:163`). Log the real fallback key as its own issue.
- **S3. `activity_float_days` has no boundary check (`:184`).** A missing value becomes 0 with no audit entry. A non-integer such as `"3.5"`, `"n/a"` or `""` raises `ValueError` and crashes the whole batch instead of dropping one row. Float drives `remaining_float_days`, so it needs to be audited the same way dates are.
- **S4. Rows are de-duplicated before they are validated (`:79-92`).** If the first copy of a PO is later dropped (bad region or date), the next valid copy is still dropped as a "duplicate", and the PO is lost. Duplicates that conflict (same id, different dates) are also not detected. Only mark an id as seen after the row is accepted, and flag rows whose contents differ.
- **S5. A date in the "wrong" regional format is silently accepted (`:259-262`).** In an NA row, `25/06/2026` parses as day-month-year, and the audit says "Normalized MDY…". The EU row `06/20/2026` parses as month-day-year. This is probably the right outcome when the day is over 12, but the audit should say so ("cross-format fallback") so a human can see the source system is inconsistent. An unparseable `plan_start_date` is also derived silently with no audit entry (`:169-176`).

### Schemas (`schemas.py`): illegal states that can still be built
- **S6.** `ChaseVendorOutcome.draft.action` can be `"escalate"`, and the same goes for the other outcome kinds. Narrow each outcome's `draft` to a `DraftMessage` subtype whose `action` is a `Literal` matching that outcome's kind.
- **S7.** `HumanDecision` allows `decision="rejected"` with `reject_reason=None`, and `"edited"` with `edited_body=None`. SPEC requires "rejected with reason code + field diff". Make it a discriminated union on `decision`.
- **S8.** `EmailExtraction` allows `date_precision="exact"` with both date fields `None`. Add a model validator, or use a union keyed on precision.
- **S9. SPEC field name mismatch.** SPEC seam 2 names the field `revised_date`. The schema has `claimed_delivery_date` plus `step_expected_done_date`. The schema's split is better because the domino math needs the step date. Update SPEC rather than leaving the conflict unmentioned (AGENTS.md: "flag spec conflicts explicitly").

### Eval data realism (`generator.py`, `data/eval/`)
- **S10. The precedence between a vague date and negative float is undocumented, and the labels depend on it.** `vague_date` is labeled `chase_vendor` / not critical. But "toward the end of Q2" means 30 Jun, and the need-by for EM-E050 is about 17 Jun with float 2. "Sometime late next month" means late June, against need-by dates of 16 to 25 Jun. An expediter who resolves these phrases would see a likely slip. The Slice 2 rule "`remaining_float_days < 0` always escalates" only holds if vague dates produce no projected date. Hamza needs to decide this, then write it into SPEC/GLOSSARY. Either relabel these records as critical or make the vague phrases clearly fall inside the float.
- **S11. Every bucket can be predicted from ERP fields alone.** The ERP float is a constant per bucket: on_track +7, openly_late −5, hidden +3, late_with_float +11 or +17, vague +4, ooo +10. Days since last contact are always 1 to 4, below the 7-day threshold, so the quiet-vendor path is never exercised. Any rule tuned on this data would get a perfect score without reading a single email. Vary float and need-by within each bucket, and add some quiet-vendor cases.
- **S12. Template repetition makes the eval look bigger than it is.** The 14 hidden-slip emails come from 5 templates, on_track from 3, openly_late from 3 and vague from 3. Every email starts with the PO id, every email has a `po_id` set, there are no multi-PO emails and everything is English. The effective sample is about 17 distinct texts, not 60. Report it that way, or add paraphrases. The brief also asks about multiple languages, so one or two non-English emails would help.
- **S13. The answer key has no expected numbers.** `GroundTruthRecord` has no expected `projected_arrival_date`, `remaining_float_days` or `date_precision`, so the eval cannot catch a domino-math bug if the bucket action still comes out right. Add these fields, derived from the generator's own construction.
- **S14. Several templates leave the step-date meaning ambiguous.** "Windings stuck until X *before assembly can start*" and "customs held until 25 May *before we can begin assembly*" (hero PO-4560) mean manufacture starts at X. The generator assumes manufacture is done at X (`remaining_after(..., include_current=False)`). The action is still escalate either way, but the implied float differs by the whole manufacture duration (18 to 28 days). Pick one meaning and match the wording to it. This matters as soon as S13 adds expected numbers.

### Demo data realism (`data/demo/`)
- **S15. Generated "on track" POs contradict their own schedule.** 20 of the 26 generated POs get the email "Drawings approved, manufacturing complete, FAT booked". But `plan_start_date` (derived as promised minus total duration) falls *after* today for several of them: PO-4610 starts 23 May, PO-4631 12 Jun, PO-4655 7 Jun, PO-4679 13 Jun. Shipping is 4 to 10 days, yet delivery is 4 to 7 weeks out. A domino engine reading `current_step=shipping` would project arrival weeks early. The routing stays the same, but the All orders / timeline UI would show nonsense. Write emails that match the derived step (by position on the plan), or set `plan_start_date` explicitly.

### Tests (`tests/test_ingestion.py`)
- **S16. Missing tests for the main risks:**
  - (a) A drift guard: committed `data/` equals regenerated output. It passes today, but nothing enforces it.
  - (b) An independent consistency check of the answer key. For each bucket, rebuild the expected action from the PO fields and the email date using the GLOSSARY formula. This test would have caught M1.
  - (c) Audit-report contents for each field (S1 to S5 cases).
  - (d) The cross-format date fallback (S5).

  Testing docs ask for expectations derived from the domain rules. The current tests mostly check counts.

---

## fyi

- **F1.** `clean_pos` takes "today" from `config.reference_today` instead of a `today: date` argument. It never reads the system clock, so the replay determinism rule holds. The AGENTS.md rule ("pass `today: date` in") is stricter, though. Consider adding the argument for consistency with `recompute_schedule`.
- **F2.** The demo docstring says "50 emails" but the generator produces 44 (36 Round 1, 8 Round 2, 4 of them OOO). The plan says "~50", so this is fine. Fix the docstring.
- **F3.** Every OOO and read-receipt email uses the subject "Automatic reply: Out of Office" and a `noreply@` sender, so the cost gate could pass on the subject line alone. Use a realistic read-receipt subject, or an OOO email from a real vendor address.
- **F4.** The customs template says "Rotterdam" for POs in every region (NA, ME, APAC). Minor realism point.
- **F5.** EM-E033 hits the `step_done <= today` clamp. It is still a valid slip (about −13 days), but its float no longer matches the "6..10 days past need_by" comment.
- **F6.** For the hero PO-4471 to show −11 / 21 Jun as in the design, Slice 2 needs an explicit rule: "a past-due step in progress restarts at `today` with its full duration". Put it in SPEC before Slice 2 so the engine and the design agree.
- **F7.** `ProjectConfig.regions` does not require all 4 regions, and `default_lead_times_days` does not require a `switchgear` key. The cleaner would `KeyError` on either. Validate both at load time.
- **F8.** The lifecycle states are shapes only, with no transition function. That is acceptable for Slice 1. Also, `manual_review` reaches the queue through `DraftedState` and `ManualReviewOutcome` but is not in the AGENTS.md state list. Document that path.
- **F9.** Round 2 emails are dated `reference_today + 1` (16 May). Slice 4 must advance `today` for Round 2 instead of treating them as future-dated.
- **F10.** `data/runtime/` contains files but is gitignored. Fine.
