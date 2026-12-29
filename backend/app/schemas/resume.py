from pydantic import BaseModel, Field


class Contact(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    github: str | None = None
    linkedin: str | None = None
    portfolio: str | None = None


class Entry(BaseModel):
    header: str = ""
    dates: str = ""
    months: int = 0
    gpa: str | None = None
    bullets: list[str] = Field(default_factory=list)


class ParsedResume(BaseModel):
    contact: Contact
    summary: str | None = None
    skills: dict[str, list[str]] = Field(default_factory=dict)
    education: list[Entry] = Field(default_factory=list)
    experience: list[Entry] = Field(default_factory=list)
    projects: list[Entry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    leadership: list[str] = Field(default_factory=list)
    sections_found: list[str] = Field(default_factory=list)
    total_experience_months: int = 0
    all_bullets: list[str] = Field(default_factory=list)
    has_degree: bool = False
    word_count: int = 0


class SubScore(BaseModel):
    name: str
    score: int = Field(ge=0, le=100)
    weight: float
    priority: str  # high | medium | low
    explanation: str
    problems: list[str] = Field(default_factory=list)
    fixes: list[str] = Field(default_factory=list)


class ATSReport(BaseModel):
    overall: int = Field(ge=0, le=100)
    grade: str
    subscores: list[SubScore]
    top_priorities: list[str]


class DocumentMeta(BaseModel):
    filename: str
    source_type: str
    pages: int
    has_tables: bool
    is_scanned: bool
    warnings: list[str]


class ParseResponse(BaseModel):
    document: DocumentMeta
    parsed: ParsedResume


class AnalysisResponse(ParseResponse):
    ats: ATSReport
    id: int | None = None  # set when the result was saved to the signed-in user's history
