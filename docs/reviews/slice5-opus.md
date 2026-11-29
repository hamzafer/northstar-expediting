# Slice 5 review (Opus): FastAPI app, 5 UI screens, API tests, Vercel config

**Reviewer:** Claude Opus 5.5 (read-only correctness review)
**Date:** 2026-11-29
**Scope:** `src/northstar/api/app.py`, `src/northstar/api/ui.py`, `api/index.py`, `vercel.json`, `.vercelignore`, `requirements.txt`, `tests/test_api.py`, `runs/ui/20261129-1032/`
**Skipped on purpose:** style and formatting.

## Verdict: NO-GO (1 must-fix)

- **`make verify`: PASS.** ruff format, ruff lint, pyright (0 errors), pytest (32 passed), offline eval gate PASS (run `20261129-103455`, Sonnet 5.5 at 100% action accuracy and 0/24 critical slips missed).
- Server-side escaping is right, and the JS `esc()` covers every text and attribute spot except one (S1).
- The screens show real numbers from `runs/latest.json`, `/api/state` and telemetry. A few labels still have hard-coded counts (S3).
- One broken interaction in the main demo flow (M1) blocks GO.

**How I checked:** I read every file in scope, ran `make verify`, and drove the app with a TestClient script (decisions, Round 2, a 422 path, a 404 path, a restart against the same telemetry log). I also looked at the screenshots `needs-you.png` and `accuracy.png`.

**Side effect of the review:** importing `northstar.api` builds the default app, which writes to the gitignored `data/runtime/telemetry.jsonl`. My probe added about 37 lines to that file (see S5). Nothing tracked by git changed.

---

## must-fix

### M1. After Round 2, an order that still needs action shows enabled buttons, and every click returns a 400

- **Where:** `ui.py:364-381` (buttons are enabled when `!sel.decision`). `ui.py:314` and `ui.py:331` (pending count). The backend check is `review/store.py:356`.
- **What happens:** after `POST /api/run-checks`, PO-4502 is `round2_updated` with action `escalate`, a draft, and no decision. The UI counts it in the "Needs you" badge and the "N orders need a decision" line, and its Approve, Edit and Reject buttons are enabled. `record_decision` only accepts `lifecycle_state == "queued"`, so every click returns 400 with "PO PO-4502 is in state 'round2_updated' and cannot accept a new decision".
- **Repro (seen in the probe):** approve PO-4471, then run checks. `needs_you` contains `('PO-4502', 'round2_updated', 'escalate', draft=True, decision=False)`.
- **Why it matters:** this is the demo's main path (Run checks now, Round 2). The reviewer lands on an order they cannot act on, while the badge says it needs them.
- **Fix (pick one, and state the choice against SPEC's state machine):**
  1. Put Round-2 orders that still need action back into `queued`. This needs a SPEC note, because the documented chain ends at `Round 2 Updated`.
  2. Base the UI's button state and pending count on `lifecycle_state === "queued"` instead of `!decision`, and label these orders as read-only.

  Add a TestClient assertion for whichever you choose.

---

## should

### S1. The `onclick` handlers do not escape the single quote (latent XSS)

- **Where:** `ui.py:340`, `ui.py:370`, `ui.py:371`, `ui.py:379`, for example `onclick="selectPO('${esc(o.po.po_id)}')"`.
- **What happens:** `esc()` encodes `& < > "` but not `'`. In a JS string inside an HTML attribute, a `po_id` such as `X');alert(1);('` breaks out and runs.
- **Risk today:** low. All 32 current ids match `PO-\d+`, and `po_id` is a plain `str` with no pattern. The brief treats ERP feeds from 4 regional systems as untrusted input, though.
- **Fix:** add `'` to `&#39;` in `esc()`. Better: use `data-po="${esc(id)}"` with a delegated listener, or enforce a `PO-\d+` pattern in the cleaner or schema.

### S2. The front end does not handle API errors

- **`refresh()` (`ui.py:310-318`):** no `res.ok` check. If `/api/state` returns 500 (for example a corrupt `runs/latest.json`, since `_load_eval_summary` has no try/except), `res.json()` throws. The unhandled rejection leaves every screen stuck on "Loading...".
- **`runChecks()` and `resetDemo()` (`ui.py:670-681`):** no `res.ok` check either. On failure, `runChecks` shows "Round undefined complete...".
- **`decide()` (`ui.py:661-664`):** for a 422, `err.detail` is an array, so the toast reads "Error: [object Object]" (seen in the probe with an invalid `reject_reason`). A non-JSON 500 makes `res.json()` throw.
- **`renderAccuracy` (`ui.py:479`):** crashes if `ev.models` is empty, because `defModel` is undefined.
- **Fix:**
  - One `api()` helper that checks `ok`, falls back to `text()`, and turns a `detail` array into readable text.
  - A catch in `refresh()` that renders an error card.
  - In `_load_eval_summary`, catch `JSONDecodeError` and `OSError` and return `None`.

### S3. Hard-coded numbers that should come from the data (rule: "real eval numbers, never sample numbers")

| Where | Hard-coded text | Take it from |
| --- | --- | --- |
| `ui.py:523` | "60 held-out emails, 4 OOO skipped" | `defModel.total_emails` and `defModel.ooo_skipped` (both are in `latest.json`) |
| `ui.py:531` | "Cost for 60-email eval" | `defModel.total_emails` |
| `ui.py:534` | "4 Claude models" | `ev.models.length` |
| `ui.py:632` | "Hard spend cap: $50.00" | `cfg.max_run_cost_usd`, sent through `/api/state` |
| `ui.py:276-277` | "32 open orders" placeholder and "4 regional systems (NA/EU/ME/APAC)" | The count is replaced after load. The regions line stays static. |

The values happen to be right today. They will go stale silently when the eval set or config changes.

### S4. The failure-cases table is pinned to Haiku, and its labels are wrong

- **Where:** `ui.py:509-517` and `ui.py:550`.
- **What happens:** the code always uses `claude-haiku-5-5` failures when Haiku exists. The heading says "claude-haiku-5-5 vs claude-sonnet-5-5" whatever the default model is. When the table is empty, it says "Zero failures on default model", but the table shows Haiku, not the default model.
- **Fix:** label the table with the model whose failures it actually shows, and build the heading from `ev.default_model`.

### S5. Health resumes the previous process's session, so it disagrees with the order list after a restart

- **Where:** `telemetry/events.py:27-39` sets `_session_id` to the highest session in the log. `app.py:46-50` then builds a fresh workspace with no decisions.
- **Repro (seen in the probe):** decide once, then build a new app against the same telemetry log. Health shows `total_decisions = 1` while 0 orders have a decision.
- **Where it shows up:** locally on every `make dev --reload` restart, and in each test run.
- **Fix:** call `start_new_session()` when the workspace is built. Or replay `decisions.jsonl` into the workspace, so both sides agree.

### S6. Importing the package writes to the repo's runtime log

- **Where:** `app.py:157` runs `app = create_app()` at import, and `__init__.py` imports it.
- **What happens:** `from northstar.api import create_app` in tests (and any import) builds the default app. That app writes telemetry events into `data/runtime/telemetry.jsonl` (192 to 229 lines in this review).
- **Why it matters:** this pollutes the real Health numbers. It also breaks "tests use tmp paths".
- **Fix:** keep the module-level `app` only in `api/index.py`, and point `make dev` at `api/index.py:app` or use a factory with `--factory`.

### S7. Deploy: an absolute local path is publicly readable

- **Where:** `/api/state` returns `eval_summary.eval_dir = "/Users/<user>/developer/career/take-homes/aecom/data/eval"`.
- **Why it matters:** on Vercel this leaks the local username and directory layout. It also goes against the "no PII" hygiene rule.
- **Fix:** write a repo-relative path in the eval runner, or drop the field from `/api/state`.

### S8. Deploy: state lives only in memory, per instance

- **Where:** on Vercel, decisions and telemetry writes fail quietly. The filesystem is read-only, and the `OSError` is swallowed in `store.py:400-406` and `events.py:49-55`.
- **What happens:**
  - Fluid Compute can send requests to different instances. A decision or Round 2 on one instance may not show on the next `refresh()`.
  - A cold start resets everything.
  - `/api/reset` and `/api/run-checks` are unauthenticated, so any visitor changes the shared state.
- **Fix:** acceptable for an offline demo, but say so in the README. Optionally, write to `/tmp` when `VERCEL` is set, and still treat the data as temporary.

---

## fyi

- **F1. `vercel.json` uses the legacy `builds` and `routes` form.** It works, but `builds` turns off zero-config detection and project build settings. Vercel now detects FastAPI at `api/index.py` with no config. Consider `{"rewrites":[{"source":"/(.*)","destination":"/api/index"}]}`, or no config at all. Confirm with a preview deploy that `src/`, `data/demo/`, `model-output/` and `runs/latest.json` end up in the function bundle, since `api/index.py` relies on `sys.path` and not on an installed package.
- **F2. `requirements.txt` has lower bounds only.** Builds are not reproducible and can drift from `uv.lock`. Consider `uv export --no-dev --no-hashes > requirements.txt`. `openai` is listed; drop it if nothing on the runtime path imports it.
- **F3. The 404 detail is double-quoted** (`"'Unknown PO: NOPE'"`), because `str(KeyError)` adds the quotes. Use `exc.args[0]`.
- **F4. Requests are unbounded.** `UIEventRequest.metadata` and `DecisionRequest.reviewer` / `edited_body` have no size limits, so a client can grow the JSONL logs at will. Add `max_length`. Also, `reviewer` is set by the client, so anyone can claim any name in the audit trail.
- **F5. Telemetry `screen` and `action` are free text.** Use a `Literal` so the analytics stay clean.
- **F6. "Save edit & send" with the draft unchanged records `edited`** with an empty-looking diff. This slightly skews the acceptance mix.
- **F7. Thin test coverage.** `tests/test_api.py` does not test 400, 404 or 422 responses, `/api/reset`, or the M1 path. Add those with the fixes.
- **F8. Screenshots in `runs/ui/20261129-1032/` are clipped on the right** (for example "manual_revi..."). The layout looks fine, but the capture viewport is narrower than the page. Re-shoot at full width for the submission.
- **F9. The committed eval run differs from the fresh one.** `runs/latest.json` is run `20261129-102226`, while `make verify` ran `20261129-103455`. The numbers are the same, so the UI is honest. Just make sure the committed run is the one the docs quote.
