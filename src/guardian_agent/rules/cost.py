from __future__ import annotations

from guardian_agent.core.state import BaseStateBackend, get_default_state_backend
from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule
from guardian_agent.rules.cost_adapters import BaseCostAdapter


class CostBudget(BaseRule):
    name = "CostBudget"

    def __init__(
        self,
        *,
        max_usd: float,
        input_cost_per_1k: float = 0.0015,
        output_cost_per_1k: float = 0.002,
        warning_threshold: float = 0.8,
        budget_key: str = "global",
        state_backend: BaseStateBackend | None = None,
        cost_adapter: BaseCostAdapter | None = None,
        adapter_fallback_to_estimate: bool = True,
    ) -> None:
        if max_usd <= 0:
            raise ValueError("max_usd must be > 0")
        if not (0 < warning_threshold <= 1):
            raise ValueError("warning_threshold must be in (0, 1].")
        if input_cost_per_1k < 0 or output_cost_per_1k < 0:
            raise ValueError("token costs must be >= 0.")
        self.max_usd = max_usd
        self.input_cost_per_1k = input_cost_per_1k
        self.output_cost_per_1k = output_cost_per_1k
        self.warning_threshold = warning_threshold
        self.budget_key = budget_key
        self.state_backend = state_backend or get_default_state_backend()
        self.cost_adapter = cost_adapter
        self.adapter_fallback_to_estimate = adapter_fallback_to_estimate

    @property
    def _state_key(self) -> str:
        return f"cost_budget:{self.budget_key}"

    @property
    def total_usd(self) -> float:
        return self.state_backend.get_float(self._state_key)

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        total = self.total_usd
        if total >= self.max_usd:
            return self._budget_exceeded_outcome(total)

        input_tokens = self._count_tokens(ctx.input_text)
        stage_cost = self._stage_cost(ctx=ctx, stage="input", token_count=input_tokens)
        total = self.state_backend.incr_float(self._state_key, stage_cost)
        ctx.token_usage += input_tokens
        ctx.total_cost_usd = total

        if total >= self.max_usd:
            return self._budget_exceeded_outcome(total)

        if total >= self.max_usd * self.warning_threshold:
            return self._budget_warning_outcome(total)

        return RuleOutcome(data={"total_cost_usd": total, "budget_utilization": total / self.max_usd})

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        output_tokens = self._count_tokens(ctx.output_text)
        stage_cost = self._stage_cost(ctx=ctx, stage="output", token_count=output_tokens)
        total = self.state_backend.incr_float(self._state_key, stage_cost)
        ctx.token_usage += output_tokens
        ctx.total_cost_usd = total

        if total > self.max_usd:
            return self._budget_exceeded_outcome(total)

        if total >= self.max_usd * self.warning_threshold:
            return self._budget_warning_outcome(total)

        return RuleOutcome(data={"total_cost_usd": total, "budget_utilization": total / self.max_usd})

    def _stage_cost(self, *, ctx: GuardianContext, stage: str, token_count: int) -> float:
        if self.cost_adapter is not None:
            adapter_value = self.cost_adapter.cost_usd(ctx=ctx, stage=stage)
            if adapter_value is not None:
                if adapter_value < 0:
                    raise ValueError("cost_adapter returned negative cost")
                return float(adapter_value)
            if not self.adapter_fallback_to_estimate:
                return 0.0

        if stage == "input":
            return (token_count / 1000.0) * self.input_cost_per_1k
        return (token_count / 1000.0) * self.output_cost_per_1k

    def _budget_exceeded_outcome(self, total: float) -> RuleOutcome:
        return RuleOutcome(
            action=RuleAction.BLOCK,
            message=f"Cost budget exceeded (${total:.4f}/${self.max_usd:.4f}).",
            data={"total_cost_usd": total, "budget_utilization": total / self.max_usd},
        )

    def _budget_warning_outcome(self, total: float) -> RuleOutcome:
        return RuleOutcome(
            action=RuleAction.WARN,
            message=f"Cost nearing limit (${total:.4f}/${self.max_usd:.4f}).",
            data={
                "total_cost_usd": total,
                "budget_warning": True,
                "budget_utilization": total / self.max_usd,
            },
        )

    def _count_tokens(self, text: str) -> int:
        try:
            import tiktoken

            enc = tiktoken.get_encoding("cl100k_base")
            return len(enc.encode(text))
        except Exception:
            return max(1, len(text.split()))

    def reset(self) -> None:
        self.state_backend.set_float(self._state_key, 0.0)
