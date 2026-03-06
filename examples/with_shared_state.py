"""Shared state example for multi-instance budget/rate enforcement."""

from guardian_agent import Guardian, InMemoryStateBackend, rules


class Agent:
    def invoke(self, text: str):
        return {"output": f"handled: {text}"}


def main() -> None:
    state = InMemoryStateBackend()

    guardian_a = Guardian(
        agent=Agent(),
        rules=[
            rules.CostBudget(max_usd=0.01, budget_key="team-a", state_backend=state),
            rules.RateLimiter(per_minute=5, namespace="team-a", metadata_key="user_id", state_backend=state),
        ],
    )

    guardian_b = Guardian(
        agent=Agent(),
        rules=[
            rules.CostBudget(max_usd=0.01, budget_key="team-a", state_backend=state),
            rules.RateLimiter(per_minute=5, namespace="team-a", metadata_key="user_id", state_backend=state),
        ],
    )

    print(guardian_a.invoke("first", metadata={"user_id": "u1"}))
    print(guardian_b.invoke("second", metadata={"user_id": "u1"}))


if __name__ == "__main__":
    main()
