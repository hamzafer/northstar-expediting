"""Extraction deep module: cost-gating, structured email extraction, quote check, and drafting."""

import json
import re
from pathlib import Path
from typing import Any

from northstar.config import REPO_ROOT, ProjectConfig
from northstar.extraction.providers import (
    LLMCallResult,
    LLMProvider,
    ReplayStore,
    append_llm_log,
    call_with_replay_and_cap,
    prompt_sha,
)
from northstar.schemas import (
    DraftMessage,
    EmailExtraction,
    PurchaseOrder,
    ScheduleAssessment,
    VendorEmail,
)
from northstar.telemetry.budget import SpendCap, SpendCapExceededError

PROMPTS_DIR = REPO_ROOT / "prompts"
DEFAULT_REPLAY_DIR = REPO_ROOT / "model-output"

_NOISE_PATTERNS = (
    "automatic reply",
    "out of office",
    "out of the office",
    "autoreply",
    "read receipt",
)
_JSON_OBJ_RE = re.compile(r"\{[\s\S]*\}")


def is_ooo_noise(email: VendorEmail) -> bool:
    """Deterministic cost gate: skip automated OOO replies and read receipts (0 tokens)."""
    combined = f"{email.subject}\n{email.body}".lower()
    return any(marker in combined for marker in _NOISE_PATTERNS)


def verify_quote(quote: str, email_body: str) -> bool:
    """Check that the LLM's evidence_quote appears verbatim in the raw email body."""
    cleaned = quote.strip()
    if not cleaned:
        return False
    return cleaned in email_body


def extract_email(
    email: VendorEmail,
    po: PurchaseOrder,
    config: ProjectConfig,
    *,
    model: str | None = None,
    replay_store: ReplayStore | None = None,
    provider: LLMProvider | None = None,
    spend_cap: SpendCap | None = None,
    replay_only: bool = True,
    llm_log_path: Path | None = None,
) -> tuple[EmailExtraction, LLMCallResult | None]:
    """Read a vendor email into strict structured facts, with cost-gating and quote verification."""
    if is_ooo_noise(email):
        return (
            EmailExtraction(
                po_id=po.po_id,
                current_step="manufacture",
                step_blocked=False,
                blocker_owner="none",
                claimed_delivery_date=None,
                step_expected_done_date=None,
                date_precision="none",
                evidence_quote="",
                confidence=1.0,
                quote_verified=True,
                is_noise_skipped=True,
            ),
            None,
        )

    active_model = model or config.llm.default_model
    store = replay_store or ReplayStore(DEFAULT_REPLAY_DIR)
    cap = spend_cap or SpendCap(limit_usd=config.llm.max_run_cost_usd)
    system_prompt = (PROMPTS_DIR / "extract_v1.md").read_text(encoding="utf-8")
    p_hash = prompt_sha(system_prompt)
    user_prompt = _build_extract_user_prompt(email, po, config)

    call_res: LLMCallResult | None = None
    try:
        call_res = call_with_replay_and_cap(
            email_id=email.email_id,
            call_kind="extract",
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=active_model,
            max_tokens=2048,
            config=config,
            replay_store=store,
            provider=provider,
            spend_cap=cap,
            replay_only=replay_only,
        )
        if call_res.stop_reason == "max_tokens":
            raise ValueError("LLM output truncated at max_tokens")

        parsed = _parse_json_object(call_res.raw_text)
        parsed["po_id"] = po.po_id
        extraction = EmailExtraction.model_validate({**parsed, "quote_verified": False})
        extraction.quote_verified = verify_quote(extraction.evidence_quote, email.body)
        if not extraction.quote_verified:
            extraction.failure_reason = "quote_unverified"
        if llm_log_path is not None:
            append_llm_log(
                llm_log_path,
                email_id=email.email_id,
                model=active_model,
                call_kind="extract",
                prompt_hash=p_hash,
                result=call_res,
                quote_verified=extraction.quote_verified,
                error_type=None if extraction.quote_verified else "quote_unverified",
            )
        return extraction, call_res
    except (KeyError, SpendCapExceededError):
        # Never swallow replay misses or hard spend-cap aborts!
        raise
    except Exception as exc:
        is_trunc = call_res is not None and call_res.stop_reason == "max_tokens"
        failure_reason = (
            "truncated_max_tokens"
            if is_trunc
            else ("parse_error" if call_res is not None else "provider_error")
        )
        if llm_log_path is not None:
            append_llm_log(
                llm_log_path,
                email_id=email.email_id,
                model=active_model,
                call_kind="extract",
                prompt_hash=p_hash,
                result=call_res,
                quote_verified=False,
                error_type=failure_reason,
                error_message=f"{type(exc).__name__}: {exc}",
            )
        # Fail safe (Q2): route to manual_review and count as a miss in eval.
        return (
            EmailExtraction(
                po_id=po.po_id,
                current_step="manufacture",
                step_blocked=False,
                blocker_owner="none",
                claimed_delivery_date=None,
                step_expected_done_date=None,
                date_precision="none",
                evidence_quote="",
                confidence=0.0,
                quote_verified=False,
                is_noise_skipped=False,
                failure_reason=failure_reason,
            ),
            call_res,
        )


def draft_message(
    po: PurchaseOrder,
    extraction: EmailExtraction,
    schedule: ScheduleAssessment,
    config: ProjectConfig,
    *,
    email_id: str,
    model: str | None = None,
    replay_store: ReplayStore | None = None,
    provider: LLMProvider | None = None,
    spend_cap: SpendCap | None = None,
    replay_only: bool = True,
    llm_log_path: Path | None = None,
) -> tuple[DraftMessage | None, LLMCallResult | None]:
    """Draft a tailored message strictly AFTER code has picked the action and recipient."""
    if schedule.action in ("do_nothing", "manual_review"):
        return None, None

    active_model = model or config.llm.default_model
    store = replay_store or ReplayStore(DEFAULT_REPLAY_DIR)
    cap = spend_cap or SpendCap(limit_usd=config.llm.max_run_cost_usd)
    system_prompt = (PROMPTS_DIR / "draft_v1.md").read_text(encoding="utf-8")
    p_hash = prompt_sha(system_prompt)
    user_prompt = _build_draft_user_prompt(po, extraction, schedule)

    call_res = call_with_replay_and_cap(
        email_id=email_id,
        call_kind="draft",
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        model=active_model,
        max_tokens=2048,
        config=config,
        replay_store=store,
        provider=provider,
        spend_cap=cap,
        replay_only=replay_only,
    )
    parsed = _parse_json_object(call_res.raw_text)
    draft = DraftMessage(
        po_id=po.po_id,
        action=schedule.action,
        recipient=schedule.recipient,
        subject=str(parsed.get("subject", f"{schedule.action.upper()}: {po.po_id} ({po.item})")),
        body=str(parsed.get("body", "")).strip(),
    )
    if llm_log_path is not None:
        append_llm_log(
            llm_log_path,
            email_id=email_id,
            model=active_model,
            call_kind="draft",
            prompt_hash=p_hash,
            result=call_res,
            quote_verified=None,
            error_type=None,
        )
    return draft, call_res


def _build_extract_user_prompt(email: VendorEmail, po: PurchaseOrder, config: ProjectConfig) -> str:
    return (
        f"Reference today: {config.reference_today.isoformat()}\n"
        f"PO ID: {po.po_id}\n"
        f"Item: {po.item}\n"
        f"Vendor: {po.vendor}\n"
        f"Region: {po.region}\n"
        f"ERP promised delivery: {po.promised_date.isoformat()}\n"
        f"Site need-by date: {po.need_by_date.isoformat()}\n"
        f"Email sent date: {email.sent_date.isoformat()}\n"
        f"Email subject: {email.subject}\n"
        f"Email body:\n{email.body}\n"
    )


def _build_draft_user_prompt(
    po: PurchaseOrder, extraction: EmailExtraction, schedule: ScheduleAssessment
) -> str:
    return (
        f"Action chosen by code: {schedule.action}\n"
        f"Recipient: {schedule.recipient}\n"
        f"PO ID: {po.po_id} ({po.item}, vendor: {po.vendor})\n"
        f"Blocker owner: {extraction.blocker_owner}\n"
        f"Current step: {extraction.current_step}\n"
        f"Verified email quote: {extraction.evidence_quote}\n"
        f"Recomputed projected arrival: {schedule.projected_arrival_date.isoformat()}\n"
        f"Site need-by date: {po.need_by_date.isoformat()}\n"
        f"Remaining float: {schedule.remaining_float_days:+d} days\n"
    )


def _parse_json_object(raw_text: str) -> dict[str, Any]:
    try:
        loaded = json.loads(raw_text)
        if isinstance(loaded, dict):
            return loaded
    except json.JSONDecodeError:
        pass
    match = _JSON_OBJ_RE.search(raw_text)
    if not match:
        raise ValueError("No JSON object found in LLM output")
    loaded = json.loads(match.group(0))
    if not isinstance(loaded, dict):
        raise ValueError("Parsed JSON is not an object")
    return loaded
