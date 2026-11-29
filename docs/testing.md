# Testing

Tests give confidence when changing code at low maintenance cost. Coverage count is not a goal.

- **Name the risk first:** Every test reduces a specific risk (cleaner bug, date math slip, fabricated quote, routing flip). Drop tests that cannot catch a plausible defect.
- **Independent expectations:** Derive expected values from domain rules or worked examples, never by reusing the logic under test.
- **Behavior over structure:** Test public interfaces and contracts so safe refactors stay green.
- **Deterministic and isolated:** Pass `today: date` explicitly. No wall-clock time, live APIs, or shared mutable state. Tests pass in any order.
- **Never weaken a failing test silently:** Understand what it signals before changing it.
