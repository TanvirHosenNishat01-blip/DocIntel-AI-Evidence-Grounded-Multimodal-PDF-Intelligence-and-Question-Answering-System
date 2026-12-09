"""Gemini adapter with bounded request budgets and sanitized diagnostics."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from threading import BoundedSemaphore, Lock
from time import perf_counter, sleep
from typing import Protocol

from google import genai
from google.genai import errors, types
from httpx2 import TimeoutException, TransportError
from pydantic import ValidationError

from app.config import Settings
from app.reasoning.grounding import GroundedDraft, SYSTEM


class ProviderFailure(RuntimeError):
    def __init__(self, kind: str, validation: str = ""):
        super().__init__(kind)
        self.kind = kind
        self.validation = validation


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
    validation_failures: list[str] = field(default_factory=list)
    finish_reasons: list[str] = field(default_factory=list)
    schema_repairs: int = 0
    cache_hits: int = 0
    language_transport_retries: int = 0


@dataclass
class RequestBudget:
    deadline: float
    remaining_attempts: int = 6
    language_transport_retries: int = 1


def _retry_after(error) -> float | None:
    headers = getattr(getattr(error, "response", None), "headers", None)
    value = headers.get("retry-after") if headers is not None else None
    if value:
        try:
            seconds = float(value)
        except (ValueError, OverflowError):
            try:
                seconds = (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                return None
        if 0 <= seconds < float("inf"):
            return seconds
    return None


class GeminiProvider:
    def __init__(self, settings: Settings, *, client=None, pause=sleep, clock=perf_counter):
        self.settings = settings
        self.pause = pause
        self.clock = clock
        self._budget: ContextVar[RequestBudget | None] = ContextVar("gemini_budget", default=None)
        self._slots = BoundedSemaphore(2)
        self._schedule_lock = Lock()
        self._next_start = 0.0
        self._quota_until = 0.0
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

    @contextmanager
    def request_budget(self):
        seconds = min(55.0, 2 * self.settings.llm_timeout_seconds + 5)
        token = self._budget.set(RequestBudget(self.clock() + seconds))
        try:
            yield
        finally:
            self._budget.reset(token)

    def _remaining(self) -> float:
        budget = self._budget.get()
        if budget is None:
            return self.settings.llm_timeout_seconds
        if budget.remaining_attempts <= 0:
            return 0.0
        return budget.deadline - self.clock()

    def can_correct_language(self) -> bool:
        budget = self._budget.get()
        return self._remaining() >= 3 and (budget is None or budget.remaining_attempts >= 2)

    def _defer_quota(self, seconds: float):
        with self._schedule_lock:
            self._quota_until = max(self._quota_until, self.clock() + seconds)

    def _call(self, payload, config, stats):
        remaining = self._remaining()
        if remaining <= 0 or not self._slots.acquire(timeout=min(1.5, remaining)):
            raise ProviderFailure("provider_timeout")
        try:
            with self._schedule_lock:
                now = self.clock()
                allowed = max(now, self._quota_until, self._next_start)
                delay = allowed - now
                if delay > min(1.5, self._remaining()):
                    kind = "provider_rate_limited" if self._quota_until > now else "provider_timeout"
                    raise ProviderFailure(kind)
                self._next_start = allowed + .15
            if delay:
                self.pause(delay)
            remaining = self._remaining()
            with self._schedule_lock:
                if self._quota_until > self.clock():
                    raise ProviderFailure("provider_rate_limited")
            if remaining <= 0:
                raise ProviderFailure("provider_timeout")
            budget = self._budget.get()
            if budget is not None:
                budget.remaining_attempts -= 1
            config = config.model_copy(update={"http_options": types.HttpOptions(
                timeout=max(1, round(min(remaining, self.settings.llm_timeout_seconds) * 1000)),
                retry_options=types.HttpRetryOptions(attempts=1),
            )})
            stats.attempts += 1
            started = self.clock()
            try:
                return self.client.models.generate_content(model=self.settings.gemini_model,
                                                           contents=payload, config=config)
            except errors.APIError as exc:
                if exc.code == 429 and budget is not None:
                    delay = _retry_after(exc)
                    self._defer_quota(delay if delay is not None else .75)
                raise
            finally:
                stats.sdk_ms += (self.clock() - started) * 1000
        finally:
            self._slots.release()

    def generate(self, payload: str, *, metrics: ProviderMetrics | None = None, repair: bool = False) -> GroundedDraft:
        stats = metrics if metrics is not None else ProviderMetrics()
        try:
            return self._generate(SYSTEM, GroundedDraft, payload, stats,
                                  retry_limit=0 if repair else self.settings.llm_max_retries)
        except ProviderFailure as error:
            # Direct adapter callers retain their original single-generation contract.
            # Every HTTP AnswerService request sets an explicit shared budget.
            if (self._budget.get() is None or repair
                    or error.validation not in {"empty", "truncated", "schema"} or self._remaining() < 1):
                raise
            stats.schema_repairs += 1
            instruction = SYSTEM + (
                "\nThe previous response was incomplete or invalid JSON. Use the exact schema, a short answer, "
                "and only the minimum necessary verbatim quotations. For an insufficient answer use only the status."
            )
            return self._generate(instruction, GroundedDraft, payload, stats, retry_limit=0)

    def language_json(self, system, schema, payload: str, *, metrics: ProviderMetrics):
        budget = self._budget.get()
        limit = int(bool(budget and budget.language_transport_retries))
        return self._generate(system, schema, payload, metrics, retry_limit=limit, language=True)

    def _parse(self, result, schema, stats):
        usage = getattr(result, "usage_metadata", None)
        for name, field in (("input_tokens", "prompt_token_count"), ("output_tokens", "candidates_token_count"),
                            ("thought_tokens", "thoughts_token_count")):
            if (count := getattr(usage, field, None)) is not None:
                setattr(stats, name, (getattr(stats, name) or 0) + count)
        candidates = getattr(result, "candidates", None) or []
        observed = getattr(candidates[0], "finish_reason", None) if candidates else None
        finish = getattr(observed, "value", observed)
        allowed = {reason.value for reason in types.FinishReason}
        if finish in allowed:
            stats.finish_reasons.append(finish)
        failure = ""
        if finish == "MAX_TOKENS":
            failure = "truncated"
        elif finish in allowed - {"STOP", "FINISH_REASON_UNSPECIFIED", "MALFORMED_RESPONSE"}:
            failure = "blocked"
        else:
            try:
                text = result.text or ""
                if text.strip():
                    return schema.model_validate_json(text)
                failure = "empty"
            except (ValidationError, ValueError, TypeError):
                failure = "schema"
        stats.validation_failures.append(failure)
        raise ProviderFailure("invalid_provider_response", failure) from None

    def _generate(self, system, schema, payload, stats, *, retry_limit, language=False):
        stats.generations += 1
        config = types.GenerateContentConfig(
            system_instruction=system, temperature=self.settings.llm_temperature,
            max_output_tokens=self.settings.llm_max_output_tokens,
            response_mime_type="application/json", response_json_schema=schema.model_json_schema(),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        for attempt in range(retry_limit + 1):
            retry = False
            delay = min(.25 * 2 ** attempt, 1.0)
            try:
                result = self._call(payload, config, stats)
                stats.sdk_responses += 1
                started = self.clock()
                try:
                    return self._parse(result, schema, stats)
                finally:
                    stats.validation_ms += (self.clock() - started) * 1000
            except ProviderFailure as error:
                stats.errors.append(error.kind)
                raise
            except TimeoutException:
                kind, retry = "provider_timeout", True
            except TransportError:
                kind, retry = "provider_unavailable", True
            except errors.APIError as exc:
                if exc.code == 429:
                    kind, retry = "provider_rate_limited", True
                    wait = _retry_after(exc)
                    delay = max(delay, wait if wait is not None else .75)
                elif exc.code in {408, 504}:
                    kind, retry = "provider_timeout", True
                elif exc.code in {401, 403, 404}:
                    kind = "provider_configuration_error"
                else:
                    kind = "provider_unavailable"
                    retry = isinstance(exc.code, int) and exc.code >= 500
            stats.errors.append(kind)
            if not retry or attempt == retry_limit or delay > min(1.5, self._remaining()):
                raise ProviderFailure(kind) from None
            if language:
                # Reserve time for validation or safe fallback. All language
                # stages share a single opportunity to recover a transport error.
                budget = self._budget.get()
                if budget is None or budget.remaining_attempts < 2 or self._remaining() < delay + 3:
                    raise ProviderFailure(kind) from None
                budget.language_transport_retries -= 1
                stats.language_transport_retries += 1
            self.pause(delay)
        raise AssertionError("Retry loop ended unexpectedly.")
