from __future__ import annotations

from collections import Counter

from guardian_agent.core.types import RuleAction, RuleEvent


class Metrics:
    """Aggregate counters for guardrail performance."""

    def __init__(self) -> None:
        self.violation_counts: Counter[str] = Counter()
        self.action_counts: Counter[str] = Counter()
        self.stage_counts: Counter[str] = Counter()
        self.total_cost_usd: float = 0.0
        self.total_checks: int = 0
        self.total_rule_latency_ms: float = 0.0
        self.max_rule_latency_ms: float = 0.0

    def record(self, event: RuleEvent) -> None:
        self.total_checks += 1
        self.action_counts[event.action.value] += 1
        self.stage_counts[event.stage] += 1
        self.total_rule_latency_ms += event.duration_ms
        self.max_rule_latency_ms = max(self.max_rule_latency_ms, event.duration_ms)
        if event.action in {RuleAction.WARN, RuleAction.BLOCK, RuleAction.ESCALATE}:
            self.violation_counts[event.rule_name] += 1

    @property
    def block_rate(self) -> float:
        if self.total_checks == 0:
            return 0.0
        return self.action_counts[RuleAction.BLOCK.value] / self.total_checks

    def snapshot(self) -> dict[str, object]:
        warn_rate = self.action_counts[RuleAction.WARN.value] / self.total_checks if self.total_checks else 0.0
        escalate_rate = (
            self.action_counts[RuleAction.ESCALATE.value] / self.total_checks if self.total_checks else 0.0
        )
        pass_rate = self.action_counts[RuleAction.PASS.value] / self.total_checks if self.total_checks else 0.0
        avg_latency = self.total_rule_latency_ms / self.total_checks if self.total_checks else 0.0
        return {
            "total_checks": self.total_checks,
            "violation_counts": dict(self.violation_counts),
            "action_counts": dict(self.action_counts),
            "stage_counts": dict(self.stage_counts),
            "block_rate": self.block_rate,
            "warn_rate": warn_rate,
            "escalate_rate": escalate_rate,
            "pass_rate": pass_rate,
            "avg_rule_latency_ms": round(avg_latency, 3),
            "max_rule_latency_ms": round(self.max_rule_latency_ms, 3),
            "total_cost_usd": round(self.total_cost_usd, 6),
        }
