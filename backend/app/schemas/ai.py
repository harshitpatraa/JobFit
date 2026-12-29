from enum import Enum

from pydantic import BaseModel, Field


class TargetRole(str, Enum):
    software_engineer = "Software Engineer"
    backend = "Backend Developer"
    frontend = "Frontend Developer"
    full_stack = "Full Stack Developer"
    ai_engineer = "AI Engineer"
    ml_engineer = "ML Engineer"
    data_scientist = "Data Scientist"
    python_dev = "Python Developer"
    devops = "DevOps Engineer"
    cloud = "Cloud Engineer"
    cybersecurity = "Cybersecurity"
    internship = "Internship"
    startup = "Startup"
    faang = "FAANG"


class CoverLetterStyle(str, Enum):
    professional = "professional"
    startup = "startup"
    corporate = "corporate"
    internship = "internship"
    research = "research"
    faang = "faang"


class QuestionCategory(str, Enum):
    hr = "HR"
    behavioral = "Behavioral"
    technical = "Technical"
    resume_based = "Resume-based"
    python = "Python"
    fastapi = "FastAPI"
    sql = "SQL"
    nlp = "NLP"
    ml = "Machine Learning"
    ai = "AI"
    coding = "Coding"


class Difficulty(str, Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


class GrammarIssue(BaseModel):
    text: str
    issue: str
    fix: str


class BulletFix(BaseModel):
    original: str
    improved: str
    reason: str


class VerbSwap(BaseModel):
    weak: str
    strong: str


class AIFeedback(BaseModel):
    summary: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    grammar_issues: list[GrammarIssue] = Field(default_factory=list)
    passive_voice: list[BulletFix] = Field(default_factory=list)
    weak_bullets: list[BulletFix] = Field(default_factory=list)
    better_action_verbs: list[VerbSwap] = Field(default_factory=list)
    formatting_suggestions: list[str] = Field(default_factory=list)
    industry_recommendations: list[str] = Field(default_factory=list)


class RewriteResult(BaseModel):
    target_role: str
    resume_markdown: str
    changes: list[str] = Field(default_factory=list)
    placeholders_to_fill: list[str] = Field(
        default_factory=list, description="Metrics/facts the candidate must supply; never invented.")


class CoverLetterResult(BaseModel):
    style: CoverLetterStyle
    letter: str


class InterviewQuestion(BaseModel):
    category: str
    difficulty: str
    question: str
    why_asked: str
    answer_outline: str
    follow_up: str | None = None


class InterviewSet(BaseModel):
    questions: list[InterviewQuestion]
