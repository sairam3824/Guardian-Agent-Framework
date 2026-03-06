from __future__ import annotations

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class HumanEscalation(BaseRule):
    name = "HumanEscalation"

    def __init__(self, *, trigger: str = "uncertain", confidence_threshold: float = 0.4) -> None:
        if not trigger.strip():
            raise ValueError("trigger must be a non-empty string.")
        self.trigger = trigger.lower()
        self.confidence_threshold = confidence_threshold

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        text = ctx.output_text.lower()
        confidence = ctx.metadata.get("confidence")

        if isinstance(confidence, (int, float)) and float(confidence) < self.confidence_threshold:
            return RuleOutcome(
                action=RuleAction.ESCALATE,
                message=f"Low confidence ({float(confidence):.2f}); requires human review.",
            )

        uncertainty_markers = [self.trigger, "not sure", "i may be wrong", "cannot verify", "unclear"]
        if any(marker in text for marker in uncertainty_markers):
            return RuleOutcome(action=RuleAction.ESCALATE, message="Model uncertainty detected.")

        return RuleOutcome()
