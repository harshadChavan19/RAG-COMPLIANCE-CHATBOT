"""LLM provider abstraction — swap Gemini/Grok without changing later phases."""

from __future__ import annotations

from phase_0_foundation.providers.base import LLMMessage, LLMProvider, LLMResponse
from phase_0_foundation.providers.factory import get_llm_provider

__all__ = [
    "LLMMessage",
    "LLMProvider",
    "LLMResponse",
    "get_llm_provider",
]
