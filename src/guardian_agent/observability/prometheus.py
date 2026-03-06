from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from typing import Any


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def metrics_to_prometheus_text(metrics: dict[str, Any]) -> str:
    lines = [
        "# HELP guardian_total_checks Total rule checks executed.",
        "# TYPE guardian_total_checks counter",
        f"guardian_total_checks {float(metrics.get('total_checks', 0))}",
        "# HELP guardian_total_cost_usd Total accumulated model cost.",
        "# TYPE guardian_total_cost_usd gauge",
        f"guardian_total_cost_usd {float(metrics.get('total_cost_usd', 0.0))}",
        "# HELP guardian_block_rate Fraction of checks resulting in blocks.",
        "# TYPE guardian_block_rate gauge",
        f"guardian_block_rate {float(metrics.get('block_rate', 0.0))}",
        "# HELP guardian_avg_rule_latency_ms Average rule execution latency in ms.",
        "# TYPE guardian_avg_rule_latency_ms gauge",
        f"guardian_avg_rule_latency_ms {float(metrics.get('avg_rule_latency_ms', 0.0))}",
        "# HELP guardian_max_rule_latency_ms Max rule execution latency in ms.",
        "# TYPE guardian_max_rule_latency_ms gauge",
        f"guardian_max_rule_latency_ms {float(metrics.get('max_rule_latency_ms', 0.0))}",
    ]

    action_counts = metrics.get("action_counts", {}) or {}
    lines.append("# HELP guardian_action_count Rule outcomes by action.")
    lines.append("# TYPE guardian_action_count counter")
    for action, count in action_counts.items():
        label = _escape_label(str(action))
        lines.append(f'guardian_action_count{{action="{label}"}} {float(count)}')

    violation_counts = metrics.get("violation_counts", {}) or {}
    lines.append("# HELP guardian_rule_violations_total Violations by rule.")
    lines.append("# TYPE guardian_rule_violations_total counter")
    for rule_name, count in violation_counts.items():
        label = _escape_label(str(rule_name))
        lines.append(f'guardian_rule_violations_total{{rule="{label}"}} {float(count)}')

    stage_counts = metrics.get("stage_counts", {}) or {}
    lines.append("# HELP guardian_stage_checks_total Checks by stage.")
    lines.append("# TYPE guardian_stage_checks_total counter")
    for stage, count in stage_counts.items():
        label = _escape_label(str(stage))
        lines.append(f'guardian_stage_checks_total{{stage="{label}"}} {float(count)}')

    return "\n".join(lines) + "\n"


def start_prometheus_endpoint(guardian: Any, *, host: str = "0.0.0.0", port: int = 9464) -> ThreadingHTTPServer:
    """Start a lightweight /metrics endpoint for Prometheus scraping."""

    class MetricsHandler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path not in {"/metrics", "/metrics/"}:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Not Found")
                return

            metrics = guardian.get_metrics()
            payload = metrics_to_prometheus_text(metrics).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A003
            return

    server = ThreadingHTTPServer((host, port), MetricsHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server
