# AI Resume Analyzer (Phases 1–5)

FastAPI service that extracts text from resumes (PDF / DOCX / TXT / MD), parses them into structured data, and produces a 13-part ATS report.

## Run locally (two terminals)
```bash
# 1) backend  → https://jobfit-ai-pr4n.onrender.com
cd backend && python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt && cp .env.example .env
uvicorn app.main:app --reload          # SQLite tables are created automatically in development

# 2) frontend → http://localhost:5173  (proxies /api to the backend)
cd frontend && npm install && npm run dev
```
Without SMTP configured, verification and password-reset links are printed in the backend terminal.
AI features (feedback, rewrite, cover letter, interview) need `GEMINI_API_KEY` in `backend/.env` (free key at https://aistudio.google.com/apikey). Without it those four tabs show a message and everything else works.

## Run with Docker (PostgreSQL)
```bash
cp .env.example .env        # set POSTGRES_PASSWORD and JWT_SECRET (python -c "import secrets; print(secrets.token_urlsafe(48))")
docker compose up --build   # app at http://localhost:8080
```
The backend container runs `alembic upgrade head` on start. The app refuses to boot in production with a weak `JWT_SECRET`.

## Tests and CI
```bash
cd backend && pytest -q      # 43 tests
cd frontend && npm run build # strict TypeScript + production build
```
GitHub Actions (`.github/workflows/ci.yml`) runs both, applies the Alembic migrations on a real PostgreSQL service (upgrade, drift check, downgrade, upgrade), and builds both Docker images.

## API overview
| Area | Endpoints |
|---|---|
| Resume | `POST /api/v1/resume/parse`, `/resume/analyze` (saved to history when signed in) |
| Job match | `POST /api/v1/match` (optional `analysis_id`), `/match/rank` |
| AI (Gemini) | `POST /api/v1/ai/feedback`, `/ai/rewrite`, `/ai/cover-letter`, `/ai/cover-letter/stream` (SSE), `/ai/interview` |
| Accounts | `POST /auth/register`, `/auth/login`, `/auth/google`, `/auth/verify-email`, `/auth/resend-verification`, `/auth/forgot-password`, `/auth/reset-password`; `GET/DELETE /auth/me` |
| History | `GET /history`, `/history/{id}`, `/history/compare?base=&other=`; `DELETE /history/{id}` |

Swagger UI at `/docs`.

## Design notes
- **Embeddings:** `EMBEDDING_BACKEND=auto` uses MiniLM if `requirements-ml.txt` is installed, else TF-IDF. Raw-cosine → % calibration is heuristic (`app/embeddings/embedder.py`).
- **Match score:** 40% skills · 20% keywords · 25% semantic · 15% experience (projects give partial credit).
- **LLM safety:** resume/JD text is fenced as untrusted data; prompts forbid inventing facts and use `[add metric]` placeholders.
- **LLM provider:** Gemini by default (`LLM_PROVIDER=gemini`). Providers sit behind a 2-method interface (`app/llm/base.py`); Claude is still available (`LLM_PROVIDER=claude`, `ANTHROPIC_API_KEY`, `pip install anthropic`). Model names change often. With `LLM_MODEL` blank the app tries `gemini-2.5-flash` and, if Google reports it as not found for your key, automatically switches to the best text model your key can use (Flash over Flash-Lite over Pro, stable over preview, newest first) and logs which one it chose. To pin one yourself, run `python -m app.llm.list_models` and set `LLM_MODEL`; an explicit `LLM_MODEL` is never overridden. Gemini "thinking" models spend output tokens on hidden reasoning, so requests ask for 3x headroom; set `LLM_THINKING_BUDGET=0` to switch thinking off on models that allow it.
- **Gemini privacy:** Google's terms for free-tier keys may allow it to use your prompts to improve its products (check the current terms). Resume text is sent to Google whenever an AI tab is used. Use a paid key, or avoid the AI tabs, if that matters to you.
- **Auth:** bcrypt passwords, short-lived JWT access tokens, typed tokens (an access token can't be used as a reset token), single-use reset links, uniform login/forgot-password responses (no account enumeration), login rate limiting, Google ID tokens verified server-side.
- **Privacy:** original files are never stored. Signed-in users save extracted results; `DELETE /auth/me` removes the account and everything under it.
- **Known trade-offs:** the access token lives in `localStorage` (simple, but readable by any XSS; httpOnly cookies + CSRF protection are the hardened alternative). The rate limiter is in-memory per process; move it to Redis before running multiple backend workers.

## Not built yet
OCR for scanned PDFs, LaTeX/academic CV analysis, exports (PDF/DOCX/CSV/Markdown reports), Redis caching and Celery workers, additional LLM providers, batch-ranking UI, pricing/testimonials sections.
