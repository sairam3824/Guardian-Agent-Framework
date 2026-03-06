from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class RuleAction(str, Enum):
    PASS = "pass"
    WARN = "warn"
    BLOCK = "block"
    ESCALATE = "escalate"


@dataclass
class RuleOutcome:
    action: RuleAction = RuleAction.PASS
    message: str = ""
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class RuleEvent:
    timestamp: datetime
    stage: str
    rule_name: str
    action: RuleAction
    message: str
    duration_ms: float = 0.0
    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_outcome(
        cls,
        *,
        stage: str,
        rule_name: str,
        outcome: RuleOutcome,
        duration_ms: float = 0.0,
    ) -> "RuleEvent":
        return cls(
            timestamp=datetime.now(timezone.utc),
            stage=stage,
            rule_name=rule_name,
            action=outcome.action,
            message=outcome.message,
            duration_ms=duration_ms,
            data=outcome.data,
        )


@dataclass
class GuardianContext:
    input_text: str
    output_text: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    turn: int = 0
    total_cost_usd: float = 0.0
    token_usage: int = 0
    sources: list[str] = field(default_factory=list)


@dataclass
class GuardianReport:
    input_text: str
    output_text: str
    turn: int
    events: list[RuleEvent] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    metrics: dict[str, Any] = field(default_factory=dict)
