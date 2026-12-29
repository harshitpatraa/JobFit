"""Resume <-> job description matching."""
import re

from rapidfuzz import fuzz, process

from app.embeddings.embedder import Embedder, to_percent
from app.nlp.jd_parser import TOKEN_RE, parse_job_description, stem
from app.nlp.skills_data import CATEGORY_OF
from app.schemas.match import (
    ComponentScores, ExperienceGap, KeywordHeat, MatchResult, RequirementCoverage, SkillGap,
)
from app.schemas.resume import ParsedResume

W_SKILLS, W_KEYWORDS, W_SEMANTIC, W_EXPERIENCE = 0.40, 0.20, 0.25, 0.15


def match_resume(parsed: ParsedResume, resume_text: str, jd_text: str, embedder: Embedder) -> MatchResult:
    jd = parse_job_description(jd_text)
    resume_skills = {s for v in parsed.skills.values() for s in v}
    resume_lower = {s.lower() for s in resume_skills}
    if "dsa" in resume_lower:  # DSA is shorthand for both
        resume_lower |= {"data structures", "algorithms"}

    # --- skills -----------------------------------------------------------
    req_hit = [s for s in jd.required_skills if s.lower() in resume_lower]
    pref_hit = [s for s in jd.preferred_skills if s.lower() in resume_lower]
    miss_req = [s for s in jd.required_skills if s.lower() not in resume_lower]
    miss_pref = [s for s in jd.preferred_skills if s.lower() not in resume_lower]
    jd_all = {s.lower() for s in (*jd.required_skills, *jd.preferred_skills)}
    extra = sorted(s for s in resume_skills if s.lower() not in jd_all
                   and CATEGORY_OF.get(s) not in ("soft_skills",))

    skill_score: float | None = None
    parts, wts = [], []
    if jd.required_skills:
        parts.append(len(req_hit) / len(jd.required_skills)); wts.append(0.7 if jd.preferred_skills else 1.0)
    if jd.preferred_skills:
        parts.append(len(pref_hit) / len(jd.preferred_skills)); wts.append(0.3 if jd.required_skills else 1.0)
    if parts:
        skill_score = sum(p * w for p, w in zip(parts, wts)) / sum(wts) * 100

    # --- keywords ---------------------------------------------------------
    resume_tokens = [stem(t) for t in TOKEN_RE.findall(resume_text.lower())]
    token_counts: dict[str, int] = {}
    for t in resume_tokens:
        token_counts[t] = token_counts.get(t, 0) + 1
    vocab = list(token_counts)
    jd_lower = jd_text.lower()
    heat: list[KeywordHeat] = []
    for kw in jd.keywords:
        jd_count = len(re.findall(rf"\b{re.escape(kw)}", jd_lower))
        if stem(kw) in token_counts:
            status, rc = "present", token_counts[stem(kw)]
        elif vocab and process.extractOne(stem(kw), vocab, scorer=fuzz.ratio, score_cutoff=85):
            status, rc = "partial", 1
        else:
            status, rc = "missing", 0
        heat.append(KeywordHeat(keyword=kw, jd_count=jd_count, resume_count=rc, status=status))
    keyword_score = (
        sum(1.0 if h.status == "present" else 0.5 if h.status == "partial" else 0 for h in heat) / len(heat) * 100
        if heat else None
    )
    missing_kw = [h.keyword for h in heat if h.status == "missing"]

    # --- semantic ---------------------------------------------------------
    doc_sim = float(embedder.similarity([resume_text], [jd_text])[0, 0])
    coverage = _requirement_coverage(jd.requirement_lines, resume_text, embedder)
    doc_pct = to_percent(doc_sim, embedder)
    # Whole-document cosine is noisy for long texts; per-requirement best matches are more telling.
    semantic_pct = 0.4 * doc_pct + 0.6 * (sum(c.similarity for c in coverage) / len(coverage)) if coverage else doc_pct

    # --- experience -------------------------------------------------------
    resume_years = round(parsed.total_experience_months / 12, 1)
    exp_gap = _experience_gap(jd.required_years, resume_years, bool(parsed.projects))
    # Projects earn partial credit (0.25 yr each, max 4) so students are not zeroed out.
    effective_years = resume_years + 0.25 * min(len(parsed.projects), 4)
    exp_score = None if jd.required_years is None else min(1.0, effective_years / jd.required_years) * 100

    # --- overall ----------------------------------------------------------
    comps = [(skill_score, W_SKILLS), (keyword_score, W_KEYWORDS), (semantic_pct, W_SEMANTIC), (exp_score, W_EXPERIENCE)]
    avail = [(s, w) for s, w in comps if s is not None]
    overall = round(sum(s * w for s, w in avail) / sum(w for _, w in avail))
    verdict = "Strong match" if overall >= 75 else "Moderate match" if overall >= 55 else "Weak match" if overall >= 35 else "Poor match"

    gaps = lambda skills, imp: [SkillGap(skill=s, category=CATEGORY_OF.get(s, "other"), importance=imp) for s in skills]
    return MatchResult(
        match_percent=max(0, min(100, overall)), verdict=verdict,
        semantic_similarity=round(doc_sim, 4), embedding_backend=embedder.name,
        components=ComponentScores(
            skills=_r(skill_score), keywords=_r(keyword_score), semantic=round(semantic_pct, 1), experience=_r(exp_score)),
        matching_skills=sorted({*req_hit, *pref_hit}),
        missing_required=gaps(miss_req, "required"), missing_preferred=gaps(miss_pref, "preferred"),
        extra_skills=extra, missing_keywords=missing_kw, recommended_keywords=(miss_req + missing_kw)[:10],
        keyword_heatmap=heat, requirement_coverage=coverage, experience_gap=exp_gap,
        suggestions=_suggestions(miss_req, miss_pref, missing_kw, coverage, exp_gap), job=jd,
    )


def _r(x: float | None) -> float | None:
    return None if x is None else round(x, 1)


def _requirement_coverage(req_lines: list[str], resume_text: str, embedder: Embedder) -> list[RequirementCoverage]:
    units = [l.lstrip("• ").strip() for l in resume_text.split("\n") if len(l.split()) >= 4]
    if not req_lines or not units:
        return []
    sims = embedder.similarity(req_lines, units)
    out = []
    for i, req in enumerate(req_lines):
        j = int(sims[i].argmax())
        pct = to_percent(float(sims[i, j]), embedder)
        out.append(RequirementCoverage(
            requirement=req, best_match=units[j], similarity=round(pct, 1),
            status="strong" if pct >= 60 else "partial" if pct >= 30 else "missing"))
    return out


def _experience_gap(required: float | None, have: float, has_projects: bool) -> ExperienceGap:
    if required is None:
        return ExperienceGap(required_years=None, resume_years=have, gap_years=0, note="No explicit experience requirement found.")
    gap = round(max(0.0, required - have), 1)
    if gap == 0:
        note = "Meets the experience requirement."
    elif has_projects:
        note = f"{gap} year(s) short on formal experience; strong projects and internships can partly offset this."
    else:
        note = f"{gap} year(s) short on formal experience."
    return ExperienceGap(required_years=required, resume_years=have, gap_years=gap, note=note)


def _suggestions(miss_req: list[str], miss_pref: list[str], miss_kw: list[str],
                 cov: list[RequirementCoverage], exp: ExperienceGap) -> list[str]:
    tips = []
    if miss_req:
        tips.append(f"Required skills not found: {', '.join(miss_req[:6])}. If you genuinely have them, add them to Skills and to a project/experience bullet; if not, they are your learning priorities.")
    if miss_pref:
        tips.append(f"Nice-to-have skills missing: {', '.join(miss_pref[:5])}.")
    if miss_kw:
        tips.append(f"Job-specific terms absent from your resume: {', '.join(miss_kw[:6])}. Mirror this wording where it is accurate.")
    weak = [c.requirement for c in cov if c.status == "missing"][:2]
    if weak:
        tips.append("No resume content closely supports: " + " | ".join(w[:90] for w in weak))
    if exp.gap_years > 0:
        tips.append(exp.note)
    return tips
