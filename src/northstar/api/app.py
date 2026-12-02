"""FastAPI app: server-rendered screens (Jinja + htmx) over a snapshot and a shared event log.

Every request reads the event log once (one Redis round trip on Vercel), applies it to the
snapshot in memory, and renders HTML. No page waits on a second fetch, so there is no loading
flash, and every server instance shows the same state.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any, Literal
from urllib.parse import urlencode

from fastapi import BackgroundTasks, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from northstar.api.views import accuracy as accuracy_view
from northstar.api.views import activity as activity_view
from northstar.api.views import data as data_view
from northstar.api.views import health as health_view
from northstar.api.views import needs_you as needs_you_view
from northstar.api.views import orders as orders_view
from northstar.api.views.common import weekday_day
from northstar.config import REPO_ROOT, load_project_config
from northstar.review.demo import (
    DemoEvent,
    DemoView,
    Snapshot,
    apply_events,
    load_snapshot,
    now,
    validate_event,
)
from northstar.review.event_store import (
    EVENTS_KEY,
    MAX_UI_EVENTS,
    UI_EVENTS_KEY,
    EventStore,
    StoreError,
    open_store,
)
from northstar.schemas import DecisionKind, RejectReason

API_DIR = Path(__file__).resolve().parent
TEMPLATES = Jinja2Templates(directory=str(API_DIR / "templates"))
ASSET_VERSION = "6"
EVAL_DIR = REPO_ROOT / "data" / "eval"
RUNS_LATEST = REPO_ROOT / "runs" / "latest.json"

DONE_TOAST = {
    "approved_as_is": "Recorded as sent (demo: not emailed). The order moved to Settled today.",
    "edited": "Your edited message was recorded as sent (demo: not emailed).",
    "rejected": "Dismissed. Nothing was sent; the reason is logged.",
    "reopen": "Reopened. The order is back in Needs you.",
    "run_checks": "Checks done: supplier replies read and every order rechecked.",
    "run_checks_again": "Checks done: no new replies since the last run.",
    "reset": "Demo reset to before the first run of checks.",
    "stale": "That order already changed (another click or window). Showing the latest.",
    "need_text": "Write the message first, then send it.",
    "store_down": "Could not save: the shared store is unreachable. Nothing changed; try again.",
}
SCREEN_TITLES = {
    "needs_you": "Needs you",
    "all_orders": "All orders",
    "activity": "Activity",
    "accuracy": "Accuracy",
    "health": "Health",
    "data": "Data",
}


@lru_cache(maxsize=1)
def _snapshot() -> Snapshot:
    return load_snapshot()


@lru_cache(maxsize=1)
def _eval_summary() -> dict[str, Any] | None:
    if not RUNS_LATEST.exists():
        return None
    return json.loads(RUNS_LATEST.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _all_runs() -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for path in sorted((REPO_ROOT / "runs").glob("*/summary.json")):
        runs.append(json.loads(path.read_text(encoding="utf-8")))
    return runs


@lru_cache(maxsize=1)
def _eval_lookup() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    emails = {e["email_id"]: e for e in json.loads((EVAL_DIR / "emails.json").read_text())}
    oracle_path = EVAL_DIR / "oracle_facts.json"
    oracle = (
        {o["email_id"]: o for o in json.loads(oracle_path.read_text())}
        if oracle_path.exists()
        else {}
    )
    return emails, oracle


def _normalize(text: str) -> str:
    """Browsers post textarea newlines as CRLF; compare text, not line endings."""
    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


class DecisionRequest(BaseModel):
    decision: DecisionKind
    edited_body: str | None = None
    reject_reason: RejectReason | None = None


class UIEventRequest(BaseModel):
    screen: str
    action: str
    po_id: str | None = None


def create_app(store: EventStore | None = None) -> FastAPI:
    app = FastAPI(title="NorthStar Expediting Agent")
    app.mount("/static", StaticFiles(directory=str(API_DIR / "static")), name="static")
    event_store = store or open_store()
    cfg = load_project_config()
    quiet_days = {r: c.chase_quiet_days for r, c in cfg.regions.items()}

    def read_events() -> tuple[list[DemoEvent], str | None]:
        try:
            raw = event_store.read(EVENTS_KEY)
            return [DemoEvent.model_validate_json(x) for x in raw], None
        except StoreError as exc:
            return [], f"{exc}. Showing the demo without saved actions."
        except ValueError:
            return [], "The saved demo log is unreadable. Press Reset to start clean."

    def current() -> tuple[DemoView, list[DemoEvent], str | None]:
        events, err = read_events()
        return apply_events(_snapshot(), events), events, err

    def log_ui(screen: str, action: str, po_id: str | None = None) -> None:
        payload = json.dumps(
            {"ts": now().isoformat(), "screen": screen, "action": action, "po_id": po_id}
        )
        try:
            event_store.append(UI_EVENTS_KEY, payload, cap=MAX_UI_EVENTS)
        except StoreError:
            return  # usage analytics are best effort; pages never depend on them

    def ui_event_count() -> int:
        try:
            return event_store.count(UI_EVENTS_KEY)
        except StoreError:
            return 0

    def append_event(event: DemoEvent) -> None:
        """Validate against the log and append only if nobody appended in between.

        Two clicks (or two server instances) racing on the same order cannot both commit: the
        loser re-reads the log, re-validates and, if the action is no longer valid, fails.
        """
        for _ in range(3):
            view, events, err = current()
            if err is not None:
                raise StoreError("Shared store unreachable")
            validate_event(view, event)
            if event_store.append_if_length(EVENTS_KEY, event.model_dump_json(), len(events)):
                return
        raise ValueError("The log kept changing; try again")

    def render(
        request: Request,
        template: str,
        screen: str,
        view: DemoView,
        err: str | None,
        **ctx: Any,
    ) -> HTMLResponse:
        done = request.query_params.get("done")
        base = {
            "screen": screen,
            "page_title": SCREEN_TITLES[screen],
            "project_name": cfg.project_name,
            "header_date": weekday_day(view.current_date),
            "last_run": view.last_run_label,
            "needs_count": len(view.needs_you()),
            "order_count": len(view.orders),
            "store_error": err,
            "toast": DONE_TOAST.get(done or ""),
            "asset_v": ASSET_VERSION,
        }
        return TEMPLATES.TemplateResponse(request, template, {**base, **ctx})

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse("/needs-you", status_code=307)

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> RedirectResponse:
        return RedirectResponse("/static/favicon.svg", status_code=308)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "store": event_store.backend}

    @app.get("/needs-you", response_class=HTMLResponse)
    def screen_needs_you(
        request: Request, background: BackgroundTasks, po: str | None = None
    ) -> HTMLResponse:
        view, _, err = current()
        background.add_task(log_ui, "needs_you", "view", po)
        vm = needs_you_view.needs_you(view, po, quiet_days)
        return render(request, "needs_you.html", "needs_you", view, err, vm=vm)

    @app.get("/all-orders", response_class=HTMLResponse)
    def screen_all_orders(
        request: Request,
        background: BackgroundTasks,
        q: str = "",
        region: str = "ALL",
        step: str = "ALL",
    ) -> HTMLResponse:
        view, _, err = current()
        vf = request.query_params.get("view", "all")
        vf = vf if vf in ("all", "needs", "quiet", "late", "escalate") else "all"
        rows = orders_view.order_rows(view, quiet_days)
        needle = q.strip().lower()
        filtered = [
            r
            for r in rows
            if (region == "ALL" or r.region == region)
            and (step == "ALL" or r.step_key == step)
            and (not needle or needle in f"{r.po_id} {r.item} {r.vendor}".lower())
            and (vf != "needs" or r.needs_you)
            and (vf != "quiet" or r.quiet)
            and (vf != "late" or r.late)
            and (vf != "escalate" or r.escalate)
        ]
        background.add_task(log_ui, "all_orders", "view")
        return render(
            request,
            "all_orders.html",
            "all_orders",
            view,
            err,
            rows=filtered,
            total=len(rows),
            needs_total=sum(1 for r in rows if r.needs_you),
            quiet_total=sum(1 for r in rows if r.quiet),
            q=q,
            region=region,
            step=step,
            view_filter=vf,
        )

    @app.get("/activity", response_class=HTMLResponse)
    def screen_activity(
        request: Request, background: BackgroundTasks, step: str | None = None
    ) -> HTMLResponse:
        view, _, err = current()
        background.add_task(log_ui, "activity", "view")
        vm = activity_view.activity(view, _snapshot(), step)
        return render(request, "activity.html", "activity", view, err, a=vm)

    @app.get("/accuracy", response_class=HTMLResponse)
    def screen_accuracy(request: Request) -> HTMLResponse:
        view, _, err = current()
        summary = _eval_summary()
        ev = None
        if summary is not None:
            emails, oracle = _eval_lookup()
            ev = accuracy_view.accuracy(summary, emails, oracle)
        history = accuracy_view.prompt_history(_all_runs())
        return render(request, "accuracy.html", "accuracy", view, err, ev=ev, history=history)

    @app.get("/data", response_class=HTMLResponse)
    def screen_data(request: Request) -> HTMLResponse:
        view, _, err = current()
        d = data_view.data_screen(view, REPO_ROOT)
        return render(request, "data.html", "data", view, err, d=d)

    @app.get("/health", response_class=HTMLResponse)
    def screen_health(request: Request) -> HTMLResponse:
        view, _, err = current()
        h = health_view.health(
            view, _snapshot(), _eval_summary(), ui_event_count(), event_store.backend
        )
        return render(request, "health.html", "health", view, err, h=h)

    # --- Form actions: POST, then redirect back (one round trip with htmx boost) ----------

    def back(path: str, **params: str | None) -> RedirectResponse:
        query = urlencode({k: v for k, v in params.items() if v})
        return RedirectResponse(f"{path}?{query}" if query else path, status_code=303)

    def run_checks_once() -> bool:
        for _ in range(3):
            _, events, err = current()
            if err is not None:
                raise StoreError("Shared store unreachable")
            if any(e.kind == "run_checks" for e in events):
                return False
            event = DemoEvent(kind="run_checks", at=now()).model_dump_json()
            if event_store.append_if_length(EVENTS_KEY, event, len(events)):
                return True
        return False

    @app.post("/actions/decide")
    def action_decide(
        background: BackgroundTasks,
        po_id: Annotated[str, Form()],
        decision: Annotated[DecisionKind, Form()],
        edited_body: Annotated[str | None, Form()] = None,
        reject_reason: Annotated[RejectReason | None, Form()] = None,
    ) -> Response:
        if decision == "approved_as_is" and edited_body is not None:
            view, _, _ = current()
            rec = view.orders.get(po_id)
            original = rec.draft.body if (rec and rec.draft) else ""
            typed = _normalize(edited_body)
            if typed and typed != _normalize(original):
                decision = "edited"  # they changed the text, so send what they wrote
        event = DemoEvent(
            kind="decide",
            at=now(),
            po_id=po_id,
            decision=decision,
            edited_body=edited_body if decision == "edited" else None,
            reject_reason=reject_reason if decision == "rejected" else None,
        )
        try:
            append_event(event)
        except StoreError:
            return back("/needs-you", po=po_id, done="store_down")
        except KeyError:
            return back("/needs-you", done="stale")
        except ValueError as exc:
            reason = "need_text" if "edit needs" in str(exc) else "stale"
            return back("/needs-you", po=po_id, done=reason)
        background.add_task(log_ui, "needs_you", decision, po_id)
        return back("/needs-you", po=po_id, done=decision)

    @app.post("/actions/reopen")
    def action_reopen(background: BackgroundTasks, po_id: Annotated[str, Form()]) -> Response:
        try:
            append_event(DemoEvent(kind="reopen", at=now(), po_id=po_id))
        except StoreError:
            return back("/needs-you", po=po_id, done="store_down")
        except (KeyError, ValueError):
            return back("/needs-you", po=po_id, done="stale")
        background.add_task(log_ui, "needs_you", "reopen", po_id)
        return back("/needs-you", po=po_id, done="reopen")

    @app.post("/actions/run-checks")
    def action_run_checks(background: BackgroundTasks) -> Response:
        try:
            ran = run_checks_once()
        except StoreError:
            return back("/needs-you", done="store_down")
        background.add_task(log_ui, "needs_you", "run_checks")
        return back("/needs-you", done="run_checks" if ran else "run_checks_again")

    @app.post("/actions/reset")
    def action_reset(background: BackgroundTasks) -> Response:
        try:
            event_store.clear(EVENTS_KEY)
        except StoreError:
            return back("/needs-you", done="store_down")
        background.add_task(log_ui, "needs_you", "reset")
        return back("/needs-you", done="reset")

    # --- JSON API (same event log; used by tests and scripts) ---------------------------

    @app.get("/api/state")
    def api_state() -> dict[str, Any]:
        view, _, err = current()
        return {
            "project_name": cfg.project_name,
            "current_date": view.current_date.isoformat(),
            "round_number": view.round_number,
            "storage_mode": event_store.backend,
            "store_error": err,
            "needs_you": [r.model_dump(mode="json") for r in view.needs_you()],
            "settled": [r.model_dump(mode="json") for r in view.settled()],
            "all_orders": [r.model_dump(mode="json") for r in view.all_sorted()],
            "eval_summary": _eval_summary(),
        }

    def api_append(event: DemoEvent) -> dict[str, Any]:
        try:
            append_event(event)
        except StoreError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return event.model_dump(mode="json")

    @app.post("/api/orders/{po_id}/decide")
    def api_decide(po_id: str, req: DecisionRequest) -> dict[str, Any]:
        return api_append(
            DemoEvent(
                kind="decide",
                at=now(),
                po_id=po_id,
                decision=req.decision,
                edited_body=req.edited_body,
                reject_reason=req.reject_reason,
            )
        )

    @app.post("/api/orders/{po_id}/reopen")
    def api_reopen(po_id: str) -> dict[str, Any]:
        return api_append(DemoEvent(kind="reopen", at=now(), po_id=po_id))

    @app.post("/api/run-checks")
    def api_run_checks() -> dict[str, Any]:
        try:
            run_checks_once()
        except StoreError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        view, _, _ = current()
        return {"round": view.round_number, "date": view.current_date.isoformat()}

    @app.post("/api/reset")
    def api_reset() -> dict[str, Literal["ok"]]:
        try:
            event_store.clear(EVENTS_KEY)
        except StoreError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        return {"status": "ok"}

    @app.post("/api/telemetry/ui")
    def api_ui_event(req: UIEventRequest) -> dict[str, Literal["ok"]]:
        log_ui(req.screen, req.action, req.po_id)
        return {"status": "ok"}

    return app


app = create_app()
