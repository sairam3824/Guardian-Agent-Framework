from __future__ import annotations

from typing import Any

from guardian_agent.core.types import GuardianContext, RuleOutcome


class BaseRule:
    """Base class for all guardrail rules."""

    name = "BaseRule"

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        return RuleOutcome()

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        return RuleOutcome()

    def update_metadata(self, ctx: GuardianContext, metadata: dict[str, Any]) -> None:
        ctx.metadata.update(metadata)
