"""Rule-based ATS scoring: 13 weighted sub-scores, each with explanation + fixes."""
import re

import textstat

from app.nlp.cleaning import BULLET_CHARS
from app.nlp.skills_data import ACTION_VERBS, WEAK_OPENERS
from app.schemas.resume import ATSReport, ParsedResume, SubScore
from app.services.extraction import ExtractedDocument

WEIGHTS = {
    "formatting": 0.08, "readability": 0.06, "grammar": 0.06, "keywords": 0.10, "skills": 0.08,
    "experience": 0.12, "projects": 0.10, "education": 0.08, "impact": 0.10, "length": 0.04,
    "action_verbs": 0.06, "structure": 0.08, "consistency": 0.04,
}
LABELS = {k: k.replace("_", " ").title() for k in WEIGHTS}
METRIC_RE = re.compile(r"\d+\s*(%|x\b|k\b|\+)|[$₹]\s?\d|\b\d{2,}\b|\b\d+\s*(users|ms|requests|students|apis?|endpoints|hours|days)\b", re.I)
PASSIVE_RE = re.compile(r"\b(was|were|been|being|is|are)\s+\w+ed\b", re.I)
REPEAT_RE = re.compile(r"\b(\w+)\s+\1\b", re.I)


def _priority(score: int) -> str:
    return "high" if score < 50 else "medium" if score < 75 else "low"


def _sub(name: str, score: float, explanation: str, problems: list[str], fixes: list[str]) -> SubScore:
    s = max(0, min(100, round(score)))
    return SubScore(name=LABELS[name], score=s, weight=WEIGHTS[name], priority=_priority(s),
                    explanation=explanation, problems=problems, fixes=fixes if problems else [])


def score_resume(parsed: ParsedResume, doc: ExtractedDocument, text: str, bullet_markers: set[str]) -> ATSReport:
    bullets = parsed.all_bullets
    subs = [
        _formatting(parsed, doc, text, bullets),
        _readability(text, bullets),
        _grammar(text, bullets),
        _keywords(parsed),
        _skills(parsed),
        _experience(parsed),
        _projects(parsed),
        _education(parsed),
        _impact(bullets),
        _length(parsed, doc),
        _action_verbs(bullets),
        _structure(parsed),
        _consistency(text, bullets, bullet_markers),
    ]
    overall = round(sum(s.score * s.weight for s in subs))
    grade = "Excellent" if overall >= 85 else "Good" if overall >= 70 else "Needs work" if overall >= 50 else "Poor"
    ranked = sorted(subs, key=lambda s: s.weight * (100 - s.score), reverse=True)
    top = [f"{s.name}: {s.fixes[0]}" for s in ranked if s.fixes][:3]
    return ATSReport(overall=overall, grade=grade, subscores=subs, top_priorities=top)


def _formatting(p: ParsedResume, doc: ExtractedDocument, text: str, bullets: list[str]) -> SubScore:
    score, problems, fixes = 100.0, [], []
    if doc.is_scanned:
        score -= 50; problems.append("Document appears scanned; ATS cannot read images."); fixes.append("Export a text-based PDF from your editor.")
    if doc.has_tables:
        score -= 15; problems.append("Tables or multi-column blocks detected."); fixes.append("Use a single-column layout without tables.")
    if doc.pages > 2:
        score -= 20; problems.append(f"{doc.pages} pages is too long."); fixes.append("Trim to one page (two at most).")
    if not bullets:
        score -= 25; problems.append("No bullet points found in experience/projects."); fixes.append("Describe each role or project in 2-4 bullets.")
    odd = sum(1 for c in text if ord(c) > 0x2FFF)
    if text and odd / len(text) > 0.02:
        score -= 10; problems.append("Unusual symbols or icons may not parse."); fixes.append("Replace icons with plain text labels.")
    return _sub("formatting", score, "Checks whether an ATS can reliably read the file layout.", problems, fixes)


def _readability(text: str, bullets: list[str]) -> SubScore:
    sample = " ".join(bullets) or text
    problems, fixes = [], []
    if len(sample.split()) < 30:
        return _sub("readability", 50, "Too little prose to assess.", ["Not enough descriptive text."], ["Add bullet descriptions."])
    fre = textstat.flesch_reading_ease(sample)
    avg_len = sum(len(b.split()) for b in bullets) / len(bullets) if bullets else 0
    score = 100.0
    if fre < 20:
        score -= min(40, (20 - fre)); problems.append(f"Text is dense (Flesch {fre:.0f})."); fixes.append("Use shorter sentences and plainer wording.")
    if avg_len > 28:
        score -= 20; problems.append(f"Bullets average {avg_len:.0f} words."); fixes.append("Keep bullets to 15-25 words.")
    elif bullets and avg_len < 7:
        score -= 20; problems.append("Bullets are very short."); fixes.append("Add what you did, how, and the result.")
    return _sub("readability", score, "Flesch reading ease and bullet length; resumes read best when scannable.", problems, fixes)


def _grammar(text: str, bullets: list[str]) -> SubScore:
    problems, fixes = [], []
    repeats = REPEAT_RE.findall(text)
    if repeats:
        problems.append(f"Repeated words: {', '.join(sorted(set(repeats))[:4])}.")
    if re.search(r"\bi\s", text):
        problems.append("Lowercase 'i' used as a pronoun.")
    lower = [b for b in bullets if b[:1].islower()]
    if lower:
        problems.append(f"{len(lower)} bullet(s) start with a lowercase letter.")
    if re.search(r"\b(I|my|me)\b", " ".join(bullets)):
        problems.append("First-person pronouns in bullets.")
    if problems:
        fixes.append("Proofread; remove pronouns and capitalise each bullet.")
    return _sub("grammar", 100 - 12 * len(problems), "Heuristic checks only (LanguageTool arrives in a later phase).", problems, fixes)


def _keywords(p: ParsedResume) -> SubScore:
    tech = sum(len(v) for k, v in p.skills.items() if k != "soft_skills")
    problems = [f"Only {tech} technical keywords found."] if tech < 12 else []
    return _sub("keywords", tech / 12 * 100, f"Detected {tech} distinct technical keywords; 12+ is a healthy baseline.",
                problems, ["Name the exact technologies you used in bullets, not just the skills list."])


def _skills(p: ParsedResume) -> SubScore:
    score, problems, fixes = 0.0, [], []
    has_sec = "skills" in p.sections_found
    cats = len([c for c in p.skills if c != "soft_skills"])
    total = sum(len(v) for v in p.skills.values())
    score += 30 if has_sec else 0
    score += min(40, cats * 10)
    score += 30 if total >= 8 else total / 8 * 30
    if not has_sec:
        problems.append("No dedicated Skills section."); fixes.append("Add a Skills section grouped by category.")
    if cats < 3:
        problems.append("Few skill categories covered."); fixes.append("Cover languages, frameworks, databases and tools.")
    return _sub("skills", score, "Skills section presence, category coverage and volume.", problems, fixes)


def _experience(p: ParsedResume) -> SubScore:
    problems, fixes = [], []
    if not p.experience:
        if len(p.projects) >= 2:
            return _sub("experience", 45, "No formal experience; projects partly compensate.",
                        ["No internships or work experience listed."], ["Add an internship, freelance, or open-source contribution."])
        return _sub("experience", 20, "No experience found.", ["No experience section detected."], ["Add internships, freelance work or open-source."])
    bullets = sum(len(e.bullets) for e in p.experience)
    score = 30 + min(40, bullets * 5) + min(30, p.total_experience_months * 5)
    if bullets < 3 * len(p.experience):
        problems.append("Some roles have fewer than 3 bullets."); fixes.append("Give each role 3-4 outcome-focused bullets.")
    return _sub("experience", score, f"{len(p.experience)} role(s), {bullets} bullets, ~{p.total_experience_months} months.", problems, fixes)


def _projects(p: ParsedResume) -> SubScore:
    problems, fixes = [], []
    n = len(p.projects)
    bullets = sum(len(e.bullets) for e in p.projects)
    score = min(60, n * 30) + min(20, bullets * 4) + (20 if p.contact.github else 0)
    if n < 2:
        problems.append("Fewer than 2 projects."); fixes.append("Add 2-3 substantial projects with tech stack and outcomes.")
    if not p.contact.github:
        problems.append("No GitHub link."); fixes.append("Link your GitHub so recruiters can open the code.")
    if n and bullets < 2 * n:
        problems.append("Projects lack detail bullets."); fixes.append("Add 2-3 bullets per project: what, how, result.")
    return _sub("projects", score, f"{n} project(s) with {bullets} bullet(s).", problems, fixes)


def _education(p: ParsedResume) -> SubScore:
    score, problems, fixes = 0.0, [], []
    if "education" in p.sections_found:
        score += 40
    else:
        problems.append("No Education section."); fixes.append("Add an Education section.")
    if p.has_degree:
        score += 30
    else:
        problems.append("Degree not clearly stated."); fixes.append("State degree, branch and institution.")
    if any(e.dates for e in p.education):
        score += 15
    else:
        problems.append("Education dates missing."); fixes.append("Add start and expected graduation year.")
    if any(e.gpa for e in p.education):
        score += 15
    else:
        problems.append("No CGPA/percentage."); fixes.append("Include CGPA if it is strong (many Indian recruiters filter on it).")
    return _sub("education", score, "Education section, degree, dates and grades.", problems, fixes)


def _impact(bullets: list[str]) -> SubScore:
    if not bullets:
        return _sub("impact", 0, "No bullets to evaluate.", ["No bullets found."], ["Add bullets with measurable results."])
    with_metric = sum(1 for b in bullets if METRIC_RE.search(b))
    frac = with_metric / len(bullets)
    problems = [f"Only {with_metric}/{len(bullets)} bullets contain numbers."] if frac < 0.4 else []
    return _sub("impact", frac / 0.5 * 100, "Share of bullets with quantified results (target ~50%).",
                problems, ["Add numbers: latency cut, users served, accuracy, time saved, test coverage."])


def _length(p: ParsedResume, doc: ExtractedDocument) -> SubScore:
    w = p.word_count
    problems, fixes = [], []
    if w < 250:
        score = 40 + w / 250 * 20; problems.append(f"Only {w} words; too thin."); fixes.append("Expand projects and skills (aim 350-700 words).")
    elif w < 350:
        score = 85
    elif w <= 700:
        score = 100
    elif w <= 900:
        score = 80; problems.append(f"{w} words is on the long side."); fixes.append("Cut older or weaker items.")
    else:
        score = 55; problems.append(f"{w} words is too long."); fixes.append("Trim to the most relevant 700 words.")
    return _sub("length", score, f"{w} words over {doc.pages} page(s); students ideally fit one page.", problems, fixes)


def _action_verbs(bullets: list[str]) -> SubScore:
    if not bullets:
        return _sub("action_verbs", 0, "No bullets to evaluate.", ["No bullets found."], ["Start bullets with strong verbs."])
    strong = weak = 0
    for b in bullets:
        first = re.sub(r"[^a-z ]", "", b.lower()).split(" ")[0] if b else ""
        if b.lower().startswith(WEAK_OPENERS):
            weak += 1
        elif first in ACTION_VERBS:
            strong += 1
    frac = strong / len(bullets)
    problems = []
    if weak:
        problems.append(f"{weak} bullet(s) open with weak phrases (e.g. 'worked on').")
    if frac < 0.6:
        problems.append(f"Only {strong}/{len(bullets)} bullets start with a strong action verb.")
    passive = sum(1 for b in bullets if PASSIVE_RE.search(b))
    if passive:
        problems.append(f"{passive} bullet(s) use passive voice.")
    return _sub("action_verbs", frac / 0.7 * 100 - 5 * passive, "Bullets should open with strong, active verbs.",
                problems, ["Rewrite as: Built / Reduced / Automated / Deployed + what + result."])


def _structure(p: ParsedResume) -> SubScore:
    problems, fixes = [], []
    score = 0.0
    c = p.contact
    if c.email and c.phone:
        score += 30
    else:
        problems.append("Email or phone missing."); fixes.append("Put email and phone at the top.")
    if "education" in p.sections_found: score += 20
    if p.experience or p.projects: score += 25
    else: problems.append("No experience/projects section."); fixes.append("Add a Projects or Experience section.")
    if "skills" in p.sections_found: score += 15
    if "summary" in p.sections_found: score += 10
    else: fixes.append("Optional: add a 2-line summary tailored to the role.")
    if not c.name:
        problems.append("Name not detected at the top."); fixes.append("Put your full name on the first line.")
        score -= 5
    return _sub("structure", score, "Standard sections and contact details present.", problems, fixes)


def _consistency(text: str, bullets: list[str], markers: set[str]) -> SubScore:
    problems, fixes = [], []
    score = 100.0
    styles = sum([
        bool(re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?,?\s*\d{4}", text, re.I)),
        bool(re.search(r"\b\d{1,2}/\d{4}\b", text)),
    ])
    if styles > 1:
        score -= 25; problems.append("Mixed date formats (e.g. 'Jun 2024' and '06/2024')."); fixes.append("Use one date format throughout.")
    if len(markers) > 1:
        score -= 15; problems.append("Mixed bullet symbols."); fixes.append("Use a single bullet style.")
    if bullets and any(b[:1].islower() for b in bullets):
        score -= 10; problems.append("Inconsistent bullet capitalisation.")
    ends = {b.rstrip()[-1] == "." for b in bullets if b.strip()}
    if len(ends) > 1:
        score -= 10; problems.append("Some bullets end with periods and others don't."); fixes.append("Pick one style.")
    return _sub("consistency", score, "Uniform dates, bullets and punctuation look professional.", problems, fixes)
