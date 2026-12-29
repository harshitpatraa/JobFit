import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.ats.scorer import score_resume
from app.core.config import get_settings
from app.core.errors import ResumeError
from app.llm.base import LLMProvider
from app.llm.factory import get_llm
from app.schemas.ai import (
    AIFeedback, CoverLetterResult, CoverLetterStyle, Difficulty, InterviewSet, QuestionCategory,
    RewriteResult, TargetRole,
)
from app.schemas.resume import ParsedResume
from app.services import ai, pipeline

router = APIRouter(prefix="/ai", tags=["ai"])


async def _load(file: UploadFile):
    data = await file.read()
    return await run_in_threadpool(pipeline.load_resume, file.filename or "", data, get_settings().max_upload_bytes)


def _need_jd(jd: str) -> str:
    jd = jd.strip()
    if len(jd) < 50:
        raise HTTPException(422, "Job description is too short (min 50 characters).")
    return jd[: get_settings().max_jd_chars]


@router.post("/feedback", response_model=AIFeedback, summary="LLM resume feedback grounded in ATS findings")
async def feedback(file: UploadFile = File(...), llm: LLMProvider = Depends(get_llm)) -> AIFeedback:
    doc, cleaned, _, parsed = await _load(file)
    ats = score_resume(parsed, doc, cleaned.text, cleaned.bullet_markers)
    return await ai.feedback(llm, parsed, ats, cleaned.text)


@router.post("/rewrite", response_model=RewriteResult, summary="ATS-optimised rewrite for a target role")
async def rewrite(file: UploadFile = File(...), target_role: TargetRole = Form(...),
                  job_description: str | None = Form(None), llm: LLMProvider = Depends(get_llm)) -> RewriteResult:
    _, cleaned, _, parsed = await _load(file)
    jd = _need_jd(job_description) if job_description and job_description.strip() else None
    return await ai.rewrite(llm, parsed, cleaned.text, target_role, jd)


@router.post("/cover-letter", response_model=CoverLetterResult, summary="Generate a cover letter")
async def cover_letter(file: UploadFile = File(...), job_description: str = Form(...),
                       style: CoverLetterStyle = Form(CoverLetterStyle.professional),
                       company: str | None = Form(None), llm: LLMProvider = Depends(get_llm)) -> CoverLetterResult:
    _, cleaned, _, parsed = await _load(file)
    return await ai.cover_letter(llm, parsed, cleaned.text, _need_jd(job_description), style, company)


@router.post("/cover-letter/stream", summary="Stream a cover letter as server-sent events")
async def cover_letter_stream(file: UploadFile = File(...), job_description: str = Form(...),
                              style: CoverLetterStyle = Form(CoverLetterStyle.professional),
                              company: str | None = Form(None), llm: LLMProvider = Depends(get_llm)):
    _, cleaned, _, parsed = await _load(file)
    jd = _need_jd(job_description)

    async def events() -> AsyncIterator[str]:
        try:
            async for chunk in ai.cover_letter_stream(llm, parsed, cleaned.text, jd, style, company):
                yield f"data: {json.dumps({'text': chunk})}\n\n"
            yield "data: [DONE]\n\n"
        except ResumeError as exc:  # headers are already sent, so report in-band
            yield f"event: error\ndata: {json.dumps({'error': exc.code, 'message': exc.message})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@router.post("/interview", response_model=InterviewSet, summary="Resume-aware interview questions")
async def interview(file: UploadFile = File(...),
                    categories: list[QuestionCategory] = Form(default=[QuestionCategory.resume_based, QuestionCategory.technical]),
                    difficulty: Difficulty = Form(Difficulty.medium), count: int = Form(8),
                    llm: LLMProvider = Depends(get_llm)) -> InterviewSet:
    if not 1 <= count <= 20:
        raise HTTPException(422, "count must be between 1 and 20.")
    _, cleaned, _, parsed = await _load(file)
    return await ai.interview(llm, parsed, cleaned.text, categories, difficulty, count)
