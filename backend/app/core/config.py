from functools import lru_cache

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Resume Analyzer"
    api_prefix: str = "/api/v1"
    log_level: str = "INFO"
    max_upload_mb: int = 5
    cors_origins: list[str] = ["http://localhost:5173"]
    embedding_backend: str = "auto"  # auto | minilm | tfidf
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    max_jd_chars: int = 20000
    llm_provider: str = "gemini"  # gemini | claude
    gemini_api_key: str | None = None
    anthropic_api_key: str | None = None  # only used when LLM_PROVIDER=claude
    llm_model: str | None = None  # blank = provider default (see app/llm/factory.py)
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
