from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from guardian_agent.core.state import BaseStateBackend, get_default_state_backend
from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class RateLimiter(BaseRule):
    name = "RateLimiter"

    def __init__(
        self,
        *,
        per_minute: int | None = None,
        per_hour: int | None = None,
        metadata_key: str = "rate_limit_key",
        key_fn: Callable[[GuardianContext], str] | None = None,
        namespace: str = "global",
        state_backend: BaseStateBackend | None = None,
    ) -> None:
        if per_minute is not None and per_minute <= 0:
            raise ValueError("per_minute must be > 0 when provided.")
        if per_hour is not None and per_hour <= 0:
            raise ValueError("per_hour must be > 0 when provided.")
        self.per_minute = per_minute
        self.per_hour = per_hour
        self.metadata_key = metadata_key
        self.key_fn = key_fn
        self.namespace = namespace
        self.state_backend = state_backend or get_default_state_backend()

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        now = datetime.now(timezone.utc)
        tenant_key = self._resolve_key(ctx)
        storage_key = f"rate_limit:{self.namespace}:{tenant_key}"

        self.state_backend.add_call(storage_key, now)
        self.state_backend.prune_calls_before(storage_key, now - timedelta(hours=1))

        if self.per_minute is not None:
            minute_count = self.state_backend.count_calls_since(storage_key, now - timedelta(minutes=1))
            if minute_count > self.per_minute:
                return RuleOutcome(
                    action=RuleAction.BLOCK,
                    message=f"Rate limit exceeded for '{tenant_key}': per-minute quota.",
                    data={"rate_limit_key": tenant_key, "window": "minute", "count": minute_count},
                )

        if self.per_hour is not None:
            hour_count = self.state_backend.count_calls_since(storage_key, now - timedelta(hours=1))
            if hour_count > self.per_hour:
                return RuleOutcome(
                    action=RuleAction.BLOCK,
                    message=f"Rate limit exceeded for '{tenant_key}': per-hour quota.",
                    data={"rate_limit_key": tenant_key, "window": "hour", "count": hour_count},
                )

        return RuleOutcome()

    def _resolve_key(self, ctx: GuardianContext) -> str:
        if self.key_fn is not None:
            try:
                return str(self.key_fn(ctx))
            except Exception:
                return "global"
        key = ctx.metadata.get(self.metadata_key)
        return str(key) if key is not None else "global"
