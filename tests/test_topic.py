from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.topic import TopicGuard


def test_topic_guard_blocks_blocked_topic():
    rule = TopicGuard(allowed=["coding", "data"], blocked=["politics"])
    ctx = GuardianContext(input_text="Discuss politics and elections")
    outcome = rule.on_input(ctx)
    assert outcome.action == RuleAction.BLOCK
