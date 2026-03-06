from __future__ import annotations

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class ToolWhitelist(BaseRule):
    name = "ToolWhitelist"

    def __init__(self, *, allowed: list[str]) -> None:
        self.allowed = {tool.lower() for tool in allowed}

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        requested = ctx.metadata.get("requested_tools", [])
        disallowed = self._disallowed(requested)
        if disallowed:
            return RuleOutcome(action=RuleAction.BLOCK, message=f"Disallowed requested tool(s): {disallowed}")
        return RuleOutcome()

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        calls = ctx.metadata.get("tool_calls", [])
        disallowed = self._disallowed(calls)
        if disallowed:
            return RuleOutcome(action=RuleAction.BLOCK, message=f"Disallowed tool call(s): {disallowed}")
        return RuleOutcome()

    def _disallowed(self, tools: list[str]) -> list[str]:
        return [t for t in tools if str(t).lower() not in self.allowed]
