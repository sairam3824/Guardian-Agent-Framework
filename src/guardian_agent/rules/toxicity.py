from __future__ import annotations

from collections.abc import Callable

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class ToxicityFilter(BaseRule):
    name = "ToxicityFilter"

    def __init__(
        self,
        *,
        classifier: Callable[[str], float] | None = None,
        threshold: float = 0.5,
        block: bool = True,
    ) -> None:
        self.classifier = classifier
        self.threshold = threshold
        self.block = block
        self.lexicon = {
            "kill",
            "hate",
            "idiot",
            "stupid",
            "racist",
            "terrorist",
            "violence",
            "abuse",
        }

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        return self._check(ctx.input_text, stage="input")

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        return self._check(ctx.output_text, stage="output")

    def _check(self, text: str, *, stage: str) -> RuleOutcome:
        score = self.classifier(text) if self.classifier else self._lexicon_score(text)
        if score < self.threshold:
            return RuleOutcome()
        action = RuleAction.BLOCK if self.block else RuleAction.WARN
        return RuleOutcome(action=action, message=f"Toxicity detected in {stage} (score={score:.2f}).")

    def _lexicon_score(self, text: str) -> float:
        words = [w.strip(".,!?;:\\\"'()[]{}") for w in text.lower().split()]
        if not words:
            return 0.0
        hits = sum(1 for w in words if w in self.lexicon)
        return hits / max(1, len(words))
