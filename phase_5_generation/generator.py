"""Generates answers with citations using LLM providers."""

from __future__ import annotations

import re
import structlog

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.providers.base import LLMMessage, LLMProvider
from phase_0_foundation.providers.factory import get_llm_provider
from phase_0_foundation.schemas.models import Citation, ChunkRecord, GenerationResult
from phase_0_foundation.shared.ids import new_run_id
from phase_5_generation.prompts import build_compliance_prompt

logger = structlog.get_logger(__name__)


class ComplianceGenerator:
    """Generates grounded answers from retrieved chunks and extracts citations."""

    def __init__(
        self,
        settings: Settings,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self.settings = settings
        self.provider = llm_provider or get_llm_provider(settings)

    def generate(
        self,
        query: str,
        chunks: list[ChunkRecord],
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> GenerationResult:
        """Assembles prompt, calls LLM, and extracts citations."""
        run_id = new_run_id()
        
        logger.info(
            "generation_started",
            run_id=run_id,
            chunk_count=len(chunks),
            provider=self.provider.provider_name,
        )

        # 1. Build prompt
        system_prompt, user_prompt = build_compliance_prompt(query, chunks)

        # 2. Invoke LLM
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt),
        ]

        llm_resp = self.provider.generate(
            messages,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

        # 3. Parse citations from draft answer
        citations = self._parse_citations(llm_resp.content, chunks)

        logger.info(
            "generation_completed",
            run_id=run_id,
            citation_count=len(citations),
            answer_length=len(llm_resp.content),
        )

        return GenerationResult(
            draft_answer=llm_resp.content,
            citations=citations,
            model=llm_resp.model,
            provider=llm_resp.provider,
            run_id=run_id,
            token_usage=llm_resp.token_usage,
        )

    def _parse_citations(
        self,
        text: str,
        chunks: list[ChunkRecord],
    ) -> list[Citation]:
        """Extract citations (like [1], [chunk_xyz]) referenced in text."""
        citations: list[Citation] = []
        seen_ids: set[str] = set()

        # Regular expression to extract bracketed numbers or IDs
        pattern = re.compile(r"\[([a-zA-Z0-9_\-]+)\]")
        matches = pattern.findall(text)

        for m in matches:
            matched_chunk: ChunkRecord | None = None
            
            # Check if it's a 1-based index (e.g. [1])
            try:
                idx = int(m)
                if 1 <= idx <= len(chunks):
                    matched_chunk = chunks[idx - 1]
            except ValueError:
                # Check if it matches any chunk_id directly
                for chunk in chunks:
                    if chunk.chunk_id == m:
                        matched_chunk = chunk
                        break

            if matched_chunk and matched_chunk.chunk_id not in seen_ids:
                seen_ids.add(matched_chunk.chunk_id)
                # Map source to a human-readable identifier
                source = (
                    matched_chunk.document_type or 
                    matched_chunk.document_id or 
                    "compliance_doc"
                )
                citations.append(
                    Citation(
                        chunk_id=matched_chunk.chunk_id,
                        document_id=matched_chunk.document_id,
                        source=source,
                        page_number=matched_chunk.page_number,
                        excerpt=matched_chunk.text[:200],
                    )
                )

        return citations
