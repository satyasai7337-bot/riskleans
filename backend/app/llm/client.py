"""LLM provider abstraction.

Every agent builds a prompt AND a deterministic `mock_fn` from the same
signals it feeds the prompt. `MockLLMClient` calls `mock_fn` directly so the
whole pipeline runs offline, with zero network calls, and is unit-testable.
`GeminiClient` ignores `mock_fn` and performs the real structured-output call.
Swap providers with the LLM_PROVIDER env var -- agents never know which one
they're talking to.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any, Callable

from pydantic import BaseModel

from app.core.config import get_settings

logger = logging.getLogger(__name__)

GEMINI_TIMEOUT_SECONDS = 15.0


class LLMClient(ABC):
    @abstractmethod
    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        mock_fn: Callable[[], dict],
    ) -> dict[str, Any]:
        """Return a dict conforming to `schema`."""
        raise NotImplementedError


class MockLLMClient(LLMClient):
    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        mock_fn: Callable[[], dict],
    ) -> dict[str, Any]:
        return mock_fn()


class GeminiClient(LLMClient):
    def __init__(self) -> None:
        from google import genai  # imported lazily so `mock` mode never needs the package installed

        settings = get_settings()
        self._client = genai.Client(api_key=settings.gemini_api_key)
        self._model = settings.gemini_model

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        schema: type[BaseModel],
        mock_fn: Callable[[], dict],
    ) -> dict[str, Any]:
        import json

        try:
            response = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self._model,
                    contents=user_prompt,
                    config={
                        "system_instruction": system_prompt,
                        "response_mime_type": "application/json",
                        "response_schema": schema,
                    },
                ),
                timeout=GEMINI_TIMEOUT_SECONDS,
            )
            return json.loads(response.text)
        except Exception:
            logger.warning(
                "Gemini generate_content call failed or timed out; falling back to "
                "deterministic mock scorer for this agent step.",
                exc_info=True,
            )
            return mock_fn()


def get_llm_client() -> LLMClient:
    settings = get_settings()
    if settings.llm_provider == "gemini":
        return GeminiClient()
    return MockLLMClient()
