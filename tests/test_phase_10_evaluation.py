"""Unit tests for Phase 10 — Evaluation."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from phase_0_foundation.providers.base import LLMMessage, LLMResponse, LLMProvider
from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain
from phase_10_evaluation.metrics.evaluators import FaithfulnessEvaluator, CitationAccuracyEvaluator
from phase_10_evaluation.runners import rag_eval, guardrail_eval


class MockLLMScoreProvider(LLMProvider):
    """Mock LLM provider for evaluator decisions."""

    provider_name = "mock_scorer"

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


def test_faithfulness_evaluator_faithful() -> None:
    provider = MockLLMScoreProvider("1")
    evaluator = FaithfulnessEvaluator(llm_provider=provider)
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_1",
            tenant_id="t1",
            text="ESG rules apply.",
            compliance_domain=ComplianceDomain.ESG,
        )
    ]
    score = evaluator.evaluate(
        query="ESG rules?",
        answer="ESG rules apply.",
        chunks=chunks,
    )
    assert score == 1.0


def test_faithfulness_evaluator_unfaithful() -> None:
    provider = MockLLMScoreProvider("0")
    evaluator = FaithfulnessEvaluator(llm_provider=provider)
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_1",
            tenant_id="t1",
            text="ESG rules apply.",
            compliance_domain=ComplianceDomain.ESG,
        )
    ]
    score = evaluator.evaluate(
        query="ESG rules?",
        answer="Trade sanctions apply.",
        chunks=chunks,
    )
    assert score == 0.0


def test_citation_accuracy_evaluator() -> None:
    evaluator = CitationAccuracyEvaluator()
    chunks = [
        ChunkRecord(
            chunk_id="chunk_1",
            document_id="doc_1",
            tenant_id="t1",
            text="ESG rules apply.",
            compliance_domain=ComplianceDomain.ESG,
        )
    ]
    # Valid index citation -> 1.0
    assert evaluator.evaluate("Rules [1].", chunks) == 1.0
    # Valid direct ID citation -> 1.0
    assert evaluator.evaluate("Rules [chunk_1].", chunks) == 1.0
    # Out of bounds citation -> 0.0
    assert evaluator.evaluate("Rules [2].", chunks) == 0.0
    # Mix of valid and invalid -> 0.5
    assert evaluator.evaluate("Rules [1] and [2].", chunks) == 0.5
