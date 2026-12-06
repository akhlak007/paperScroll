"""Documented secondary adapter stub for Groq free-tier inference."""

from __future__ import annotations

from collections.abc import Callable

from .base import ModelProvider, ProviderError, ProviderMetadata


class GroqProvider(ModelProvider):
    """Secondary free-tier adapter stub (not enabled in Phase 3B initial rollout)."""

    def __init__(self, model: str = "qwen/qwen3.8-27b") -> None:
        super().__init__()
        self._model = model

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(name="groq", model=self._model, is_mock=False, is_cloud=True)

    @property
    def supports_native_schema(self) -> bool:
        return True

    def generate_raw(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 900,
        cancel_check: Callable[[], bool] | None = None,
        response_schema: dict[str, object] | None = None,
    ) -> str:
        raise ProviderError(
            "provider_not_enabled",
            "Groq adapter is documented as a secondary option and is not enabled.",
        )
