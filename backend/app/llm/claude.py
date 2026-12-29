import logging
from typing import AsyncIterator

import anthropic

from app.core.errors import LLMError, LLMNotConfigured, LLMRateLimited

log = logging.getLogger(__name__)


class ClaudeProvider:
    name = "claude"

    def __init__(self, api_key: str, model: str, max_tokens: int, timeout: float) -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key, timeout=timeout, max_retries=2)
        self._model = model
        self._max_tokens = max_tokens

    def _kwargs(self, system: str, user: str, max_tokens: int | None) -> dict:
        return dict(model=self._model, max_tokens=max_tokens or self._max_tokens, system=system,
                    messages=[{"role": "user", "content": user}])

    async def complete(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> str:
        try:
            msg = await self._client.messages.create(**self._kwargs(system, user, max_tokens))
        except Exception as exc:
            raise _translate(exc) from exc
        return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")

    async def stream(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> AsyncIterator[str]:
        try:
            async with self._client.messages.stream(**self._kwargs(system, user, max_tokens)) as s:
                async for text in s.text_stream:
                    yield text
        except Exception as exc:
            raise _translate(exc) from exc


def _translate(exc: Exception):
    if isinstance(exc, anthropic.AuthenticationError):
        return LLMNotConfigured("The Anthropic API key was rejected. Check ANTHROPIC_API_KEY.")
    if isinstance(exc, anthropic.RateLimitError):
        return LLMRateLimited("Claude is rate-limiting requests. Try again shortly.")
    log.exception("claude call failed")
    return LLMError(f"Claude request failed: {type(exc).__name__}")
