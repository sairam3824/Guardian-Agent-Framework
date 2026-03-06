"""Build Guardian from YAML/JSON config without code changes."""

from guardian_agent import build_guardian_from_config


class Agent:
    def invoke(self, text: str):
        return {
            "output": f"configured: {text}",
            "tool_calls": ["search"],
            "confidence": 0.9,
            "usage": {"prompt_tokens": 20, "completion_tokens": 30},
            "model": "gpt-4o-mini",
        }


def main() -> None:
    guardian = build_guardian_from_config(agent=Agent(), config="config/guardian.rules.yaml")
    result, report = guardian.invoke_with_report("Analyze this dataset", metadata={"user_id": "u-101"})
    print(result)
    print(report.metrics)


if __name__ == "__main__":
    main()
