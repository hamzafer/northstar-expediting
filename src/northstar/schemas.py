"""Core domain schemas and discriminated unions (no representable illegal states)."""

from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from northstar.config import Region, StepDurations

StepName = Literal["drawing_approval", "manufacture", "inspection", "shipping", "delivered"]
BlockerOwner = Literal[
    "vendor",
    "vendor_sub_supplier",
    "third_party_inspector",
    "northstar_internal",
    "external_customs",
    "none",
]
DatePrecision = Literal["exact", "vague", "none"]
ActionKind = Literal["do_nothing", "chase_vendor", "nudge_internal", "escalate", "manual_review"]
ScenarioBucket = Literal[
    "on_track",
    "openly_late",
    "hidden_step_slip",
    "late_with_float",
    "vague_date",
    "ooo_noise",
]
LeadTimeSource = Literal["po_schedule", "estimated_fallback"]
DecisionKind = Literal["approved_as_is", "edited", "rejected"]
RejectReason = Literal[
    "false_alarm",
    "wrong_step_or_date",
    "wrong_recipient",
    "already_handled_offline",
    "quote_misread",
]


class PurchaseOrder(BaseModel):
    """Cleaned, validated Purchase Order ready for deterministic scheduling."""

    po_id: str
    item: str
    vendor: str
    region: Region
    equipment_type: str
    promised_date: date
    need_by_date: date
    activity_float_days: int = Field(ge=0)
    last_contact_date: date
    plan_start_date: date
    step_durations: StepDurations
    lead_time_source: LeadTimeSource = "po_schedule"
    # Display only (the Needs you money line). Never put this in an LLM prompt: prompts are
    # replay-cache keys, see extraction/service.py.
    order_value_usd: int | None = Field(default=None, ge=0)


class VendorEmail(BaseModel):
    """Incoming email from the project's read-only shared expediting mailbox."""

    email_id: str
    po_id: str | None = None
    sender: str
    sent_date: date
    subject: str
    body: str
    round: Literal[1, 2] = 1


class EmailExtraction(BaseModel):
    """Structured facts read from a single vendor email by the LLM."""

    po_id: str
    current_step: StepName
    step_blocked: bool
    blocker_owner: BlockerOwner
    claimed_delivery_date: date | None = None
    step_expected_done_date: date | None = None
    blocked_until_date: date | None = None
    date_precision: DatePrecision
    vague_window_start: date | None = None
    vague_window_end: date | None = None
    vague_phrase: str | None = None
    evidence_quote: str
    confidence: float = Field(ge=0.0, le=1.0)
    quote_verified: bool = False
    is_noise_skipped: bool = False
    failure_reason: (
        Literal["truncated_max_tokens", "parse_error", "provider_error", "quote_unverified"] | None
    ) = None


DateConfidence = Literal["firm", "vague", "erp_only"]


class ScheduleAssessment(BaseModel):
    """Deterministic 4-step domino math and routing outcome."""

    po_id: str
    projected_arrival_date: date
    remaining_float_days: int
    date_confidence: DateConfidence = "firm"
    vague_phrase: str | None = None
    action: ActionKind
    recipient: Literal["none", "vendor", "internal_engineer", "project_manager", "expediter"]
    math_trace: list[str]
    rules_baseline_action: ActionKind


class DraftMessage(BaseModel):
    """Tailored follow-up drafted by the LLM strictly after code picks the action."""

    po_id: str
    action: Literal["chase_vendor", "nudge_internal", "escalate"]
    recipient: str
    subject: str
    body: str
    failure_reason: Literal["truncated_max_tokens", "parse_error", "provider_error"] | None = None


# --- Discriminated Union: Action Outcomes ---


class DoNothingOutcome(BaseModel):
    kind: Literal["do_nothing"] = "do_nothing"
    reason: str


class ChaseVendorOutcome(BaseModel):
    kind: Literal["chase_vendor"] = "chase_vendor"
    reason: str
    draft: DraftMessage


class NudgeInternalOutcome(BaseModel):
    kind: Literal["nudge_internal"] = "nudge_internal"
    reason: str
    draft: DraftMessage


class EscalateOutcome(BaseModel):
    kind: Literal["escalate"] = "escalate"
    reason: str
    remaining_float_days: int
    draft: DraftMessage


class ManualReviewOutcome(BaseModel):
    kind: Literal["manual_review"] = "manual_review"
    reason: str
    raw_email_id: str


ActionOutcome = Annotated[
    DoNothingOutcome
    | ChaseVendorOutcome
    | NudgeInternalOutcome
    | EscalateOutcome
    | ManualReviewOutcome,
    Field(discriminator="kind"),
]


# --- Discriminated Union: Explicit PO Lifecycle States ---


class IngestedState(BaseModel):
    state: Literal["ingested"] = "ingested"
    raw_po_id: str


class CleanedState(BaseModel):
    state: Literal["cleaned"] = "cleaned"
    po: PurchaseOrder


class ExtractedState(BaseModel):
    state: Literal["extracted"] = "extracted"
    po: PurchaseOrder
    extraction: EmailExtraction


class ScheduledState(BaseModel):
    state: Literal["scheduled"] = "scheduled"
    po: PurchaseOrder
    extraction: EmailExtraction
    schedule: ScheduleAssessment


class ClosedNoActionState(BaseModel):
    state: Literal["closed_no_action"] = "closed_no_action"
    po: PurchaseOrder
    schedule: ScheduleAssessment


class DraftedState(BaseModel):
    state: Literal["drafted"] = "drafted"
    po: PurchaseOrder
    extraction: EmailExtraction
    schedule: ScheduleAssessment
    outcome: ActionOutcome


class QueuedState(BaseModel):
    state: Literal["queued"] = "queued"
    po: PurchaseOrder
    extraction: EmailExtraction | None = None
    schedule: ScheduleAssessment
    outcome: ActionOutcome


class HumanDecision(BaseModel):
    po_id: str
    decision: DecisionKind
    reviewer: str = "Mara K."
    decided_at: datetime
    edited_body: str | None = None
    reject_reason: RejectReason | None = None
    field_diff: dict[str, tuple[str, str]] = Field(default_factory=dict)


class DecidedState(BaseModel):
    state: Literal["decided"] = "decided"
    po: PurchaseOrder
    schedule: ScheduleAssessment
    outcome: ActionOutcome
    decision: HumanDecision


class Round2UpdatedState(BaseModel):
    state: Literal["round2_updated"] = "round2_updated"
    po: PurchaseOrder
    previous_action: ActionKind
    updated_schedule: ScheduleAssessment
    round2_email_id: str


POLifecycleState = Annotated[
    IngestedState
    | CleanedState
    | ExtractedState
    | ScheduledState
    | ClosedNoActionState
    | DraftedState
    | QueuedState
    | DecidedState
    | Round2UpdatedState,
    Field(discriminator="state"),
]


# --- Cleaning & Eval Schemas ---


class CleaningIssue(BaseModel):
    po_id: str
    field: str
    issue_type: Literal["duplicate", "normalized", "missing_fallback", "dropped"]
    original_value: str | None
    resolved_value: str | None
    detail: str


class CleaningReport(BaseModel):
    total_raw: int
    accepted: int
    dropped: int
    issues: list[CleaningIssue]

    def summary_by_type(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for issue in self.issues:
            counts[issue.issue_type] = counts.get(issue.issue_type, 0) + 1
        return counts


class CleanResult(BaseModel):
    cleaned: list[PurchaseOrder]
    dropped: list[dict[str, object]]
    report: CleaningReport


class GroundTruthRecord(BaseModel):
    """Answer key for a single held-out evaluation email."""

    email_id: str
    po_id: str
    bucket: ScenarioBucket
    expected_step: StepName | None = None
    expected_blocker_owner: BlockerOwner = "none"
    expected_action: ActionKind
    is_critical_slip: bool
    is_ooo_noise: bool = False
