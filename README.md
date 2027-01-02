# AI Resume Analyzer (Phases 1–5)

FastAPI service that extracts text from resumes (PDF / DOCX / TXT / MD), parses them into structured data, and produces a 13-part ATS report.

## Run locally (two terminals)
```bash
# 1) backend  → http://localhost:8000/docs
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

## Deploy on Render (backend + frontend as two services)
`render.yaml` describes everything: **New > Blueprint**, pick your repo, then fill in the values it asks for. Or create the services by hand:

**Backend: Web Service**
- Root directory `backend`, runtime Python, build `pip install -r requirements.txt`
- Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`
- Environment: `APP_ENV=production`, `JWT_SECRET` (32+ random characters), `DATABASE_URL` (your Render Postgres connection string; the `postgres://` form is accepted), `EMBEDDING_BACKEND=tfidf`, `PYTHON_VERSION=3.12.8`, `GEMINI_API_KEY`
- `FRONTEND_URL=https://<your-frontend>.onrender.com` (this alone is enough: the backend automatically allows that address). `CORS_ORIGINS` is optional and accepts a JSON list, a comma-separated list, or one URL; trailing slashes are ignored.

**Frontend: Static Site**
- Root directory `frontend`, build `npm install && npm run build`, publish directory `dist`
- Environment: `VITE_API_URL=https://<your-backend>.onrender.com`. It is read **at build time**, so after changing it use *Manual Deploy > Clear build cache & deploy*.
- Redirects/Rewrites: add a **Rewrite** from `/*` to `/index.html`. Without it, refreshing `/analyze` or opening an emailed `/reset?token=...` link shows "Not Found".

**Troubleshooting**
- *"Not Found" or "couldn't find its API" on upload:* `VITE_API_URL` is missing or was set after the last build. Set it and redeploy the frontend.
- *"Can't reach the server at https://...":* open `https://<your-backend>.onrender.com/health` in a browser tab. If it shows `{"status":"ok"}` the backend is fine, so check `FRONTEND_URL` matches the frontend's address exactly (a CORS error will also appear in the browser console). If it times out, wait a minute (free services sleep). If it shows an error page, open the backend's **Logs** tab: it crashed on startup, usually a missing `DATABASE_URL` / `JWT_SECRET` or a failed migration.
- *First request after a quiet spell takes ~a minute:* free web services sleep when idle.
- Check the current limits of Render's free tiers (sleeping, database lifetime) before relying on them.
- With no SMTP configured, verification and reset links are written to the backend's **Logs** tab instead of being emailed.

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
- **Overload handling:** a 503 from Gemini ("model overloaded", common on free keys and brand-new models) is retried three times with growing waits (1.5s, 4s, 8s). If the model is still overloaded, **one different model is tried for that request**: your `LLM_FALLBACK_MODEL` if set, otherwise the best other text model your key can use. The overloaded model is then skipped for a minute so later requests don't wait again, and it is tried again afterwards. If everything is busy you get a friendly "try again in a minute" message (`llm_busy`). This applies even when `LLM_MODEL` is pinned; set `LLM_STRICT_MODEL=true` if you'd rather it never switch (a named `LLM_FALLBACK_MODEL` is still honoured). The Render **Logs** tab shows each switch.
- **Gemini privacy:** Google's terms for free-tier keys may allow it to use your prompts to improve its products (check the current terms). Resume text is sent to Google whenever an AI tab is used. Use a paid key, or avoid the AI tabs, if that matters to you.
- **Auth:** bcrypt passwords, short-lived JWT access tokens, typed tokens (an access token can't be used as a reset token), single-use reset links, uniform login/forgot-password responses (no account enumeration), login rate limiting, Google ID tokens verified server-side.
- **Privacy:** original files are never stored. Signed-in users save extracted results; `DELETE /auth/me` removes the account and everything under it.
- **Known trade-offs:** the access token lives in `localStorage` (simple, but readable by any XSS; httpOnly cookies + CSRF protection are the hardened alternative). The rate limiter is in-memory per process; move it to Redis before running multiple backend workers.

## Not built yet
OCR for scanned PDFs, LaTeX/academic CV analysis, exports (PDF/DOCX/CSV/Markdown reports), Redis caching and Celery workers, additional LLM providers, batch-ranking UI, pricing/testimonials sections.
