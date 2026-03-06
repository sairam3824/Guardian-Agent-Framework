from __future__ import annotations

import re

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class OutputFilter(BaseRule):
    name = "OutputFilter"

    def __init__(self, *, block_patterns: list[str], case_sensitive: bool = False, block: bool = True) -> None:
        flags = 0 if case_sensitive else re.IGNORECASE
        self.patterns = [re.compile(p, flags=flags) for p in block_patterns]
        self.block = block

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        hits = [p.pattern for p in self.patterns if p.search(ctx.output_text)]
        if not hits:
            return RuleOutcome()
        action = RuleAction.BLOCK if self.block else RuleAction.WARN
        return RuleOutcome(action=action, message=f"Sensitive pattern(s) found: {hits}", data={"patterns": hits})
