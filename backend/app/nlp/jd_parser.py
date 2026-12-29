"""Job-description parsing: required vs preferred skills, years, keywords."""
import re
from collections import Counter

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from app.nlp.parser import extract_skills
from app.nlp.skills_data import CATEGORY_OF
from app.schemas.match import JobDescription

PREFERRED_RE = re.compile(r"\b(preferred|nice to have|good to have|bonus|plus|desirable|a plus)\b", re.I)
REQUIRED_HDR_RE = re.compile(r"\b(requirements?|qualifications?|must have|required|what you.?ll need|you have|who you are|skills)\b", re.I)
RESP_HDR_RE = re.compile(r"\b(responsibilities|what you.?ll do|your role|about the (role|job)|duties)\b", re.I)
YEARS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:-\s*\d+\s*)?(?:years?|yrs?)", re.I)
GENERIC = set("""experience team work working ability strong skills role looking candidate candidates years year knowledge
including etc using use good excellent understanding required preferred responsibilities requirements qualifications
company join help build new will must should also well able like need needs across within based related environment
opportunity position job apply plus bonus nice have has are you your our we their about such other more least
degree bachelor master science engineering computer related field equivalent familiarity building engineer intern
internship maintain slow optimise optimize ensure strong solid proven passion passionate fast growing great modern
teams collaborate collaboration contribute responsible""".split())
TOKEN_RE = re.compile(r"[a-z][a-z+#.\-]{2,}")


def stem(word: str) -> str:
    """Crude suffix stripper so 'queries'/'query' and 'deployed'/'deploy' compare equal."""
    w = word.lower().strip(".-")
    for suf, rep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)] + rep
            break
    return w[:-1] if w.endswith("e") and len(w) > 3 else w


def _lines(text: str) -> list[str]:
    return [re.sub(r"^[\s•\-*–]+", "", l).strip() for l in text.replace("\r", "").split("\n") if l.strip()]


def parse_job_description(text: str) -> JobDescription:
    lines = _lines(text)
    mode = "required"
    required: dict[str, None] = {}
    preferred: dict[str, None] = {}
    req_lines: list[str] = []
    years: list[float] = []

    for line in lines:
        is_header = len(line) < 60 and not line.endswith(".")
        if is_header and PREFERRED_RE.search(line):
            mode = "preferred"; continue
        if is_header and RESP_HDR_RE.search(line):
            mode = "responsibilities"; continue
        if is_header and REQUIRED_HDR_RE.search(line):
            mode = "required"; continue

        line_mode = "preferred" if PREFERRED_RE.search(line) else mode
        for cat_skills in extract_skills(line).values():
            for s in cat_skills:
                (preferred if line_mode == "preferred" else required).setdefault(s)
        if len(line.split()) >= 4:
            req_lines.append(line)
        if re.search(r"experience|exp\b", line, re.I) and line_mode != "preferred":
            years += [float(m.group(1)) for m in YEARS_RE.finditer(line) if float(m.group(1)) <= 20]

    preferred = {s: None for s in preferred if s not in required}
    skill_set = {s.lower() for s in (*required, *preferred)}
    title = lines[0] if lines and len(lines[0].split()) <= 8 and len(lines[0]) < 70 else None

    return JobDescription(
        title=title,
        required_skills=sorted(required),
        preferred_skills=sorted(preferred),
        keywords=_keywords(lines, skill_set),
        required_years=min(years) if years else None,
        requirement_lines=req_lines[:25],
    )


def _keywords(lines: list[str], skip: set[str], limit: int = 20) -> list[str]:
    # Words that are merely parts of a skill phrase ("data structures", "REST API") are not keywords.
    skip_stems = {stem(t) for phrase in skip for t in re.split(r"[\s/]+", phrase)}
    counts: Counter[str] = Counter()
    for line in lines:
        for tok in TOKEN_RE.findall(line.lower()):
            tok = tok.strip(".-")
            if len(tok) < 3 or tok in GENERIC or tok in ENGLISH_STOP_WORDS or tok in skip or stem(tok) in skip_stems:
                continue
            if tok in {s.lower() for s in CATEGORY_OF}:
                continue
            counts[tok] += 1
    return [w for w, _ in sorted(counts.items(), key=lambda kv: (-kv[1], -len(kv[0]), kv[0]))[:limit]]
