"""Gemini runtime adapter with bounded retries and safe public failure codes."""
from dataclasses import dataclass, field
from time import perf_counter, sleep
from typing import Protocol

from google import genai
from google.genai import errors, types
from httpx2 import TimeoutException, TransportError
from pydantic import ValidationError

from app.config import Settings
from app.reasoning.grounding import GroundedDraft, SYSTEM


class ProviderFailure(RuntimeError):
    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


class Provider(Protocol):
    def generate(self, payload: str) -> GroundedDraft: ...


@dataclass
class ProviderMetrics:
    generations: int = 0
    attempts: int = 0
    sdk_responses: int = 0
    sdk_ms: float = 0.0
    validation_ms: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None
    thought_tokens: int | None = None
    errors: list[str] = field(default_factory=list)


class GeminiProvider:
    def __init__(self, settings: Settings, *, client=None, pause=sleep):
        self.settings = settings
        self.pause = pause
        key = settings.gemini_api_key.get_secret_value().strip()
        if client is None and (not key or not settings.gemini_model.strip()):
            raise ProviderFailure("provider_unconfigured")
        self.client = client if client is not None else genai.Client(
            api_key=key, vertexai=False,
            http_options=types.HttpOptions(
                timeout=round(settings.llm_timeout_seconds * 1000),
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )

    def generate(self, payload: str, *, metrics: ProviderMetrics | None = None, repair: bool = False) -> GroundedDraft:
        return self._generate(SYSTEM, GroundedDraft, payload, metrics,
                              retry_limit=0 if repair else self.settings.llm_max_retries)

    def language_json(self, system, schema, payload: str, *, metrics: ProviderMetrics):
        return self._generate(system, schema, payload, metrics, retry_limit=0)

    def _generate(self, system, schema, payload, metrics, *, retry_limit):
        stats = metrics if metrics is not None else ProviderMetrics()
        stats.generations += 1
        config = types.GenerateContentConfig(
            system_instruction=system, temperature=self.settings.llm_temperature,
            max_output_tokens=self.settings.llm_max_output_tokens,
            response_mime_type="application/json",
            response_json_schema=schema.model_json_schema(),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        for attempt in range(retry_limit + 1):
            retry = False
            try:
                stats.attempts += 1
                started = perf_counter()
                try:
                    result = self.client.models.generate_content(
                        model=self.settings.gemini_model, contents=payload, config=config,
                    )
                finally:
                    stats.sdk_ms += (perf_counter() - started) * 1000
                stats.sdk_responses += 1
                started = perf_counter()
                try:
                    usage = getattr(result, "usage_metadata", None)
                    for name, field in (("input_tokens", "prompt_token_count"), ("output_tokens", "candidates_token_count"),
                                        ("thought_tokens", "thoughts_token_count")):
                        if (count := getattr(usage, field, None)) is not None:
                            setattr(stats, name, (getattr(stats, name) or 0) + count)
                    return schema.model_validate_json(result.text or "")
                finally:
                    stats.validation_ms += (perf_counter() - started) * 1000
            except TimeoutException:
                kind = "provider_timeout"
                retry = True
            except TransportError:
                kind = "provider_unavailable"
                retry = True
            except errors.APIError as exc:
                if exc.code == 429:
                    kind = "provider_rate_limited"
                    retry = True
                elif exc.code in {408, 504}:
                    kind = "provider_timeout"
                    retry = True
                elif exc.code in {401, 403, 404}:
                    kind = "provider_configuration_error"
                else:
                    kind = "provider_unavailable"
                    retry = isinstance(exc.code, int) and exc.code >= 500
            except (ValidationError, ValueError, TypeError):
                kind = "invalid_provider_response"
            stats.errors.append(kind)
            if not retry or attempt == retry_limit:
                raise ProviderFailure(kind) from None
            self.pause(min(0.25 * 2 ** attempt, 1))
        raise AssertionError("Retry loop ended unexpectedly.")
