from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule


class NoHallucination(BaseRule):
    name = "NoHallucination"

    def __init__(
        self,
        *,
        sources: Any = None,
        min_overlap: float = 0.3,
        strict: bool = False,
        require_numeric_consistency: bool = True,
        claim_verifier: Callable[[str, list[str]], bool] | None = None,
    ) -> None:
        self.sources = sources
        self.min_overlap = min_overlap
        self.strict = strict
        self.require_numeric_consistency = require_numeric_consistency
        self.claim_verifier = claim_verifier

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        source_texts = self._resolve_sources(ctx)
        if not source_texts:
            return RuleOutcome(action=RuleAction.WARN, message="No sources available for hallucination check.")

        claims = self._extract_claims(ctx.output_text)
        if not claims:
            return RuleOutcome()

        unsupported = [claim for claim in claims if not self._is_supported(claim, source_texts)]
        if not unsupported:
            return RuleOutcome()

        action = RuleAction.BLOCK if self.strict else RuleAction.WARN
        return RuleOutcome(
            action=action,
            message=f"Potential hallucination: {len(unsupported)} unsupported claims.",
            data={"unsupported_claims": unsupported[:3]},
        )

    def _resolve_sources(self, ctx: GuardianContext) -> list[str]:
        if ctx.sources:
            return ctx.sources
        if self.sources is None:
            return []
        if isinstance(self.sources, list):
            return [str(s) for s in self.sources]
        if callable(self.sources):
            items = self.sources(ctx.input_text)
            return self._normalize_source_items(items)
        if hasattr(self.sources, "get_relevant_documents"):
            docs = self.sources.get_relevant_documents(ctx.input_text)
            return self._normalize_source_items(docs)
        return []

    def _normalize_source_items(self, items: Any) -> list[str]:
        if not items:
            return []
        out: list[str] = []
        for item in items:
            if isinstance(item, str):
                out.append(item)
            elif hasattr(item, "page_content"):
                out.append(str(item.page_content))
            else:
                out.append(str(item))
        return out

    def _extract_claims(self, text: str) -> list[str]:
        claims = [c.strip() for c in re.split(r"[.!?]\s+", text) if c.strip()]
        return [c for c in claims if len(c.split()) >= 6]

    def _is_supported(self, claim: str, sources: list[str]) -> bool:
        if self.claim_verifier is not None:
            try:
                return bool(self.claim_verifier(claim, sources))
            except Exception:
                return False

        claim_tokens = {t for t in re.findall(r"\w+", claim.lower()) if len(t) > 3}
        claim_numbers = self._extract_numbers(claim)
        if not claim_tokens:
            return True
        had_textual_match = False
        for src in sources:
            src_tokens = {t for t in re.findall(r"\w+", src.lower()) if len(t) > 3}
            if not src_tokens:
                continue
            overlap = len(claim_tokens & src_tokens) / max(1, len(claim_tokens))
            if overlap < self.min_overlap:
                continue
            had_textual_match = True
            if self.require_numeric_consistency and claim_numbers:
                src_numbers = self._extract_numbers(src)
                if src_numbers and not claim_numbers.issubset(src_numbers):
                    continue
            if overlap >= self.min_overlap:
                return True
        if self.require_numeric_consistency and claim_numbers and had_textual_match:
            return False
        return False

    def _extract_numbers(self, text: str) -> set[str]:
        return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))
