# Workflow

One coding thread (**Neon** as CTO + builder) builds in small, verifiable slices. One shared command (`make verify`) proves every slice locally and in CI.

```mermaid
flowchart LR
  S[1 Spec] --> B[2 Build + TDD] --> V[3 make verify] --> R[4 Correctness Review] --> G[5 Final Gate]
```

## Review Loop (2 Reviewers, Correctness Only)

1. **Per slice:** Run `make verify`, then a correctness-only review (explicitly skip style) via `delegate_task` using **Claude Opus 5.5** (`claudeAgent`) + a lightweight **Codex (`gpt-6-luna`)** pass.
2. **Once before submission:** Run **`hiring-cto`** (`claude-opus-5-5` via `delegate_task`) cold against `BRIEF.md`, the live/replay prototype, evals, and kill test.

## Rules

- **Prove what code can prove:** `make verify` enforces formatting, lint, types, unit/contract/sensitivity tests, quote-in-email verification, and the offline replay eval gate.
- **Read-only reviewers:** Reviewers report `must-fix`, `should`, or `fyi` to `.local/reports/`; only the builder edits code. Max 3 fix rounds per slice.
- **No silent ADR/spec drift:** Decisions live in `SPEC.md` and `GLOSSARY.md`. Flag conflicts explicitly.
- **Commits flow when `make verify` and review are green.** Feature freeze before Mon 08:00 so Hamza can review every diff and defend it cold in Q&A.
