from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.pii import NoPII


def test_no_pii_detects_and_redacts_email():
    rule = NoPII(redact=True, block=False, use_ner=False)
    ctx = GuardianContext(input_text="Contact me at test@example.com")
    outcome = rule.on_input(ctx)
    assert outcome.action == RuleAction.WARN
    assert "[REDACTED_EMAIL]" in ctx.input_text
