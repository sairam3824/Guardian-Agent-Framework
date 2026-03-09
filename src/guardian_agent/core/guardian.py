from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any, Literal

from guardian_agent.core.audit import AuditLog
from guardian_agent.core.config import GuardianConfig
from guardian_agent.core.exceptions import GuardianEscalationError, GuardianViolationError
from guardian_agent.core.metrics import Metrics
from guardian_agent.core.pipeline import Pipeline
from guardian_agent.core.types import (
    GuardianContext,
    GuardianReport,
    RuleAction,
    RuleEvent,
    RuleOutcome,
)
from guardian_agent.rules.base import BaseRule


class Guardian:
    """Safety wrapper that adds guardrail rules around any agent-like callable."""

    def __init__(
        self,
        *,
        agent: Any,
        rules: list[BaseRule] | None = None,
        on_violation: Literal["warn", "block", "escalate"] = "warn",
        on_rule_error: Literal["warn", "block", "escalate"] = "escalate",
        on_unauthorized_escalation: Literal["warn", "block", "escalate"] = "block",
        rule_policies: dict[str, str] | None = None,
        on_violation_callback: Callable[[RuleEvent], None] | None = None,
        on_escalation: Callable[[RuleEvent], None] | None = None,
        on_budget_warning: Callable[[RuleEvent], None] | None = None,
        on_unauthorized_escalation_callback: Callable[[RuleEvent], None] | None = None,
        escalation_authenticator: Callable[[GuardianContext], dict[str, Any]] | None = None,
        escalation_authorizer: Callable[[RuleEvent, GuardianContext, dict[str, Any]], bool] | None = None,
        audit_path: str | None = None,
    ) -> None:
        self.agent = agent
        self.rules = rules or []
        self.config = GuardianConfig(
            on_violation=on_violation,
            on_rule_error=on_rule_error,
            on_unauthorized_escalation=on_unauthorized_escalation,
        )
        self.audit_log = AuditLog(path=audit_path)
        self.metrics = Metrics()
        self._turn = 0
        self.on_unauthorized_escalation_callback = on_unauthorized_escalation_callback
        self.escalation_authenticator = escalation_authenticator
        self.escalation_authorizer = escalation_authorizer
        self.pipeline = Pipeline(
            rules=self.rules,
            on_violation=self.config.on_violation,
            on_rule_error=self.config.on_rule_error,
            rule_policies=rule_policies,
            on_violation_callback=on_violation_callback,
            on_escalation_callback=on_escalation,
            on_budget_warning_callback=on_budget_warning,
        )

    def invoke(self, input_data: Any, *, metadata: dict[str, Any] | None = None, **kwargs: Any) -> Any:
        result, _report = self.invoke_with_report(input_data, metadata=metadata, **kwargs)
        return result

    def invoke_with_report(
        self,
        input_data: Any,
        *,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> tuple[Any, GuardianReport]:
        self._turn += 1
        ctx = GuardianContext(input_text=str(input_data), metadata=metadata or {}, turn=self._turn)
        all_events: list[RuleEvent] = []

        input_events = self.pipeline.run_input(ctx)
        all_events.extend(input_events)
        self._record_events(input_events, ctx)
        self._raise_on_terminal_event(input_events, ctx)

        agent_result = self._call_agent(ctx.input_text, **kwargs)
        ctx.output_text, apply_output = self._extract_output_text(agent_result)
        self._enrich_metadata_from_result(ctx, agent_result)

        output_events = self.pipeline.run_output(ctx)
        all_events.extend(output_events)
        self._record_events(output_events, ctx)
        self._raise_on_terminal_event(output_events, ctx)

        final_result = apply_output(ctx.output_text)
        report = self._build_report(ctx, all_events)
        return final_result, report

    async def ainvoke(self, input_data: Any, *, metadata: dict[str, Any] | None = None, **kwargs: Any) -> Any:
        result, _report = await self.ainvoke_with_report(input_data, metadata=metadata, **kwargs)
        return result

    async def ainvoke_with_report(
        self,
        input_data: Any,
        *,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> tuple[Any, GuardianReport]:
        self._turn += 1
        ctx = GuardianContext(input_text=str(input_data), metadata=metadata or {}, turn=self._turn)
        all_events: list[RuleEvent] = []

        input_events = await self.pipeline.arun_input(ctx)
        all_events.extend(input_events)
        self._record_events(input_events, ctx)
        self._raise_on_terminal_event(input_events, ctx)

        agent_result = await self._acall_agent(ctx.input_text, **kwargs)
        ctx.output_text, apply_output = self._extract_output_text(agent_result)
        self._enrich_metadata_from_result(ctx, agent_result)

        output_events = await self.pipeline.arun_output(ctx)
        all_events.extend(output_events)
        self._record_events(output_events, ctx)
        self._raise_on_terminal_event(output_events, ctx)

        final_result = apply_output(ctx.output_text)
        report = self._build_report(ctx, all_events)
        return final_result, report

    def _build_report(self, ctx: GuardianContext, events: list[RuleEvent]) -> GuardianReport:
        return GuardianReport(
            input_text=ctx.input_text,
            output_text=ctx.output_text,
            turn=ctx.turn,
            events=list(events),
            metadata=dict(ctx.metadata),
            metrics=self.metrics.snapshot(),
        )

    def _call_agent(self, input_text: str, **kwargs: Any) -> Any:
        if hasattr(self.agent, "invoke"):
            result = self.agent.invoke(input_text, **kwargs)
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):
                    result.close()
                raise RuntimeError("Agent returned an awaitable in sync invoke; use ainvoke().")
            return result
        if callable(self.agent):
            result = self.agent(input_text, **kwargs)
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):
                    result.close()
                raise RuntimeError("Agent returned an awaitable in sync invoke; use ainvoke().")
            return result
        raise TypeError("Agent must be callable or expose invoke/ainvoke methods.")

    async def _acall_agent(self, input_text: str, **kwargs: Any) -> Any:
        if hasattr(self.agent, "ainvoke"):
            return await self.agent.ainvoke(input_text, **kwargs)
        if hasattr(self.agent, "invoke"):
            result = self.agent.invoke(input_text, **kwargs)
            if inspect.isawaitable(result):
                return await result
            return result
        if callable(self.agent):
            result = self.agent(input_text, **kwargs)
            if inspect.isawaitable(result):
                return await result
            return result
        raise TypeError("Agent must be callable or expose invoke/ainvoke methods.")

    def _extract_output_text(self, result: Any) -> tuple[str, Callable[[str], Any]]:
        if isinstance(result, str):
            return result, lambda new_text: new_text

        if isinstance(result, dict):
            for key in ("output", "result", "content", "text", "answer"):
                if key in result:
                    original = str(result[key])

                    def _apply(new_text: str, *, _result: dict[str, Any] = result, _key: str = key) -> dict[str, Any]:
                        updated = dict(_result)
                        updated[_key] = new_text
                        return updated

                    return original, _apply
            as_text = str(result)
            return as_text, lambda _new_text: result

        if hasattr(result, "content"):
            as_text = str(getattr(result, "content"))

            def _apply_content(new_text: str, *, _result: Any = result) -> Any:
                try:
                    setattr(_result, "content", new_text)
                    return _result
                except Exception:
                    return new_text

            return as_text, _apply_content

        as_text = str(result)
        return as_text, lambda _new_text: result

    def _extract_tool_names(self, tool_calls: list[Any]) -> list[str]:
        names: list[str] = []
        for item in tool_calls:
            if isinstance(item, str):
                names.append(item)
                continue
            if isinstance(item, dict):
                if isinstance(item.get("name"), str):
                    names.append(item["name"])
                    continue
                fn = item.get("function")
                if isinstance(fn, dict) and isinstance(fn.get("name"), str):
                    names.append(fn["name"])
                    continue
            names.append(str(item))
        return names

    def _enrich_metadata_from_result(self, ctx: GuardianContext, result: Any) -> None:
        data = {}
        if isinstance(result, dict):
            data = result
        elif hasattr(result, "model_dump") and callable(result.model_dump):
            data = result.model_dump()
        elif hasattr(result, "dict") and callable(result.dict):
            data = result.dict()
        elif hasattr(result, "response_metadata") and isinstance(result.response_metadata, dict):
            # Known field in LangChain AIMessage
            data = {"response_metadata": result.response_metadata}
        
        if not data:
            return

        if "tool_calls" in data and isinstance(data["tool_calls"], list):
            ctx.metadata["tool_calls"] = self._extract_tool_names(data["tool_calls"])
        if "confidence" in data:
            ctx.metadata["confidence"] = data["confidence"]
        if "sources" in data and isinstance(data["sources"], list):
            ctx.sources = [str(s) for s in data["sources"]]

        if isinstance(data.get("usage"), dict):
            ctx.metadata["usage"] = data["usage"]
        elif isinstance(data.get("usage_metadata"), dict):
            ctx.metadata["usage"] = data["usage_metadata"]
        
        if isinstance(data.get("model"), str):
            ctx.metadata["model"] = data["model"]
        if isinstance(data.get("provider"), str):
            ctx.metadata["provider"] = data["provider"]

        response_metadata = data.get("response_metadata")
        if isinstance(response_metadata, dict):
            token_usage = response_metadata.get("token_usage")
            if isinstance(token_usage, dict) and "usage" not in ctx.metadata:
                ctx.metadata["usage"] = token_usage
            model_name = response_metadata.get("model_name") or response_metadata.get("model")
            if isinstance(model_name, str) and "model" not in ctx.metadata:
                ctx.metadata["model"] = model_name

    def _record_events(self, events: list[RuleEvent], ctx: GuardianContext) -> None:
        for event in events:
            self.audit_log.add(event)
            self.metrics.record(event)
            if "total_cost_usd" in event.data:
                self.metrics.total_cost_usd = float(event.data["total_cost_usd"])
        self.metrics.total_cost_usd = max(self.metrics.total_cost_usd, ctx.total_cost_usd)

    def _auth_principal(self, ctx: GuardianContext) -> dict[str, Any]:
        if self.escalation_authenticator is not None:
            try:
                principal = self.escalation_authenticator(ctx)
                return principal if isinstance(principal, dict) else {}
            except Exception:
                return {}
        auth = ctx.metadata.get("auth")
        return auth if isinstance(auth, dict) else {}

    def _unauthorized_escalation_event(self, event: RuleEvent, ctx: GuardianContext) -> RuleEvent | None:
        if self.escalation_authorizer is None:
            return None
        principal = self._auth_principal(ctx)
        is_allowed = bool(self.escalation_authorizer(event, ctx, principal))
        if is_allowed:
            return None

        action_map = {
            "warn": RuleAction.WARN,
            "block": RuleAction.BLOCK,
            "escalate": RuleAction.ESCALATE,
        }
        outcome = RuleOutcome(
            action=action_map[self.config.on_unauthorized_escalation],
            message="Escalation attempted without authorized reviewer context.",
            data={"principal": principal, "unauthorized_escalation": True},
        )
        unauthorized = RuleEvent.from_outcome(
            stage=event.stage,
            rule_name="EscalationAuth",
            outcome=outcome,
            duration_ms=0.0,
        )
        if self.on_unauthorized_escalation_callback is not None:
            self.on_unauthorized_escalation_callback(unauthorized)
        return unauthorized

    def _raise_on_terminal_event(self, events: list[RuleEvent], ctx: GuardianContext) -> None:
        for event in events:
            if event.action == RuleAction.BLOCK:
                raise GuardianViolationError(event)
            if event.action == RuleAction.ESCALATE:
                unauthorized = self._unauthorized_escalation_event(event, ctx)
                if unauthorized is not None:
                    self._record_events([unauthorized], ctx)
                    if unauthorized.action == RuleAction.WARN:
                        continue
                    if unauthorized.action == RuleAction.BLOCK:
                        raise GuardianViolationError(unauthorized)
                    raise GuardianEscalationError(unauthorized)
                raise GuardianEscalationError(event)

    def get_audit_events(self) -> list[RuleEvent]:
        return self.audit_log.events

    def get_metrics(self) -> dict[str, object]:
        return self.metrics.snapshot()
