"""Google Gemini provider (google-genai SDK). Implements the same two methods as every other provider."""
import asyncio
import logging
import re
import time
from typing import Any, AsyncIterator

from app.core.errors import LLMBusy, LLMError, LLMNotConfigured, LLMRateLimited, ResumeError

log = logging.getLogger(__name__)

# Gemini "thinking" models spend part of max_output_tokens on hidden reasoning, which can leave too little
# room for the visible answer. Asking for 3x headroom avoids truncated JSON without changing answer length.
HEADROOM = 3
HARD_CAP = 65_000
OVERLOAD_CODES = {500, 502, 503, 504}   # transient server-side trouble worth retrying
RETRY_DELAYS = (1.5, 4.0, 8.0)          # seconds to wait before retries 1, 2 and 3
COOLDOWN = 60.0                         # after a model stays overloaded, skip straight to the alternative for this long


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
                 thinking_budget: int | None = None, client: Any = None, explicit_model: bool = True,
                 retry_delays: tuple[float, ...] = RETRY_DELAYS, fallback_model: str | None = None,
                 strict_model: bool = False) -> None:
        from google.genai import types  # lazy: keeps app start fast and the dependency optional

        self._types = types
        if client is None:
            from google import genai

            client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout * 1000)))
        self._client, self._model, self._max_tokens, self._thinking = client, model, max_tokens, thinking_budget
        self._explicit, self._resolved = explicit_model, False  # auto-detect only when LLM_MODEL was left blank
        self._delays, self._names = retry_delays, None
        self._fallback = fallback_model if fallback_model and fallback_model != model else None
        self._strict = strict_model                  # True: never swap models on overload unless a fallback was named
        self._cool: dict[str, float] = {}            # model -> time until which it is considered overloaded
        self._last_alt: str | None = None

    def _config(self, system: str, max_tokens: int | None, json_mode: bool):
        kw: dict[str, Any] = {"system_instruction": system,
                              "max_output_tokens": min((max_tokens or self._max_tokens) * HEADROOM, HARD_CAP)}
        if json_mode:
            kw["response_mime_type"] = "application/json"
        if self._thinking is not None:
            kw["thinking_config"] = self._types.ThinkingConfig(thinking_budget=self._thinking)
        return self._types.GenerateContentConfig(**kw)

    async def _model_names(self) -> list[str]:
        if self._names is None:
            self._names = usable_names([m async for m in await self._client.aio.models.list()])
        return self._names

    async def _auto_model(self, exc: Exception) -> bool:
        """The default model name isn't served to this key: ask Google what is, switch to the best one. True if switched."""
        from google.genai import errors

        if self._explicit or self._resolved or not (isinstance(exc, errors.APIError) and exc.code == 404):
            return False
        self._resolved = True  # only ever try once per process
        try:
            choice = pick_model(await self._model_names())
        except Exception:
            log.exception("could not list Gemini models")
            return False
        if not choice or choice == self._model:
            return False
        log.warning("Gemini model '%s' not available for this key; using '%s'. Set LLM_MODEL=%s to make this permanent.",
                    self._model, choice, choice)
        self._model = choice
        return True

    async def _alternate(self, current: str) -> str | None:
        """A different usable model to try for this one request while `current` is overloaded."""
        try:
            return pick_model([n for n in await self._model_names() if n != current])
        except Exception:
            return None

    def _plan(self) -> "_Plan":
        return _Plan(self)

    async def complete(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> str:
        plan = self._plan()
        while True:
            try:
                resp = await self._client.aio.models.generate_content(
                    model=plan.model, contents=user, config=self._config(system, max_tokens, json_mode))
                return _text_or_raise(resp)
            except ResumeError:
                raise
            except Exception as exc:
                if await plan.should_retry(exc):
                    continue
                raise _translate(exc, plan.model) from exc

    async def stream(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> AsyncIterator[str]:
        plan, started = self._plan(), False
        while True:
            try:
                chunks = await self._client.aio.models.generate_content_stream(
                    model=plan.model, contents=user, config=self._config(system, max_tokens, json_mode))
                async for chunk in chunks:
                    started = True
                    if chunk.text:
                        yield chunk.text
                return
            except ResumeError:
                raise
            except Exception as exc:
                if not started and await plan.should_retry(exc):  # never retry mid-stream: the reader already has text
                    continue
                raise _translate(exc, plan.model) from exc


class _Plan:
    """Per-request retry state: auto-detect a missing model, back off on overload, then try one other model."""

    def __init__(self, prov: GeminiProvider) -> None:
        self.p, self.model, self.attempt, self.switched, self.next_model = prov, prov._model, 0, False, None
        if prov._last_alt and prov._cool.get(prov._model, 0) > time.monotonic():
            # The main model was overloaded moments ago: go straight to the alternative instead of making the user wait again.
            self.model, self.next_model = prov._last_alt, prov._model

    async def should_retry(self, exc: Exception) -> bool:
        from google.genai import errors

        if self.model == self.p._model and await self.p._auto_model(exc):  # a 404 on the fallback must not rewrite the main model
            self.model = self.p._model
            return True
        if isinstance(exc, errors.APIError) and exc.code in OVERLOAD_CODES:
            if self.attempt < len(self.p._delays):
                await asyncio.sleep(self.p._delays[self.attempt])
                self.attempt += 1
                return True
            if not self.switched and (self.next_model or self.p._fallback or not self.p._strict):
                self.switched = True
                alt = self.next_model or self.p._fallback or await self.p._alternate(self.model)
                if alt:
                    log.warning("Gemini model '%s' is overloaded; trying '%s' for this request.", self.model, alt)
                    if self.model == self.p._model:  # remember, so the next requests don't each wait through the retries again
                        self.p._cool[self.model] = time.monotonic() + COOLDOWN
                        self.p._last_alt = alt
                    self.model, self.attempt = alt, 0
                    return True
        return False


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
        if code in OVERLOAD_CODES:
            return LLMBusy(f"Google's Gemini service is overloaded right now ({code}). This is temporary: please try again in a minute.")
        return LLMError(f"Gemini request failed ({code} {status}).".strip())
    log.exception("gemini call failed")
    return LLMError(f"Gemini request failed: {type(exc).__name__}")
