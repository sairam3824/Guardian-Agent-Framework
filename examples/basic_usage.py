from guardian_agent import Guardian, rules


class SimpleAgent:
    def invoke(self, text: str):
        return {"output": f"Data analysis summary for: {text}", "tool_calls": ["search"], "confidence": 0.82}


def main() -> None:
    guardian = Guardian(
        agent=SimpleAgent(),
        rules=[
            rules.NoPII(),
            rules.CostBudget(max_usd=1.0),
            rules.NoHallucination(sources=["Dataset has 10 columns and 5,000 rows."]),
            rules.TopicGuard(allowed=["coding", "data"], blocked=["politics"]),
            rules.MaxTurns(limit=20),
            rules.HumanEscalation(trigger="uncertain"),
            rules.OutputFilter(block_patterns=[r"password", r"api[_-]?key"]),
            rules.ToolWhitelist(allowed=["search", "calculator"]),
            rules.InputSanitizer(),
            rules.ToxicityFilter(),
            rules.RateLimiter(per_minute=60, per_hour=2000, metadata_key="user_id"),
            rules.ResponseLength(min_chars=10, max_chars=3000),
        ],
        on_violation="warn",
        on_rule_error="escalate",
        rule_policies={"NoPII": "block"},
        audit_path="./guardian_audit.jsonl",
    )

    result, report = guardian.invoke_with_report("Analyze this dataset", metadata={"user_id": "demo-user-1"})
    print("Result:", result)
    print("Metrics:", report.metrics)
    print("Events:", len(report.events))


if __name__ == "__main__":
    main()
