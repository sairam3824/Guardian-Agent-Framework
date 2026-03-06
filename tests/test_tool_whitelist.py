from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.tool_whitelist import ToolWhitelist


def test_tool_whitelist_blocks_disallowed_tool_call():
    rule = ToolWhitelist(allowed=["search"])
    ctx = GuardianContext(input_text="x", metadata={"tool_calls": ["calculator"]})
    outcome = rule.on_output(ctx)
    assert outcome.action == RuleAction.BLOCK
