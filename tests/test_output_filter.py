from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.output_filter import OutputFilter


def test_output_filter_blocks_sensitive_pattern():
    rule = OutputFilter(block_patterns=[r"api[_-]?key"])
    ctx = GuardianContext(input_text="x", output_text="Here is api_key=123")
    outcome = rule.on_output(ctx)
    assert outcome.action == RuleAction.BLOCK
