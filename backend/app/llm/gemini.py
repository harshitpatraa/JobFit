"""Google Gemini provider (google-genai SDK). Implements the same two methods as every other provider."""
import logging
import re
from typing import Any, AsyncIterator

from app.core.errors import LLMError, LLMNotConfigured, LLMRateLimited, ResumeError

log = logging.getLogger(__name__)

# Gemini "thinking" models spend part of max_output_tokens on hidden reasoning, which can leave too little
# room for the visible answer. Asking for 3x headroom avoids truncated JSON without changing answer length.
HEADROOM = 3
HARD_CAP = 65_000


SKIP = ("image", "tts", "embedding", "live", "audio", "aqa", "imagen", "veo", "robotics", "computer-use", "latest", "exp", "tuning")


def pick_model(names: list[str]) -> str | None:
    """Choose a sensible text model from what the key can use: Flash over Flash-Lite over Pro (cheaper, higher free quota),
    stable over preview, then the newest version."""
    def rank(n: str):
        tier = 3 if "flash" in n and "lite" not in n else 2 if "flash" in n else 1 if "pro" in n else 0
        ver = tuple(int(x) for x in re.findall(r"\d+", n.split("gemini-", 1)[-1])[:2]) or (0,)
        return (tier, "preview" not in n, ver)
    pool = [n for n in names if n.startswith("gemini") and not any(k in n for k in SKIP)]
    best = max(pool, key=rank, default=None)
    return best if best and rank(best)[0] > 0 else None


def usable_names(models: list[Any]) -> list[str]:
    return sorted(m.name.removeprefix("models/") for m in models if "generateContent" in (getattr(m, "supported_actions", None) or []))


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str, max_tokens: int, timeout: float,
                 thinking_budget: int | None = None, client: Any = None, explicit_model: bool = True) -> None:
        from google.genai import types  # lazy: keeps app start fast and the dependency optional

        self._types = types
        if client is None:
            from google import genai

            client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout * 1000)))
        self._client, self._model, self._max_tokens, self._thinking = client, model, max_tokens, thinking_budget
        self._explicit, self._resolved = explicit_model, False  # auto-detect only when LLM_MODEL was left blank

    def _config(self, system: str, max_tokens: int | None, json_mode: bool):
        kw: dict[str, Any] = {"system_instruction": system,
                              "max_output_tokens": min((max_tokens or self._max_tokens) * HEADROOM, HARD_CAP)}
        if json_mode:
            kw["response_mime_type"] = "application/json"
        if self._thinking is not None:
            kw["thinking_config"] = self._types.ThinkingConfig(thinking_budget=self._thinking)
        return self._types.GenerateContentConfig(**kw)

    async def _auto_model(self, exc: Exception) -> bool:
        """The default model name isn't served to this key: ask Google what is, switch to the best one. True if switched."""
        from google.genai import errors

        if self._explicit or self._resolved or not (isinstance(exc, errors.APIError) and exc.code == 404):
            return False
        self._resolved = True  # only ever try once per process
        try:
            names = usable_names([m async for m in await self._client.aio.models.list()])
        except Exception:
            log.exception("could not list Gemini models")
            return False
        choice = pick_model(names)
        if not choice or choice == self._model:
            return False
        log.warning("Gemini model '%s' not available for this key; using '%s'. Set LLM_MODEL=%s to make this permanent.",
                    self._model, choice, choice)
        self._model = choice
        return True

    async def complete(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> str:
        for attempt in (1, 2):
            try:
                resp = await self._client.aio.models.generate_content(
                    model=self._model, contents=user, config=self._config(system, max_tokens, json_mode))
                return _text_or_raise(resp)
            except ResumeError:
                raise
            except Exception as exc:
                if attempt == 1 and await self._auto_model(exc):
                    continue
                raise _translate(exc, self._model) from exc
        raise LLMError("Gemini request failed.")  # unreachable; keeps type-checkers happy

    async def stream(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> AsyncIterator[str]:
        for attempt in (1, 2):
            started = False
            try:
                chunks = await self._client.aio.models.generate_content_stream(
                    model=self._model, contents=user, config=self._config(system, max_tokens, json_mode))
                async for chunk in chunks:
                    started = True
                    if chunk.text:
                        yield chunk.text
                return
            except ResumeError:
                raise
            except Exception as exc:
                if attempt == 1 and not started and await self._auto_model(exc):
                    continue
                raise _translate(exc, self._model) from exc


def _text_or_raise(resp: Any) -> str:
    text = getattr(resp, "text", None)
    if text:
        return text
    cands = getattr(resp, "candidates", None) or []
    reason = getattr(cands[0], "finish_reason", None) if cands else None
    block = getattr(getattr(resp, "prompt_feedback", None), "block_reason", None)
    raise LLMError(f"Gemini returned no text (reason: {reason or block or 'unknown'}). Try again, or set a different LLM_MODEL.")


def _translate(exc: Exception, model: str) -> ResumeError:
    from google.genai import errors

    if isinstance(exc, errors.APIError):
        code, status, msg = exc.code, (exc.status or ""), (exc.message or "")
        if code in (401, 403) or (code == 400 and "API key" in msg):
            return LLMNotConfigured("The Gemini API key was rejected. Check GEMINI_API_KEY (create one at aistudio.google.com).")
        if code == 400 and status == "FAILED_PRECONDITION":
            return LLMError("Gemini isn't available for this key or region (billing may be required on your Google project).")
        if code == 429:
            return LLMRateLimited("Gemini's rate limit or quota was reached. Wait a minute, or check your quota in Google AI Studio.")
        if code == 404:
            return LLMError(f"Gemini model '{model}' wasn't found for your key. Run `python -m app.llm.list_models` and set LLM_MODEL to one it lists.")
        if code == 400:
            return LLMError(f"Gemini rejected the request: {msg[:160]}")
        return LLMError(f"Gemini request failed ({code} {status}).".strip())
    log.exception("gemini call failed")
    return LLMError(f"Gemini request failed: {type(exc).__name__}")
