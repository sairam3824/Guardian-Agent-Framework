from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from guardian_agent import Guardian
from guardian_agent.core.state import RedisStateBackend
from guardian_agent.rules.cost import CostBudget
from guardian_agent.rules.escalation import HumanEscalation
from guardian_agent.rules.rate_limiter import RateLimiter


class _SyncInvokeOnlyAgent:
    def invoke(self, text: str):
        return {"output": text}


class _AsyncInvokeOnlyAgent:
    async def invoke(self, text: str):
        return {"output": text}


class _FakeRedis:
    def __init__(self) -> None:
        self.last_zadd: tuple[str, dict[str, float]] | None = None
        self.last_expire: tuple[str, timedelta] | None = None
        self.last_zcount: tuple[str, float, str] | None = None
        self.last_prune: tuple[str, str, str] | None = None

    def zadd(self, key: str, mapping: dict[str, float]) -> None:
        self.last_zadd = (key, mapping)

    def expire(self, key: str, ttl: timedelta) -> None:
        self.last_expire = (key, ttl)

    def zcount(self, key: str, min_score: float, max_score: str) -> int:
        self.last_zcount = (key, min_score, max_score)
        return 7

    def zremrangebyscore(self, key: str, min_score: str, max_score: str) -> None:
        self.last_prune = (key, min_score, max_score)


@pytest.mark.asyncio
async def test_ainvoke_supports_invoke_only_sync_agent():
    guardian = Guardian(agent=_SyncInvokeOnlyAgent(), rules=[])
    result = await guardian.ainvoke("hello")
    assert result["output"] == "hello"


@pytest.mark.asyncio
async def test_ainvoke_awaits_invoke_only_async_agent():
    guardian = Guardian(agent=_AsyncInvokeOnlyAgent(), rules=[])
    result = await guardian.ainvoke("hello")
    assert result["output"] == "hello"


def test_invoke_raises_for_async_agent_results():
    guardian = Guardian(agent=_AsyncInvokeOnlyAgent(), rules=[])
    with pytest.raises(RuntimeError, match="use ainvoke"):
        guardian.invoke("hello")


def test_redis_backend_uses_utc_and_exclusive_prune_boundary():
    fake = _FakeRedis()
    backend = RedisStateBackend(client=fake, prefix="g")
    dt = datetime(2026, 1, 1, 10, 0, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    expected_ts = dt.astimezone(timezone.utc).timestamp()

    backend.add_call("u1", dt)
    assert fake.last_zadd is not None
    zadd_key, mapping = fake.last_zadd
    assert zadd_key == "g:calls:u1"
    assert list(mapping.values())[0] == expected_ts

    count = backend.count_calls_since("u1", dt)
    assert count == 7
    assert fake.last_zcount == ("g:calls:u1", expected_ts, "+inf")

    backend.prune_calls_before("u1", dt)
    assert fake.last_prune == ("g:calls:u1", "-inf", f"({expected_ts}")


def test_rule_parameter_validation():
    with pytest.raises(ValueError):
        CostBudget(max_usd=1.0, warning_threshold=0)
    with pytest.raises(ValueError):
        CostBudget(max_usd=1.0, input_cost_per_1k=-0.1)
    with pytest.raises(ValueError):
        RateLimiter(per_minute=0)
    with pytest.raises(ValueError):
        HumanEscalation(trigger=" ")
