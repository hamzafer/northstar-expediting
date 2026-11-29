# How to write a PR

Write for a busy reviewer: what changed, why, what stayed the same, and how sure we are. Short by default; long evidence goes in `<details>`.

## Title

`area: Imperative outcome in sentence case`
Areas: `ingestion`, `schedule`, `extraction`, `evaluation`, `review`, `telemetry`, `api`, `ui`, `ci`, `docs`.
Example: `schedule: Recompute float after a drawing slip` (not `Changes to float logic`).

## Body (in order)

1. **Opening (1–3 sentences):** Start with the verb or problem, never "This PR". State what changed and why.
2. **What stays the same:** Name it explicitly (e.g., *"Routing thresholds, rules baseline, and answer key are unchanged."*).
3. **0–3 bullets (only if needed):** Merge order, known limits, or isolated pre-existing failures.
4. **Links (1 line):** `Stacked on #12.` / `Part of #4.`
5. **Evidence (`<details>`):** Steps to reproduce, numbers, or a short Mermaid diagram (only for branching flows).

## Evidence & tone

- **Prove both ways:** Fail before -> pass after -> fail with fix reverted. State what the proof does *not* cover.
- **Numbers over adjectives:** `Agent catches 17/20 hidden slips; rules baseline 2/20`, not "much better". Claim only what ran.
- **Need a human call?** Put it first in bold with one direct question.
- **No slop:** No "Summary / Changes / Test plan" boilerplate, no emoji lists, no "robust / seamless / comprehensive". Keep raw logs and private data out of the PR.
- **Single-purpose:** If the body needs "and also", split it into two PRs.
