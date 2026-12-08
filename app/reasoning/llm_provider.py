"""Gemini runtime adapter with bounded retries and safe public failure codes."""
from time import sleep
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

    def generate(self, payload: str) -> GroundedDraft:
        config = types.GenerateContentConfig(
            system_instruction=SYSTEM, temperature=self.settings.llm_temperature,
            max_output_tokens=self.settings.llm_max_output_tokens,
            response_mime_type="application/json",
            response_json_schema=GroundedDraft.model_json_schema(),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        for attempt in range(self.settings.llm_max_retries + 1):
            retry = False
            try:
                result = self.client.models.generate_content(
                    model=self.settings.gemini_model, contents=payload, config=config,
                )
                return GroundedDraft.model_validate_json(result.text or "")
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
            if not retry or attempt == self.settings.llm_max_retries:
                raise ProviderFailure(kind) from None
            self.pause(min(0.25 * 2 ** attempt, 1))
        raise AssertionError("Retry loop ended unexpectedly.")
