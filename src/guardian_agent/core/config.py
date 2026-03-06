from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class GuardianConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    on_violation: Literal["warn", "block", "escalate"] = "warn"
    on_rule_error: Literal["warn", "block", "escalate"] = "escalate"
    on_unauthorized_escalation: Literal["warn", "block", "escalate"] = "block"
    callbacks_enabled: bool = True
    name: str = Field(default="guardian-agent")
