# Testing

Tests give confidence when changing code at low maintenance cost. Coverage count is not a goal.

- **Name the risk first:** Every test reduces a specific risk (cleaner bug, date math slip, fabricated quote, routing flip). Drop tests that cannot catch a plausible defect.
- **Independent expectations:** Derive expected values from domain rules or worked examples, never by reusing the logic under test.
- **Behavior over structure:** Test public interfaces and contracts so safe refactors stay green.
- **Deterministic and isolated:** Pass `today: date` explicitly. No wall-clock time, live APIs, or shared mutable state. Tests pass in any order.
- **Never weaken a failing test silently:** Understand what it signals before changing it.

## Browser end-to-end (`make e2e`)

- Playwright drives the installed Chrome through every action on every screen: approve, edit,
  dismiss with a reason, reopen, run checks, reset, filters, step cards, deep links, phone width.
- It also fails if any screen shows code words (`do_nothing`, `blocked=`) or ISO dates, or arrives
  empty ("Loading"), and if two server instances disagree on state.
- Locally it starts the app the way Vercel runs it (`api/index.py`, two workers, shared log).
  `BASE_URL=https://<preview> make e2e` runs the same suite against a deployment.
- Not part of `make verify` (needs a browser); run it before every deploy.
