import json

import pytest

from guardian_agent import build_guardian_from_config, build_rules_from_config, load_guardian_config


class EchoAgent:
    def invoke(self, text: str):
        return {"output": text, "tool_calls": ["search"], "confidence": 0.9}


def test_load_and_build_guardian_from_json_config(tmp_path):
    config = {
        "on_violation": "warn",
        "on_rule_error": "escalate",
        "rules": [
            {"name": "InputSanitizer", "kwargs": {"block": True}},
            {"name": "ToolWhitelist", "kwargs": {"allowed": ["search"]}},
        ],
    }
    path = tmp_path / "guardian.json"
    path.write_text(json.dumps(config), encoding="utf-8")

    loaded = load_guardian_config(path)
    assert loaded["on_violation"] == "warn"

    guardian = build_guardian_from_config(agent=EchoAgent(), config=path)
    result = guardian.invoke("hello")
    assert result["output"] == "hello"


def test_build_rules_unknown_rule_raises():
    with pytest.raises(ValueError, match="Unknown rule"):
        build_rules_from_config([{"name": "DoesNotExist", "kwargs": {}}])
