"""Unit tests for Phase 5 — Generation."""

from __future__ import annotations

import pytest

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.providers.base import LLMMessage, LLMResponse, LLMProvider
from phase_0_foundation.schemas.models import ChunkRecord, ComplianceDomain
from phase_5_generation.prompts import build_compliance_prompt
from phase_5_generation.generator import ComplianceGenerator


class MockLLMProvider(LLMProvider):
    """Mock LLM provider for testing generator logic without API calls."""

    provider_name = "mock_provider"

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
            token_usage={"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30},
        )


def test_build_compliance_prompt() -> None:
    chunks = [
        ChunkRecord(
            chunk_id="chunk_101",
            document_id="doc_1",
            tenant_id="tenant_x",
            text="General privacy protection is required.",
            compliance_domain=ComplianceDomain.PRIVACY,
            jurisdiction="US",
            page_number=3,
            section="Section A",
        )
    ]
    sys_prompt, user_prompt = build_compliance_prompt("What is required?", chunks)
    
    assert "strict Compliance RAG Assistant" in sys_prompt
    assert "Index: 1" in user_prompt
    assert "Chunk ID: chunk_101" in user_prompt
    assert "Jurisdiction: US" in user_prompt
    assert "Domain: privacy" in user_prompt
    assert "What is required?" in user_prompt


def test_generator_with_valid_citations() -> None:
    settings = Settings()
    
    # 1. Prepare retrieved chunks
    chunks = [
        ChunkRecord(
            chunk_id="chunk_a",
            document_id="doc_1",
            tenant_id="tenant_x",
            text="Trade sanctions must be followed.",
            compliance_domain=ComplianceDomain.SANCTIONS,
            jurisdiction="US",
            page_number=1,
        ),
        ChunkRecord(
            chunk_id="chunk_b",
            document_id="doc_2",
            tenant_id="tenant_x",
            text="ESG reporting is quarterly.",
            compliance_domain=ComplianceDomain.ESG,
            jurisdiction="EU",
            page_number=5,
        ),
    ]

    # Mock response referencing chunks: index [1] and direct id [chunk_b]
    mock_text = "According to [1], sanctions apply. Also, see [chunk_b] for ESG."
    provider = MockLLMProvider(mock_text)
    
    generator = ComplianceGenerator(settings, llm_provider=provider)
    result = generator.generate(query="Check rules", chunks=chunks)

    assert result.draft_answer == mock_text
    assert result.provider == "mock_provider"
    assert result.model == "mock-model"
    
    # Citations parsed
    assert len(result.citations) == 2
    
    cit_a = next(c for c in result.citations if c.chunk_id == "chunk_a")
    assert cit_a.document_id == "doc_1"
    assert cit_a.page_number == 1
    assert cit_a.source == "doc_1"
    # Actually, in generator.py:
    # source = matched_chunk.document_type or matched_chunk.document_id or "compliance_doc"
    # Since document_type is None, source should be "doc_1" or "doc_2" respectively.
    assert cit_a.source == "doc_1"

    cit_b = next(c for c in result.citations if c.chunk_id == "chunk_b")
    assert cit_b.document_id == "doc_2"
    assert cit_b.page_number == 5
    assert cit_b.source == "doc_2"


def test_generator_insufficient_context() -> None:
    settings = Settings()
    chunks = []
    
    mock_text = "I cannot answer this question based on the provided context."
    provider = MockLLMProvider(mock_text)
    
    generator = ComplianceGenerator(settings, llm_provider=provider)
    result = generator.generate(query="Check rules", chunks=chunks)
    
    assert result.draft_answer == mock_text
    assert len(result.citations) == 0
