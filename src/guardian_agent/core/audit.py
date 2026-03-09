from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict
from pathlib import Path

from guardian_agent.core.types import RuleEvent


class AuditLog:
    """In-memory audit log with optional JSONL persistence."""

    def __init__(self, path: str | Path | None = None) -> None:
        self._events: list[RuleEvent] = []
        self._path = Path(path) if path else None

    @property
    def events(self) -> list[RuleEvent]:
        return list(self._events)

    def to_dicts(self) -> list[dict[str, object]]:
        return [
            {
                "timestamp": e.timestamp.isoformat(),
                "stage": e.stage,
                "rule_name": e.rule_name,
                "action": e.action.value,
                "message": e.message,
                "duration_ms": e.duration_ms,
                "data": e.data,
            }
            for e in self._events
        ]

    def tail(self, n: int = 50) -> list[RuleEvent]:
        if n <= 0:
            return []
        return self._events[-n:]

    def add(self, event: RuleEvent) -> None:
        self._events.append(event)
        if not self._path:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        record = asdict(event)
        record["timestamp"] = event.timestamp.isoformat()
        with self._path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")

    def extend(self, events: Iterable[RuleEvent]) -> None:
        for event in events:
            self.add(event)
