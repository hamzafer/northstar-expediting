# Workflow

Neon (Cursor in T3) acts as CTO: drives each slice, delegates `.claude/agents/` and multi-model reviews via
T3 `delegate_task`, and summarizes decisions for Hamza.

```mermaid
flowchart LR
  U[1 Understand] --> D[2 Decide] --> P[3 Plan] --> B[4 Build] --> C[5 Check] --> L[6 Learn & Submit]
  L -.-> D
```

| Step | Skill / Work | Checker (`claudeAgent`) | Multi-Model Review |
| --- | --- | --- | --- |
| 1 Understand | Read `BRIEF.md`, inspect data | `data-skeptic` | |
| 2 Decide | `/grill-with-docs` -> `GLOSSARY.md`, `docs/adr/` | `domain-expert` | **Claude Opus 5.5** per ADR |
| 3 Plan | `/to-spec`, `/to-tickets` | | |
| 4 Build | `/implement` + `/tdd` (`make check`) | | |
| 5 Check | CI + `/code-review` | `panel-judge` | **Claude Fable 5.2** (every 2–3 ADRs/slices) + **one Codex (`gpt-6.2-sol`) pass per PR** |
| 6 Learn & Submit | `/retro` + Submission Gate | `domain-expert`, `hiring-cto`, `teacher` | |

## Rules

- **Prove what code can prove:** cleaner invariants, domino date math, quote-in-email, replay, sensitivity tests. Agents spend tokens only on judgment.
- **Read-only checkers:** `.claude/agents/` write reports to `.local/reports/<YYYY-MM-DD>-<agent>-<topic>.md`, tagging findings `must-fix`, `should`, or `fyi`. Only builders edit code.
- **Async brief (`teacher`):** While Hamza is away, `teacher` condenses `.local/reports/` into one short morning brief (every `must-fix` first, max 5 bullets, 1 decision).
- **Submission Gate:** Before sending, `panel-judge` audits Tasks 2–3, `hiring-cto` audits Tasks 4–5 cold and runs offline replay, and `.local/pitch-ideas.md` / `.local/call-script.md` stay current.
- **Flow & limits:** Commits/merges flow when CI and required reviews are green. Max 3 fix rounds per change, then Hamza decides. Repeat mistakes become tests or lint rules.
