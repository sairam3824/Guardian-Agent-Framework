from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.response_length import ResponseLength


def test_response_length_warns_when_too_short():
    rule = ResponseLength(min_chars=10, block=False)
    ctx = GuardianContext(input_text="x", output_text="short")
    outcome = rule.on_output(ctx)
    assert outcome.action == RuleAction.WARN
