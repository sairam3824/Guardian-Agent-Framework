from __future__ import annotations

from typing import Any

from guardian_agent.core.guardian import Guardian


def wrap_crewai_agent(agent: Any, **guardian_kwargs: Any) -> Guardian:
    """Wrap a CrewAI agent/crew with Guardian."""
    return Guardian(agent=agent, **guardian_kwargs)
