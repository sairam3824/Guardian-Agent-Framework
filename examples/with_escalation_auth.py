"""Escalation auth/authorization hook example."""

from guardian_agent import Guardian, rules


class Agent:
    def invoke(self, text: str):
        return {"output": "I am uncertain about this result.", "confidence": 0.2}


def escalation_authorizer(event, ctx, principal) -> bool:
    roles = principal.get("roles", [])
    return "human_reviewer" in roles


def main() -> None:
    guardian = Guardian(
        agent=Agent(),
        rules=[rules.HumanEscalation(confidence_threshold=0.5)],
        escalation_authorizer=escalation_authorizer,
        on_unauthorized_escalation="block",
    )

    try:
        guardian.invoke("Need final answer", metadata={"auth": {"user_id": "abc", "roles": ["viewer"]}})
    except Exception as exc:
        print(f"Stopped by guardrails: {exc}")


if __name__ == "__main__":
    main()
