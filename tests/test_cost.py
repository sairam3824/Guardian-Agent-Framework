from guardian_agent.core.state import InMemoryStateBackend
from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.cost import CostBudget


def test_cost_budget_blocks_when_exceeded():
    rule = CostBudget(max_usd=0.000001, budget_key="test", state_backend=InMemoryStateBackend())
    ctx = GuardianContext(input_text="hello world")
    outcome = rule.on_input(ctx)
    assert outcome.action == RuleAction.BLOCK
