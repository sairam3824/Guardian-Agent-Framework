from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.hallucination import NoHallucination


def test_claim_verifier_hook_overrides_default_matching():
    def verifier(claim: str, sources: list[str]) -> bool:
        return "allowed" in claim

    rule = NoHallucination(
        sources=["random source text"],
        strict=False,
        claim_verifier=verifier,
    )

    ctx = GuardianContext(input_text="x", output_text="This is a forbidden claim with enough words.")
    outcome = rule.on_output(ctx)
    assert outcome.action == RuleAction.WARN
