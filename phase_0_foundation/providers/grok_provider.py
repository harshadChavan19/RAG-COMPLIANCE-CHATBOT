"""xAI Grok provider — OpenAI-compatible REST API."""

from __future__ import annotations

import httpx

from phase_0_foundation.config.settings import Settings
from phase_0_foundation.providers.base import LLMMessage, LLMResponse
from phase_0_foundation.shared.exceptions import ConfigurationError, ProviderError


class GrokProvider:
    """
    Grok adapter via xAI REST API (OpenAI-compatible chat completions).

    Why support Grok alongside Gemini?
    - Lets you compare answer quality on compliance prompts at no framework cost.
    - xAI occasionally offers promotional free credits; check https://x.ai/api.
    - Alternatives: keep Gemini only (simpler), or add Ollama for fully offline inference.
    """

    provider_name = "grok"

    def __init__(self, settings: Settings) -> None:
        if not settings.grok_api_key:
            raise ConfigurationError(
                "GROK_API_KEY is required when LLM_PROVIDER=grok. "
                "Get a key at https://console.x.ai/"
            )
        self._api_key = settings.grok_api_key.get_secret_value()
        self._model_name = settings.grok_model
        self._base_url = settings.grok_base_url.rstrip("/")
        self._temperature = settings.llm_temperature
        self._max_output_tokens = settings.llm_max_output_tokens

    def generate(
        self,
        messages: list[LLMMessage],
        *,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> LLMResponse:
        payload = {
            "model": self._model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature if temperature is not None else self._temperature,
            "max_tokens": (
                max_output_tokens
                if max_output_tokens is not None
                else self._max_output_tokens
            ),
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=120.0) as client:
                resp = client.post(
                    f"{self._base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                )
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as exc:
            raise ProviderError(f"Grok API HTTP error: {exc}") from exc
        except Exception as exc:
            raise ProviderError(f"Grok API error: {exc}") from exc

        try:
            choice = data["choices"][0]
            content = choice["message"]["content"]
            usage_raw = data.get("usage", {})
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"Unexpected Grok response shape: {data}") from exc

        usage = {
            "prompt_tokens": int(usage_raw.get("prompt_tokens", 0)),
            "completion_tokens": int(usage_raw.get("completion_tokens", 0)),
            "total_tokens": int(usage_raw.get("total_tokens", 0)),
        }

        return LLMResponse(
            content=(content or "").strip(),
            model=self._model_name,
            provider=self.provider_name,
            token_usage=usage,
        )
