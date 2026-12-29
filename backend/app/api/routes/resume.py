from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool

from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.user import User
from app.schemas.resume import AnalysisResponse, ParseResponse
from app.services import history, pipeline

router = APIRouter(prefix="/resume", tags=["resume"])


@router.post("/parse", response_model=ParseResponse, summary="Extract structured data from a resume")
async def parse_resume(file: UploadFile = File(...)) -> ParseResponse:
    data = await file.read()
    return await run_in_threadpool(pipeline.parse_bytes, file.filename or "", data, get_settings().max_upload_bytes)


@router.post("/analyze", response_model=AnalysisResponse, summary="Parse a resume and compute the ATS report")
async def analyze_resume(file: UploadFile = File(...), user: User | None = Depends(get_optional_user),
                         db: Session = Depends(get_db)) -> AnalysisResponse:
    data = await file.read()
    result = await run_in_threadpool(pipeline.analyze_bytes, file.filename or "", data, get_settings().max_upload_bytes)
    if user is not None:  # anonymous users still get full results; they just aren't saved
        result.id = await run_in_threadpool(history.save_analysis, db, user, result)
    return result
