"""Live telemetry sink: OTel GenAI spans, Mixpanel-style UI/decision events, Sentry-safe errors."""

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from typing import Any

from northstar.config import REPO_ROOT

DEFAULT_TELEMETRY_LOG = REPO_ROOT / "data" / "runtime" / "telemetry.jsonl"


class TelemetrySink:
    """Append-only local JSONL telemetry with session-scoped health rollups and env hooks."""

    def __init__(self, log_path: Path | None = None) -> None:
        self._log_path = log_path
        self._memory: list[dict[str, Any]] = []
        self._session_id: int = 1
        self._otel_endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT")
        self._mixpanel_token = os.environ.get("MIXPANEL_TOKEN")
        self._sentry_dsn = os.environ.get("SENTRY_DSN")
        self._load_existing()

    def _load_existing(self) -> None:
        if self._log_path is None or not self._log_path.exists():
            return
        try:
            for line in self._log_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    ev = json.loads(line)
                    self._memory.append(ev)
                    sid = int(ev.get("session_id", 1))
                    if sid >= self._session_id:
                        self._session_id = sid
        except OSError:
            pass

    def start_new_session(self) -> int:
        """Advance session_id on workspace reset so health metrics never double-count."""
        self._session_id += 1
        return self._session_id

    def _emit(self, event: dict[str, Any]) -> dict[str, Any]:
        payload = {"session_id": self._session_id, **event}
        self._memory.append(payload)
        if self._log_path is not None:
            try:
                self._log_path.parent.mkdir(parents=True, exist_ok=True)
                with self._log_path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(payload) + "\n")
            except OSError:
                pass
        return payload

    def record_genai_span(
        self,
        *,
        model: str,
        call_kind: str,
        email_id: str,
        input_tokens: int,
        output_tokens: int,
        cache_read_tokens: int,
        cost_usd: float,
        latency_ms: float,
        quote_verified: bool | None,
        from_cache: bool,
    ) -> dict[str, Any]:
        """Record an OTel GenAI semantic-convention span (no raw email body)."""
        return self._emit(
            {
                "ts": datetime.now(UTC).isoformat(),
                "kind": "otel_genai_span",
                "gen_ai.system": "anthropic" if "claude" in model else "openai",
                "gen_ai.request.model": model,
                "gen_ai.operation.name": call_kind,
                "email_id": email_id,
                "gen_ai.usage.input_tokens": input_tokens,
                "gen_ai.usage.output_tokens": output_tokens,
                "gen_ai.usage.cache_read_input_tokens": cache_read_tokens,
                "cost_usd": round(cost_usd, 6),
                "latency_ms": round(latency_ms, 2),
                "quote_verified": quote_verified,
                "from_cache": from_cache,
                "otlp_configured": bool(self._otel_endpoint),
            }
        )

    def record_ui_event(
        self,
        *,
        screen: str,
        action: str,
        po_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record a UI/decision event to local JSONL (email prose stripped; PO id kept local)."""
        safe_meta = {
            k: v
            for k, v in (metadata or {}).items()
            if k not in ("body", "email_body", "raw_text", "edited_body")
        }
        return self._emit(
            {
                "ts": datetime.now(UTC).isoformat(),
                "kind": "product_event",
                "screen": screen,
                "action": action,
                "po_id": po_id,
                "metadata": safe_meta,
                "mixpanel_configured": bool(self._mixpanel_token),
            }
        )

    def record_error(
        self,
        *,
        source: str,
        error_type: str,
        message: str,
        po_id: str | None = None,
    ) -> dict[str, Any]:
        """Record a Sentry-safe error/warning (send_default_pii=False, prompt capture off)."""
        return self._emit(
            {
                "ts": datetime.now(UTC).isoformat(),
                "kind": "sentry_error",
                "source": source,
                "error_type": error_type,
                "message": message[:240],
                "po_id": po_id,
                "sentry_configured": bool(self._sentry_dsn),
            }
        )

    def read_events(self, limit: int = 200) -> list[dict[str, Any]]:
        return list(self._memory[-limit:])

    def health_snapshot(self) -> dict[str, Any]:
        """Compute live Ops/Health metrics scoped to the active session (no double-counting)."""
        session_events = [e for e in self._memory if e.get("session_id") == self._session_id]

        # Deduplicate GenAI spans within the session by (email_id, operation_name).
        span_by_key: dict[tuple[str, str], dict[str, Any]] = {}
        for e in session_events:
            if e.get("kind") == "otel_genai_span":
                key = (str(e.get("email_id", "")), str(e.get("gen_ai.operation.name", "")))
                span_by_key[key] = e
        spans = list(span_by_key.values())

        ui_events = [e for e in session_events if e.get("kind") == "product_event"]
        errors = [e for e in session_events if e.get("kind") == "sentry_error"]

        # Count latest decision per PO in the active session.
        latest_decision_by_po: dict[str, dict[str, Any]] = {}
        for e in ui_events:
            if e.get("action") in ("approved_as_is", "edited", "rejected") and e.get("po_id"):
                latest_decision_by_po[str(e["po_id"])] = e

        decision_events = list(latest_decision_by_po.values())
        approved_as_is = sum(1 for e in decision_events if e.get("action") == "approved_as_is")
        edited = sum(1 for e in decision_events if e.get("action") == "edited")
        rejected = sum(1 for e in decision_events if e.get("action") == "rejected")
        total_decisions = len(decision_events)
        acceptance_rate = (
            round((approved_as_is + edited) / total_decisions, 4) if total_decisions else None
        )
        as_is_rate = round(approved_as_is / total_decisions, 4) if total_decisions else None

        reject_reasons: dict[str, int] = {}
        for e in decision_events:
            if e.get("action") == "rejected":
                reason = str((e.get("metadata") or {}).get("reject_reason") or "unspecified")
                reject_reasons[reason] = reject_reasons.get(reason, 0) + 1

        latencies = sorted(float(s.get("latency_ms", 0.0)) for s in spans if s.get("latency_ms"))
        p50_ms = round(median(latencies), 1) if latencies else 0.0
        p95_idx = min(len(latencies) - 1, int(len(latencies) * 0.95)) if latencies else 0
        p95_ms = round(latencies[p95_idx], 1) if latencies else 0.0

        total_cost = round(sum(float(s.get("cost_usd", 0.0)) for s in spans), 5)
        total_tokens = sum(
            int(s.get("gen_ai.usage.input_tokens", 0)) + int(s.get("gen_ai.usage.output_tokens", 0))
            for s in spans
        )

        return {
            "session_id": self._session_id,
            "total_decisions": total_decisions,
            "approved_as_is": approved_as_is,
            "edited": edited,
            "rejected": rejected,
            "acceptance_rate": acceptance_rate,
            "as_is_rate": as_is_rate,
            "reject_reasons": reject_reasons,
            "llm_spans": len(spans),
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "cost_per_call_usd": round(total_cost / len(spans), 6) if spans else 0.0,
            "p50_latency_ms": p50_ms,
            "p95_latency_ms": p95_ms,
            "ui_events_count": len(ui_events),
            "error_count": len(errors),
            "integrations": {
                "otel_otlp_configured": bool(self._otel_endpoint),
                "mixpanel_configured": bool(self._mixpanel_token),
                "sentry_configured": bool(self._sentry_dsn),
            },
        }
