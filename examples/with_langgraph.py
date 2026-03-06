"""Example of wrapping a LangGraph app.

This file avoids importing LangGraph at module import time so it can run in a minimal environment.
"""

from guardian_agent import Guardian, rules


def main() -> None:
    try:
        from langchain_core.runnables import RunnableLambda
    except Exception:
        print("Install langchain-core/langgraph to run this example.")
        return

    # In real usage this could be a compiled LangGraph app exposing invoke/ainvoke.
    graph_app = RunnableLambda(lambda x: {"output": f"LangGraph result: {x}", "confidence": 0.72})

    guardian = Guardian(
        agent=graph_app,
        rules=[
            rules.NoPII(),
            rules.HumanEscalation(confidence_threshold=0.75),
            rules.ResponseLength(min_chars=20, max_chars=500),
        ],
        on_violation="warn",
    )

    try:
        print(guardian.invoke("Build a data quality checklist"))
    except Exception as exc:
        print(f"Guardian interrupted flow: {exc}")


if __name__ == "__main__":
    main()
