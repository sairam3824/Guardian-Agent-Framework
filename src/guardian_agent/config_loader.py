from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from guardian_agent.core.guardian import Guardian
from guardian_agent.rules.base import BaseRule
from guardian_agent.rules.cost import CostBudget
from guardian_agent.rules.cost_adapters import AnthropicUsageCostAdapter, OpenAIUsageCostAdapter
from guardian_agent.rules.escalation import HumanEscalation
from guardian_agent.rules.hallucination import NoHallucination
from guardian_agent.rules.injection import InputSanitizer
from guardian_agent.rules.max_turns import MaxTurns
from guardian_agent.rules.output_filter import OutputFilter
from guardian_agent.rules.pii import NoPII
from guardian_agent.rules.rate_limiter import RateLimiter
from guardian_agent.rules.response_length import ResponseLength
from guardian_agent.rules.tool_whitelist import ToolWhitelist
from guardian_agent.rules.topic import TopicGuard
from guardian_agent.rules.toxicity import ToxicityFilter

_RULE_REGISTRY: dict[str, type[BaseRule]] = {
    "NoPII": NoPII,
    "CostBudget": CostBudget,
    "NoHallucination": NoHallucination,
    "TopicGuard": TopicGuard,
    "MaxTurns": MaxTurns,
    "HumanEscalation": HumanEscalation,
    "OutputFilter": OutputFilter,
    "ToolWhitelist": ToolWhitelist,
    "InputSanitizer": InputSanitizer,
    "ToxicityFilter": ToxicityFilter,
    "RateLimiter": RateLimiter,
    "ResponseLength": ResponseLength,
}

_COST_ADAPTER_REGISTRY = {
    "openai": OpenAIUsageCostAdapter,
    "anthropic": AnthropicUsageCostAdapter,
}


def load_guardian_config(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    suffix = p.suffix.lower()
    text = p.read_text(encoding="utf-8")

    if suffix == ".json":
        data = json.loads(text)
    elif suffix in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except Exception as exc:  # pragma: no cover
            raise RuntimeError("PyYAML is required for YAML config files.") from exc
        data = yaml.safe_load(text)
    else:
        raise ValueError("Config file must be .json, .yaml, or .yml")

    if not isinstance(data, dict):
        raise ValueError("Guardian config root must be an object")
    return data


def build_rules_from_config(rule_items: list[dict[str, Any]]) -> list[BaseRule]:
    built: list[BaseRule] = []
    for item in rule_items:
        if not isinstance(item, dict):
            raise ValueError("Each rule entry must be an object")
        if item.get("enabled", True) is False:
            continue

        name = item.get("name") or item.get("type")
        if not isinstance(name, str):
            raise ValueError("Rule must include string 'name' or 'type'")
        rule_cls = _RULE_REGISTRY.get(name)
        if rule_cls is None:
            supported = ", ".join(sorted(_RULE_REGISTRY))
            raise ValueError(f"Unknown rule '{name}'. Supported: {supported}")

        kwargs = item.get("kwargs") or {}
        if not isinstance(kwargs, dict):
            raise ValueError(f"Rule '{name}' kwargs must be an object")

        if name == "CostBudget":
            adapter_name = item.get("cost_adapter")
            adapter_kwargs = item.get("cost_adapter_kwargs") or {}
            if adapter_name is not None:
                if not isinstance(adapter_name, str):
                    raise ValueError("cost_adapter must be a string when provided")
                adapter_cls = _COST_ADAPTER_REGISTRY.get(adapter_name.lower())
                if adapter_cls is None:
                    raise ValueError("Unsupported cost_adapter. Use 'openai' or 'anthropic'.")
                kwargs = dict(kwargs)
                kwargs["cost_adapter"] = adapter_cls(**adapter_kwargs)

        built.append(rule_cls(**kwargs))
    return built


def build_guardian_from_config(
    *,
    agent: Any,
    config: dict[str, Any] | str | Path,
    **guardian_overrides: Any,
) -> Guardian:
    cfg = load_guardian_config(config) if isinstance(config, str | Path) else config
    if not isinstance(cfg, dict):
        raise ValueError("config must be a dict or a path")

    rule_items = cfg.get("rules", [])
    if not isinstance(rule_items, list):
        raise ValueError("config.rules must be a list")

    guardian_kwargs = {
        "on_violation": cfg.get("on_violation", "warn"),
        "on_rule_error": cfg.get("on_rule_error", "escalate"),
        "rule_policies": cfg.get("rule_policies", {}),
    }
    guardian_kwargs.update(guardian_overrides)

    return Guardian(agent=agent, rules=build_rules_from_config(rule_items), **guardian_kwargs)
