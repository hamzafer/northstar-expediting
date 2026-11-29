"""FastAPI application serving the 5 docs/design/ screens and live review/eval/telemetry APIs."""

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel

from northstar.config import REPO_ROOT, ProjectConfig, load_project_config
from northstar.review import ReviewWorkspace, load_workspace
from northstar.schemas import DecisionKind, RejectReason
from northstar.telemetry import DEFAULT_TELEMETRY_LOG, TelemetrySink

DEFAULT_RUNS_LATEST = REPO_ROOT / "runs" / "latest.json"
DEFAULT_DECISIONS_LOG = REPO_ROOT / "data" / "runtime" / "decisions.jsonl"


class DecisionRequest(BaseModel):
    decision: DecisionKind
    edited_body: str | None = None
    reject_reason: RejectReason | None = None
    reviewer: str = "Mara K."


class UIEventRequest(BaseModel):
    screen: str
    action: str
    po_id: str | None = None
    metadata: dict[str, Any] | None = None


def create_app(
    *,
    config: ProjectConfig | None = None,
    telemetry_log_path: Path | None = DEFAULT_TELEMETRY_LOG,
    decisions_log_path: Path | None = DEFAULT_DECISIONS_LOG,
    eval_latest_path: Path = DEFAULT_RUNS_LATEST,
) -> FastAPI:
    """Create the NorthStar FastAPI app (runs 100% offline with zero API key)."""
    from northstar.api.ui import render_shell

    cfg = config or load_project_config()
    sink = TelemetrySink(log_path=telemetry_log_path)
    workspace: ReviewWorkspace = load_workspace(
        config=cfg,
        telemetry=sink,
        decisions_log_path=decisions_log_path,
    )

    app = FastAPI(title="NorthStar Procurement Expediting Agent", version="0.1.0")
    app.state.workspace = workspace
    app.state.telemetry = sink

    def _load_eval_summary() -> dict[str, Any] | None:
        if not eval_latest_path.exists():
            return None
        return json.loads(eval_latest_path.read_text(encoding="utf-8"))

    def _load_raw_pos_sample(demo_dir: Path) -> list[dict[str, Any]]:
        raw_path = demo_dir / "raw_pos.json"
        if not raw_path.exists():
            return []
        rows: list[dict[str, Any]] = json.loads(raw_path.read_text(encoding="utf-8"))
        # Pick 6 representative messy rows (heroes + regional aliases + duplicate)
        sample_idx = [0, 1, 2, 6, 8, len(rows) - 1]
        return [rows[i] for i in sample_idx if i < len(rows)]

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse(url="/needs-you")

    @app.get("/needs-you", response_class=HTMLResponse)
    def screen_needs_you() -> str:
        return render_shell(
            active_screen="needs_you",
            project_name=cfg.project_name,
            current_date_label=workspace.current_date.strftime("%a %d %b"),
        )

    @app.get("/activity", response_class=HTMLResponse)
    def screen_activity() -> str:
        return render_shell(
            active_screen="activity",
            project_name=cfg.project_name,
            current_date_label=workspace.current_date.strftime("%a %d %b"),
        )

    @app.get("/accuracy", response_class=HTMLResponse)
    def screen_accuracy() -> str:
        return render_shell(
            active_screen="accuracy",
            project_name=cfg.project_name,
            current_date_label=workspace.current_date.strftime("%a %d %b"),
        )

    @app.get("/all-orders", response_class=HTMLResponse)
    def screen_all_orders() -> str:
        return render_shell(
            active_screen="all_orders",
            project_name=cfg.project_name,
            current_date_label=workspace.current_date.strftime("%a %d %b"),
        )

    @app.get("/health", response_class=HTMLResponse)
    def screen_health() -> str:
        return render_shell(
            active_screen="health",
            project_name=cfg.project_name,
            current_date_label=workspace.current_date.strftime("%a %d %b"),
        )

    @app.get("/api/state")
    def api_state() -> dict[str, Any]:
        return {
            "project_name": cfg.project_name,
            "current_date": workspace.current_date.isoformat(),
            "round_number": workspace.round_number,
            "storage_mode": ("ephemeral_serverless" if os.environ.get("VERCEL") else "local_jsonl"),
            "needs_you": [r.model_dump(mode="json") for r in workspace.needs_you_orders()],
            "all_orders": [r.model_dump(mode="json") for r in workspace.all_orders_sorted()],
            "activity_steps": [s.model_dump(mode="json") for s in workspace.activity_steps],
            "cleaning_report": (
                workspace.cleaning_report.model_dump(mode="json")
                if workspace.cleaning_report
                else None
            ),
            "raw_pos_sample": _load_raw_pos_sample(workspace.demo_dir),
            "eval_summary": _load_eval_summary(),
            "health": sink.health_snapshot(),
        }

    @app.post("/api/orders/{po_id}/decide")
    def api_decide(po_id: str, req: DecisionRequest) -> dict[str, Any]:
        try:
            decision = workspace.record_decision(
                po_id,
                req.decision,
                edited_body=req.edited_body,
                reject_reason=req.reject_reason,
                reviewer=req.reviewer,
            )
            return decision.model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/orders/{po_id}/reopen")
    def api_reopen(po_id: str) -> dict[str, Any]:
        try:
            rec = workspace.reopen_decision(po_id)
            return rec.model_dump(mode="json")
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/run-checks")
    def api_run_checks() -> dict[str, Any]:
        return workspace.run_next_day()

    @app.post("/api/reset")
    def api_reset() -> dict[str, str]:
        workspace.reset()
        return {"status": "reset"}

    @app.post("/api/telemetry/ui")
    def api_ui_event(req: UIEventRequest) -> dict[str, Any]:
        return sink.record_ui_event(
            screen=req.screen, action=req.action, po_id=req.po_id, metadata=req.metadata
        )

    return app


app = create_app()
