import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import ai, auth, history, match, resume
from app.core.config import get_settings
from app.core.errors import ResumeError
from app.core.logging import setup_logging
from app.database.base import Base
from app.database.session import get_engine
import app.models  # noqa: F401

settings = get_settings()
setup_logging(settings.log_level)
log = logging.getLogger("app")

@asynccontextmanager
async def lifespan(_: FastAPI):
    # Zero-setup dev: SQLite tables are created on boot. Postgres schemas come from `alembic upgrade head`.
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(get_engine())
    yield


app = FastAPI(title=settings.app_name, version="0.5.0", lifespan=lifespan,
              description="Resume parsing, ATS scoring and job-description matching, and LLM-powered AI features (Gemini by default).")
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(ResumeError)
async def resume_error_handler(_: Request, exc: ResumeError) -> JSONResponse:
    log.warning("%s: %s", exc.code, exc.message)
    return JSONResponse(status_code=exc.status_code, content={"error": exc.code, "message": exc.message})


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    log.error("unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    return JSONResponse(status_code=500, content={
        "error": "internal_error",
        "message": "Something went wrong on the server. The full error is in the backend terminal."})


@app.get("/health", tags=["meta"])
async def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(resume.router, prefix=settings.api_prefix)
app.include_router(match.router, prefix=settings.api_prefix)
app.include_router(ai.router, prefix=settings.api_prefix)
app.include_router(auth.router, prefix=settings.api_prefix)
app.include_router(history.router, prefix=settings.api_prefix)
