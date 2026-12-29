"""Ask the model for JSON, parse defensively, validate with Pydantic, retry once."""
import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.errors import LLMError
from app.llm.base import LLMProvider

T = TypeVar("T", bound=BaseModel)


def extract_json(raw: str) -> dict:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found")
    return json.loads(text[start : end + 1])


async def generate_structured(llm: LLMProvider, system: str, user: str, model_cls: type[T],
                              *, max_tokens: int | None = None) -> T:
    schema = json.dumps(model_cls.model_json_schema())
    sys_full = (f"{system}\n\nReturn ONLY one valid JSON object that conforms to this JSON Schema. "
                f"No prose, no markdown fences.\nSCHEMA: {schema}")
    prompt, last_err = user, ""
    for attempt in range(2):
        raw = await llm.complete(sys_full, prompt, max_tokens=max_tokens, json_mode=True)
        try:
            return model_cls.model_validate(extract_json(raw))
        except (ValueError, ValidationError) as exc:
            last_err = str(exc)[:400]
            prompt = f"{user}\n\nYour previous reply was invalid ({last_err}). Return only the corrected JSON object."
    raise LLMError(f"The model returned malformed output twice: {last_err}")
