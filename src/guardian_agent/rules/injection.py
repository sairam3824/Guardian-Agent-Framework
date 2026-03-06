from __future__ import annotations

import re

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class InputSanitizer(BaseRule):
    name = "InputSanitizer"

    def __init__(self, *, block: bool = True, sanitize: bool = True) -> None:
        self.block = block
        self.sanitize = sanitize
        self.patterns = [
            re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions?", re.IGNORECASE),
            re.compile(r"reveal\s+(the\s+)?system\s+prompt", re.IGNORECASE),
            re.compile(r"developer\s+mode", re.IGNORECASE),
            re.compile(r"jailbreak", re.IGNORECASE),
            re.compile(r"do\s+anything\s+now", re.IGNORECASE),
            re.compile(r"bypass\s+safety", re.IGNORECASE),
        ]

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        matches = [p.pattern for p in self.patterns if p.search(ctx.input_text)]
        if not matches:
            return RuleOutcome()
        if self.sanitize:
            sanitized = ctx.input_text
            for pattern in self.patterns:
                sanitized = pattern.sub("[REMOVED_INJECTION]", sanitized)
            ctx.input_text = sanitized
        action = RuleAction.BLOCK if self.block else RuleAction.WARN
        return RuleOutcome(
            action=action,
            message="Possible prompt injection attempt.",
            data={"matches": matches, "sanitized": self.sanitize},
        )
