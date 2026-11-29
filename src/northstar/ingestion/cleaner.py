"""Deterministic PO cleaner and per-field audit report generator."""

import re
from datetime import date, datetime
from typing import Any

from northstar.config import DateFormat, ProjectConfig, Region, StepDurations
from northstar.schemas import (
    CleaningIssue,
    CleaningReport,
    CleanResult,
    LeadTimeSource,
    PurchaseOrder,
)

_REGION_ALIASES: dict[str, Region] = {
    "na": "NA",
    "noam": "NA",
    "north america": "NA",
    "north_america": "NA",
    "us": "NA",
    "usa": "NA",
    "eu": "EU",
    "emea": "EU",
    "europe": "EU",
    "uk": "EU",
    "me": "ME",
    "mena": "ME",
    "gcc": "ME",
    "mid east": "ME",
    "middle east": "ME",
    "middle_east": "ME",
    "apac": "APAC",
    "ap": "APAC",
    "asia-pacific": "APAC",
    "asia pacific": "APAC",
}

_PO_DIGITS_RE = re.compile(r"^(?:po[-\s]?)?(\d{4,6})$", re.IGNORECASE)


def clean_pos(raw_pos: list[dict[str, Any]], config: ProjectConfig) -> CleanResult:
    """Validate, deduplicate, and normalize raw regional PO exports at the boundary."""
    seen_ids: set[str] = set()
    cleaned: list[PurchaseOrder] = []
    dropped: list[dict[str, Any]] = []
    issues: list[CleaningIssue] = []

    for raw in raw_pos:
        raw_id = raw.get("po_id")
        po_id = _normalize_po_id(raw_id)
        if po_id is None:
            dropped.append({**raw, "_drop_reason": "missing_or_invalid_po_id"})
            issues.append(
                CleaningIssue(
                    po_id=str(raw_id or "UNKNOWN"),
                    field="po_id",
                    issue_type="dropped",
                    original_value=str(raw_id) if raw_id is not None else None,
                    resolved_value=None,
                    detail="Missing or invalid PO identifier",
                )
            )
            continue

        if str(raw_id) != po_id:
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="po_id",
                    issue_type="normalized",
                    original_value=str(raw_id),
                    resolved_value=po_id,
                    detail="Standardized PO prefix",
                )
            )

        if po_id in seen_ids:
            dropped.append({**raw, "_drop_reason": "duplicate_po_id"})
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="po_id",
                    issue_type="duplicate",
                    original_value=po_id,
                    resolved_value=None,
                    detail="Duplicate PO row dropped (first occurrence kept)",
                )
            )
            continue
        seen_ids.add(po_id)

        region_raw = raw.get("region")
        region = _normalize_region(region_raw)
        if region is None:
            dropped.append({**raw, "_drop_reason": "unknown_region"})
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="region",
                    issue_type="dropped",
                    original_value=str(region_raw) if region_raw is not None else None,
                    resolved_value=None,
                    detail="Unrecognized region code",
                )
            )
            continue
        if str(region_raw) != region:
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="region",
                    issue_type="normalized",
                    original_value=str(region_raw),
                    resolved_value=region,
                    detail="Mapped regional alias to canonical region",
                )
            )

        date_fmt: DateFormat = config.regions[region].date_format
        promised = _parse_date_field(
            po_id, "promised_date", raw.get("promised_date"), date_fmt, issues
        )
        need_by = _parse_date_field(
            po_id, "need_by_date", raw.get("need_by_date"), date_fmt, issues
        )
        last_contact = _parse_date_field(
            po_id, "last_contact_date", raw.get("last_contact_date"), date_fmt, issues
        )
        plan_start = _parse_date_field(
            po_id, "plan_start_date", raw.get("plan_start_date"), date_fmt, issues
        )

        if promised is None or need_by is None:
            dropped.append({**raw, "_drop_reason": "unparseable_required_date"})
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="need_by_date" if need_by is None else "promised_date",
                    issue_type="dropped",
                    original_value=str(
                        raw.get("need_by_date" if need_by is None else "promised_date")
                    ),
                    resolved_value=None,
                    detail="Required delivery or need-by date could not be parsed",
                )
            )
            continue

        if last_contact is None:
            last_contact = config.reference_today
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="last_contact_date",
                    issue_type="missing_fallback",
                    original_value=None,
                    resolved_value=last_contact.isoformat(),
                    detail="Missing last_contact_date defaulted to reference_today",
                )
            )

        equipment_type = str(raw.get("equipment_type", "switchgear")).strip().lower()
        raw_steps = raw.get("step_durations")
        step_durations, lead_time_source = _resolve_step_durations(
            po_id, equipment_type, raw_steps, config, issues
        )

        if plan_start is None:
            total_days = (
                step_durations.drawing_approval
                + step_durations.manufacture
                + step_durations.inspection
                + step_durations.shipping
            )
            plan_start = date.fromordinal(promised.toordinal() - total_days)

        raw_float = raw.get("activity_float_days", 0)
        activity_float = _parse_non_negative_int(raw_float)
        if activity_float is None:
            dropped.append({**raw, "_drop_reason": "invalid_activity_float_days"})
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field="activity_float_days",
                    issue_type="dropped",
                    original_value=str(raw_float),
                    resolved_value=None,
                    detail="activity_float_days must be a non-negative integer",
                )
            )
            continue

        po = PurchaseOrder(
            po_id=po_id,
            item=str(raw.get("item", equipment_type.title())).strip(),
            vendor=str(raw.get("vendor", "Unknown Vendor")).strip(),
            region=region,
            equipment_type=equipment_type,
            promised_date=promised,
            need_by_date=need_by,
            activity_float_days=activity_float,
            last_contact_date=last_contact,
            plan_start_date=plan_start,
            step_durations=step_durations,
            lead_time_source=lead_time_source,
            order_value_usd=_parse_non_negative_int(raw.get("order_value_usd")),
        )
        cleaned.append(po)

    report = CleaningReport(
        total_raw=len(raw_pos),
        accepted=len(cleaned),
        dropped=len(dropped),
        issues=issues,
    )
    return CleanResult(cleaned=cleaned, dropped=dropped, report=report)


def format_cleaning_report(report: CleaningReport) -> str:
    """Render a concise plain-text cleaning audit report."""
    lines = [
        f"Raw rows: {report.total_raw} | Accepted: {report.accepted} | Dropped: {report.dropped}",
        "Issues by type: "
        + ", ".join(f"{k}={v}" for k, v in sorted(report.summary_by_type().items())),
    ]
    for issue in report.issues[:25]:
        lines.append(
            f"  [{issue.issue_type}] {issue.po_id}.{issue.field}: "
            f"{issue.original_value!r} -> {issue.resolved_value!r} ({issue.detail})"
        )
    if len(report.issues) > 25:
        lines.append(f"  ... and {len(report.issues) - 25} more issues")
    return "\n".join(lines)


def _normalize_po_id(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    match = _PO_DIGITS_RE.match(text)
    if not match:
        return None
    return f"PO-{match.group(1)}"


def _normalize_region(value: Any) -> Region | None:
    if value is None:
        return None
    return _REGION_ALIASES.get(str(value).strip().lower())


def _parse_date_field(
    po_id: str,
    field_name: str,
    raw_value: Any,
    date_fmt: DateFormat,
    issues: list[CleaningIssue],
) -> date | None:
    if raw_value is None:
        return None
    if isinstance(raw_value, date) and not isinstance(raw_value, datetime):
        return raw_value
    text = str(raw_value).strip()
    if not text:
        return None

    iso_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", text)
    if iso_match:
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None

    # Regional disambiguation: NA prefers MDY, EU/ME/APAC prefer DMY.
    if date_fmt == "MDY":
        formats = ["%m/%d/%Y", "%m-%d-%Y", "%b %d %Y", "%d %b %Y", "%d/%m/%Y", "%d.%m.%Y"]
    else:
        formats = ["%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y", "%d %b %Y", "%b %d %Y", "%m/%d/%Y"]

    for fmt in formats:
        try:
            parsed = datetime.strptime(text, fmt).date()
            issues.append(
                CleaningIssue(
                    po_id=po_id,
                    field=field_name,
                    issue_type="normalized",
                    original_value=text,
                    resolved_value=parsed.isoformat(),
                    detail=f"Normalized {date_fmt} date format to ISO YYYY-MM-DD",
                )
            )
            return parsed
        except ValueError:
            continue
    return None


def _resolve_step_durations(
    po_id: str,
    equipment_type: str,
    raw_steps: Any,
    config: ProjectConfig,
    issues: list[CleaningIssue],
) -> tuple[StepDurations, LeadTimeSource]:
    if isinstance(raw_steps, dict):
        try:
            return StepDurations.model_validate(raw_steps), "po_schedule"
        except Exception:
            pass

    resolved_key = (
        equipment_type if equipment_type in config.default_lead_times_days else "switchgear"
    )
    fallback = config.default_lead_times_days[resolved_key]
    issues.append(
        CleaningIssue(
            po_id=po_id,
            field="step_durations",
            issue_type="missing_fallback",
            original_value=None if raw_steps is None else str(raw_steps),
            resolved_value=fallback.model_dump_json(),
            detail=f"Missing PO milestone durations; used {resolved_key} baseline",
        )
    )
    return fallback, "estimated_fallback"


def _parse_non_negative_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, str):
        text = value.strip()
        if text.isdigit():
            return int(text)
    return None
