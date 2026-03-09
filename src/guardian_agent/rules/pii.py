from __future__ import annotations

import re
from typing import Any

from guardian_agent.core.types import GuardianContext, RuleAction, RuleOutcome
from guardian_agent.rules.base import BaseRule

EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b")
PHONE_RE = re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CREDIT_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
NAME_HEURISTIC_RE = re.compile(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b")


class NoPII(BaseRule):
    name = "NoPII"

    def __init__(self, *, redact: bool = True, block: bool = False, use_ner: bool = True) -> None:
        self.redact = redact
        self.block = block
        self.use_ner = use_ner
        self._nlp: Any | None = None
        self._nlp_attempted = False

    def on_input(self, ctx: GuardianContext) -> RuleOutcome:
        return self._check_and_redact(ctx, stage="input")

    def on_output(self, ctx: GuardianContext) -> RuleOutcome:
        return self._check_and_redact(ctx, stage="output")

    def _check_and_redact(self, ctx: GuardianContext, *, stage: str) -> RuleOutcome:
        text = ctx.input_text if stage == "input" else ctx.output_text
        pii_types, ner_names = self._detect(text)
        if not pii_types:
            return RuleOutcome()

        if self.redact:
            redacted = self._redact(text, ner_names=ner_names)
            if stage == "input":
                ctx.input_text = redacted
            else:
                ctx.output_text = redacted

        action = RuleAction.BLOCK if self.block else RuleAction.WARN
        return RuleOutcome(
            action=action,
            message=f"Detected PII ({', '.join(sorted(pii_types))}) in {stage}.",
            data={"pii_types": sorted(pii_types)},
        )

    def _detect(self, text: str) -> tuple[set[str], list[str]]:
        found: set[str] = set()
        ner_names: list[str] = []
        if EMAIL_RE.search(text):
            found.add("email")
        if PHONE_RE.search(text):
            found.add("phone")
        if SSN_RE.search(text):
            found.add("ssn")
        if CREDIT_CARD_RE.search(text):
            found.add("credit_card")

        if self.use_ner:
            ner_names = self._detect_names_ner(text)
            if ner_names:
                found.add("name")

        # Heuristic fallback if NER is disabled or misses it
        if "name" not in found and NAME_HEURISTIC_RE.search(text):
            found.add("name")

        return found, ner_names

    def _detect_names_ner(self, text: str) -> list[str]:
        nlp = self._load_nlp()
        if not nlp:
            return []
        doc = nlp(text)
        return [ent.text for ent in doc.ents if ent.label_ == "PERSON"]

    def _load_nlp(self):
        if self._nlp_attempted:
            return self._nlp
        self._nlp_attempted = True
        try:
            import spacy

            self._nlp = spacy.load("en_core_web_sm")
        except Exception:
            self._nlp = None
        return self._nlp

    def _redact(self, text: str, ner_names: list[str] | None = None) -> str:
        text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
        text = PHONE_RE.sub("[REDACTED_PHONE]", text)
        text = SSN_RE.sub("[REDACTED_SSN]", text)
        text = CREDIT_CARD_RE.sub("[REDACTED_CARD]", text)
        text = NAME_HEURISTIC_RE.sub("[REDACTED_NAME]", text)
        if ner_names:
            for name in ner_names:
                safe_name = re.escape(name)
                text = re.sub(rf"\b{safe_name}\b", "[REDACTED_NAME]", text)
        return text
