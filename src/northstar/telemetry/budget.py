"""Hard spend cap enforced before and after every live LLM call."""

from dataclasses import dataclass, field


class SpendCapExceededError(RuntimeError):
    """Raised when a live LLM run would exceed or has exceeded its USD budget."""


@dataclass
class SpendCap:
    """Tracks cumulative USD spend for a run and aborts before exceeding `limit_usd`."""

    limit_usd: float = 50.0
    spent_usd: float = 0.0
    calls: int = 0
    history: list[tuple[str, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.limit_usd <= 0:
            raise ValueError("limit_usd must be positive")

    @property
    def remaining_usd(self) -> float:
        return max(0.0, self.limit_usd - self.spent_usd)

    def check_before_call(self, estimated_cost_usd: float = 0.0) -> None:
        """Abort before sending a live request if the cap is reached or would be exceeded."""
        if estimated_cost_usd < 0:
            raise ValueError("estimated_cost_usd cannot be negative")
        if (
            self.spent_usd >= self.limit_usd
            or (self.spent_usd + estimated_cost_usd) > self.limit_usd
        ):
            raise SpendCapExceededError(
                f"Spend cap hit: spent=${self.spent_usd:.4f}, "
                f"estimated=${estimated_cost_usd:.4f}, limit=${self.limit_usd:.2f}"
            )

    def record(self, model: str, actual_cost_usd: float) -> None:
        """Record actual cost after a call and abort immediately if the cap is now reached."""
        if actual_cost_usd < 0:
            raise ValueError("actual_cost_usd cannot be negative")
        self.spent_usd += actual_cost_usd
        self.calls += 1
        self.history.append((model, actual_cost_usd))
        if self.spent_usd > self.limit_usd:
            raise SpendCapExceededError(
                f"Spend cap exceeded after {model} call: "
                f"spent=${self.spent_usd:.4f}, limit=${self.limit_usd:.2f}"
            )
