"""Example of wrapping a LangChain agent.

This file avoids importing LangChain at module import time so it can run in a minimal environment.
"""

from guardian_agent import Guardian, rules


def main() -> None:
    try:
        from langchain_core.runnables import RunnableLambda
    except Exception:
        print("Install langchain-core to run this example.")
        return

    runnable = RunnableLambda(lambda x: {"output": f"LangChain processed: {x}", "tool_calls": ["search"]})

    guardian = Guardian(
        agent=runnable,
        rules=[
            rules.NoPII(),
            rules.ToolWhitelist(allowed=["search"]),
            rules.InputSanitizer(),
        ],
    )

    print(guardian.invoke("Summarize this data pipeline"))


if __name__ == "__main__":
    main()
