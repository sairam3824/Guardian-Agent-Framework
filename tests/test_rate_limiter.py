from guardian_agent.core.state import InMemoryStateBackend
from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.rate_limiter import RateLimiter


def test_rate_limiter_blocks_after_limit():
    rule = RateLimiter(per_minute=1, namespace="unit", state_backend=InMemoryStateBackend())
    first = rule.on_input(GuardianContext(input_text="a"))
    second = rule.on_input(GuardianContext(input_text="b"))
    assert first.action == RuleAction.PASS
    assert second.action == RuleAction.BLOCK
