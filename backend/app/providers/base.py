"""Provider interface for sequential local or consented free-tier JSON generation."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class ProviderError(RuntimeError):
    """Typed failure from a model provider."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class ProviderMetadata:
    name: str
    model: str
    is_mock: bool = False
    is_cloud: bool = False


@dataclass
class ProviderUsage:
    request_count: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    def record(self, *, input_tokens: int = 0, output_tokens: int = 0) -> None:
        """Record one completed request and its reported token usage."""
        self.request_count += 1
        self.record_tokens(input_tokens=input_tokens, output_tokens=output_tokens)

    def record_request(self) -> None:
        """Record an attempted inference request, including failed HTTP calls."""
        self.request_count += 1

    def record_tokens(self, *, input_tokens: int = 0, output_tokens: int = 0) -> None:
        """Add reported tokens without incrementing the request count."""
        self.input_tokens += max(0, input_tokens)
        self.output_tokens += max(0, output_tokens)


class ModelProvider(ABC):
    """Single-instance sequential model provider."""

    def __init__(self) -> None:
        self.usage = ProviderUsage()

    @property
    @abstractmethod
    def metadata(self) -> ProviderMetadata:
        """Return provider and model identification."""

    @property
    def supports_native_schema(self) -> bool:
        """Whether generate_raw enforces a JSON Schema natively."""
        return False

    @abstractmethod
    def generate_raw(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 900,
        cancel_check: Callable[[], bool] | None = None,
        response_schema: dict[str, object] | None = None,
    ) -> str:
        """Generate raw JSON text from bounded prompts."""

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[T],
        max_tokens: int = 900,
        max_retries: int = 1,
        cancel_check: Callable[[], bool] | None = None,
    ) -> T:
        """Generate and validate structured JSON with at most one repair retry."""
        last_summary = "unknown validation error"
        prompt = user_prompt
        native_schema = (
            schema_model.model_json_schema() if self.supports_native_schema else None
        )
        for attempt in range(max_retries + 1):
            if cancel_check and cancel_check():
                raise ProviderError("cancelled", "Generation cancelled by user.")
            if native_schema is not None:
                raw = self.generate_raw(
                    system_prompt=system_prompt,
                    user_prompt=prompt,
                    max_tokens=max_tokens,
                    cancel_check=cancel_check,
                    response_schema=native_schema,
                )
            else:
                raw = self.generate_raw(
                    system_prompt=system_prompt,
                    user_prompt=prompt,
                    max_tokens=max_tokens,
                    cancel_check=cancel_check,
                )
            cleaned = extract_json_object(raw)
            try:
                data = json.loads(cleaned)
                return schema_model.model_validate(data)
            except json.JSONDecodeError:
                last_summary = "invalid JSON"
                if attempt >= max_retries:
                    break
                prompt = (
                    f"{user_prompt}\n\n"
                    f"PREVIOUS OUTPUT FAILED VALIDATION: {last_summary}.\n"
                    "Return ONLY a single valid JSON object matching the exact schema."
                )
            except ValidationError as exc:
                details: list[str] = []
                for error in exc.errors()[:12]:
                    location = ".".join(str(part) for part in error["loc"])
                    message = str(error.get("msg", "invalid value"))
                    details.append(f"{location}: {message}")
                last_summary = "; ".join(details) or "schema mismatch"
                if attempt >= max_retries:
                    break
                prompt = (
                    f"{user_prompt}\n\n"
                    f"PREVIOUS OUTPUT FAILED VALIDATION. Missing or invalid fields: "
                    f"{last_summary}.\n"
                    "Return ONLY a single valid JSON object matching the exact schema."
                )
        raise ProviderError(
            "malformed_model_output",
            f"Model output did not match {schema_model.__name__} after "
            f"{max_retries + 1} attempts. Missing or invalid fields: {last_summary}.",
        )


def extract_json_object(raw: str) -> str:
    """Strip markdown fences or <think> blocks and extract the outer JSON object."""
    text = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if fence:
        return fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


class MockModelProvider(ModelProvider):
    """Deterministic test provider; never presented as real AI generation."""

    def __init__(
        self,
        responses: dict[str, str] | None = None,
        *,
        native_schema: bool = False,
    ) -> None:
        super().__init__()
        self._responses = responses or {}
        self._native_schema = native_schema
        self.calls: list[str] = []
        self.last_response_schema: dict[str, object] | None = None

    @property
    def metadata(self) -> ProviderMetadata:
        return ProviderMetadata(
            name="mock",
            model="deterministic-test-mock",
            is_mock=True,
            is_cloud=False,
        )

    @property
    def supports_native_schema(self) -> bool:
        return self._native_schema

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
        self.calls.append(system_prompt[:60])
        self.last_response_schema = response_schema
        self.usage.record(
            input_tokens=max(1, len(user_prompt) // 4),
            output_tokens=64,
        )
        for key, value in self._responses.items():
            if key.lower() in system_prompt.lower() or key.lower() in user_prompt.lower():
                return value
        raise ProviderError("mock_unconfigured", "No mock response matched prompt.")
