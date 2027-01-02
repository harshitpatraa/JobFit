from functools import lru_cache

from app.core.config import get_settings
from app.core.errors import LLMNotConfigured, ProviderNotConfigured
from app.llm.base import LLMProvider

# Used when LLM_MODEL is blank. Model names change often: override with LLM_MODEL if Google/Anthropic retire one.
DEFAULT_MODELS = {"gemini": "gemini-2.5-flash", "claude": "claude-sonnet-5-5"}
KEY_ENV = {"gemini": "GEMINI_API_KEY", "claude": "ANTHROPIC_API_KEY"}


@lru_cache(maxsize=4)
def _build(provider: str, key: str, model: str, max_tokens: int, timeout: float, thinking: int | None,
           explicit_model: bool = True, fallback: str | None = None, strict: bool = False) -> LLMProvider:
    if provider == "gemini":
        from app.llm.gemini import GeminiProvider

        return GeminiProvider(key, model, max_tokens, timeout, thinking, explicit_model=explicit_model, fallback_model=fallback, strict_model=strict)
    from app.llm.claude import ClaudeProvider  # needs `pip install anthropic`

    return ClaudeProvider(key, model, max_tokens, timeout)


def get_llm() -> LLMProvider:
    """FastAPI dependency. Tests override this with a fake provider."""
    s = get_settings()
    provider = (s.llm_provider or "gemini").strip().lower()
    if provider not in KEY_ENV:
        raise ProviderNotConfigured(f"Unknown LLM_PROVIDER '{provider}'. Use 'gemini' or 'claude'.")
    key = s.gemini_api_key if provider == "gemini" else s.anthropic_api_key
    if not key:
        raise LLMNotConfigured(f"AI features need {KEY_ENV[provider]}. Set it in backend/.env and restart the server.")
    return _build(provider, key, s.llm_model or DEFAULT_MODELS[provider], s.llm_max_tokens,
                  s.llm_timeout_seconds, s.llm_thinking_budget, bool(s.llm_model), (s.llm_fallback_model or None), s.llm_strict_model)
