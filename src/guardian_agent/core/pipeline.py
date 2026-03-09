from __future__ import annotations

import inspect
import time
from collections.abc import Callable

from guardian_agent.core.types import GuardianContext, RuleAction, RuleEvent, RuleOutcome
from guardian_agent.rules.base import BaseRule

Callback = Callable[[RuleEvent], None]


class Pipeline:
    def __init__(
        self,
        *,
        rules: list[BaseRule],
        on_violation: str,
        on_rule_error: str = "escalate",
        rule_policies: dict[str, str] | None = None,
        on_violation_callback: Callback | None = None,
        on_escalation_callback: Callback | None = None,
        on_budget_warning_callback: Callback | None = None,
    ) -> None:
        self.rules = rules
        self.on_violation = on_violation
        self.on_rule_error = on_rule_error
        self.rule_policies = rule_policies or {}
        self.on_violation_callback = on_violation_callback
        self.on_escalation_callback = on_escalation_callback
        self.on_budget_warning_callback = on_budget_warning_callback

    def run_input(self, ctx: GuardianContext) -> list[RuleEvent]:
        return self._run_stage("input", ctx)

    def run_output(self, ctx: GuardianContext) -> list[RuleEvent]:
        return self._run_stage("output", ctx)

    async def arun_input(self, ctx: GuardianContext) -> list[RuleEvent]:
        return await self._arun_stage("input", ctx)

    async def arun_output(self, ctx: GuardianContext) -> list[RuleEvent]:
        return await self._arun_stage("output", ctx)

    def _policy_for(self, rule_name: str) -> str:
        return self.rule_policies.get(rule_name, self.on_violation)

    def _normalize(self, rule_name: str, outcome: RuleOutcome) -> RuleOutcome:
        if outcome.action == RuleAction.WARN:
            policy = self._policy_for(rule_name)
            if policy == "block":
                return RuleOutcome(action=RuleAction.BLOCK, message=outcome.message, data=outcome.data)
            if policy == "escalate":
                return RuleOutcome(action=RuleAction.ESCALATE, message=outcome.message, data=outcome.data)
        return outcome

    def _rule_error_outcome(self, rule_name: str, exc: Exception) -> RuleOutcome:
        action_map = {
            "warn": RuleAction.WARN,
            "block": RuleAction.BLOCK,
            "escalate": RuleAction.ESCALATE,
        }
        action = action_map.get(self.on_rule_error, RuleAction.ESCALATE)
        return RuleOutcome(
            action=action,
            message=f"Rule execution failed in {rule_name}: {type(exc).__name__}: {exc}",
            data={"rule_error": True, "error_type": type(exc).__name__},
        )

    def _emit_callback(self, event: RuleEvent) -> None:
        if event.action in {RuleAction.WARN, RuleAction.BLOCK} and self.on_violation_callback:
            self.on_violation_callback(event)
        if event.action == RuleAction.ESCALATE and self.on_escalation_callback:
            self.on_escalation_callback(event)
        if event.data.get("budget_warning") and self.on_budget_warning_callback:
            self.on_budget_warning_callback(event)

    def _run_stage(self, stage: str, ctx: GuardianContext) -> list[RuleEvent]:
        events: list[RuleEvent] = []
        for rule in self.rules:
            method = rule.on_input if stage == "input" else rule.on_output
            started = time.perf_counter()
            try:
                outcome = method(ctx)
                if inspect.isawaitable(outcome):
                    raise RuntimeError("Async rule used in sync invoke; use ainvoke().")
            except Exception as exc:  # pragma: no cover - covered via behavior tests
                outcome = self._rule_error_outcome(rule.name, exc)
            duration_ms = (time.perf_counter() - started) * 1000.0
            normalized = self._normalize(rule.name, outcome)
            event = RuleEvent.from_outcome(
                stage=stage,
                rule_name=rule.name,
                outcome=normalized,
                duration_ms=duration_ms,
            )
            events.append(event)
            if normalized.action != RuleAction.PASS:
                self._emit_callback(event)
            if normalized.action in {RuleAction.BLOCK, RuleAction.ESCALATE}:
                break
        return events

    async def _arun_stage(self, stage: str, ctx: GuardianContext) -> list[RuleEvent]:
        events: list[RuleEvent] = []
        for rule in self.rules:
            method = rule.on_input if stage == "input" else rule.on_output
            started = time.perf_counter()
            try:
                outcome = method(ctx)
                if inspect.isawaitable(outcome):
                    outcome = await outcome
            except Exception as exc:  # pragma: no cover - covered via behavior tests
                outcome = self._rule_error_outcome(rule.name, exc)
            duration_ms = (time.perf_counter() - started) * 1000.0
            normalized = self._normalize(rule.name, outcome)
            event = RuleEvent.from_outcome(
                stage=stage,
                rule_name=rule.name,
                outcome=normalized,
                duration_ms=duration_ms,
            )
            events.append(event)
            if normalized.action != RuleAction.PASS:
                self._emit_callback(event)
            if normalized.action in {RuleAction.BLOCK, RuleAction.ESCALATE}:
                break
        return events
