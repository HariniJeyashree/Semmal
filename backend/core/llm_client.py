"""Reusable, resilient multi-provider LLM client with retry, fallback, and telemetry."""

from abc import ABC, abstractmethod
import asyncio
from dataclasses import dataclass, field
import json
import logging
import random
import time
from typing import Any, Callable, Dict, Optional, Tuple, Type, TypeVar

import httpx
from fastapi import HTTPException
from google import genai
from google.genai import types as genai_types
from google.genai.errors import APIError as GeminiAPIError
from groq import APIError as GroqAPIError
from groq import AsyncGroq
from pydantic import BaseModel, ValidationError

from core.config import GEMINI_API_KEY, GROQ_API_KEY

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger(__name__)

# Initialize clients if keys are present
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# Disable SSL verification only if needed in dev proxy environments
http_client = httpx.AsyncClient(verify=False)
groq_client = AsyncGroq(api_key=GROQ_API_KEY, http_client=http_client) if GROQ_API_KEY else None

# Approximate published token rates (USD per 1M tokens) for telemetry estimation
MODEL_PRICING_USD_PER_1M: Dict[str, Dict[str, float]] = {
    "gemini-2.5-flash": {"input": 0.15, "output": 0.60},
    "llama-3.3-70b-versatile": {"input": 0.59, "output": 0.79},
    "mock": {"input": 0.0, "output": 0.0},
}


@dataclass(frozen=True)
class RetryPolicy:
    """Exponential backoff configuration for transient provider errors."""

    max_retries: int = 3
    base_backoff_sec: float = 0.5
    retryable_status_codes: Tuple[int, ...] = (429, 500, 502, 503, 504)

    def compute_delay(self, attempt: int) -> float:
        return self.base_backoff_sec * (2 ** attempt) + random.uniform(0.0, 0.1 * self.base_backoff_sec)


@dataclass
class LLMTelemetryTracker:
    """Tracks call volume, retries, fallbacks, latency, token estimates, and cost."""

    pricing_table: Dict[str, Dict[str, float]] = field(
        default_factory=lambda: dict(MODEL_PRICING_USD_PER_1M)
    )
    metrics: Dict[str, Any] = field(
        default_factory=lambda: {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "gemini_retries": 0,
            "groq_fallbacks": 0,
            "total_latency_ms": 0.0,
            "total_input_tokens": 0,
            "total_output_tokens": 0,
            "total_estimated_cost_usd": 0.0,
        }
    )

    @staticmethod
    def estimate_tokens(text: str) -> int:
        return max(1, len(text) // 4) if text else 0

    def estimate_cost(self, model_name: str, input_tokens: int, output_tokens: int) -> float:
        rates = self.pricing_table.get(model_name, {"input": 0.0, "output": 0.0})
        return (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000.0

    def record_call_start(self) -> None:
        self.metrics["total_calls"] += 1

    def record_retry(self, provider_name: str) -> None:
        if provider_name == "gemini":
            self.metrics["gemini_retries"] += 1

    def record_fallback(self, provider_name: str) -> None:
        if provider_name == "groq":
            self.metrics["groq_fallbacks"] += 1

    def record_success(self, model_name: str, in_tokens: int, out_tokens: int, elapsed_ms: float) -> float:
        cost = self.estimate_cost(model_name, in_tokens, out_tokens)
        self.metrics["successful_calls"] += 1
        self.metrics["total_latency_ms"] += elapsed_ms
        self.metrics["total_input_tokens"] += in_tokens
        self.metrics["total_output_tokens"] += out_tokens
        self.metrics["total_estimated_cost_usd"] += cost
        return cost

    def record_failure(self, elapsed_ms: float) -> None:
        self.metrics["failed_calls"] += 1
        self.metrics["total_latency_ms"] += elapsed_ms

    def snapshot(self) -> Dict[str, Any]:
        total = self.metrics["total_calls"]
        return {
            **self.metrics,
            "avg_latency_ms": round(self.metrics["total_latency_ms"] / total, 2) if total else 0.0,
            "avg_cost_usd": round(self.metrics["total_estimated_cost_usd"] / total, 8) if total else 0.0,
            "failure_rate": round(self.metrics["failed_calls"] / total, 4) if total else 0.0,
        }

    def reset(self) -> None:
        for key, value in self.metrics.items():
            self.metrics[key] = 0.0 if isinstance(value, float) else 0


class BaseLLMProvider(ABC):
    """Abstract base class for structured JSON LLM providers."""

    name: str
    model_name: str

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the provider client is configured and ready."""

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        retry_policy: RetryPolicy,
        telemetry: LLMTelemetryTracker,
    ) -> Tuple[T, int]:
        """Generate and validate a Pydantic schema response, returning (model, out_tokens)."""


class GeminiProvider(BaseLLMProvider):
    """Google Gemini structured completion provider with exponential backoff."""

    name = "gemini"

    def __init__(
        self,
        client_getter: Optional[Callable[[], Any]] = None,
        model_name: str = "gemini-2.5-flash",
    ) -> None:
        self._client_getter = client_getter or (lambda: gemini_client)
        self.model_name = model_name

    def is_available(self) -> bool:
        return self._client_getter() is not None

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        retry_policy: RetryPolicy,
        telemetry: LLMTelemetryTracker,
    ) -> Tuple[T, int]:
        client = self._client_getter()
        if not client:
            raise RuntimeError("Gemini client is not configured.")

        for attempt in range(retry_policy.max_retries):
            try:
                response = await client.aio.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=genai_types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                    ),
                )
                parsed_data = schema.model_validate_json(response.text)
                out_tokens = telemetry.estimate_tokens(response.text)
                return parsed_data, out_tokens
            except GeminiAPIError as exc:
                status_code = getattr(exc, "code", None)
                is_retryable = status_code in retry_policy.retryable_status_codes or status_code is None
                if is_retryable and attempt < retry_policy.max_retries - 1:
                    telemetry.record_retry(self.name)
                    delay = retry_policy.compute_delay(attempt)
                    logger.warning(
                        "Gemini API error (%s); retrying in %.2fs (attempt %d/%d).",
                        status_code,
                        delay,
                        attempt + 1,
                        retry_policy.max_retries,
                    )
                    await asyncio.sleep(delay)
                    continue
                raise


class GroqProvider(BaseLLMProvider):
    """Groq fallback provider using JSON object mode with schema instructions."""

    name = "groq"

    def __init__(
        self,
        client_getter: Optional[Callable[[], Any]] = None,
        model_name: str = "llama-3.3-70b-versatile",
    ) -> None:
        self._client_getter = client_getter or (lambda: groq_client)
        self.model_name = model_name

    def is_available(self) -> bool:
        return self._client_getter() is not None

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        retry_policy: RetryPolicy,
        telemetry: LLMTelemetryTracker,
    ) -> Tuple[T, int]:
        client = self._client_getter()
        if not client:
            raise RuntimeError("Groq client is not configured.")

        groq_prompt = (
            f"{prompt}\n\nPlease output valid JSON that strictly satisfies this JSON schema. "
            f"Do not output anything other than JSON.\n{json.dumps(schema.model_json_schema())}"
        )
        chat_completion = await client.chat.completions.create(
            messages=[{"role": "user", "content": groq_prompt}],
            model=self.model_name,
            response_format={"type": "json_object"},
        )
        content = chat_completion.choices[0].message.content
        parsed_data = schema.model_validate_json(content)
        out_tokens = telemetry.estimate_tokens(content)
        return parsed_data, out_tokens


class ResilientLLMClient:
    """
    Reusable multi-provider LLM orchestrator supporting primary + fallback providers,
    exponential backoff, Pydantic schema validation, and telemetry tracking.
    """

    def __init__(
        self,
        primary: BaseLLMProvider,
        fallback: Optional[BaseLLMProvider] = None,
        telemetry: Optional[LLMTelemetryTracker] = None,
    ) -> None:
        self.primary = primary
        self.fallback = fallback
        self.telemetry = telemetry or LLMTelemetryTracker()

    async def generate_completion(
        self,
        prompt: str,
        schema: Type[T],
        max_retries: int = 3,
        base_backoff_sec: float = 0.5,
    ) -> dict:
        start_time = time.perf_counter()
        self.telemetry.record_call_start()
        in_tokens = self.telemetry.estimate_tokens(prompt)
        retry_policy = RetryPolicy(max_retries=max_retries, base_backoff_sec=base_backoff_sec)

        has_primary = self.primary.is_available()
        has_fallback = self.fallback is not None and self.fallback.is_available()

        if not has_primary and not has_fallback:
            logger.warning("No LLM API keys configured. Returning empty dict as mock fallback.")
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            self.telemetry.record_success("mock", 0, 0, elapsed_ms)
            return {
                "provider": "mock",
                "data": {},
                "latency_ms": round(elapsed_ms, 2),
                "cost_usd": 0.0,
            }

        if has_primary:
            try:
                parsed, out_tokens = await self.primary.generate_structured(
                    prompt, schema, retry_policy, self.telemetry
                )
                elapsed_ms = (time.perf_counter() - start_time) * 1000.0
                cost = self.telemetry.record_success(self.primary.model_name, in_tokens, out_tokens, elapsed_ms)
                return {
                    "provider": self.primary.name,
                    "data": parsed.model_dump(),
                    "latency_ms": round(elapsed_ms, 2),
                    "cost_usd": round(cost, 8),
                }
            except GeminiAPIError as exc:
                logger.warning("Gemini API failed (%s). Falling back to Groq.", getattr(exc, "code", None))
            except (json.JSONDecodeError, ValidationError) as exc:
                logger.warning("Gemini returned invalid JSON/schema: %s. Falling back to Groq.", exc)
            except Exception as exc:
                logger.warning("Gemini unexpected error: %s. Falling back to Groq.", type(exc).__name__)

        if not has_fallback or self.fallback is None:
            self.telemetry.record_failure((time.perf_counter() - start_time) * 1000.0)
            raise HTTPException(
                status_code=503,
                detail="AI service is currently unavailable. Gemini failed and Groq is not configured.",
            )

        self.telemetry.record_fallback(self.fallback.name)
        try:
            parsed, out_tokens = await self.fallback.generate_structured(
                prompt, schema, retry_policy, self.telemetry
            )
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            cost = self.telemetry.record_success(self.fallback.model_name, in_tokens, out_tokens, elapsed_ms)
            return {
                "provider": self.fallback.name,
                "data": parsed.model_dump(),
                "latency_ms": round(elapsed_ms, 2),
                "cost_usd": round(cost, 8),
            }
        except GroqAPIError as exc:
            self.telemetry.record_failure((time.perf_counter() - start_time) * 1000.0)
            logger.error("Groq fallback failed (%s): %s", getattr(exc, "status_code", "unknown"), exc)
            raise HTTPException(
                status_code=503,
                detail="AI service is currently unavailable or rate limited. Please wait a moment and try again.",
            ) from exc
        except (json.JSONDecodeError, ValidationError) as exc:
            self.telemetry.record_failure((time.perf_counter() - start_time) * 1000.0)
            logger.error("Groq returned malformed JSON: %s.", exc)
            raise HTTPException(
                status_code=503,
                detail="AI service returned invalid data. Please try again.",
            ) from exc
        except Exception as exc:
            self.telemetry.record_failure((time.perf_counter() - start_time) * 1000.0)
            logger.error("Groq encountered unexpected error: %s.", type(exc).__name__)
            raise HTTPException(
                status_code=503,
                detail="An unexpected error occurred while communicating with the AI service.",
            ) from exc


_telemetry_tracker = LLMTelemetryTracker()
_TELEMETRY = _telemetry_tracker.metrics

default_llm_client = ResilientLLMClient(
    primary=GeminiProvider(client_getter=lambda: gemini_client),
    fallback=GroqProvider(client_getter=lambda: groq_client),
    telemetry=_telemetry_tracker,
)


def _estimate_tokens(text: str) -> int:
    return _telemetry_tracker.estimate_tokens(text)


def _estimate_cost(model_name: str, input_tokens: int, output_tokens: int) -> float:
    return _telemetry_tracker.estimate_cost(model_name, input_tokens, output_tokens)


def get_llm_metrics() -> dict:
    return _telemetry_tracker.snapshot()


def reset_llm_metrics() -> None:
    _telemetry_tracker.reset()


async def generate_completion(
    prompt: str,
    schema: Type[T],
    max_retries: int = 3,
    base_backoff_sec: float = 0.5,
) -> dict:
    """Backward-compatible helper delegating to default_llm_client."""
    return await default_llm_client.generate_completion(
        prompt=prompt,
        schema=schema,
        max_retries=max_retries,
        base_backoff_sec=base_backoff_sec,
    )
