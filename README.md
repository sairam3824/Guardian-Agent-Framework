# Guardian Agent

Guardian Agent is a Python framework that wraps AI agents with production safety guardrails.
It works with LangChain, LangGraph, CrewAI, or any custom callable agent.

## Why this project exists

Production agents need controls for safety, compliance, cost, and reliability.
Guardian Agent adds these controls as a reusable layer, without forcing you to rebuild agent logic.

Use it to:
- block PII/secrets and unsafe outputs
- detect prompt-injection attempts
- control cost budgets and request rates
- reduce hallucination risk
- escalate uncertain answers to humans
- audit every rule check and expose metrics

## What it provides

- Unified wrapper API: `invoke`, `ainvoke`, `invoke_with_report`, `ainvoke_with_report`
- Rule pipeline with actions: `pass`, `warn`, `block`, `escalate`
- Per-rule policy overrides via `rule_policies`
- Rule-failure policy via `on_rule_error`
- Escalation auth/authorization hooks for reviewer workflows
- Shared state backends: in-memory + Redis
- Config-driven setup from JSON/YAML
- Optional Streamlit dashboard + Prometheus `/metrics`
- Docker stack + CI pipeline

## Built-in rules

1. `NoPII`
2. `CostBudget`
3. `NoHallucination`
4. `TopicGuard`
5. `MaxTurns`
6. `HumanEscalation`
7. `OutputFilter`
8. `ToolWhitelist`
9. `InputSanitizer`
10. `ToxicityFilter`
11. `RateLimiter`
12. `ResponseLength`

## Fastest way to run

```bash
make venv
source .venv/bin/activate
make setup-all
make run-basic
```

## Make targets (recommended)

```bash
make help
```

Common targets:
- `make setup` / `make setup-all` / `make setup-dev`
- `make run-basic`
- `make run-config`
- `make run-auth`
- `make run-prom`
- `make run-dashboard`
- `make test`
- `make ci-local`
- `make docker-up` / `make docker-down`

## Installation (manual)

```bash
pip install -e .
```

Extras:

```bash
pip install -e .[all]      # full stack
pip install -e .[redis]    # redis backend
pip install -e .[config]   # yaml config support
pip install -e .[dashboard]
```

## Quick usage

```python
from guardian_agent import Guardian, rules

class DemoAgent:
    def invoke(self, text: str):
        return {
            "output": f"Processed: {text}",
            "tool_calls": ["search"],
            "confidence": 0.86,
        }

guardian = Guardian(
    agent=DemoAgent(),
    rules=[
        rules.InputSanitizer(),
        rules.NoPII(),
        rules.CostBudget(max_usd=1.0),
        rules.NoHallucination(sources=["trusted source text"]),
        rules.TopicGuard(allowed=["coding", "data"], blocked=["politics"]),
        rules.MaxTurns(limit=20),
        rules.HumanEscalation(confidence_threshold=0.45),
        rules.OutputFilter(block_patterns=[r"password", r"api[_-]?key"]),
        rules.ToolWhitelist(allowed=["search", "calculator"]),
        rules.ToxicityFilter(),
        rules.RateLimiter(per_minute=60, per_hour=1000, metadata_key="user_id"),
        rules.ResponseLength(min_chars=20, max_chars=3000),
    ],
    on_violation="warn",
    on_rule_error="escalate",
    rule_policies={"NoPII": "block"},
)

result, report = guardian.invoke_with_report("Analyze this dataset", metadata={"user_id": "u-123"})
print(result)
print(report.metrics)
```

## Config-driven setup (JSON/YAML)

Config files included:
- `config/guardian.rules.yaml`
- `config/guardian.rules.json`

```python
from guardian_agent import build_guardian_from_config

guardian = build_guardian_from_config(agent=my_agent, config="config/guardian.rules.yaml")
```

## Escalation auth hooks

```python
def authorizer(event, ctx, principal):
    return "human_reviewer" in principal.get("roles", [])

guardian = Guardian(
    agent=my_agent,
    rules=[rules.HumanEscalation(confidence_threshold=0.5)],
    escalation_authorizer=authorizer,
    on_unauthorized_escalation="block",
)
```

## Provider cost adapters

```python
openai_adapter = rules.OpenAIUsageCostAdapter()
anthropic_adapter = rules.AnthropicUsageCostAdapter()

cost_rule = rules.CostBudget(max_usd=10.0, cost_adapter=openai_adapter)
```

## Shared state (multi-instance)

```python
from guardian_agent import RedisStateBackend

state = RedisStateBackend.from_url("redis://localhost:6379/0", prefix="guardian-prod")
```

Use this `state` in `CostBudget` and `RateLimiter` rules.

## Observability

Dashboard:

```bash
make run-dashboard
```

Prometheus endpoint:

```bash
make run-prom
# scrape: http://localhost:9464/metrics
```

## Docker stack

```bash
make docker-up
```

Services:
- app metrics: `http://localhost:9464/metrics`
- dashboard: `http://localhost:8501`
- Prometheus UI: `http://localhost:9090`

## CI

Workflow: `.github/workflows/ci.yml`

Local equivalent:

```bash
make ci-local
```

## Tests

```bash
make test
```

Current suite includes adversarial coverage for:
- prompt-injection variants
- noisy PII patterns
- tool-call payload edge cases

## License

Apache-2.0
