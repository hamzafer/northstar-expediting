# Slice 5 correctness review (Codex)

Scope: `src/northstar/api/app.py`, `src/northstar/api/ui.py`, `api/index.py`, Vercel configuration/ignore rules, `requirements.txt`, `tests/test_api.py`, and the UI captures in `runs/ui/20261129-1032/`. Review was limited to correctness, XSS/HTML escaping, API error handling, real data wiring, and deployment hygiene. Style/formatting was intentionally skipped.

## Verdict: NO-GO

### must-fix — PO ID interpolation permits stored XSS in inline handlers

`src/northstar/api/ui.py:370-379` inserts `esc(sel.po.po_id)` into a single-quoted JavaScript argument inside an HTML event-handler attribute. The `esc()` function escapes HTML delimiters and double quotes, but not apostrophes or JavaScript string syntax. A PO ID containing an apostrophe and handler payload can terminate the JS string and execute script when the page renders or the button is clicked. PO IDs are plain `str` fields without a restrictive validation pattern (`src/northstar/schemas.py:43`), and may originate in ingested records. Encode values for the JavaScript context (or avoid inline handlers and use DOM event listeners with `dataset` values); HTML escaping alone is insufficient.

### must-fix — Vercel deployment silently loses decisions and telemetry

The default decision and telemetry logs target `data/runtime/` (`src/northstar/api/app.py:16-17`), while `.vercelignore:7` excludes that directory from deployment. On Vercel, the deployed application filesystem is not a durable writable store; `ReviewWorkspace.record_decision()` and `TelemetrySink._emit()` catch `OSError` and continue (`src/northstar/review/store.py:395-405`, `src/northstar/telemetry/events.py:48-55`). The browser receives success and displays “Decision recorded,” while the append-only record is silently dropped; telemetry likewise only survives in a particular warm process. This breaks the decision/audit and health behavior advertised by the deployed UI and is especially problematic across serverless invocations. Use a durable store for deployed decisions/events or make the deployment explicitly read-only and surface failed persistence rather than reporting success.

### should — UI mutation and state-fetch failures are not handled consistently

`refresh()` assumes `/api/state` returns valid JSON, and `runChecks()`/`resetDemo()` do not check HTTP status before showing success (`src/northstar/api/ui.py:307-319, 669-683`). A failed request or a 500 response can therefore leave the page at “Loading...” or announce a completed/reset action that did not occur. Handle fetch/JSON errors and only show success after an OK response. `/api/state` can also fail as a whole if `runs/latest.json` exists but is malformed because `_load_eval_summary()` parses it without an error boundary (`src/northstar/api/app.py:49-52`); either validate/report this state or keep the rest of the application state available.

## Checks and observations

- `make verify`: **PASS** — Ruff format/check, Pyright (0 diagnostics), 32 pytest tests, and offline replay eval gate all passed. Eval gate reported PASS.
- The five UI captures were generated and present under `runs/ui/20261129-1032/`. The Accuracy screen shows a committed run ID and metrics from `runs/latest.json`; the API state uses the current workspace/eval/telemetry objects rather than embedding metric samples.
- The smoke tests cover all five HTTP screen routes and a basic decision/Round 2 flow. They do not exercise hostile PO IDs in the inline handler context or deployment persistence behavior.
- `api/index.py`, `vercel.json`, and `requirements.txt` appear structurally consistent with the Vercel Python ASGI entrypoint. The deployment durability issue above is in the runtime storage behavior and ignore configuration, rather than dependency packaging.
