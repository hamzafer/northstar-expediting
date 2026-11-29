# Workflow

One coding thread (Neon in T3) builds in small slices, verified by `make verify` on every change.

## Loop per slice

1. **Build with TDD:** Write contract tests at the module seam (`docs/testing.md`), then implement the smallest deep module that passes.
2. **Verify locally:** Run `make verify` (`ruff`, `pyright`, `pytest`, offline replay eval gate, UI smoke check).
3. **One correctness review:** Run one fresh **Codex (`gpt-6.2-sol`)** review via `delegate_task` checking correctness and bugs only (skip style). Fix `must-fix` items (max 3 rounds).
4. **Commit & push:** Small, single-purpose commit matching `docs/pr-style.md`.

## Before submission

- Run **`hiring-cto`** (`claudeAgent` via `delegate_task`) once against the finished repo, evals, and offline replay as a final rehearsal for the 5-minute exec read and 30-minute Q&A.
- Keep `.local/pitch-ideas.md` and `.local/call-script.md` updated as slices land.

## Rules

- Prove what code can prove (cleaner, domino math, quote-in-email, replay, sensitivity, CI eval gate). Spend review tokens only on judgment code cannot check.
- Never commit `_prep/`, `.local/`, secrets, or PII. No AI attribution anywhere.
- Repeat mistakes become a test or lint rule, not another line of prose.
