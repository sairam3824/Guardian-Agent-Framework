from __future__ import annotations

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class MaxTurns(BaseRule):
    name = "MaxTurns"

    def __init__(self, *, limit: int = 20) -> None:
        self.limit = limit

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        if ctx.turn > self.limit:
            return RuleOutcome(
                action=RuleAction.BLOCK,
                message=f"Turn limit exceeded ({ctx.turn}/{self.limit}).",
            )
        return RuleOutcome()
