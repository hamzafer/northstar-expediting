# NorthStar Expediting Agent

A procurement expediting assistant for NorthStar. It brings purchase orders, project schedules and supplier email updates together, finds the orders that will land late (even when the ERP still says "on time"), and drafts a message for each one. A person approves, edits or dismisses every draft; nothing is sent without them.

- **Live app:** https://northstar-expediting.vercel.app
- **Submission (start here):** https://claude.ai/artifact/CtQxVRpjDcrEQGssVCSLsh (executive summary, stop rules and assumptions, design review)
- **99-second story:** https://claude.ai/artifact/JXv7GDP8irxzLHftbW3WCE
- **Demo video (7:42):** https://youtu.be/nGlUxafN8sE
- **PDF copies:** `docs/submission/` (start with `00-start-here.pdf`)

## Key result

On a held-out set of 100 supplier emails, the assistant caught 43 of 44 late orders. The best rule without AI caught 12. It costs about $0.004 per email.

## How to run

Needs [uv](https://docs.astral.sh/uv/). No API key needed: AI answers are replayed from `model-output/`.

- `make setup`: install dependencies
- `make serve`: run the app locally at http://127.0.0.1:8000
- `make verify`: format check, lint, type check, unit tests and the eval gate (offline)
- `make e2e`: browser end-to-end tests (needs Chrome; `BASE_URL=https://... make e2e` runs them against a deployment)

## Repo map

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

## Data note

All data is mocked. NorthStar, its projects, suppliers, orders and emails are fictional. There is no real mailbox or ERP connection; everything is read from files.
