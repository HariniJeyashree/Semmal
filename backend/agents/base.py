"""Reusable abstract base agent for structured, self-validating LLM workflows."""

from abc import ABC, abstractmethod
import logging
from typing import Any, Awaitable, Callable, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel

from core.llm_client import generate_completion

OutputSchemaT = TypeVar("OutputSchemaT", bound=BaseModel)
CompletionCallable = Callable[..., Awaitable[Dict[str, Any]]]

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Template-method base class for structured LLM agents.

    Subclasses define `schema_cls`, `build_prompt(...)`, and optionally override
    `validate_output(...)` and `post_process(...)` to share retry/validation logic
    without duplicating LLM orchestration boilerplate.
    """

    name: str = "base_agent"
    schema_cls: Type[BaseModel]
    max_validation_retries: int = 1

    def __init__(self, completion_fn: Optional[CompletionCallable] = None) -> None:
        self._completion_fn = completion_fn

    async def _invoke_llm(self, prompt: str) -> Dict[str, Any]:
        fn = self._completion_fn or generate_completion
        return await fn(prompt, self.schema_cls)

    @abstractmethod
    def build_prompt(self, *args: Any, **kwargs: Any) -> str:
        """Construct the prompt sent to the LLM."""

    def validate_output(self, parsed_data: Dict[str, Any], *args: Any, **kwargs: Any) -> List[str]:
        """Return a list of validation error strings; empty means valid."""
        return []

    def build_retry_prompt(
        self,
        base_prompt: str,
        errors: List[str],
        *args: Any,
        **kwargs: Any,
    ) -> str:
        """Append corrective instructions after a validation failure."""
        return f"{base_prompt}\n\nERRORS IN PREVIOUS ATTEMPT:\n{' '.join(errors)}"

    def post_process(
        self,
        parsed_data: Dict[str, Any],
        provider: str,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """Transform validated LLM payload into the agent's return contract."""
        result = dict(parsed_data)
        result["llm_provider"] = provider
        return result

    async def run(self, *args: Any, **kwargs: Any) -> Any:
        """Execute prompt generation, LLM call, validation retries, and post-processing."""
        base_prompt = self.build_prompt(*args, **kwargs)
        prompt = base_prompt
        last_response: Dict[str, Any] = {"provider": "mock", "data": {}}

        attempts = max(1, self.max_validation_retries)
        for attempt in range(attempts):
            last_response = await self._invoke_llm(prompt)
            parsed_data = last_response.get("data", {})
            errors = self.validate_output(parsed_data, *args, **kwargs)
            if not errors:
                break
            if attempt < attempts - 1:
                logger.warning(
                    "%s validation failed on attempt %d/%d: %s",
                    self.name,
                    attempt + 1,
                    attempts,
                    errors,
                )
                prompt = self.build_retry_prompt(base_prompt, errors, *args, **kwargs)
            else:
                logger.warning("%s validation failed after %d attempts; proceeding.", self.name, attempts)

        return self.post_process(
            last_response.get("data", {}),
            last_response.get("provider", "unknown"),
            *args,
            **kwargs,
        )
