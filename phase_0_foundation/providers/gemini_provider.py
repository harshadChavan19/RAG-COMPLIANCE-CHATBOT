"""Google Gemini provider — free tier via Google AI Studio API key."""

from __future__ import annotations

import google.generativeai as genai

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.providers.base import LLMMessage, LLMResponse
from phase_0_foundation.shared.exceptions import ConfigurationError, ProviderError


class GeminiProvider:
    """
    Gemini adapter using google-generativeai SDK.

    Why Gemini as default?
    - Generous free tier on Google AI Studio (rate-limited but $0 for development).
    - Strong multilingual + long-context support for regulatory documents.
    - Alternatives: Grok (xAI free credits vary), Ollama (fully local, needs GPU/RAM),
      OpenAI (paid), Azure OpenAI (enterprise billing).
    """

    provider_name = "gemini"

    def __init__(self, settings: Settings) -> None:
        if not settings.gemini_api_key:
            raise ConfigurationError(
                "GEMINI_API_KEY is required when LLM_PROVIDER=gemini. "
                "Get a free key at https://aistudio.google.com/apikey"
            )
        genai.configure(api_key=settings.gemini_api_key.get_secret_value())
        self._model_name = settings.gemini_model
        self._temperature = settings.llm_temperature
        self._max_output_tokens = settings.llm_max_output_tokens
        self._model = genai.GenerativeModel(self._model_name)

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> LLMResponse:
        system_parts: list[str] = []
        conversation: list[str] = []

        for msg in messages:
            if msg.role == "system":
                system_parts.append(msg.content)
            elif msg.role == "user":
                conversation.append(f"User: {msg.content}")
            elif msg.role == "assistant":
                conversation.append(f"Assistant: {msg.content}")

        prompt = ""
        if system_parts:
            prompt += "\n\n".join(system_parts) + "\n\n"
        prompt += "\n".join(conversation)

        try:
            response = self._model.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=temperature if temperature is not None else self._temperature,
                    max_output_tokens=(
                        max_output_tokens
                        if max_output_tokens is not None
                        else self._max_output_tokens
                    ),
                ),
            )
        except Exception as exc:
            raise ProviderError(f"Gemini API error: {exc}") from exc

        text = getattr(response, "text", None) or ""
        usage: dict[str, int] = {}
        meta = getattr(response, "usage_metadata", None)
        if meta:
            usage = {
                "prompt_tokens": getattr(meta, "prompt_token_count", 0) or 0,
                "completion_tokens": getattr(meta, "candidates_token_count", 0) or 0,
                "total_tokens": getattr(meta, "total_token_count", 0) or 0,
            }

        return LLMResponse(
            content=text.strip(),
            model=self._model_name,
            provider=self.provider_name,
            token_usage=usage,
        )
