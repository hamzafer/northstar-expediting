"""Extraction deep module: cost-gating, structured email extraction, quote check, and drafting."""

import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Literal

import anthropic
import openai

from northstar.config import REPO_ROOT, ProjectConfig, UnknownModelPricingError
from northstar.extraction.providers import (
    LLMCallResult,
    LLMProvider,
    ReplayMissError,
    ReplayStore,
    append_llm_log,
    call_with_replay_and_cap,
    replay_key_hash,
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
EXTRACT_PROMPT = "extract_v2.md"
DRAFT_PROMPT = "draft_v2.md"
_FATAL_ERRORS: tuple[type[BaseException], ...] = (
    ReplayMissError,
    SpendCapExceededError,
    UnknownModelPricingError,
    anthropic.AuthenticationError,
    anthropic.PermissionDeniedError,
    anthropic.NotFoundError,
    openai.AuthenticationError,
    openai.PermissionDeniedError,
    openai.NotFoundError,
)
DEFAULT_REPLAY_DIR = REPO_ROOT / "model-output"

# Auto-reply markers, matched only where mail systems put them: the subject line, the sender
# address, or the very first line of a short body. A real update whose signature says
# "out of office next Friday" is NOT noise.
_NOISE_SUBJECT_MARKERS = (
    "automatic reply",
    "auto-reply",
    "autoreply",
    "out of office",
    "out of the office",
    "read receipt",
    "delivery status notification",
    "undeliverable",
    "abwesenheitsnotiz",
    "automatische antwort",
    "automatisk svar",
    "fraværsmelding",
    "réponse automatique",
)
# Prefixes mail clients put at the very start of a receipt's subject ("Read: ...").
_NOISE_SUBJECT_PREFIXES = ("auto:", "read:", "delivered:")
# Only bounce/system senders. Supplier portals often send real status from no-reply addresses.
_NOISE_SENDER_MARKERS = ("mailer-daemon", "postmaster")
_NOISE_FIRST_LINE_MARKERS = (
    "i am out of the office",
    "i'm out of the office",
    "i am currently out of",
    "i'm currently out of",
    "this is an automatic",
    "this is an automated",
    "your message was read",
    "your message has been delivered",
)
_NOISE_MAX_BODY_CHARS = 600
_JSON_OBJ_RE = re.compile(r"\{[\s\S]*\}")


class FatalLLMError(RuntimeError):
    """A failure that must stop the run (bad key, unknown model or price), never become a review."""


def is_ooo_noise(email: VendorEmail) -> bool:
    """Deterministic cost gate: skip automated replies and receipts (0 tokens).

    Checks the subject, the sender, and the first line of a short body only.
    """
    subject = email.subject.strip().lower()
    if any(marker in subject for marker in _NOISE_SUBJECT_MARKERS):
        return True
    if subject.startswith(_NOISE_SUBJECT_PREFIXES):
        return True
    sender = email.sender.lower()
    if any(marker in sender for marker in _NOISE_SENDER_MARKERS):
        return True
    body = email.body.strip()
    if len(body) > _NOISE_MAX_BODY_CHARS:
        return False
    first_line = next((ln.strip().lower() for ln in body.splitlines() if ln.strip()), "")
    return any(first_line.startswith(marker) for marker in _NOISE_FIRST_LINE_MARKERS)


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
    system_prompt = (PROMPTS_DIR / EXTRACT_PROMPT).read_text(encoding="utf-8")
    user_prompt = extract_user_prompt(email, po, config)
    p_hash = replay_key_hash(system_prompt, user_prompt)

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
    except _FATAL_ERRORS as exc:
        # Replay misses, spend-cap aborts, bad keys and unknown prices stop the run loudly.
        if llm_log_path is not None:
            append_llm_log(
                llm_log_path,
                email_id=email.email_id,
                model=active_model,
                call_kind="extract",
                prompt_hash=p_hash,
                result=call_res,
                quote_verified=False,
                error_type="fatal",
                error_message=f"{type(exc).__name__}: {exc}",
            )
        if isinstance(exc, (ReplayMissError, SpendCapExceededError)):
            raise
        raise FatalLLMError(f"{type(exc).__name__}: {exc}") from exc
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
    system_prompt = (PROMPTS_DIR / DRAFT_PROMPT).read_text(encoding="utf-8")
    user_prompt = draft_user_prompt(po, extraction, schedule)
    p_hash = replay_key_hash(system_prompt, user_prompt)
    draft_action = schedule.action
    fallback_subject = f"{po.po_id} ({po.item})"

    call_res: LLMCallResult | None = None
    try:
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
        if call_res.stop_reason == "max_tokens":
            raise ValueError("LLM output truncated at max_tokens")
        parsed = _parse_json_object(call_res.raw_text)
        body = str(parsed.get("body", "")).strip()
        if not body:
            raise ValueError("Draft JSON has an empty body")
        draft = DraftMessage(
            po_id=po.po_id,
            action=draft_action,
            recipient=schedule.recipient,
            subject=str(parsed.get("subject") or fallback_subject),
            body=body,
        )
    except _FATAL_ERRORS as exc:
        if llm_log_path is not None:
            append_llm_log(
                llm_log_path,
                email_id=email_id,
                model=active_model,
                call_kind="draft",
                prompt_hash=p_hash,
                result=call_res,
                error_type="fatal",
                error_message=f"{type(exc).__name__}: {exc}",
            )
        if isinstance(exc, (ReplayMissError, SpendCapExceededError)):
            raise
        raise FatalLLMError(f"{type(exc).__name__}: {exc}") from exc
    except Exception as exc:
        is_trunc = call_res is not None and call_res.stop_reason == "max_tokens"
        reason: Literal["truncated_max_tokens", "parse_error", "provider_error"] = (
            "truncated_max_tokens"
            if is_trunc
            else ("parse_error" if call_res is not None else "provider_error")
        )
        if llm_log_path is not None:
            append_llm_log(
                llm_log_path,
                email_id=email_id,
                model=active_model,
                call_kind="draft",
                prompt_hash=p_hash,
                result=call_res,
                error_type=reason,
                error_message=f"{type(exc).__name__}: {exc}",
            )
        # The action still stands (code chose it); the person writes the message themselves.
        return (
            DraftMessage(
                po_id=po.po_id,
                action=draft_action,
                recipient=schedule.recipient,
                subject=fallback_subject,
                body="",
                failure_reason=reason,
            ),
            call_res,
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


def extract_user_prompt(email: VendorEmail, po: PurchaseOrder, config: ProjectConfig) -> str:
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


def draft_user_prompt(
    po: PurchaseOrder, extraction: EmailExtraction, schedule: ScheduleAssessment
) -> str:
    arrival = _human_date(schedule.projected_arrival_date)
    if schedule.date_confidence == "vague":
        arrival = f"uncertain, at the earliest {arrival} (supplier said: {schedule.vague_phrase})"
    return (
        f"Action chosen by code: {_ACTION_WORDS[schedule.action]}\n"
        f"Recipient: {_RECIPIENT_WORDS[schedule.recipient]}\n"
        f"PO: {po.po_id} ({po.item}), supplier {po.vendor}\n"
        f"Current step: {extraction.current_step.replace('_', ' ')}\n"
        f"Who is blocking: {extraction.blocker_owner.replace('_', ' ')}\n"
        f"Verified quote from the supplier's email: {extraction.evidence_quote}\n"
        f"Projected arrival: {arrival}\n"
        f"Needed on site: {_human_date(po.need_by_date)}\n"
        f"Spare days: {schedule.remaining_float_days:+d}\n"
    )


_ACTION_WORDS = {
    "escalate": "escalate to the project manager",
    "chase_vendor": "ask the supplier for a firm date",
    "nudge_internal": "nudge our own engineer who is holding the step",
    "do_nothing": "no action",
    "manual_review": "hold for a person",
}
_RECIPIENT_WORDS = {
    "project_manager": "the project manager",
    "vendor": "the supplier",
    "internal_engineer": "the NorthStar engineer",
    "expediter": "the expediter",
    "none": "nobody",
}


def _human_date(value: date) -> str:
    return f"{value.day} {value.strftime('%b')}"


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
