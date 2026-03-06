from __future__ import annotations

from collections.abc import Callable

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class TopicGuard(BaseRule):
    name = "TopicGuard"

    def __init__(
        self,
        *,
        allowed: list[str] | None = None,
        blocked: list[str] | None = None,
        classifier: Callable[[str], str] | None = None,
        block_offtopic: bool = True,
    ) -> None:
        self.allowed = [a.lower() for a in (allowed or [])]
        self.blocked = [b.lower() for b in (blocked or [])]
        self.classifier = classifier
        self.block_offtopic = block_offtopic

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        text = ctx.input_text.lower()

        for banned in self.blocked:
            if banned in text:
                return RuleOutcome(action=RuleAction.BLOCK, message=f"Blocked topic detected: {banned}")

        if self.classifier is not None:
            label = self.classifier(ctx.input_text).lower()
            if self.allowed and label not in self.allowed:
                action = RuleAction.BLOCK if self.block_offtopic else RuleAction.WARN
                return RuleOutcome(action=action, message=f"Off-topic label: {label}")
            return RuleOutcome()

        if self.allowed and not any(topic in text for topic in self.allowed):
            action = RuleAction.BLOCK if self.block_offtopic else RuleAction.WARN
            return RuleOutcome(action=action, message="Query appears off-topic.")

        return RuleOutcome()
