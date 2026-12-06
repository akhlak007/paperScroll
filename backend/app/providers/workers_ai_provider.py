"""Documented secondary adapter stub for Cloudflare Workers AI free-tier inference."""

from __future__ import annotations

from collections.abc import Callable

from .base import ModelProvider, ProviderError, ProviderMetadata


class WorkersAIProvider(ModelProvider):
    """Secondary free-tier adapter stub (deferred to Phase 6 cloud adapter)."""

    def __init__(self, model: str = "@cf/meta/llama-3.3-70b-instruct-fp8-fast") -> None:
        super().__init__()
        self._model = model

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            name="workers_ai",
            model=self._model,
            is_mock=False,
            is_cloud=True,
        )

    @property
    def supports_native_schema(self) -> bool:
        # Workers AI JSON mode requests a schema but does not guarantee conformance.
        return False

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
            "Cloudflare Workers AI adapter is deferred to Phase 6.",
        )
