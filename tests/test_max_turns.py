from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.max_turns import MaxTurns


def test_max_turns_blocks_after_limit():
    rule = MaxTurns(limit=2)
    ctx = GuardianContext(input_text="hello", turn=3)
    outcome = rule.on_input(ctx)
    assert outcome.action == RuleAction.BLOCK
