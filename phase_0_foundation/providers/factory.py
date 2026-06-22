"""Factory — select LLM provider from settings."""

from __future__ import annotations

from phase_0_foundation.config.settings import LLMProvider, Settings, get_settings
from phase_0_foundation.providers.base import LLMProvider as LLMProviderProtocol
from phase_0_foundation.providers.gemini_provider import GeminiProvider
from phase_0_foundation.providers.grok_provider import GrokProvider
from phase_0_foundation.shared.exceptions import ConfigurationError


def get_llm_provider(settings: Settings | None = None) -> LLMProviderProtocol:
    """
    Return the configured LLM provider instance.

    Switch providers by setting LLM_PROVIDER=gemini|grok in .env — no code changes.
    """
    cfg = settings or get_settings()

    if cfg.llm_provider == LLMProvider.GEMINI:
        return GeminiProvider(cfg)
    if cfg.llm_provider == LLMProvider.GROK:
        return GrokProvider(cfg)

    raise ConfigurationError(f"Unsupported LLM provider: {cfg.llm_provider}")
