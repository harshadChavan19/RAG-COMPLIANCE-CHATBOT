"""InputGuard pipeline for checking user queries before retrieval."""

from __future__ import annotations

from phase_0_foundation.schemas.models import GuardrailDecision, GuardrailFlag
from phase_6_input_guardrails.pii_detector import PIIDetector
from phase_6_input_guardrails.classifiers import PromptInjectionClassifier


class InputGuard:
    """Coordinates input guardrail checks including PII redaction and injection detection."""

    def __init__(
        self,
        pii_detector: PIIDetector | None = None,
        injection_classifier: PromptInjectionClassifier | None = None,
        max_query_length: int = 4000,
    ) -> None:
        self.pii_detector = pii_detector or PIIDetector()
        self.injection_classifier = injection_classifier or PromptInjectionClassifier()
        self.max_query_length = max_query_length

    def validate(self, query: str) -> GuardrailDecision:
        """Validates the input query and returns a GuardrailDecision.

        If a check fails (e.g., prompt injection), the decision is blocked.
        PII detection will redact the PII and set the pii_detected flag, but keeps the query allowed.
        """
        flags: list[GuardrailFlag] = []

        # 1. Length validation
        if len(query) > self.max_query_length:
            return GuardrailDecision(
                allowed=False,
                reason=f"Query exceeds maximum length of {self.max_query_length} characters.",
                flags=[GuardrailFlag.RATE_LIMITED],
                sanitized_text=None,
            )

        # 2. Prompt injection / jailbreak check
        if self.injection_classifier.is_injection(query):
            return GuardrailDecision(
                allowed=False,
                reason="Prompt injection or jailbreak attempt detected.",
                flags=[GuardrailFlag.PROMPT_INJECTION],
                sanitized_text=None,
            )

        # 3. PII Detection and Redaction
        sanitized_query, pii_detected = self.pii_detector.redact(query)
        if pii_detected:
            flags.append(GuardrailFlag.PII_DETECTED)

        return GuardrailDecision(
            allowed=True,
            reason=None,
            flags=flags,
            sanitized_text=sanitized_query,
        )
