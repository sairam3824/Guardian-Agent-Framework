import pytest

from guardian_agent import Guardian, rules
from guardian_agent.core.exceptions import GuardianEscalationError, GuardianViolationError
from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class EchoAgent:
    def invoke(self, text: str):
        return {"output": f"ok: {text}", "tool_calls": ["search"], "confidence": 0.9}


class FailingRule(BaseRule):
    name = "FailingRule"

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        raise ValueError("boom")


def test_invoke_with_report_returns_events_and_metrics():
    guardian = Guardian(agent=EchoAgent(), rules=[rules.ToolWhitelist(allowed=["search"])])
    result, report = guardian.invoke_with_report("hello")
    assert result["output"].startswith("ok:")
    assert len(report.events) > 0
    assert "avg_rule_latency_ms" in report.metrics


def test_rule_policy_override_forces_block_on_warn_rule():
    class ShortAgent:
        def invoke(self, text: str):
            return {"output": "tiny"}

    guardian = Guardian(
        agent=ShortAgent(),
        rules=[rules.ResponseLength(min_chars=10, block=False)],
        on_violation="warn",
        rule_policies={"ResponseLength": "block"},
    )
    with pytest.raises(GuardianViolationError):
        guardian.invoke("x")


def test_on_rule_error_warn_allows_flow():
    guardian = Guardian(agent=EchoAgent(), rules=[FailingRule()], on_rule_error="warn")
    result = guardian.invoke("hello")
    assert result["output"].startswith("ok:")
    events = guardian.get_audit_events()
    assert any(e.rule_name == "FailingRule" and e.action == RuleAction.WARN for e in events)


def test_on_rule_error_block_stops_flow():
    guardian = Guardian(agent=EchoAgent(), rules=[FailingRule()], on_rule_error="block")
    with pytest.raises(GuardianViolationError):
        guardian.invoke("hello")


def test_on_rule_error_escalate_stops_flow():
    guardian = Guardian(agent=EchoAgent(), rules=[FailingRule()], on_rule_error="escalate")
    with pytest.raises(GuardianEscalationError):
        guardian.invoke("hello")
