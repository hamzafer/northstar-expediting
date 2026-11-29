# NorthStar Expediting Agent: fact pack (single source of truth)

All numbers below come from the repo at main e8e46b4 (runs/latest.json run 20261129-163307, data/snapshot/demo.json, SPEC.md, data/eval/README.md). Anything not here is an ASSUMPTION and must be labeled as one.

## The brief (what is asked)
- Company: NorthStar Infrastructure Group, fictional, ~50,000 staff, NA/EU/ME/APAC, fragmented systems from acquisitions, compliance-heavy, skeptical of AI hype.
- Cluster: PRO, Procurement (scheduling, planning, forecasting). Banned: invoice processing, CV screening, contract review, ticket routing, knowledge chatbots, lead qualification.
- 5 tasks: prototype; technical design review (architecture, models, tooling, build vs buy, eval, measured quality, failure cases); production readiness (data access, identity/permissions, languages/jurisdictions, cost at scale, on-call, skeptical users, "two quarters and these three things"); exec summary (5-min reader, value, ROI, risks, costs, rollout) + 5-10 min video; assumptions (top 3: why it matters, validate, impact if false) + 3 kill metrics with windows and thresholds.
- Judged on reasoning, trade-offs, realism; not polish. No 6-month data engineering prerequisite.

## The problem
- PO status is split across ERPs, project schedules and supplier email threads.
- The ERP shows a PO "on time" while an email reveals an upstream step is stuck (drawing approval, sub-supplier, inspection slot, customs). This is a "hidden step slip".
- The expediter is the glue. Slips go silent during overload or handovers.
- User: an expediter (demo persona "Mara K.") who reads supplier email to keep orders on schedule.

## What it does (one overnight run)
1. Clean messy PO rows from 4 regions (mixed date formats, region aliases, duplicates, missing step durations flagged as estimated).
2. Skip auto-replies and noise in code (0 AI cost).
3. AI reads each supplier email: current step, who is blocking, any new date, how firm the date is, and a verbatim quote. Code checks the quote really is in the email; invented quotes are rejected.
4. Code (not AI) recomputes the 4-step chain: drawing approval -> manufacture -> inspection -> shipping, the projected arrival, and spare days = (need-by - projected arrival) + schedule float.
5. Code picks the action: do nothing, chase supplier, nudge our own team, or escalate to the project manager.
6. AI drafts the message for that action only. Code fact-checks the draft (quote, dates, spare days).
7. A person approves, edits, or dismisses with a reason. Nothing is sent without a person.
8. Next day, replies update the orders (round 2).

## Hero example (demo, PO-4471)
- Switchgear panels, supplier Voltaro Electric, EU.
- ERP promised date 7 Jun, needed on site 10 Jun, schedule float 0. ERP view: on time.
- Email: "Drawings are still waiting on your comments, we start fabrication once approved."
- Code: drawing approval still open on 15 May; it and the steps after take 37 days; arrives 21 Jun, 11 days after need-by (-11 spare days). Escalate to project manager. The delay is on NorthStar's side.
- The non-AI date rule says: do nothing.

## Demo run (round 1)
- 33 orders, 39 new emails, 38 matched, 1 matched no order (held for a person), 6 noise skipped, 32 sent to AI, 32 quotes verified, 7 flagged, 6 drafts.
- Actions: 26 do nothing, 4 escalate, 2 chase supplier, 1 nudge internal. So the person looks at ~7 of 33, not 33.

## Evaluation (held-out, leak-free)
- First test set leaked: the prompt quoted its phrases, so every model scored 100%. Retired and marked inflated.
- New set: 100 emails, 105 POs, drafted by a separate isolated agent; EVERY email and label reviewed by the author (human-reviewed ground truth) that never saw the code or prompts. A test fails if prompts or keyword rules share wording with it. Independent label checker recomputes all labels.
- Buckets: on track 22, openly late 16, hidden step slip 22, late but float absorbs it 16, vague date 14, auto-reply/noise 10. Critical slips: 44.
- Writers: regional English (Norwegian, German, Italian, Gulf, Korean, Japanese, Filipino and others). Noise in English, Norwegian, German, Arabic transliteration, Dutch, French. Supplier bodies in non-English languages are NOT tested.
- Hidden slips never use the words "late" or "delay"; several say "on track".

| Approach | Right action | Slips caught (of 44) | False alarms | Cost per email | Median time |
|---|---|---|---|---|---|
| Date and float rule (no AI, ignores email) | 43% | 0 | 0% | $0 | 0 |
| Keyword rule (no AI) | 46% | 12 (27%) | 34% | $0 | 0 |
| Claude Haiku 5.5 | 90% | 41 (93%) | 0% | $0.00034 | 3.1 s |
| Claude Sonnet 5.5 (default) | 96% | 43 (98%) | 0% | $0.0043 | 2.4 s |
| Claude Opus 5.5 | 95% | 42 (95%) | 0% | $0.0108 | 4.3 s |
| Claude Fable 5.2 | 96% | 43 (98%) | 0% | $0.0256 | 5.0 s |

- Re-running all 4 models cost $4.11 total. Spend cap $50.
- Default model rule: recall first, then false alarms, then accuracy, then cost. Sonnet ties Fable on quality, costs ~6x less, so Sonnet.
- Haiku is 12x cheaper than Sonnet but misses 2 more slips of 44.
- Confidence: 95% Wilson intervals shown on the Accuracy page (n=100 is small).
- Release gate in CI: slip recall >= 85%, quote match >= 95%, false alarms <= 15%.

## Sonnet's 4 misses
1. EM-V026 / PO-7008, vague date: expected chase supplier, got do nothing. (Dangerous kind: a vague answer let through.)
2. EM-V090 / PO-7031, vague date: expected escalate, got chase supplier. (Softer action than needed.)
3. EM-V027 / PO-7016, late but float absorbs it: expected do nothing, got chase supplier. (Over-cautious; costs a polite email.)
4. EM-V089 / PO-7029, same as 3.

## Trust features in the app
- Verbatim quote, highlighted. Plain-language "how the date was worked out". Rule vs agent chips (what the non-AI rule would have done). Draft fact-check. For each order, every AI call with its input, output, tokens, time and cost. Audit trail; dismiss needs a reason.
- Health page: weekly approval rate with kill line at 50% (weeks 1-7 are labeled sample data, "Now" is live), dismiss reasons, cost per order, time per email, errors by type, per-model table. AI calls recorded with OpenTelemetry GenAI names; nothing exported yet.

## Build vs buy (as built)
- Bought: Claude models via API; Vercel hosting (Frankfurt, fra1); Upstash Redis for the shared action log.
- Built: PO cleaner, schedule/float engine and action router (pure code, testable), quote check, draft fact-check, review UI, eval set and harness.
- Choice: AI only reads text and writes drafts. Dates, float and routing are code so they are exact, testable and explainable.
- Stack: Python, FastAPI, server-rendered pages (Jinja + htmx, no front-end build), pages ~0.3 s. Offline replay of AI outputs so tests and demo run with no API key.
- Tests: 52 unit tests + eval gate (make verify), 26 browser end-to-end tests passing locally, on preview and production.

## Not built / production gaps
- No real mailbox or ERP connection (files only).
- No sign-in or roles; one demo reviewer.
- Non-English supplier emails not evaluated.
- No alerting or on-call; telemetry not exported.
- Out of scope: ERP write-back, PDF packing-list OCR, shipping-news triggers, vendor history scoring, Slack bot.

## Decisions already made with the user (for the write-up)
- Lead value: slips caught early; hours saved second.
- ROI: labeled assumptions, ranges, to validate in pilot. Inputs: 1 expediter ~150 open POs, ~2 h/day on supplier email, agent saves ~1 h/day; ~1 slip per project per quarter caught 2+ weeks earlier, avoiding ~1 week critical-path delay (cost project-specific, often six figures); run cost ~$0.004 per email, under $50/month per project.
- Rollout: 1 project, 1 region. Weeks 1-2 shadow mode (agent flags, expediter works as usual, compare). Weeks 3-8 live drafts with approval. Then go/kill.
- Kill metrics (all from the app log): late orders caught < 85% (6 live weeks pooled, weekly audited sample, same bar as CI gate); false alarms > 1 in 4 flags dismissed 'not actually late' (any 4 live weeks); drafts accepted < 50% (any 4 live weeks, plus weekly spot check). Time saved is reported from mailbox activity counts vs shadow weeks, not a kill rule (too noisy).
- Assumptions: (1) suppliers state a date, window or blocker in emails (validate: sample 200 real emails in shadow); (2) PO need-by and step durations are accurate enough to compute float (validate: compare with the planner's schedule); (3) expediters review drafts rather than rubber-stamp or ignore (validate: edit rate, approval rate, time to decision).
- Two quarters + three things: (1) data access: read-only mailbox (Microsoft Graph) + nightly PO/schedule export; (2) identity: SSO, roles per project/region, audit per policy; (3) languages: extend held-out eval to top 3 non-English supplier languages before each new region.
- More time: real connectors; vendor history/risk signals; OTel export + alerts; multilingual eval; learn from edits.
- Do NOT write a section about how it was built with AI tools.
- Voice: first person "I", plain. Pitch understandable to a non-technical reader; decisions technical but plain words. Decision format: chose / considered / why / what would change my mind.
- Live app: https://northstar-expediting.vercel.app . Video: placeholder.
