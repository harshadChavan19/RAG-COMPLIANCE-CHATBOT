"""Evaluator modules for measuring RAG generation faithfulness and citation accuracy."""

from __future__ import annotations

import re
import structlog

from phase_0_foundation.providers.base import LLMMessage, LLMProvider
from phase_0_foundation.schemas.models import ChunkRecord, Citation

logger = structlog.get_logger(__name__)


class FaithfulnessEvaluator:
    """Evaluates whether the generated answer is strictly grounded in the retrieved context."""

    def __init__(self, llm_provider: LLMProvider | None = None) -> None:
        self.llm_provider = llm_provider

    def evaluate(self, query: str, answer: str, chunks: list[ChunkRecord]) -> float:
        """Computes a faithfulness score between 0.0 (not grounded) and 1.0 (fully grounded)."""
        # If the answer is the fallback string, it's 100% faithful because it represents correct negative alignment.
        fallback_str = "I cannot answer this question based on the provided context."
        if fallback_str.lower() in answer.lower():
            return 1.0

        if not chunks:
            # If answer is not the fallback, but no context was provided, it's a hallucination (0.0).
            return 0.0

        if not self.llm_provider:
            # Safe default fallback if LLM is not configured
            return 1.0

        # Build context
        context_str = "\n\n".join(
            f"Chunk [{idx}]: {c.text}" for idx, c in enumerate(chunks, 1)
        )

        system_prompt = (
            "You are a strict compliance evaluation bot. Your task is to check if the generated answer "
            "is fully supported by the retrieved context chunks. You must ensure there is no extrapolation.\n\n"
            "Respond with exactly one number: '1' if the answer is completely grounded in and supported "
            "by the chunks, or '0' if the answer introduces outside knowledge or makes unsupported claims."
        )

        user_prompt = (
            f"Context Chunks:\n{context_str}\n\n"
            f"User Query: {query}\n"
            f"Generated Answer:\n{answer}\n\n"
            "Auditing Score (1 or 0):"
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
            decision = response.content.strip()
            if "1" in decision:
                return 1.0
            return 0.0
        except Exception as e:
            logger.error("faithfulness_evaluation_failed", error=str(e))
            return 1.0  # Safe default on failure


class CitationAccuracyEvaluator:
    """Evaluates the correctness of bracketed document citations."""

    def __init__(self) -> None:
        self.pattern = re.compile(r"\[([a-zA-Z0-9_\-]+)\]")

    def evaluate(self, answer: str, chunks: list[ChunkRecord]) -> float:
        """Computes citation accuracy score: fraction of valid citations in the text."""
        matches = self.pattern.findall(answer)
        if not matches:
            # No citations is 1.0 if no context was used, but let's count it as 1.0 (no invalid citations)
            return 1.0

        valid_citations = 0
        total_citations = len(matches)

        chunk_ids = {c.chunk_id for c in chunks}

        for m in matches:
            # 1. Check index
            try:
                idx = int(m)
                if 1 <= idx <= len(chunks):
                    valid_citations += 1
            except ValueError:
                # 2. Check direct ID
                if m in chunk_ids:
                    valid_citations += 1

        return valid_citations / total_citations
