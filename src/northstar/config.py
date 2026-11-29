"""Typed project configuration loaded from config/project.json."""

from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

Region = Literal["NA", "EU", "ME", "APAC"]
DateFormat = Literal["MDY", "DMY"]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = REPO_ROOT / "config" / "project.json"


class StepDurations(BaseModel):
    """Calendar-day durations for the 4 sequential milestones behind delivery."""

    drawing_approval: int = Field(gt=0)
    manufacture: int = Field(gt=0)
    inspection: int = Field(gt=0)
    shipping: int = Field(gt=0)

    def remaining_after(self, completed_or_current: str, include_current: bool = True) -> int:
        """Sum calendar days for remaining steps in the 4-step chain."""
        ordered = [
            ("drawing_approval", self.drawing_approval),
            ("manufacture", self.manufacture),
            ("inspection", self.inspection),
            ("shipping", self.shipping),
        ]
        if completed_or_current == "delivered":
            return 0
        for idx, (name, _) in enumerate(ordered):
            if name == completed_or_current:
                start = idx if include_current else idx + 1
                return sum(days for _, days in ordered[start:])
        raise ValueError(f"Unknown step: {completed_or_current}")


class RegionConfig(BaseModel):
    """Regional parsing and routing thresholds."""

    date_format: DateFormat
    escalation_float_days: int = 0
    chase_quiet_days: int = Field(gt=0)


class UnknownModelPricingError(ValueError):
    """Raised when a model has no price in config; a run must stop rather than guess cost."""


class ModelPricing(BaseModel):
    input: float = Field(ge=0.0)
    output: float = Field(ge=0.0)


class LLMConfig(BaseModel):
    default_model: str
    benchmark_models: list[str]
    max_run_cost_usd: float = Field(gt=0.0, default=50.0)
    replay_mode: bool = True
    pricing_per_1m_tokens: dict[str, ModelPricing]

    def estimate_cost_usd(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        *,
        cache_read_input_tokens: int = 0,
        cache_creation_input_tokens: int = 0,
    ) -> float:
        pricing = self.pricing_per_1m_tokens.get(model)
        if pricing is None:
            raise UnknownModelPricingError(
                f"Unknown model pricing: {model!r}; add it to config/project.json"
            )
        effective_input = (
            input_tokens + 0.1 * cache_read_input_tokens + 1.25 * cache_creation_input_tokens
        )
        return (effective_input * pricing.input + output_tokens * pricing.output) / 1_000_000.0


class EvalGates(BaseModel):
    min_critical_slip_recall: float = Field(ge=0.0, le=1.0)
    min_quote_match_rate: float = Field(ge=0.0, le=1.0)
    max_false_alarm_rate: float = Field(ge=0.0, le=1.0)


class ProjectConfig(BaseModel):
    """Single source of configuration for a NorthStar project deployment."""

    project_id: str
    project_name: str
    reference_today: date
    regions: dict[Region, RegionConfig]
    default_lead_times_days: dict[str, StepDurations]
    llm: LLMConfig
    eval_gates: EvalGates


def load_project_config(path: Path | None = None) -> ProjectConfig:
    """Load and validate project configuration at the boundary."""
    target = path or DEFAULT_CONFIG_PATH
    return ProjectConfig.model_validate_json(target.read_text(encoding="utf-8"))
