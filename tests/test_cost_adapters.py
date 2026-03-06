from guardian_agent.core.state import InMemoryStateBackend
from guardian_agent.core.types import GuardianContext, RuleAction
from guardian_agent.rules.cost import CostBudget
from guardian_agent.rules.cost_adapters import AnthropicUsageCostAdapter, OpenAIUsageCostAdapter


def test_openai_adapter_computes_cost_from_usage():
    adapter = OpenAIUsageCostAdapter(pricing_per_1k={"gpt-4o-mini": (0.001, 0.002)})
    ctx = GuardianContext(
        input_text="x",
        output_text="y",
        metadata={"usage": {"prompt_tokens": 1000, "completion_tokens": 500}, "model": "gpt-4o-mini"},
    )
    assert adapter.cost_usd(ctx=ctx, stage="input") == 0.0
    assert adapter.cost_usd(ctx=ctx, stage="output") == 0.002


def test_anthropic_adapter_computes_cost_from_usage():
    adapter = AnthropicUsageCostAdapter(pricing_per_1k={"claude-3-5-sonnet": (0.003, 0.015)})
    ctx = GuardianContext(
        input_text="x",
        output_text="y",
        metadata={"usage": {"input_tokens": 1000, "output_tokens": 1000}, "model": "claude-3-5-sonnet"},
    )
    assert adapter.cost_usd(ctx=ctx, stage="output") == 0.018


def test_cost_budget_with_adapter_uses_provider_usage():
    adapter = OpenAIUsageCostAdapter(pricing_per_1k={"gpt-4o-mini": (0.001, 0.002)})
    rule = CostBudget(
        max_usd=0.01,
        budget_key="adapter",
        state_backend=InMemoryStateBackend(),
        cost_adapter=adapter,
        adapter_fallback_to_estimate=False,
    )

    input_ctx = GuardianContext(input_text="hello")
    input_outcome = rule.on_input(input_ctx)
    assert input_outcome.action == RuleAction.PASS

    output_ctx = GuardianContext(
        input_text="hello",
        output_text="world",
        metadata={"usage": {"prompt_tokens": 2000, "completion_tokens": 1000}, "model": "gpt-4o-mini"},
    )
    output_outcome = rule.on_output(output_ctx)
    assert output_outcome.action == RuleAction.PASS
    assert abs(rule.total_usd - 0.004) < 1e-9
