from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.escalation import HumanEscalation


def test_human_escalation_on_low_confidence():
    rule = HumanEscalation(confidence_threshold=0.5)
    ctx = GuardianContext(input_text="x", output_text="answer", metadata={"confidence": 0.2})
    outcome = rule.on_output(ctx)
    assert outcome.action == RuleAction.ESCALATE
