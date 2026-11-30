# NorthStar Expediting Agent

> **The ERP says on time. The supplier's email says 11 days late.**
> An assistant that finds the late orders hiding in supplier emails, and drafts the message a person approves.

![The Needs you screen: 7 orders need you, $4.4M of equipment, PO-4471 in detail](docs/images/needs-you.jpg)

### Start here

1. **Submission page** (executive summary, stop rules, design review): [open](https://claude.ai/artifact/CtQxVRpjDcrEQGssVCSLsh)
2. **The story in 99 seconds**, plays by itself: [open](https://claude.ai/artifact/JXv7GDP8irxzLHftbW3WCE)
3. **Demo video (7:42):** [youtu.be/nGlUxafN8sE](https://youtu.be/nGlUxafN8sE)
4. **Working app:** [northstar-expediting.vercel.app](https://northstar-expediting.vercel.app)
5. **PDF copies:** [`docs/submission/`](docs/submission/) (start with [`00-start-here.pdf`](docs/submission/00-start-here.pdf))

## How it works

**AI reads the messy parts. Code does the maths. A person decides.**

```mermaid
flowchart LR
  S["Sources<br/>ERP orders, schedule,<br/>supplier emails"]:::src --> C["Clean<br/>one record per order"]:::code
  C --> R["Read<br/>facts + exact quote"]:::ai
  R --> K["Check and recalculate<br/>quote, date, spare days"]:::code
  K --> A["Pick action<br/>chase, nudge, escalate"]:::code
  A --> D["Draft<br/>from the record"]:::ai
  D --> P["Decide<br/>approve, edit, dismiss"]:::person
  classDef src fill:#ffffff,stroke:#8a7d70,stroke-dasharray:4 3,color:#2b2420
  classDef code fill:#ebe3d6,stroke:#5c5048,color:#2b2420
  classDef ai fill:#d6e6e2,stroke:#2f6f6a,color:#2b2420
  classDef person fill:#f1e6c9,stroke:#96701c,color:#2b2420
```

Each time new data arrives, it runs again. Nothing sends itself.

## Results

**43 of 44** late orders caught on 100 held-out supplier emails, built and checked by hand. The best rule without AI caught 12. About $0.004 per email.

<details>
<summary><b>Full results table</b></summary>

| Approach | Late orders caught | False alarms | Cost per email |
|---|---|---|---|
| Date rule, no AI | 0 of 44 | 0% | $0 |
| Keyword rule, no AI | 12 of 44 | 34% | $0 |
| Claude Haiku 5.5 | 41 of 44 | 0% | $0.0003 |
| **Claude Sonnet 5.5 (chosen)** | **43 of 44** | **0%** | **$0.0043** |
| Claude Opus 5.5 | 42 of 44 | 0% | $0.0108 |
| Claude Fable 5.2 | 43 of 44 | 0% | $0.0256 |

</details>

## How to run

Needs [uv](https://docs.astral.sh/uv/). No API key needed: AI answers are replayed from `model-output/`.

- `make setup`: install dependencies
- `make serve`: run the app locally at http://127.0.0.1:8000
- `make verify`: format check, lint, type check, unit tests and the eval gate (offline)
- `make e2e`: browser end-to-end tests (needs Chrome; `BASE_URL=https://... make e2e` runs them against a deployment)

## More detail

<details>
<summary><b>Key decisions</b></summary>

- **Code does every date and decision.** AI only reads text and writes drafts.
- **A person approves every message.** Nothing sends itself.
- **Sonnet by a fixed rule:** late orders caught first, cost last.
- **Held-out test set**, kept apart from the prompts. A CI gate blocks any change that catches fewer late orders.
- **Vague dates become a range**, never a guess.

</details>

<details>
<summary><b>Stack</b></summary>

- **Python 3.12**, managed with `uv`
- **FastAPI** with server-rendered **Jinja2** pages and **htmx**: no front-end build step
- **Pydantic** models for every record (orders, extracted facts, schedule, decisions)
- **Claude** through the Anthropic API: Sonnet 5.5 by default, Haiku, Opus and Fable benchmarked
- **Upstash Redis** for the shared action log (a local file when run locally)
- **Vercel** hosting in Frankfurt, for the demo only
- Quality: `ruff`, `pyright`, `pytest`, **Playwright** end-to-end tests, GitHub Actions CI

</details>

<details>
<summary><b>How the pipeline is built</b></summary>

- **Ingestion** cleans messy PO rows from 4 regions (date formats, aliases, duplicates, missing step durations) and writes a cleaning report.
- **Extraction:** the AI returns fixed fields (step, blocker, dates, exact quote); code rejects a quote that is not in the email.
- **Schedule engine:** pure code recalculates the 4 steps, the arrival date and spare days, and picks the action.
- **Drafting:** the AI writes the message from the order record; code checks the quote, dates and spare days made it in.
- **Review:** approve, edit or dismiss with a reason; every decision is an append-only event.

</details>

<details>
<summary><b>Evaluation and release gate</b></summary>

- 100-email held-out set in [`data/eval/`](data/eval/), built and checked by hand, with an independent label checker.
- A test fails if any prompt shares wording with the test set.
- CI gate: at least 85% of late orders caught, 95% of quotes verified, at most 15% false alarms.
- Run records carry the git commit, the test-set hash and the prompt files used.

</details>

<details>
<summary><b>Runs without an API key</b></summary>

- Every AI answer is saved in `model-output/`, keyed by email, call kind, model and prompt hash, and replayed offline.
- The demo is a prebuilt snapshot plus an event log, so every server shows the same state.

</details>

<details>
<summary><b>Observability</b></summary>

- Every AI call is recorded with OpenTelemetry GenAI names: model, tokens, time, cost, input and output. Nothing is exported yet.
- The Health page shows drafts accepted, dismiss reasons, cost per order, time per email and errors.

</details>

<details>
<summary><b>Repo map</b></summary>

| Path | What is there |
|---|---|
| `src/northstar/ingestion` | Cleans messy PO rows from 4 regions |
| `src/northstar/extraction` | AI reads supplier emails and drafts messages; code checks quotes |
| `src/northstar/schedule` | Pure code: step chain, arrival date, spare days, chosen action |
| `src/northstar/review` | Human decisions, round 2 replies, demo snapshot |
| `src/northstar/evaluation` | Eval runner, baselines and release gate |
| `src/northstar/api` | FastAPI app and server-rendered pages |
| `data/demo` | Demo orders and emails |
| `data/eval` | Held-out eval set (see its README) |
| `prompts/` | Prompts for reading emails and drafting messages |
| `model-output/` | Saved AI answers, so it runs without an API key |

</details>

---

All data is mocked. NorthStar and its projects, suppliers, orders and emails are fictional.
