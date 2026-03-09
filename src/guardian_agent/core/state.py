from __future__ import annotations

import json
import threading
import uuid
from abc import ABC, abstractmethod
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any


class BaseStateBackend(ABC):
    """Backend contract for cross-process/shared guardrail state."""

    @abstractmethod
    def get_float(self, key: str) -> float:
        raise NotImplementedError

    @abstractmethod
    def set_float(self, key: str, value: float) -> None:
        raise NotImplementedError

    @abstractmethod
    def incr_float(self, key: str, amount: float) -> float:
        raise NotImplementedError

    @abstractmethod
    def add_call(self, key: str, timestamp: datetime) -> None:
        raise NotImplementedError

    @abstractmethod
    def count_calls_since(self, key: str, since: datetime) -> int:
        raise NotImplementedError

    @abstractmethod
    def prune_calls_before(self, key: str, before: datetime) -> None:
        raise NotImplementedError


class InMemoryStateBackend(BaseStateBackend):
    """Thread-safe in-memory state backend (shared within current process)."""

    def __init__(self) -> None:
        self._float_values: dict[str, float] = {}
        self._calls: dict[str, deque[datetime]] = defaultdict(deque)
        self._lock = threading.Lock()

    def get_float(self, key: str) -> float:
        with self._lock:
            return float(self._float_values.get(key, 0.0))

    def set_float(self, key: str, value: float) -> None:
        with self._lock:
            self._float_values[key] = float(value)

    def incr_float(self, key: str, amount: float) -> float:
        with self._lock:
            new_value = float(self._float_values.get(key, 0.0)) + float(amount)
            self._float_values[key] = new_value
            return new_value

    def add_call(self, key: str, timestamp: datetime) -> None:
        with self._lock:
            self._calls[key].append(timestamp)

    def count_calls_since(self, key: str, since: datetime) -> int:
        with self._lock:
            return sum(1 for ts in self._calls.get(key, ()) if ts >= since)

    def prune_calls_before(self, key: str, before: datetime) -> None:
        with self._lock:
            calls = self._calls.get(key)
            if not calls:
                return
            while calls and calls[0] < before:
                calls.popleft()


class RedisStateBackend(BaseStateBackend):
    """Redis-backed state backend for multi-instance deployments."""

    def __init__(self, client: Any, *, prefix: str = "guardian") -> None:
        self.client = client
        self.prefix = prefix

    @classmethod
    def from_url(cls, url: str, *, prefix: str = "guardian") -> RedisStateBackend:
        try:
            import redis
        except Exception as exc:  # pragma: no cover
            raise RuntimeError("redis package is required for RedisStateBackend") from exc

        client = redis.Redis.from_url(url, decode_responses=True)
        return cls(client=client, prefix=prefix)

    def _key(self, suffix: str) -> str:
        return f"{self.prefix}:{suffix}"

    def _utc_timestamp(self, dt: datetime) -> float:
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.timestamp()

    def get_float(self, key: str) -> float:
        value = self.client.get(self._key(f"float:{key}"))
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        return float(value) if value is not None else 0.0

    def set_float(self, key: str, value: float) -> None:
        self.client.set(self._key(f"float:{key}"), float(value))

    def incr_float(self, key: str, amount: float) -> float:
        return float(self.client.incrbyfloat(self._key(f"float:{key}"), float(amount)))

    def add_call(self, key: str, timestamp: datetime) -> None:
        ts = self._utc_timestamp(timestamp)
        redis_key = self._key(f"calls:{key}")
        member = json.dumps({"id": uuid.uuid4().hex, "ts": ts})
        self.client.zadd(redis_key, {member: ts})
        self.client.expire(redis_key, timedelta(hours=2))

    def count_calls_since(self, key: str, since: datetime) -> int:
        since_ts = self._utc_timestamp(since)
        redis_key = self._key(f"calls:{key}")
        return int(self.client.zcount(redis_key, since_ts, "+inf"))

    def prune_calls_before(self, key: str, before: datetime) -> None:
        before_ts = self._utc_timestamp(before)
        redis_key = self._key(f"calls:{key}")
        # Keep events at the boundary timestamp to align with ">= since" counting.
        self.client.zremrangebyscore(redis_key, "-inf", f"({before_ts}")


_DEFAULT_BACKEND = InMemoryStateBackend()


def get_default_state_backend() -> BaseStateBackend:
    return _DEFAULT_BACKEND
