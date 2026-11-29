# Final review: hiring CTO read of the prototype

**Reviewer role:** NorthStar hiring CTO (`.claude/agents/hiring-cto.md`), checked against `BRIEF.md`.
**Date:** 2026-11-29
**Scope:** Prototype only (Task 1 and the evidence behind Tasks 2 and 5). README, design doc and exec summary are deferred to Hamza on purpose, so they are not flagged.
**Tree reviewed:** `main` at `76b483b` plus the uncommitted slice 5 work (`src/northstar/api/`, `api/`, `vercel.json`, `tests/test_api.py`).

## Verdict: GO (one must-fix before the demo video)

The core idea holds up. The LLM reads, the code does the math, and a human decides. You can see each of those steps in the code, not just in a diagram. One bug sits on the main demo path (Round 2) and has to be fixed before recording. Everything else is material for Q&A prep.

---

## 1. `make verify`

| Check | Result |
|---|---|
| ruff format / lint | clean (31 files) |
| pyright | 0 errors |
| pytest | 32 passed in 1.14 s |
| offline replay eval gate | **PASS** |

The replay eval matches `runs/latest.json` (`20261129-102226`):

| Model | Action acc | Critical recall | False alarm | Quote OK | Cost (60 emails) |
|---|---|---|---|---|---|
| rules_baseline (ERP dates) | 46.7% | 41.7% | 25.0% | n/a | $0 |
| rules_baseline_regex | 58.3% | 79.2% | 83.3% | n/a | $0 |
| Haiku 5.5 | 95.0% | 91.7% | 4.2% | 96.4% | $0.019 |
| **Sonnet 5.5 (default)** | 100% | 100% | 0% | 100% | $0.251 |
| Opus 5.5 | 100% | 100% | 0% | 100% | $0.653 |
| Fable 5.2 | 100% | 100% | 0% | 100% | $1.412 |

`fyi`: `make eval` prints a `RuntimeWarning: 'northstar.evaluation.runner' found in sys.modules`. It is harmless, but it shows up on screen in a demo. Lazy-import the runner in `evaluation/__init__.py` to silence it.

---

## 2. End-to-end trace: PO-4471 (offline replay)

I drove `load_workspace()` directly with in-memory telemetry and no decisions log, so no repo files were written.

**Ingest.** `raw_pos.json` has PO-4471 twice. The cleaner drops the second row and logs it (`duplicate`, "first occurrence kept"). 32 rows accepted, 2 dropped.

**PO facts.** EU, switchgear, ERP promised 2026-06-07, need-by 2026-06-10, activity float 0. Steps: drawings 12, manufacture 18, inspection 3, shipping 4. Reference today: 2026-05-15.

**Raw email (EM-D001, 13 May):**
> Hi team, all on track for delivery 7 Jun. Drawings are still waiting on your comments, we start fabrication once approved.

**Extraction (Sonnet, replay):** `drawing_approval`, `step_blocked=true`, `blocker_owner=northstar_internal`, claimed 2026-06-07, confidence 0.93.
**Verbatim quote:** "Drawings are still waiting on your comments, we start fabrication once approved." `quote_verified=true` (exact substring).

**Domino math (code, `schedule/engine.py:_project_arrival`):**
- Blocked step with no completion date, so the vendor's "on track 7 Jun" is ignored. Good.
- 2026-05-15 + (12 + 18 + 3 + 4 = 37 days) = **2026-06-21**.
- 2026-06-10 minus 2026-06-21 + 0 float = **-11 days**.
- Rule 1: negative float always escalates, even when the blocker is internal, so the action is `escalate` to `project_manager`.
- The ERP rules baseline said `do_nothing` for this PO. That contrast makes a strong demo moment.

**Draft (LLM, after code chose the action):** "ESCALATION: PO-4471 Switchgear Panels Projected 11 Days Late – Drawing Comments Needed from NorthStar". It quotes the verbatim line and uses the code's numbers (2026-06-21, -11 days). It invents no dates.

**Human approval:** `record_decision("PO-4471", "approved_as_is")` works. A second decision is rejected ("in state 'decided'"). The audit trail records the AI, Code and Human actors in order.

**Round 2 (run checks, 16 May), EM-D002:**
> Thanks for sending the electrical comments today. We locked an expedited fabrication slot and air-freight option; revised arrival is 9 Jun.

Extraction: `manufacture`, not blocked, claimed 2026-06-09, quote "revised arrival is 9 Jun", confidence **0.75**. Code: 2026-06-09 vs 2026-06-10, so float **+1** and the action is `do_nothing`. Lifecycle is `round2_updated` and `decision_history` is kept. The loop closes.

The trace works and is easy to explain. The issues it surfaced are below.

---

## 3. Findings

### must-fix

**M1. In Round 2, an order that gets worse lands in "Needs you" but cannot be decided. Every button click returns a 400.**
- Repro: `load_workspace(); run_next_day()`. PO-4502 is then `escalate`, float -5, with a new split-shipment escalation draft, `decision=None`, `lifecycle_state="round2_updated"`. `record_decision("PO-4502", "approved_as_is")` raises `ValueError: ... in state 'round2_updated' and cannot accept a new decision`.
- `review/store.py:259` sets every Round 2 order to `round2_updated`, and `record_decision` (`store.py:350`) accepts only `queued`. The UI (`api/ui.py:~370`) enables Approve, Edit and Reject whenever `sel.decision` is null, so the buttons look live.
- Why it matters: "Run checks now" is the main path of the demo video. The 5 to 10 minute recording would hit an error toast on the one order that shows the agent still matters after Round 2.
- `docs/reviews/slice5-opus.md` M1 already flags this, and it is still open in the working tree. Fix: if Round 2 still yields a non-`do_nothing` action, set it back to `queued`. Keep `round2_updated` for orders that resolved. Add one test for the PO-4502 path.

### should

**S1. The eval set and the prompt come from the same hand, and the eval is built from templates. "100%" will be the first thing I attack.**
- `ingestion/eval_generator.py` builds the 14 `hidden_step_slip` emails from one internal-hold template plus 4 supplier templates (`_build_hidden_slip_email`), with variable values swapped in. The other buckets work the same way.
- `prompts/extract_v1.md` rule 1 names the generator's exact phrases: "waiting on your comments", "NorthStar engineering", "NorthStar civil review". So the test answers sit in the instructions.
- n = 56 LLM calls. 4 of the 60 "emails" are OOO auto-replies skipped by a string match, and they count as correct in the accuracy number.
- What to do: present the numbers as "passes our synthetic regression suite". Say that Haiku's 3 misses are the real signal. Ideally add 10 to 15 emails someone else wrote (a friend, a different model, or rephrased by hand) with no prompt tuning, and report that number next to it. Even 80% on a blind set is worth more than 100% on your own.

**S2. The eval scores only the final action. It never scores the extracted fields.**
- `GroundTruthRecord` has `expected_step` and `expected_blocker_owner`, but `evaluation/runner.py` never reads them. An extraction with the wrong step and wrong owner still counts as correct if routing lands on the same action. This hides the errors that would show in production.
- What to do: add step accuracy and owner accuracy columns. It is cheap and it makes the eval story more honest.

**S3. Round 2 trusts the vendor's date with no downstream floor and no check on confidence.**
- On the unblocked path (`engine.py`, the `claimed_delivery_date ... exact` branch), the claimed date is used as-is unless `step_expected_done_date` is set. For PO-4471: manufacture has not started (comments went out 16 May), and the standard durations give 16 May + 18 + 3 + 4 = 10 Jun. The vendor says 9 Jun "expedited + air freight". That is plausible, but the system marks it `do_nothing` at confidence 0.75 with no note for the human.
- Round 1 was built to catch exactly this ("all on track for 7 Jun"). In Round 2, the same kind of optimistic claim gets through because the email doesn't say the word "blocked".
- `confidence` is validated in `schemas.py:80` and used nowhere else. Either use it (for example, below 0.8 or a claim tighter than the standard floor means flag for human) or drop it, and be ready to say which.
- What to do: apply the same `today + remaining_including_current` floor as the blocked branch. When the claim beats the floor, add a trace line ("vendor claim beats standard durations by N days, compressed schedule asserted") and keep it in "Needs you" rather than closing it.

**S4. "Approve & send" sends nothing, and the Round 2 reply comes whatever the human decides.**
- I rejected PO-4471's escalation in a fresh workspace and ran Round 2. EM-D002 ("Thanks for sending the electrical comments") still arrived and closed the order. The escalation went to the PM, not the vendor, so the vendor reply is pre-scripted and not caused by the decision.
- That is fine for a prototype, but the button label and the demo story suggest causality. A CTO will ask "what does approval actually change?"
- What to do: rename the button to "Approve" (or "Approve (queued to outbox)"), or write approved drafts to an outbox file. In the video, say clearly that Round 2 replies are scripted fixtures.

**S5. The quote check proves the text exists. It does not prove the extraction.**
- `verify_quote` is a plain `in` substring check (`extraction/service.py:47`). It has no minimum length and no link to which field the quote supports. In Round 2, "revised arrival is 9 Jun" verifies the date, but says nothing about `step=manufacture` or `blocker=none`. A quote like "the" would pass.
- What to do: add a minimum length (for example, 15 characters or 3 words). In Q&A, call it "anti-hallucination for evidence, not proof of correctness". The human plus the highlighted quote is the real check.

**S6. Hosted state lives in memory per instance (Vercel).**
- `create_app()` builds one `ReviewWorkspace` at import time. On Vercel Fluid Compute, requests can hit different instances, so a decision on one instance may not show on the next refresh, and a cold start resets everything. The slice 5 Opus review raises this too.
- What to do: for the hosted demo, either pin to a single instance or make clear it is a "per-session demo sandbox". The evaluators will click around the hosted link.

### fyi

- **F1. Re-adding the full blocked-step duration is conservative.** PO-4471's drawing step started 1 May. The engine adds all 12 days from 15 May, not the remaining days. That is a defensible worst case ("we don't know when comments return"), but say so out loud, because a planner will spot it.
- **F2. The reviewer is hardcoded as `"Mara K."`** (`store.py:334`). That's fine for the persona. In Q&A, mention it as the identity gap (Task 3: SSO, per-region permissions).
- **F3. `escalation_float_days` is 0 in every region**, so the per-region config is in place but has no effect. `chase_quiet_days` does differ (ME = 10). Be ready to give one example of why a region would set it differently.
- **F4. The journal says the Codex reviewer was `gpt-6-luna`.** The model is `gpt-5.6-luna`. Fix the name before anyone reads the journal.
- **F5. Cost claims are sound.** Pricing includes the cache multipliers, there is a $50 SpendCap that cannot be swallowed by error handling, and the 98.2% cache-hit rate is measured. Sonnet at about $0.0045 per email makes a strong per-PO cost line for the exec summary.
- **F6. Slice 5 (API, UI, Vercel) is uncommitted.** Commit it after M1 so the hosted build matches a SHA.

---

## 4. What impresses me

1. **The LLM never does arithmetic or decides routing.** Extraction outputs facts. `recompute_schedule` does the date math and routing. Drafting runs only after the code has picked the action and recipient. The math trace is readable English. That is the right answer to "why should a planner trust this?"
2. **The PO-4471 contrast.** The ERP baseline says `do_nothing`. The vendor says "all on track". The system says -11 days, escalate, and the blocker is *us*. That is a real expediting insight, not a toy.
3. **Honest baselines, including one that hurts.** A regex baseline with 79% recall but 83% false alarms shows why keywords alone fail. It's a much better argument than comparing against nothing.
4. **Failure handling is designed in, not bolted on.** A missing quote goes to `manual_review`. Truncation is detected and logged (the journal's `max_tokens=512` bug story is great for Q&A). The spend cap propagates. Replay keys hash both prompts.
5. **A 4-model benchmark with cost and latency, plus a deliberate default.** Sonnet over Opus or Fable on cost, with Haiku's specific failures named (2 quote failures, 1 misroute). That is a real build-vs-buy and model-choice argument.
6. **Process discipline.** Each slice had two reviewers (Opus + Codex), a journal entry per slice, a strict gate in `make verify`, and fully offline replay so the demo needs no API key.

## 5. What I would grill Hamza on (30-min Q&A)

1. **"Your eval is 100%. Who wrote the emails, and who wrote the prompt?"** (S1). Have the blind-set number ready, or say plainly that it is a regression suite.
2. **"Show me where `confidence` is used."** (S3). It isn't used today. Have a one-line answer and a plan.
3. **"Round 2: the vendor says 9 Jun. Manufacturing hasn't started. Why did you close it?"** (S3). Walk the 18 + 3 + 4 math live.
4. **"What does Approve actually do?"** (S4). Outbox, Outlook or Teams send, and who owns sending in production.
5. **"A quote of 'the' passes your verifier. Is that anti-hallucination?"** (S5)
6. **"Field-level accuracy? How often is the blocker owner wrong?"** (S2). The data exists, so have the number.
7. **"Real vendor email is in 6 languages, has PDFs attached, and long threads. What breaks first?"** Multi-language (Task 3), attachments (drawing revision PDFs), and threads where several POs share one email (handled in the prompt, but how well?).
8. **"How do you get the step durations?"** They come from `step_durations` per PO in the mock. In reality they live in P6/Primavera or vendor schedules, or nowhere. This is the data-access question from Task 3 and the likely #1 kill assumption.
9. **"Two quarters: what are the three things?"** Have them ready: (a) mailbox and ERP connectors with identity (Graph API, SSO, per-project ACLs), (b) a labeled blind set from 2 to 3 real expediters plus a shadow-mode pilot, (c) sending and integration with the outbox, Teams, and audit retention for compliance.
10. **"What kills this project?"** Tie it to the measured metrics: critical-slip recall on real emails below the 0.85 gate for 4 weeks, reviewer reject rate on drafts above X% (the reject reasons already exist, so that's a great hook), and expediter time saved below Y minutes per PO in the pilot.
