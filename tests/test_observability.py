from guardian_agent.observability import metrics_to_prometheus_text


def test_prometheus_text_contains_core_metrics():
    metrics = {
        "total_checks": 10,
        "total_cost_usd": 0.42,
        "block_rate": 0.1,
        "avg_rule_latency_ms": 1.2,
        "max_rule_latency_ms": 4.8,
        "action_counts": {"pass": 8, "block": 1, "warn": 1},
        "violation_counts": {"NoPII": 1},
        "stage_counts": {"input": 5, "output": 5},
    }

    text = metrics_to_prometheus_text(metrics)
    assert "guardian_total_checks" in text
    assert 'guardian_action_count{action="block"}' in text
    assert 'guardian_rule_violations_total{rule="NoPII"}' in text
    assert 'guardian_stage_checks_total{stage="input"}' in text
