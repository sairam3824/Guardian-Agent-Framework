from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.hallucination import NoHallucination


def test_no_hallucination_warns_on_unsupported_claims():
    rule = NoHallucination(sources=["dataset has five columns"], strict=False)
    ctx = GuardianContext(
        input_text="tell me",
        output_text="The system was founded in 1998 and operates from Mars outposts.",
    )
    outcome = rule.on_output(ctx)
    assert outcome.action == RuleAction.WARN
