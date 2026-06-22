"""LLM provider protocol — implemented by Gemini and Grok adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class LLMMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class LLMResponse:
    content: str
    model: str
    provider: str
    token_usage: dict[str, int] = field(default_factory=dict)


@runtime_checkable
class LLMProvider(Protocol):
    """
    Minimal interface for Phase 5 generation.

    Why a Protocol instead of ABC?
    - Duck typing: any class with generate() works without inheritance.
    - Alternative: LangChain ChatModel — faster to prototype but couples us to LangChain.
    - Alternative: direct API calls in Phase 5 — duplicates provider logic per phase.
    """

    provider_name: str

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> LLMResponse: ...
