from typing import AsyncIterator, Protocol


class LLMProvider(Protocol):
    """Minimal provider contract. Gemini and Claude are built in; add OpenAI/Ollama by implementing these two methods. `json_mode` asks the model for syntactically valid JSON where the provider supports it."""

    name: str

    async def complete(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> str: ...

    def stream(self, system: str, user: str, *, max_tokens: int | None = None, json_mode: bool = False) -> AsyncIterator[str]: ...
