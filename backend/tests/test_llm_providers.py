import asyncio
from types import SimpleNamespace

import pytest
from google.genai import errors

from app.core.config import get_settings
from app.core.errors import LLMError, LLMNotConfigured, LLMRateLimited
from app.llm import factory
from app.llm.gemini import GeminiProvider


# ---------- fake google-genai client (same call shape as the real SDK) ----------
class FakeModels:
    def __init__(self, result=None, exc=None, chunks=()):
        self.result, self.exc, self.chunks, self.calls = result, exc, chunks, []

    async def generate_content(self, *, model, contents, config):
        self.calls.append((model, contents, config))
        if self.exc:
            raise self.exc
        return self.result

    async def generate_content_stream(self, *, model, contents, config):
        self.calls.append((model, contents, config))
        if self.exc:
            raise self.exc

        async def gen():
            for c in self.chunks:
                yield SimpleNamespace(text=c)
        return gen()


def provider(models, **kw):
    client = SimpleNamespace(aio=SimpleNamespace(models=models))
    return GeminiProvider("k", kw.pop("model", "gemini-test"), 1000, 30, client=client, **kw)


def ok(text="hello"):
    return SimpleNamespace(text=text, candidates=[SimpleNamespace(finish_reason="STOP")], prompt_feedback=None)


def run(coro):
    return asyncio.run(coro)


# ---------- factory ----------
def test_factory_requires_the_right_key_per_provider(monkeypatch):
    s = get_settings()
    monkeypatch.setattr(s, "gemini_api_key", None)
    with pytest.raises(LLMNotConfigured, match="GEMINI_API_KEY"):
        factory.get_llm()
    monkeypatch.setattr(s, "llm_provider", "claude")
    with pytest.raises(LLMNotConfigured, match="ANTHROPIC_API_KEY"):
        factory.get_llm()
    monkeypatch.setattr(s, "llm_provider", "skynet")
    with pytest.raises(Exception, match="Unknown LLM_PROVIDER"):
        factory.get_llm()


def test_factory_builds_gemini_with_default_model(monkeypatch):
    s = get_settings()
    factory._build.cache_clear()
    monkeypatch.setattr(s, "gemini_api_key", "test-key")
    monkeypatch.setattr(s, "llm_provider", "gemini")
    llm = factory.get_llm()
    assert llm.name == "gemini" and llm._model == "gemini-2.5-flash"
    monkeypatch.setattr(s, "llm_model", "gemini-custom")
    assert factory.get_llm()._model == "gemini-custom"  # LLM_MODEL overrides the default
    factory._build.cache_clear()


# ---------- request construction ----------
def test_complete_sends_system_prompt_json_mode_and_token_headroom():
    m = FakeModels(result=ok('{"a": 1}'))
    out = run(provider(m).complete("SYS", "USER", max_tokens=2000, json_mode=True))
    assert out == '{"a": 1}'
    model, contents, cfg = m.calls[0]
    assert model == "gemini-test" and contents == "USER"
    assert cfg.system_instruction == "SYS" and cfg.response_mime_type == "application/json"
    assert cfg.max_output_tokens == 6000  # 3x headroom for hidden "thinking" tokens


def test_plain_calls_do_not_force_json_and_thinking_budget_is_optional():
    m = FakeModels(result=ok())
    run(provider(m).complete("s", "u"))
    assert m.calls[0][2].response_mime_type is None and m.calls[0][2].thinking_config is None
    m2 = FakeModels(result=ok())
    run(provider(m2, thinking_budget=0).complete("s", "u"))
    assert m2.calls[0][2].thinking_config.thinking_budget == 0


def test_empty_response_is_a_clear_error_not_a_crash():
    empty = SimpleNamespace(text=None, candidates=[SimpleNamespace(finish_reason="SAFETY")], prompt_feedback=None)
    with pytest.raises(LLMError, match="no text.*SAFETY"):
        run(provider(FakeModels(result=empty)).complete("s", "u"))


def test_stream_yields_only_text_chunks():
    async def collect():
        return [c async for c in provider(FakeModels(chunks=["Dear ", "", "Hiring\nManager"])).stream("s", "u")]
    assert run(collect()) == ["Dear ", "Hiring\nManager"]


# ---------- error mapping ----------
@pytest.mark.parametrize("code,status,msg,exc_type,needle", [
    (400, "INVALID_ARGUMENT", "API key not valid. Please pass a valid API key.", LLMNotConfigured, "GEMINI_API_KEY"),
    (403, "PERMISSION_DENIED", "denied", LLMNotConfigured, "GEMINI_API_KEY"),
    (429, "RESOURCE_EXHAUSTED", "quota", LLMRateLimited, "quota"),
    (404, "NOT_FOUND", "model gone", LLMError, "list_models"),
    (400, "FAILED_PRECONDITION", "location", LLMError, "region"),
    (400, "INVALID_ARGUMENT", "bad field", LLMError, "rejected"),
    (503, "UNAVAILABLE", "overloaded", LLMError, "503"),
])
def test_gemini_errors_map_to_clean_app_errors(code, status, msg, exc_type, needle):
    err = (errors.ClientError if code < 500 else errors.ServerError)(code, {"error": {"code": code, "message": msg, "status": status}})
    with pytest.raises(exc_type, match=needle):
        run(provider(FakeModels(exc=err)).complete("s", "u"))


def test_network_failures_and_stream_errors_are_translated():
    with pytest.raises(LLMError, match="ConnectionError"):
        run(provider(FakeModels(exc=ConnectionError("dns"))).complete("s", "u"))

    async def drain():
        async for _ in provider(FakeModels(exc=errors.ClientError(429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "q"}}))).stream("s", "u"):
            pass
    with pytest.raises(LLMRateLimited):
        run(drain())


def test_real_sdk_reaches_for_the_network_and_fails_cleanly():
    """No fake here: build the real client. Without internet (or with a bad key) we must get an LLMError, never a raw crash."""
    real = GeminiProvider("not-a-real-key", "gemini-2.5-flash", 100, 5)
    with pytest.raises((LLMError, LLMNotConfigured)):
        run(real.complete("s", "u"))


# ---------- automatic model discovery (when LLM_MODEL is blank) ----------
from app.llm.gemini import pick_model  # noqa: E402


def test_pick_model_prefers_stable_flash_and_ignores_non_text_models():
    names = ["gemini-2.5-pro", "gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash-image",
             "gemini-embedding-001", "gemini-2.5-flash-preview-tts", "gemini-flash-latest", "gemma-3-27b-it"]
    assert pick_model(names) == "gemini-3.5-flash"            # newest stable Flash
    assert pick_model([n for n in names if "3.5" not in n]) == "gemini-2.5-flash"
    assert pick_model(["gemini-3.5-flash-preview-09-2026", "gemini-2.5-flash"]) == "gemini-2.5-flash"  # stable beats newer preview
    assert pick_model(["gemini-3.5-flash-preview-09-2026"]) == "gemini-3.5-flash-preview-09-2026"      # preview only if nothing else
    assert pick_model(["gemini-2.5-pro", "gemini-2.5-flash-lite"]) == "gemini-2.5-flash-lite"          # Lite before Pro (cost/quota)
    assert pick_model(["gemini-2.5-pro"]) == "gemini-2.5-pro"
    assert pick_model(["gemini-embedding-001", "imagen-4"]) is None


NOT_FOUND = errors.ClientError(404, {"error": {"code": 404, "message": "model not found", "status": "NOT_FOUND"}})


class SwitchingModels:
    """Serves only `works`; any other model name 404s. Tracks list() calls."""
    def __init__(self, works="gemini-3.5-flash", available=None, list_fails=False):
        self.works, self.list_calls, self.used = works, 0, []
        self.available = available if available is not None else ["gemini-2.5-flash", works, "gemini-2.5-flash-image"]
        self.list_fails = list_fails

    async def generate_content(self, *, model, contents, config):
        self.used.append(model)
        if model != self.works:
            raise NOT_FOUND
        return ok("it worked")

    async def generate_content_stream(self, *, model, contents, config):
        self.used.append(model)
        if model != self.works:
            raise NOT_FOUND

        async def gen():
            yield SimpleNamespace(text="Dear ")
            yield SimpleNamespace(text="you")
        return gen()

    async def list(self):
        self.list_calls += 1
        if self.list_fails:
            raise ConnectionError("offline")

        async def gen():
            for n in self.available:
                yield SimpleNamespace(name=f"models/{n}", supported_actions=["generateContent"])
        return gen()


def blank_model_provider(models):
    return GeminiProvider("k", "gemini-2.5-flash", 1000, 30, client=SimpleNamespace(aio=SimpleNamespace(models=models)), explicit_model=False)


def test_blank_model_auto_switches_on_404_and_remembers():
    m = SwitchingModels()
    p = blank_model_provider(m)
    assert run(p.complete("s", "u")) == "it worked"
    assert m.used == ["gemini-2.5-flash", "gemini-3.5-flash"] and m.list_calls == 1
    assert run(p.complete("s", "u")) == "it worked"
    assert m.used[-1] == "gemini-3.5-flash" and m.list_calls == 1  # no repeat lookup, no repeat 404


def test_stream_also_auto_switches():
    async def collect():
        return [c async for c in blank_model_provider(SwitchingModels()).stream("s", "u")]
    assert run(collect()) == ["Dear ", "you"]


def test_explicit_llm_model_is_never_overridden():
    m = SwitchingModels()
    p = GeminiProvider("k", "gemini-2.5-flash", 1000, 30, client=SimpleNamespace(aio=SimpleNamespace(models=m)), explicit_model=True)
    with pytest.raises(LLMError, match="list_models"):
        run(p.complete("s", "u"))
    assert m.list_calls == 0 and m.used == ["gemini-2.5-flash"]


def test_auto_switch_gives_up_cleanly():
    with pytest.raises(LLMError, match="list_models"):           # listing itself fails
        run(blank_model_provider(SwitchingModels(list_fails=True)).complete("s", "u"))
    with pytest.raises(LLMError, match="list_models"):           # nothing usable on the key
        run(blank_model_provider(SwitchingModels(available=["gemini-embedding-001"])).complete("s", "u"))
