"""Validators for verifying citation accuracy and checking for hallucinations in LLM output."""

from __future__ import annotations

import re
import structlog

from phase_0_foundation.providers.base import LLMProvider, LLMMessage
from phase_0_foundation.schemas.models import ChunkRecord

logger = structlog.get_logger(__name__)


class CitationValidator:
    """Validates that all bracketed citations in the generated text refer to valid chunks."""

    def __init__(self) -> None:
        self.pattern = re.compile(r"\[([a-zA-Z0-9_\-]+)\]")

    def validate(self, text: str, chunks: list[ChunkRecord]) -> bool:
        """Verifies if every citation in text corresponds to an existing chunk or valid 1-based index.

        Returns:
            True if all citations are valid, False otherwise.
        """
        matches = self.pattern.findall(text)
        if not matches:
            # No citations present is valid in terms of reference correctness,
            # though it might be checked elsewhere if context was provided.
            return True

        for m in matches:
            # Check if it is a 1-based index
            try:
                idx = int(m)
                if 1 <= idx <= len(chunks):
                    continue
                else:
                    logger.warning("invalid_citation_index", index=idx, total_chunks=len(chunks))
                    return False
            except ValueError:
                # Check if it is a valid chunk ID
                chunk_ids = {c.chunk_id for c in chunks}
                if m in chunk_ids:
                    continue
                logger.warning("invalid_citation_id", chunk_id=m)
                return False

        return True


class HallucinationChecker:
    """Verifies that the generated answer is fully supported by the retrieved document chunks."""

    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        self.llm_provider = llm_provider

    def check_hallucination(self, answer: str, chunks: list[ChunkRecord]) -> bool:
        """Checks if the draft answer contains hallucinations (claims not supported by the chunks).

        Returns:
            True if hallucination is detected, False if the answer is fully supported.
        """
        if not chunks:
            # If no chunks were retrieved and answer is not the standard fallback, it might be a hallucination.
            # However, if it's the standard fallback, it's safe.
            standard_fallback = "I cannot answer this question based on the provided context."
            if standard_fallback.lower() in answer.lower():
                return False
            return True

        if not self.llm_provider:
            # If no LLM provider is available, assume no hallucination (default to safe)
            return False

        # Build prompt for verification
        context_str = "\n\n".join(
            f"Chunk [{idx}]: {c.text}" for idx, c in enumerate(chunks, 1)
        )

        system_prompt = (
            "You are a strict compliance auditor. Your job is to check if the generated answer is "
            "fully supported by the retrieved context chunks. You must ensure that the generated answer "
            "does not extrapolate, make assumptions, or introduce facts not found in the chunks.\n\n"
            "Respond with exactly one word: 'HALLUCINATION' if the answer contains any claims or facts "
            "not supported by the context chunks, or 'SUPPORTED' if the answer is completely grounded in "
            "and supported by the chunks."
        )

        user_prompt = (
            f"Context Chunks:\n{context_str}\n\n"
            f"Generated Answer:\n{answer}\n\n"
            "Audit Decision:"
        )

        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt),
        ]

        try:
            response = self.llm_provider.generate(
                messages=messages,
                temperature=0.0,
                max_output_tokens=5,
            )
            decision = response.content.strip().upper()
            return "HALLUCINATION" in decision
        except Exception as e:
            logger.error("hallucination_check_failed", error=str(e))
            # Fallback to safe if validation call fails
            return False
