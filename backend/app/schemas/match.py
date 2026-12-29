from pydantic import BaseModel, Field


class JobDescription(BaseModel):
    title: str | None = None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    required_years: float | None = None
    requirement_lines: list[str] = Field(default_factory=list)


class SkillGap(BaseModel):
    skill: str
    category: str
    importance: str  # required | preferred


class KeywordHeat(BaseModel):
    keyword: str
    jd_count: int
    resume_count: int
    status: str  # present | partial | missing


class RequirementCoverage(BaseModel):
    requirement: str
    best_match: str
    similarity: float  # 0-100 display scale
    status: str  # strong | partial | missing


class ExperienceGap(BaseModel):
    required_years: float | None
    resume_years: float
    gap_years: float
    note: str


class ComponentScores(BaseModel):
    skills: float | None
    keywords: float | None
    semantic: float
    experience: float | None


class MatchResult(BaseModel):
    match_percent: int = Field(ge=0, le=100)
    verdict: str
    semantic_similarity: float  # raw cosine
    embedding_backend: str
    components: ComponentScores
    matching_skills: list[str]
    missing_required: list[SkillGap]
    missing_preferred: list[SkillGap]
    extra_skills: list[str]
    missing_keywords: list[str]
    recommended_keywords: list[str]
    keyword_heatmap: list[KeywordHeat]
    requirement_coverage: list[RequirementCoverage]
    experience_gap: ExperienceGap
    suggestions: list[str]
    job: JobDescription


class RankedResume(BaseModel):
    rank: int | None = None
    filename: str
    name: str | None = None
    match_percent: int | None = None
    matching_skills: int = 0
    missing_required: int = 0
    error: str | None = None
