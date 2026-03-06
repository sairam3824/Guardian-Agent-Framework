import pytest

from guardian_agent import Guardian, rules
from guardian_agent.core.exceptions import GuardianEscalationError, GuardianViolationError


class EchoAgent:
    def invoke(self, text: str):
        return {"output": f"Echo: {text}", "tool_calls": ["search"], "confidence": 0.95}


def test_guardian_invoke_success():
    guardian = Guardian(
        agent=EchoAgent(),
        rules=[rules.ToolWhitelist(allowed=["search"]), rules.ResponseLength(min_chars=3)],
        on_violation="warn",
    )
    result = guardian.invoke("hello")
    assert "Echo:" in result["output"]
    assert guardian.get_metrics()["total_checks"] >= 0


def test_guardian_blocks_violation():
    guardian = Guardian(
        agent=EchoAgent(),
        rules=[rules.ToolWhitelist(allowed=["calculator"])],
        on_violation="warn",
    )
    with pytest.raises(GuardianViolationError):
        guardian.invoke("hello")


def test_guardian_escalates():
    class LowConfidenceAgent:
        def invoke(self, text: str):
            return {"output": text, "confidence": 0.1}

    guardian = Guardian(agent=LowConfidenceAgent(), rules=[rules.HumanEscalation(confidence_threshold=0.5)])
    with pytest.raises(GuardianEscalationError):
        guardian.invoke("test")
