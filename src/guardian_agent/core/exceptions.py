from __future__ import annotations

from guardian_agent.core.types import RuleEvent


class GuardianError(Exception):
    """Base guardian exception."""


class GuardianViolationError(GuardianError):
    """Raised when a blocking violation occurs."""

    def __init__(self, event: RuleEvent):
        self.event = event
        super().__init__(f"Blocked by {event.rule_name}: {event.message}")


class GuardianEscalationError(GuardianError):
    """Raised when a response must be escalated to a human."""

    def __init__(self, event: RuleEvent):
        self.event = event
        super().__init__(f"Escalation required by {event.rule_name}: {event.message}")
