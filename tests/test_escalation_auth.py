import pytest

from guardian_agent import Guardian, rules
from guardian_agent.core.exceptions import GuardianEscalationError, GuardianViolationError


class LowConfidenceAgent:
    def invoke(self, text: str):
        return {"output": "uncertain", "confidence": 0.2}


def _authorizer(_event, _ctx, principal):
    return "human_reviewer" in principal.get("roles", [])


def test_escalation_blocked_when_principal_not_authorized():
    guardian = Guardian(
        agent=LowConfidenceAgent(),
        rules=[rules.HumanEscalation(confidence_threshold=0.5)],
        escalation_authorizer=_authorizer,
        on_unauthorized_escalation="block",
    )

    with pytest.raises(GuardianViolationError):
        guardian.invoke("x", metadata={"auth": {"roles": ["viewer"]}})


def test_escalation_allowed_when_authorized_principal_present():
    guardian = Guardian(
        agent=LowConfidenceAgent(),
        rules=[rules.HumanEscalation(confidence_threshold=0.5)],
        escalation_authorizer=_authorizer,
        on_unauthorized_escalation="block",
    )

    with pytest.raises(GuardianEscalationError):
        guardian.invoke("x", metadata={"auth": {"roles": ["human_reviewer"]}})


def test_escalation_can_warn_when_unauthorized_policy_is_warn():
    guardian = Guardian(
        agent=LowConfidenceAgent(),
        rules=[rules.HumanEscalation(confidence_threshold=0.5)],
        escalation_authorizer=_authorizer,
        on_unauthorized_escalation="warn",
    )

    result = guardian.invoke("x", metadata={"auth": {"roles": ["viewer"]}})
    assert result["output"] == "uncertain"
