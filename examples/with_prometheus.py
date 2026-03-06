"""Run Guardian and expose metrics at /metrics for Prometheus."""

import os
from time import sleep

from guardian_agent import Guardian, rules
from guardian_agent.observability import start_prometheus_endpoint


class Agent:
    def invoke(self, text: str):
        return {"output": f"answer: {text}"}


def main() -> None:
    audit_path = os.getenv("GUARDIAN_AUDIT_PATH", "./guardian_audit.jsonl")
    metrics_host = os.getenv("GUARDIAN_METRICS_HOST", "127.0.0.1")
    metrics_port = int(os.getenv("GUARDIAN_METRICS_PORT", "9464"))
    guardian = Guardian(
        agent=Agent(),
        rules=[rules.InputSanitizer(), rules.ResponseLength(min_chars=3), rules.RateLimiter(per_minute=100)],
        audit_path=audit_path,
    )

    server = start_prometheus_endpoint(guardian, host=metrics_host, port=metrics_port)
    print(f"Prometheus endpoint up at http://{metrics_host}:{metrics_port}/metrics")

    try:
        while True:
            guardian.invoke("hello", metadata={"user_id": "demo"})
            sleep(1)
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
