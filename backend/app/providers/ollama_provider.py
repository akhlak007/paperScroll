"""Ollama local inference provider using bounded sequential HTTP requests."""

from __future__ import annotations

from collections.abc import Callable
from urllib.parse import urlparse

import httpx

from ..config import settings
from .base import ModelProvider, ProviderError, ProviderMetadata


class OllamaProvider(ModelProvider):
    """Sequential local Ollama provider bound to localhost by default."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout_s: float | None = None,
        num_ctx: int | None = None,
    ) -> None:
        super().__init__()
        self._base_url = (base_url or settings.ollama_base_url).rstrip("/")
        parsed = urlparse(self._base_url)
        if parsed.scheme != "http" or parsed.hostname not in {
            "127.0.0.1",
            "localhost",
            "::1",
        }:
            raise ValueError("OllamaProvider only permits a local HTTP endpoint.")
        self._model = model or settings.ollama_model
        self._timeout_s = timeout_s or settings.llm_timeout_s
        self._num_ctx = num_ctx or settings.llm_num_ctx

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(name="ollama", model=self._model, is_mock=False)

    def health_check(self) -> tuple[bool, list[str]]:
        """Check whether local Ollama is reachable and list installed models."""
        try:
            with httpx.Client(timeout=3.0) as client:
                resp = client.get(f"{self._base_url}/api/tags")
                resp.raise_for_status()
                models = [
                    m.get("name", "")
                    for m in resp.json().get("models", [])
                    if isinstance(m, dict) and m.get("name")
                ]
                return True, models
        except Exception:
            return False, []

    def generate_raw(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 900,
        cancel_check: Callable[[], bool] | None = None,
        response_schema: dict[str, object] | None = None,
    ) -> str:
        if cancel_check and cancel_check():
            raise ProviderError("cancelled", "Generation cancelled.")

        payload = {
            "model": self._model,
            "stream": False,
            "format": "json",
            "think": False,
            "keep_alive": 0,
            "options": {
                "temperature": 0.1,
                "num_ctx": self._num_ctx,
                "num_predict": max_tokens,
            },
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        self.usage.record_request()
        try:
            with httpx.Client(timeout=self._timeout_s) as client:
                resp = client.post(f"{self._base_url}/api/chat", json=payload)
                if resp.status_code == 404:
                    raise ProviderError(
                        "model_not_installed",
                        f"Ollama model '{self._model}' is not installed locally.",
                    )
                resp.raise_for_status()
                data = resp.json()
        except ProviderError:
            raise
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "llm_timeout",
                f"Local model '{self._model}' timed out after {self._timeout_s}s.",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "ollama_unavailable",
                f"Local Ollama server is unavailable at {self._base_url}: {exc}",
            ) from exc

        self.usage.record_tokens(
            input_tokens=int(data.get("prompt_eval_count", 0) or 0),
            output_tokens=int(data.get("eval_count", 0) or 0),
        )
        message = data.get("message") or {}
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ProviderError("empty_model_output", "Model returned empty content.")
        return content
