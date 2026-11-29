# AGENTS.md

> **Mantra:** I would rather do less than not understand what's going on and present it.
> Keep everything simple enough to explain out loud, like a flow. Cut anything complex that needs explaining.

NorthStar Infrastructure Group (`PRO · Procurement`): Procurement Expediting Agent.
Case brief: [BRIEF.md](BRIEF.md). Spec: [SPEC.md](SPEC.md).

## Read first

- [docs/workflow.md](docs/workflow.md) before starting work.
- [docs/testing.md](docs/testing.md) before writing or changing tests.
- [docs/pr-style.md](docs/pr-style.md) before writing a PR description.
- [docs/design/README.md](docs/design/README.md) before building UI (`Needs you`, `Activity`, `Accuracy` first; use real eval numbers, never sample numbers).
- [SPEC.md](SPEC.md) and [GLOSSARY.md](GLOSSARY.md) before changing domain logic. Flag spec conflicts explicitly; never override silently.

## Rules

- **Numbers -> code, Text -> LLM, Decisions -> code.** Dates, float, routing, quote checks (`quote in email_body`), and cost-gating are deterministic Python. Drafting runs only after code picks the action.
- **No illegal states.** Validate at boundaries with Pydantic discriminated unions; explicit PO state machine (`Ingested -> Cleaned -> Extracted -> Scheduled -> Drafted -> Queued -> Decided -> Round 2 Updated`, or `Scheduled -> Closed (NoAction)` for `do_nothing`).
- **Deterministic core.** Pass `today: date` in; never read the system clock. Same inputs + replay cache (`model-output/`) = identical output with zero API key.
- **Deep modules, tiny public surface.** Domain folders (`ingestion`, `schedule`, `extraction`, `evaluation`, `review`, `telemetry`, `api`) each expose 1–2 obvious public functions at the top (`clean_pos`, `extract_email`, `recompute_schedule`, `draft_message`, `run_eval`, `record_decision`) and hide all internal mechanics below. No god files, no pass-through wrappers.
- **Hygiene.** Never commit `_prep/`, `.local/`, secrets, or PII. No AI attribution anywhere.

## Done means

- `make verify` passes (`ruff`, `pyright`, `pytest`, offline eval gate, UI smoke).
- Evals run against the held-out answer key (Rules Baseline vs. LLM) and offline replay works end-to-end.
- Claude Opus 5.5 + Codex (`gpt-6-luna`) correctness review per slice; `hiring-cto` once before submission.
