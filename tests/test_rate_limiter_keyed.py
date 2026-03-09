from guardian_agent import Guardian, rules
from guardian_agent.core.exceptions import GuardianViolationError
from guardian_agent.core.state import InMemoryStateBackend


class EchoAgent:
    def invoke(self, text: str):
        return {"output": text}


def test_rate_limiter_isolated_by_key():
    state = InMemoryStateBackend()
    guardian = Guardian(
        agent=EchoAgent(),
        rules=[rules.RateLimiter(per_minute=1, metadata_key="user_id", namespace="keyed", state_backend=state)],
    )

    guardian.invoke("a", metadata={"user_id": "u1"})
    guardian.invoke("b", metadata={"user_id": "u2"})  # separate tenant bucket

    blocked = False
    try:
        guardian.invoke("c", metadata={"user_id": "u1"})
    except GuardianViolationError:
        blocked = True

    assert blocked
