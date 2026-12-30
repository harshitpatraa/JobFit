import pytest

from app.core.config import Settings


@pytest.mark.parametrize("given,expected", [
    ("postgres://u:p@h:5432/db", "postgresql+psycopg://u:p@h:5432/db"),          # Render / Heroku style
    ("postgresql://u:p@h/db", "postgresql+psycopg://u:p@h/db"),
    ("postgresql+psycopg://u:p@h/db", "postgresql+psycopg://u:p@h/db"),          # already explicit: untouched
    ("sqlite:///./x.db", "sqlite:///./x.db"),
])
def test_database_url_driver_is_normalised(given, expected):
    assert Settings(database_url=given).database_url == expected


@pytest.mark.parametrize("raw", [
    '["https://my-app.onrender.com"]',          # JSON list
    "https://my-app.onrender.com",              # plain URL (used to crash the backend at startup)
    "https://my-app.onrender.com/",             # trailing slash (used to silently fail CORS)
    ' https://my-app.onrender.com/ , ',         # sloppy whitespace and commas
    '["https://my-app.onrender.com/"]',
])
def test_cors_origins_accepts_every_reasonable_format(raw, monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", raw)
    assert Settings().cors_origins == ["https://my-app.onrender.com"]


def test_comma_separated_origins_and_frontend_url_is_always_allowed(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://a.com, https://b.com/")
    monkeypatch.setenv("FRONTEND_URL", "https://web.onrender.com/")
    assert Settings().allowed_origins == ["https://a.com", "https://b.com", "https://web.onrender.com"]
    monkeypatch.setenv("CORS_ORIGINS", "https://web.onrender.com")
    assert Settings().allowed_origins == ["https://web.onrender.com"]  # no duplicate


def test_real_preflight_is_approved_for_the_configured_site(monkeypatch):
    """End to end through the real middleware: a browser preflight from the frontend must be allowed."""
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.testclient import TestClient

    monkeypatch.setenv("CORS_ORIGINS", "")
    monkeypatch.setenv("FRONTEND_URL", "https://web.onrender.com/")  # only this is set, with a trailing slash
    s = Settings()
    app = FastAPI()
    app.add_middleware(CORSMiddleware, allow_origins=s.allowed_origins, allow_methods=["*"], allow_headers=["*"])

    @app.post("/x")
    def x():
        return {}

    ok = TestClient(app).options("/x", headers={"Origin": "https://web.onrender.com", "Access-Control-Request-Method": "POST"})
    assert ok.status_code == 200 and ok.headers["access-control-allow-origin"] == "https://web.onrender.com"
    bad = TestClient(app).options("/x", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in bad.headers  # other sites still blocked
