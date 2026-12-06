"""Google Gemini API free-tier provider with native structured output and 429 handling."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from ..config import settings
from .base import ModelProvider, ProviderError, ProviderMetadata

_GEMINI_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"


def to_gemini_response_schema(json_schema: dict[str, Any]) -> dict[str, Any]:
    """Convert a Pydantic JSON Schema into Gemini OpenAPI 3.0 responseSchema."""
    defs = json_schema.get("$defs", {})

    def _resolve(node: dict[str, Any]) -> dict[str, Any]:
        if "$ref" in node:
            ref_name = str(node["$ref"]).rsplit("/", 1)[-1]
            target = defs.get(ref_name, {})
            return _resolve(target)

        if "anyOf" in node:
            non_null = [s for s in node["anyOf"] if s.get("type") != "null"]
            if non_null:
                resolved = _resolve(non_null[0])
                if len(non_null) < len(node["anyOf"]):
                    resolved["nullable"] = True
                return resolved

        raw_type = node.get("type", "object")
        type_map = {
            "object": "OBJECT",
            "array": "ARRAY",
            "string": "STRING",
            "integer": "INTEGER",
            "number": "NUMBER",
            "boolean": "BOOLEAN",
        }
        out: dict[str, Any] = {"type": type_map.get(str(raw_type), "STRING")}

        if "enum" in node and isinstance(node["enum"], list):
            out["enum"] = [str(v) for v in node["enum"]]

        if out["type"] == "OBJECT":
            props = node.get("properties", {})
            if isinstance(props, dict):
                out["properties"] = {k: _resolve(v) for k, v in props.items()}
            else:
                out["properties"] = {}
            req = node.get("required")
            if isinstance(req, list):
                out["required"] = [str(r) for r in req]
        elif out["type"] == "ARRAY":
            items = node.get("items")
            out["items"] = _resolve(items) if isinstance(items, dict) else {"type": "STRING"}

        return out

    return _resolve(json_schema)


class GeminiProvider(ModelProvider):
    """Strictly free-tier Google Gemini REST provider (consent & public-doc gated)."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str | None = None,
        timeout_s: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__()
        self._api_key = (api_key if api_key is not None else settings.gemini_api_key).strip()
        self._model = model or settings.gemini_model
        self._timeout_s = timeout_s or settings.gemini_timeout_s
        self._transport = transport

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            name="gemini",
            model=self._model,
            is_mock=False,
            is_cloud=True,
        )

    @property
    def supports_native_schema(self) -> bool:
        return True

    def generate_raw(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1200,
        cancel_check: Callable[[], bool] | None = None,
        response_schema: dict[str, object] | None = None,
    ) -> str:
        if cancel_check and cancel_check():
            raise ProviderError("cancelled", "Generation cancelled.")
        if not self._api_key:
            raise ProviderError(
                "missing_api_key",
                "PAPERSCROLL_GEMINI_API_KEY is not configured on the local backend.",
            )

        gen_config: dict[str, Any] = {
            "temperature": 0.1,
            "maxOutputTokens": max_tokens,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        }
        if response_schema is not None:
            gen_config["responseSchema"] = to_gemini_response_schema(response_schema)

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_config,
        }
        url = f"{_GEMINI_ENDPOINT}/{self._model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }

        self.usage.record_request()
        try:
            with httpx.Client(timeout=self._timeout_s, transport=self._transport) as client:
                resp = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "llm_timeout",
                f"Gemini request timed out after {self._timeout_s}s.",
            ) from exc
        except httpx.HTTPError as exc:
            raise ProviderError(
                "cloud_unavailable",
                f"Gemini API connection failed: {type(exc).__name__}",
            ) from exc

        if resp.status_code == 429:
            raise ProviderError(
                "quota_exhausted",
                "Free-tier Gemini quota exhausted (HTTP 429). No paid fallback is enabled; "
                "view existing/cached reels or retry after quota resets.",
            )
        if resp.status_code == 402:
            raise ProviderError(
                "billing_required",
                "Gemini refused the unbilled request (HTTP 402). PaperScroll will not "
                "enable billing or use a paid fallback.",
            )
        if resp.status_code in {401, 403}:
            raise ProviderError(
                "invalid_api_key",
                f"Gemini API rejected credentials (HTTP {resp.status_code}). Check backend key.",
            )
        if resp.status_code >= 400:
            raise ProviderError(
                "provider_http_error",
                f"Gemini API returned HTTP {resp.status_code}.",
            )

        data = resp.json()
        usage_meta = data.get("usageMetadata") or {}
        self.usage.record_tokens(
            input_tokens=int(usage_meta.get("promptTokenCount", 0) or 0),
            output_tokens=int(usage_meta.get("candidatesTokenCount", 0) or 0),
        )

        candidates = data.get("candidates") or []
        if not candidates:
            raise ProviderError("empty_model_output", "Gemini returned no candidates.")
        parts = ((candidates[0].get("content") or {}).get("parts")) or []
        text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict)).strip()
        if not text:
            raise ProviderError("empty_model_output", "Gemini returned empty text.")
        return text
