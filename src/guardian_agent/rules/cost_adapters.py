from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from guardian_agent.core.types import GuardianContext


class BaseCostAdapter(ABC):
    """Provider-aware adapter for translating usage metadata into USD cost."""

    @abstractmethod
    def cost_usd(self, *, ctx: GuardianContext, stage: str) -> float | None:
        """Return stage cost in USD, or None when cost cannot be computed."""
        raise NotImplementedError


class OpenAIUsageCostAdapter(BaseCostAdapter):
    """Cost adapter for OpenAI-style usage metadata."""

    DEFAULT_PRICING_PER_1K: dict[str, tuple[float, float]] = {
        # input, output USD per 1k tokens (example defaults, override in prod)
        "gpt-4o": (0.005, 0.015),
        "gpt-4o-mini": (0.00015, 0.0006),
        "gpt-4.1": (0.01, 0.03),
        "gpt-4.1-mini": (0.0008, 0.0032),
    }

    def __init__(
        self,
        *,
        pricing_per_1k: dict[str, tuple[float, float]] | None = None,
        default_input_per_1k: float = 0.0015,
        default_output_per_1k: float = 0.002,
    ) -> None:
        self.pricing_per_1k = pricing_per_1k or self.DEFAULT_PRICING_PER_1K
        self.default_input_per_1k = default_input_per_1k
        self.default_output_per_1k = default_output_per_1k

    def cost_usd(self, *, ctx: GuardianContext, stage: str) -> float | None:
        # OpenAI usage is usually available after response; avoid input fallback double-counting.
        if stage == "input":
            return 0.0

        usage = _normalize_usage(ctx.metadata.get("usage"))
        if not usage:
            return None

        prompt_tokens = _as_int(usage.get("prompt_tokens") or usage.get("input_tokens"))
        completion_tokens = _as_int(usage.get("completion_tokens") or usage.get("output_tokens"))
        if prompt_tokens is None or completion_tokens is None:
            return None

        model = str(ctx.metadata.get("model") or usage.get("model") or "")
        input_rate, output_rate = self._resolve_rates(model)
        return (prompt_tokens / 1000.0) * input_rate + (completion_tokens / 1000.0) * output_rate

    def _resolve_rates(self, model: str) -> tuple[float, float]:
        if model in self.pricing_per_1k:
            return self.pricing_per_1k[model]
        for known_model, rates in self.pricing_per_1k.items():
            if model.startswith(known_model):
                return rates
        return self.default_input_per_1k, self.default_output_per_1k


class AnthropicUsageCostAdapter(BaseCostAdapter):
    """Cost adapter for Anthropic-style usage metadata."""

    DEFAULT_PRICING_PER_1K: dict[str, tuple[float, float]] = {
        # input, output USD per 1k tokens (example defaults, override in prod)
        "claude-3-5-sonnet": (0.003, 0.015),
        "claude-3-5-haiku": (0.0008, 0.004),
        "claude-3-opus": (0.015, 0.075),
    }

    def __init__(
        self,
        *,
        pricing_per_1k: dict[str, tuple[float, float]] | None = None,
        default_input_per_1k: float = 0.003,
        default_output_per_1k: float = 0.015,
    ) -> None:
        self.pricing_per_1k = pricing_per_1k or self.DEFAULT_PRICING_PER_1K
        self.default_input_per_1k = default_input_per_1k
        self.default_output_per_1k = default_output_per_1k

    def cost_usd(self, *, ctx: GuardianContext, stage: str) -> float | None:
        if stage == "input":
            return 0.0

        usage = _normalize_usage(ctx.metadata.get("usage"))
        if not usage:
            return None

        input_tokens = _as_int(usage.get("input_tokens") or usage.get("prompt_tokens"))
        output_tokens = _as_int(usage.get("output_tokens") or usage.get("completion_tokens"))
        if input_tokens is None or output_tokens is None:
            return None

        model = str(ctx.metadata.get("model") or usage.get("model") or "")
        input_rate, output_rate = self._resolve_rates(model)
        return (input_tokens / 1000.0) * input_rate + (output_tokens / 1000.0) * output_rate

    def _resolve_rates(self, model: str) -> tuple[float, float]:
        if model in self.pricing_per_1k:
            return self.pricing_per_1k[model]
        for known_model, rates in self.pricing_per_1k.items():
            if model.startswith(known_model):
                return rates
        return self.default_input_per_1k, self.default_output_per_1k


def _normalize_usage(value: Any) -> dict[str, Any] | None:
    if isinstance(value, dict):
        return value
    return None


def _as_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except Exception:
        return None
