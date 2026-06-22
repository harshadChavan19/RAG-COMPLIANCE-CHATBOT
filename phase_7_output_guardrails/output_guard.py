"""OutputGuard pipeline for checking and post-processing draft answers before returning them to the user."""

from __future__ import annotations

from phase_0_foundation.schemas.models import GuardrailDecision, GuardrailFlag, ChunkRecord
from phase_6_input_guardrails.pii_detector import PIIDetector
from phase_7_output_guardrails.validators import CitationValidator, HallucinationChecker
from phase_7_output_guardrails.policies import DisclaimerAppender


class OutputGuard:
    """Coordinates output guardrail validation checks and post-processing policy applications."""

    def __init__(
        self,
        pii_detector: PIIDetector | None = None,
        citation_validator: CitationValidator | None = None,
        hallucination_checker: HallucinationChecker | None = None,
        disclaimer_appender: DisclaimerAppender | None = None,
    ) -> None:
        self.pii_detector = pii_detector or PIIDetector()
        self.citation_validator = citation_validator or CitationValidator()
        self.hallucination_checker = hallucination_checker or HallucinationChecker()
        self.disclaimer_appender = disclaimer_appender or DisclaimerAppender()

    def validate(self, answer: str, chunks: list[ChunkRecord]) -> GuardrailDecision:
        """Validates the generated draft answer against PII leaks, citations, and hallucinations.

        Appends disclaimers if allowed is True.
        """
        flags: list[GuardrailFlag] = []

        # 1. PII Leakage Check (using same PIIDetector logic)
        _, pii_detected = self.pii_detector.redact(answer)
        if pii_detected:
            return GuardrailDecision(
                allowed=False,
                reason="PII leakage detected in generated answer.",
                flags=[GuardrailFlag.PII_LEAKAGE],
                sanitized_text=None,
            )

        # 2. Citation Verification
        if not self.citation_validator.validate(answer, chunks):
            return GuardrailDecision(
                allowed=False,
                reason="Invalid document citation found in generated answer.",
                flags=[GuardrailFlag.CITATION_INVALID],
                sanitized_text=None,
            )

        # 3. Hallucination Detection
        if self.hallucination_checker.check_hallucination(answer, chunks):
            return GuardrailDecision(
                allowed=False,
                reason="Hallucination or unsupported claim detected in generated answer.",
                flags=[GuardrailFlag.HALLUCINATION],
                sanitized_text=None,
            )

        # 4. Appenders / Policies
        final_text = self.disclaimer_appender.apply(answer, chunks)

        return GuardrailDecision(
            allowed=True,
            reason=None,
            flags=flags,
            sanitized_text=final_text,
        )
