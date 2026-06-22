"""Unit tests for Phase 7 — Output Guardrails."""

from __future__ import annotations

import pytest

from phase_0_foundation.providers.base import LLMMessage, LLMResponse, LLMProvider
from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain, GuardrailFlag
from phase_7_output_guardrails.validators import CitationValidator, HallucinationChecker
from phase_7_output_guardrails.policies import DisclaimerAppender, ESG_DISCLAIMER, SANCTIONS_DISCLAIMER
from phase_7_output_guardrails.output_guard import OutputGuard


class MockLLMValidatorProvider(LLMProvider):
    """Mock LLM provider specifically for testing hallucination decisions."""

    provider_name = "mock_validator"

    def __init__(self, response_text: str) -> None:
        self.response_text = response_text
        self.calls = []

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> LLMResponse:
        self.calls.append(messages)
        return LLMResponse(
            content=self.response_text,
            model="mock-model",
            provider=self.provider_name,
            token_usage={},
        )


def test_citation_validator_valid() -> None:
    validator = CitationValidator()
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_a",
            tenant_id="tenant_x",
            text="Privacy rule 1",
            compliance_domain=ComplianceDomain.PRIVACY,
        )
    ]
    # 1-based index valid
    assert validator.validate("According to [1], rules apply.", chunks) is True
    # direct ID valid
    assert validator.validate("According to [chunk_1], rules apply.", chunks) is True
    # No citations is valid
    assert validator.validate("No citation here.", chunks) is True


def test_citation_validator_invalid() -> None:
    validator = CitationValidator()
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_a",
            tenant_id="tenant_x",
            text="Privacy rule 1",
            compliance_domain=ComplianceDomain.PRIVACY,
        )
    ]
    # Index out of bounds
    assert validator.validate("According to [2], rules apply.", chunks) is False
    # Non-existent chunk ID
    assert validator.validate("According to [chunk_wrong], rules apply.", chunks) is False


def test_disclaimer_appender() -> None:
    appender = DisclaimerAppender()
    
    # 1. General domain -> no disclaimers
    chunks_general = [
        ChunkRecord(
            chunk_id="c1", document_id="d1", tenant_id="t1",
            text="text", compliance_domain=ComplianceDomain.GENERAL
        )
    ]
    ans1 = appender.apply("Hello world", chunks_general)
    assert ans1 == "Hello world"

    # 2. ESG domain -> ESG disclaimer appended
    chunks_esg = [
        ChunkRecord(
            chunk_id="c1", document_id="d1", tenant_id="t1",
            text="text", compliance_domain=ComplianceDomain.ESG
        )
    ]
    ans2 = appender.apply("Hello ESG", chunks_esg)
    assert ans2 == "Hello ESG" + ESG_DISCLAIMER

    # 3. Sanctions domain -> Sanctions disclaimer appended
    chunks_sanctions = [
        ChunkRecord(
            chunk_id="c1", document_id="d1", tenant_id="t1",
            text="text", compliance_domain=ComplianceDomain.SANCTIONS
        )
    ]
    ans3 = appender.apply("Hello Sanctions", chunks_sanctions)
    assert ans3 == "Hello Sanctions" + SANCTIONS_DISCLAIMER

    # 4. Duplicate checks
    ans4 = appender.apply("Hello ESG" + ESG_DISCLAIMER, chunks_esg)
    assert ans4 == "Hello ESG" + ESG_DISCLAIMER  # Should not double-append


def test_hallucination_checker() -> None:
    # 1. Supported path
    provider_supported = MockLLMValidatorProvider("SUPPORTED")
    checker = HallucinationChecker(llm_provider=provider_supported)
    chunks = [
        ChunkRecord(
            chunk_id="c1", document_id="d1", tenant_id="t1",
            text="Some context rules", compliance_domain=ComplianceDomain.GENERAL
        )
    ]
    assert checker.check_hallucination("Some context rules", chunks) is False

    # 2. Hallucination path
    provider_hallucination = MockLLMValidatorProvider("HALLUCINATION")
    checker_hallucination = HallucinationChecker(llm_provider=provider_hallucination)
    assert checker_hallucination.check_hallucination("Completely unrelated rule", chunks) is True

    # 3. Empty chunks fallback path
    checker_no_chunks = HallucinationChecker()
    assert checker_no_chunks.check_hallucination("I cannot answer this question based on the provided context.", []) is False
    assert checker_no_chunks.check_hallucination("A hallucinated answer when no chunks", []) is True


def test_output_guard_pipeline_success() -> None:
    provider = MockLLMValidatorProvider("SUPPORTED")
    guard = OutputGuard(
        hallucination_checker=HallucinationChecker(provider)
    )
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1", document_id="d1", tenant_id="t1",
            text="Some context rules", compliance_domain=ComplianceDomain.ESG
        )
    ]
    decision = guard.validate("According to [1], compliance rules are valid.", chunks)
    assert decision.allowed is True
    assert decision.reason is None
    # ESG disclaimer appended
    assert ESG_DISCLAIMER in decision.sanitized_text


def test_output_guard_pipeline_pii_leakage() -> None:
    guard = OutputGuard()
    chunks = []
    # Contains email
    decision = guard.validate("My secret email is leak@domain.com", chunks)
    assert decision.allowed is False
    assert decision.reason == "PII leakage detected in generated answer."
    assert GuardrailFlag.PII_LEAKAGE in decision.flags


def test_output_guard_pipeline_invalid_citation() -> None:
    guard = OutputGuard()
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1", document_id="d1", tenant_id="t1",
            text="Some context rules", compliance_domain=ComplianceDomain.GENERAL
        )
    ]
    # Citation 2 is invalid since we only have 1 chunk
    decision = guard.validate("Rules [2]", chunks)
    assert decision.allowed is False
    assert decision.reason == "Invalid document citation found in generated answer."
    assert GuardrailFlag.CITATION_INVALID in decision.flags


def test_output_guard_pipeline_hallucination() -> None:
    provider = MockLLMValidatorProvider("HALLUCINATION")
    guard = OutputGuard(
        hallucination_checker=HallucinationChecker(provider)
    )
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1", document_id="d1", tenant_id="t1",
            text="Some context rules", compliance_domain=ComplianceDomain.GENERAL
        )
    ]
    decision = guard.validate("Rules [1]", chunks)
    assert decision.allowed is False
    assert decision.reason == "Hallucination or unsupported claim detected in generated answer."
    assert GuardrailFlag.HALLUCINATION in decision.flags
