"""LLM-backed features. Provider-agnostic: takes any LLMProvider."""
from typing import AsyncIterator

from app.core.config import get_settings
from app.llm import prompts
from app.llm.base import LLMProvider
from app.llm.structured import generate_structured
from app.schemas.ai import (
    AIFeedback, CoverLetterResult, CoverLetterStyle, Difficulty, InterviewSet, QuestionCategory,
    RewriteResult, TargetRole,
)
from app.schemas.resume import ATSReport, ParsedResume


def _limit() -> int:
    return get_settings().max_resume_chars_for_llm


def _resume(text: str) -> str:
    return prompts.fence("resume", text, _limit())


async def feedback(llm: LLMProvider, parsed: ParsedResume, ats: ATSReport, text: str) -> AIFeedback:
    user = f"{_resume(text)}\n\n<ats_findings>\n{prompts.ats_context(ats)}\n</ats_findings>"
    return await generate_structured(llm, prompts.FEEDBACK_SYSTEM, user, AIFeedback)


async def rewrite(llm: LLMProvider, parsed: ParsedResume, text: str, role: TargetRole,
                  jd: str | None) -> RewriteResult:
    user = f"Target role: {role.value}\n\n{_resume(text)}"
    if jd:
        user += "\n\n" + prompts.fence("job_description", jd, 8000)
    res = await generate_structured(llm, prompts.REWRITE_SYSTEM, user, RewriteResult, max_tokens=6000)
    res.target_role = role.value
    return res


def _cover_user(parsed: ParsedResume, text: str, jd: str, company: str | None) -> str:
    name = parsed.contact.name or "the candidate"
    head = f"Candidate name: {name}\nCompany: {company or 'not specified'}\n\n"
    return head + _resume(text) + "\n\n" + prompts.fence("job_description", jd, 8000)


async def cover_letter(llm: LLMProvider, parsed: ParsedResume, text: str, jd: str,
                       style: CoverLetterStyle, company: str | None) -> CoverLetterResult:
    letter = await llm.complete(prompts.cover_system(style), _cover_user(parsed, text, jd, company), max_tokens=1500)
    return CoverLetterResult(style=style, letter=letter.strip())


def cover_letter_stream(llm: LLMProvider, parsed: ParsedResume, text: str, jd: str,
                        style: CoverLetterStyle, company: str | None) -> AsyncIterator[str]:
    return llm.stream(prompts.cover_system(style), _cover_user(parsed, text, jd, company), max_tokens=1500)


async def interview(llm: LLMProvider, parsed: ParsedResume, text: str, categories: list[QuestionCategory],
                    difficulty: Difficulty, count: int) -> InterviewSet:
    cats = ", ".join(c.value for c in categories)
    user = (f"Categories: {cats}\nDifficulty: {difficulty.value}\nNumber of questions: {count}\n\n"
            f"{prompts.parsed_context(parsed)}\n\n{_resume(text)}")
    res = await generate_structured(llm, prompts.INTERVIEW_SYSTEM, user, InterviewSet, max_tokens=5000)
    res.questions = res.questions[:count]
    return res
