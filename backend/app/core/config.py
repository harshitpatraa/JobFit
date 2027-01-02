import json
from functools import lru_cache
from typing import Annotated

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Resume Analyzer"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    max_upload_mb: int = 5
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]  # JSON list, comma list, or one URL
    embedding_backend: str = "auto"  # auto | minilm | tfidf
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    max_jd_chars: int = 20000
    llm_provider: str = "gemini"  # gemini | claude
    gemini_api_key: str | None = None
    anthropic_api_key: str | None = None  # only used when LLM_PROVIDER=claude
    llm_model: str | None = None  # blank = provider default (see app/llm/factory.py)
    llm_strict_model: bool = False  # True: a pinned LLM_MODEL is never swapped on overload (unless LLM_FALLBACK_MODEL is set)
    llm_fallback_model: str | None = None  # Gemini only: tried when the main model stays overloaded (503)
    llm_thinking_budget: int | None = None  # Gemini only; 0 turns thinking off on models that allow it
    llm_max_tokens: int = 4000
    llm_timeout_seconds: float = 90.0
    max_resume_chars_for_llm: int = 12000
    max_rank_files: int = 20
    app_env: str = "development"  # development | production
    database_url: str = "sqlite:///./resume_analyzer.db"
    jwt_secret: str = "dev-insecure-change-me"
    access_token_minutes: int = 60
    frontend_url: str = "http://localhost:5173"
    google_client_id: str | None = None
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    mail_from: str = "Resume Analyzer <no-reply@localhost>"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_origins(cls, v):
        """Accept '["https://a.com"]', 'https://a.com,https://b.com' or 'https://a.com'; drop blanks and trailing slashes
        (browsers send the Origin header without one, so 'https://a.com/' would never match)."""
        if isinstance(v, str):
            v = v.strip()
            v = json.loads(v) if v.startswith("[") else v.split(",")
        return [o.strip().rstrip("/") for o in v if o and o.strip()]

    @property
    def allowed_origins(self) -> list[str]:
        """CORS list plus the frontend's own address, so setting FRONTEND_URL alone is enough."""
        fe = self.frontend_url.strip().rstrip("/")
        return [*self.cors_origins, fe] if fe and fe not in self.cors_origins else list(self.cors_origins)

    @field_validator("database_url")
    @classmethod
    def _postgres_driver(cls, v: str) -> str:
        # Render/Heroku hand out "postgres://..." or "postgresql://..."; SQLAlchemy would then look for the
        # psycopg2 driver, which this project doesn't install. Pin the psycopg 3 driver we do ship.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @model_validator(mode="after")
    def _prod_safety(self) -> "Settings":
        if self.app_env == "production" and (self.jwt_secret.startswith("dev-") or len(self.jwt_secret) < 32):
            raise ValueError("JWT_SECRET must be set to a random value of 32+ characters in production.")
        return self

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
