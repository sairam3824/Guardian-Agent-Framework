from guardian_agent import Guardian, rules
from guardian_agent.core.exceptions import GuardianViolationError
from guardian_agent.core.state import InMemoryStateBackend


class EchoAgent:
    def invoke(self, text: str):
        return {"output": text}


def test_cost_budget_is_shared_across_guardians_with_same_key():
    state = InMemoryStateBackend()
    rule_a = rules.CostBudget(
        max_usd=0.00003,
        budget_key="team-x",
        state_backend=state,
        input_cost_per_1k=0.01,
        output_cost_per_1k=0.01,
    )
    rule_b = rules.CostBudget(
        max_usd=0.00003,
        budget_key="team-x",
        state_backend=state,
        input_cost_per_1k=0.01,
        output_cost_per_1k=0.01,
    )

    g1 = Guardian(agent=EchoAgent(), rules=[rule_a])
    g2 = Guardian(agent=EchoAgent(), rules=[rule_b])

    g1.invoke("hello")

    blocked = False
    try:
        g2.invoke("world")
    except GuardianViolationError:
        blocked = True

    assert blocked
