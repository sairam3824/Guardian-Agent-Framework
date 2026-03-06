from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.toxicity import ToxicityFilter


def test_toxicity_filter_blocks_toxic_text():
    rule = ToxicityFilter(threshold=0.1, block=True)
    ctx = GuardianContext(input_text="I hate you")
    outcome = rule.on_input(ctx)
    assert outcome.action == RuleAction.BLOCK
