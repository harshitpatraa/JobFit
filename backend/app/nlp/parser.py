"""Rule-based resume parser: contact info, sections, skills, entries, dates."""
import re
from datetime import date

from app.nlp.skills_data import CATEGORY_OF, SKILL_PATTERNS
from app.schemas.resume import Contact, Entry, ParsedResume

SECTION_ALIASES: dict[str, str] = {}
for _canon, _names in {
    "summary": ["summary", "professional summary", "objective", "career objective", "profile", "about me"],
    "education": ["education", "academic background", "academics", "educational qualifications", "academic qualifications"],
    "experience": ["experience", "work experience", "professional experience", "employment history",
                   "internships", "internship experience", "work history", "industrial experience"],
    "projects": ["projects", "personal projects", "academic projects", "key projects", "technical projects"],
    "skills": ["skills", "technical skills", "key skills", "core competencies", "technologies",
               "skills & tools", "tech stack", "technical proficiency"],
    "certifications": ["certifications", "certificates", "licenses & certifications", "courses", "training"],
    "achievements": ["achievements", "awards", "honors", "awards & achievements", "accomplishments",
                     "honors & awards"],
    "publications": ["publications", "research papers", "research"],
    "leadership": ["leadership", "positions of responsibility", "extracurricular activities",
                   "extracurriculars", "volunteer experience", "volunteering", "responsibilities"],
    "languages": ["languages", "language proficiency"],
    "interests": ["interests", "hobbies", "hobbies & interests"],
}.items():
    for _n in _names:
        SECTION_ALIASES[_n] = _canon

MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
POINT = rf"(?:{MONTH}\.?,?\s*\d{{4}}|\d{{1,2}}/\d{{4}}|\d{{4}})"
DATE_RANGE = re.compile(rf"({POINT})\s*(?:-|–|—|to)\s*({POINT}|present|current|now|ongoing)", re.I)
MONTH_YEAR = re.compile(rf"({MONTH})\.?,?\s*(\d{{4}})", re.I)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<![\w/])(\+?\d[\d\s().-]{8,16}\d)(?![\w/])")
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[\w.-]+", re.I)
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:[\w]+\.)?linkedin\.com/in/[\w%-]+/?", re.I)
URL_RE = re.compile(r"(?:https?://)[\w.-]+\.[a-z]{2,}(?:/[\w./%-]*)?", re.I)
GPA_RE = re.compile(r"(?:cgpa|gpa)\s*[:\-]?\s*(\d(?:\.\d+)?)(?:\s*/\s*(\d+(?:\.\d+)?))?", re.I)
PERCENT_RE = re.compile(r"(\d{2}(?:\.\d+)?)\s*%")
DEGREE_RE = re.compile(r"\b(b\.?\s?tech|b\.?\s?e\.?|b\.?\s?sc|bca|m\.?\s?tech|m\.?\s?sc|mca|mba|bachelor|master|ph\.?d|diploma|b\.?\s?com|10th|12th|higher secondary|intermediate)\b", re.I)


def split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for line in text.split("\n"):
        s = line.strip()
        if not s:
            continue
        key = _heading_key(s)
        if key:
            current = key
            sections.setdefault(current, [])
        else:
            sections[current].append(s)
    return sections


def _heading_key(line: str) -> str | None:
    if len(line) > 45 or line.startswith("•"):
        return None
    norm = re.sub(r"\s+", " ", re.sub(r"[^a-z& ]", "", line.lower())).strip()
    return SECTION_ALIASES.get(norm)


def extract_contact(text: str) -> Contact:
    head = "\n".join(text.split("\n")[:12])
    emails = EMAIL_RE.findall(text)
    phone = None
    for m in PHONE_RE.finditer(head + "\n" + text[:1500]):
        digits = re.sub(r"\D", "", m.group(1))
        if 10 <= len(digits) <= 13 and not DATE_RANGE.search(m.group(1)):
            phone = m.group(1).strip()
            break
    github = GITHUB_RE.search(text)
    linkedin = LINKEDIN_RE.search(text)
    portfolio = next(
        (u for u in URL_RE.findall(text) if "github.com" not in u.lower() and "linkedin.com" not in u.lower()),
        None,
    )
    return Contact(
        name=_guess_name(text),
        email=emails[0] if emails else None,
        phone=phone,
        github=github.group(0) if github else None,
        linkedin=linkedin.group(0) if linkedin else None,
        portfolio=portfolio,
    )


def _guess_name(text: str) -> str | None:
    for line in text.split("\n")[:6]:
        s = line.strip()
        if not s or "@" in s or any(c.isdigit() for c in s) or len(s) > 40 or _heading_key(s):
            continue
        words = s.replace(",", " ").split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z.'-]+", w) for w in words):
            return " ".join(w.capitalize() if w.isupper() else w for w in words)
    return None


def extract_skills(text: str) -> dict[str, list[str]]:
    found: dict[str, set[str]] = {}
    for canonical, pattern in SKILL_PATTERNS:
        if pattern.search(text):
            found.setdefault(CATEGORY_OF[canonical], set()).add(canonical)
    return {cat: sorted(skills) for cat, skills in sorted(found.items())}


def _to_months(point: str, *, is_end: bool) -> int | None:
    p = point.strip().lower()
    if p in {"present", "current", "now", "ongoing"}:
        today = date.today()
        return today.year * 12 + today.month
    m = MONTH_YEAR.search(p)
    if m:
        month = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"].index(m.group(1)[:3].lower()) + 1
        return int(m.group(2)) * 12 + month
    m = re.fullmatch(r"(\d{1,2})/(\d{4})", p)
    if m:
        return int(m.group(2)) * 12 + int(m.group(1))
    m = re.fullmatch(r"\d{4}", p)
    if m:
        return int(p) * 12 + (12 if is_end else 1)
    return None


def range_months(text: str) -> int:
    m = DATE_RANGE.search(text)
    if not m:
        return 0
    start, end = _to_months(m.group(1), is_end=False), _to_months(m.group(2), is_end=True)
    if start is None or end is None or end < start:
        return 0
    return end - start + 1  # inclusive of both months


def parse_entries(lines: list[str], *, split_on_dates: bool) -> list[Entry]:
    entries: list[Entry] = []
    cur: Entry | None = None
    pending: str | None = None
    for line in lines:
        is_bullet = line.startswith("•")
        date_m = DATE_RANGE.search(line) if not is_bullet else None
        if is_bullet:
            if cur is None:
                cur = Entry(header=pending or "")
                entries.append(cur)
                pending = None
            cur.bullets.append(line.lstrip("• ").strip())
        elif split_on_dates and date_m:
            header = " | ".join(x for x in (pending, line) if x)
            cur = Entry(header=header, dates=date_m.group(0), months=range_months(line))
            entries.append(cur)
            pending = None
        elif line[:1].islower() and cur is not None:
            if cur.bullets:
                cur.bullets[-1] += " " + line  # wrapped bullet line
            else:
                cur.header += " " + line
        elif split_on_dates:
            if cur is not None and not cur.bullets and not pending:
                cur.header += " | " + line
            else:
                pending = line
        else:  # projects: any non-bullet line starts a new entry
            cur = Entry(header=line)
            entries.append(cur)
    return entries


def parse_education(lines: list[str]) -> list[Entry]:
    entries = parse_entries(lines, split_on_dates=True)
    for e in entries:
        blob = e.header + " " + " ".join(e.bullets)
        g = GPA_RE.search(blob)
        if g:
            e.gpa = f"{g.group(1)}/{g.group(2)}" if g.group(2) else g.group(1)
        elif (p := PERCENT_RE.search(blob)):
            e.gpa = p.group(0)
        e.months = 0
    return entries


def _plain_list(lines: list[str]) -> list[str]:
    return [l.lstrip("• ").strip() for l in lines if l.strip()]


def parse_resume(text: str) -> ParsedResume:
    sections = split_sections(text)
    experience = parse_entries(sections.get("experience", []), split_on_dates=True)
    projects = parse_entries(sections.get("projects", []), split_on_dates=False)
    education = parse_education(sections.get("education", []))
    bullets = [b for e in (*experience, *projects) for b in e.bullets]
    bullets += [l.lstrip("• ").strip() for k in ("leadership", "achievements") for l in sections.get(k, []) if l.startswith("•")]
    degree_found = bool(DEGREE_RE.search("\n".join(sections.get("education", [])) or text))

    return ParsedResume(
        contact=extract_contact(text),
        summary=" ".join(sections.get("summary", [])) or None,
        skills=extract_skills(text),
        education=education,
        experience=experience,
        projects=projects,
        certifications=_plain_list(sections.get("certifications", [])),
        achievements=_plain_list(sections.get("achievements", [])),
        leadership=_plain_list(sections.get("leadership", [])),
        sections_found=[k for k, v in sections.items() if k != "header" and (v or k in sections)],
        total_experience_months=sum(e.months for e in experience),
        all_bullets=bullets,
        has_degree=degree_found,
        word_count=len(text.split()),
    )
