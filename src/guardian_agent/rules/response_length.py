from __future__ import annotations

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class ResponseLength(BaseRule):
    name = "ResponseLength"

    def __init__(
        self,
        *,
        min_chars: int | None = None,
        max_chars: int | None = None,
        by_words: bool = False,
        block: bool = False,
    ) -> None:
        self.min_chars = min_chars
        self.max_chars = max_chars
        self.by_words = by_words
        self.block = block

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        length = len(ctx.output_text.split()) if self.by_words else len(ctx.output_text)
        unit = "words" if self.by_words else "chars"

        if self.min_chars is not None and length < self.min_chars:
            action = RuleAction.BLOCK if self.block else RuleAction.WARN
            return RuleOutcome(action=action, message=f"Response too short ({length} {unit}).")

        if self.max_chars is not None and length > self.max_chars:
            action = RuleAction.BLOCK if self.block else RuleAction.WARN
            return RuleOutcome(action=action, message=f"Response too long ({length} {unit}).")

        return RuleOutcome()
