# NorthStar AI Engineer Case Brief

Committed summary so worktrees, checker agents, and CI can read the brief without gitignored files.

## Context

- **Company:** NorthStar Infrastructure Group (fictional, ~50,000 staff across North America, Europe, Middle East, APAC). Fragmented systems from acquisitions, regional workarounds, strict compliance, and skepticism toward AI hype.
- **Selected cluster:** `PRO · Procurement` (`scheduling`, `planning`, `forecasting`).
- **Selected workflow:** Procurement Expediting Agent. Reads messy vendor emails, extracts step status and blocker owner with verbatim quotes, recomputes 4-step delivery dates (`Drawing Approval -> Manufacture -> Inspection -> Shipping`) and schedule float in code, drafts follow-ups or escalations for human approval, and updates state on vendor replies.
- **Banned workflows (do not build):** invoice processing, CV screening, contract review, ticket routing, knowledge chatbots, lead qualification.
- **Hard rule:** No 6-month data engineering prerequisite. Mocked data is expected, but must expose the hard parts of the problem.

## The 5 tasks

1. **Prototype:** Working end-to-end workflow + hosted access. Define user, current pain, future workflow, and why users trust it.
2. **Technical design review:** Architecture, models, tooling, build-vs-buy trade-offs, evaluation strategy, measured quality, and real failure cases observed.
3. **Production readiness:** Fragmented data access, identity/permissions, multiple languages/jurisdictions, cost at scale, on-call, and skeptical users. Give an honest effort estimate ("two quarters and these three things").
4. **Executive summary + demo video:** Standalone 5-minute exec summary (value, ROI, risks, costs, rollout) + 5 to 10 min end-to-end demo video.
5. **Assumptions & kill test:** Top 3 assumptions (why it matters, how to validate, impact if false) + 3 kill metrics with windows and thresholds.

Live session: ~30 min presentation/demo + ~30 min technical and business Q&A.
