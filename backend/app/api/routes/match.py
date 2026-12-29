from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.core.errors import ResumeError
from app.embeddings.embedder import get_embedder
from app.schemas.match import MatchResult, RankedResume
from app.services import history, pipeline

router = APIRouter(prefix="/match", tags=["job-match"])


def _embedder():
    s = get_settings()
    return get_embedder(s.embedding_backend, s.embedding_model)


def _check_jd(jd: str) -> str:
    s = get_settings()
    jd = jd.strip()
    if len(jd) < 50:
        raise HTTPException(422, "Job description is too short (min 50 characters).")
    if len(jd) > s.max_jd_chars:
        raise HTTPException(413, f"Job description exceeds {s.max_jd_chars} characters.")
    return jd


@router.post("", response_model=MatchResult, summary="Match one resume against a job description")
async def match(file: UploadFile = File(...), job_description: str = Form(...), analysis_id: int | None = Form(None),
                user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)) -> MatchResult:
    jd = _check_jd(job_description)
    data = await file.read()
    s = get_settings()
    _, result = await run_in_threadpool(
        pipeline.match_bytes, file.filename or "", data, jd, s.max_upload_bytes, _embedder())
    if user is not None and analysis_id is not None:
        await run_in_threadpool(history.save_match, db, user, analysis_id, result)
    return result


@router.post("/rank", response_model=list[RankedResume], summary="Rank several resumes against one job description")
async def rank(files: list[UploadFile] = File(...), job_description: str = Form(...)) -> list[RankedResume]:
    s = get_settings()
    jd = _check_jd(job_description)
    if len(files) > s.max_rank_files:
        raise HTTPException(413, f"At most {s.max_rank_files} resumes per request.")
    embedder = _embedder()
    rows: list[RankedResume] = []
    for f in files:
        name = f.filename or "unnamed"
        try:
            parsed, res = await run_in_threadpool(
                pipeline.match_bytes, name, await f.read(), jd, s.max_upload_bytes, embedder)
            rows.append(RankedResume(
                filename=name, name=parsed.contact.name, match_percent=res.match_percent,
                matching_skills=len(res.matching_skills), missing_required=len(res.missing_required)))
        except ResumeError as exc:  # one bad file must not fail the batch
            rows.append(RankedResume(filename=name, error=exc.message))
    ok = sorted((r for r in rows if r.match_percent is not None), key=lambda r: -r.match_percent)
    for i, r in enumerate(ok, 1):
        r.rank = i
    return ok + [r for r in rows if r.match_percent is None]
