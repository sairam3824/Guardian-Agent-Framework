from __future__ import annotations

from typing import Any

from guardian_agent.core.guardian import Guardian


def wrap_langchain_agent(agent: Any, **guardian_kwargs: Any) -> Guardian:
    """Wrap a LangChain Runnable/AgentExecutor with Guardian."""
    return Guardian(agent=agent, **guardian_kwargs)
