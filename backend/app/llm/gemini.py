"""Google Gemini provider (google-genai SDK)."""

import logging
import re
from typing import Any, AsyncIterator

from app.core.errors import (
    LLMError,
    LLMNotConfigured,
    LLMRateLimited,
    ResumeError,
)

log = logging.getLogger(__name__)

HEADROOM = 3
HARD_CAP = 65000

SKIP = (
    "image",
    "tts",
    "embedding",
    "live",
    "audio",
    "aqa",
    "imagen",
    "veo",
    "robotics",
    "computer-use",
    "latest",
    "exp",
    "tuning",
    "antigravity",
)


def pick_model(names: list[str]) -> str | None:

    def rank(name: str):

        tier = (
            3 if "flash" in name and "lite" not in name
            else 2 if "flash" in name
            else 1 if "pro" in name
            else 0
        )

        version = tuple(
            int(x)
            for x in re.findall(
                r"\d+",
                name.split("gemini-", 1)[-1]
            )[:2]
        ) or (0,)

        return (
            tier,
            "preview" not in name,
            version,
        )

    pool = [
        n for n in names
        if n.startswith("gemini")
        and not any(x in n for x in SKIP)
    ]

    best = max(
        pool,
        key=rank,
        default=None
    )

    return best if best and rank(best)[0] > 0 else None



def usable_names(models: list[Any]) -> list[str]:

    return sorted(
        m.name.removeprefix("models/")
        for m in models
        if "generateContent"
        in (
            getattr(
                m,
                "supported_actions",
                None
            )
            or []
        )
    )



class GeminiProvider:

    name = "gemini"


    def __init__(
        self,
        api_key: str,
        model: str,
        max_tokens: int,
        timeout: float,
        thinking_budget: int | None = None,
        client: Any = None,
        explicit_model: bool = True,
    ) -> None:

        from google.genai import types

        self._types = types

        if client is None:

            from google import genai

            client = genai.Client(
                api_key=api_key,
                http_options=types.HttpOptions(
                    api_version="v1beta",
                    timeout=int(timeout * 1000),
                ),
            )

        self._client = client
        self._model = model
        self._max_tokens = max_tokens
        self._explicit = explicit_model
        self._resolved = False



    def _prompt(
        self,
        system: str,
        user: str,
        json_mode: bool = False,
    ) -> str:

        prompt = ""

        if system:
            prompt += system + "\n\n"

        prompt += user

        if json_mode:
            prompt += """

IMPORTANT:
Return only valid JSON.
Do not use markdown code blocks.
Do not add any explanation outside JSON.
"""

        return prompt



    def _config(
        self,
        max_tokens: int | None,
        json_mode: bool,
    ):

        kwargs = {
            "max_output_tokens": min(
                (max_tokens or self._max_tokens) * HEADROOM,
                HARD_CAP,
            )
        }

        # Disabled because antigravity-preview-09-2026
        # does not support:
        # - system_instruction
        # - response_mime_type
        # - thinking_config

        return self._types.GenerateContentConfig(
            **kwargs
        )



    async def _auto_model(
        self,
        exc: Exception,
    ) -> bool:

        from google.genai import errors

        if (
            self._explicit
            or self._resolved
            or not (
                isinstance(exc, errors.APIError)
                and exc.code == 404
            )
        ):
            return False


        self._resolved = True


        try:

            models = await self._client.aio.models.list()

            names = usable_names(
                [
                    m async for m in models
                ]
            )

        except Exception:

            log.exception(
                "Could not list Gemini models"
            )

            return False


        choice = pick_model(names)


        if not choice or choice == self._model:
            return False


        log.warning(
            "Changing Gemini model %s -> %s",
            self._model,
            choice,
        )

        self._model = choice

        return True



    async def complete(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> str:


        for attempt in (1, 2):

            try:

                response = await (
                    self._client.aio.models.generate_content(
                        model=self._model,
                        contents=self._prompt(
                            system,
                            user,
                            json_mode,
                        ),
                        config=self._config(
                            max_tokens,
                            json_mode,
                        ),
                    )
                )

                return _text_or_raise(response)


            except ResumeError:

                raise


            except Exception as exc:

                if (
                    attempt == 1
                    and await self._auto_model(exc)
                ):
                    continue


                raise _translate(
                    exc,
                    self._model,
                ) from exc



    async def stream(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int | None = None,
        json_mode: bool = False,
    ) -> AsyncIterator[str]:


        for attempt in (1, 2):

            started = False


            try:

                chunks = (
                    await self._client.aio.models
                    .generate_content_stream(
                        model=self._model,
                        contents=self._prompt(
                            system,
                            user,
                            json_mode,
                        ),
                        config=self._config(
                            max_tokens,
                            json_mode,
                        ),
                    )
                )


                async for chunk in chunks:

                    started = True

                    if chunk.text:
                        yield chunk.text


                return


            except ResumeError:

                raise


            except Exception as exc:

                if (
                    attempt == 1
                    and not started
                    and await self._auto_model(exc)
                ):
                    continue


                raise _translate(
                    exc,
                    self._model,
                ) from exc




def _text_or_raise(
    response: Any,
) -> str:

    text = getattr(
        response,
        "text",
        None,
    )

    if text:
        return text


    raise LLMError(
        "Gemini returned no text."
    )




def _translate(
    exc: Exception,
    model: str,
) -> ResumeError:

    from google.genai import errors


    if isinstance(
        exc,
        errors.APIError,
    ):

        code = exc.code
        message = exc.message or ""


        if code in (401, 403):

            return LLMNotConfigured(
                "Gemini API key rejected."
            )


        if code == 404:

            return LLMError(
                f"Gemini model '{model}' was not found."
            )


        if code == 429:

            return LLMRateLimited(
                "Gemini quota exceeded."
            )


        if code == 400:

            return LLMError(
                f"Gemini rejected request: {message[:200]}"
            )


    return LLMError(
        f"Gemini request failed: {type(exc).__name__}"
    )