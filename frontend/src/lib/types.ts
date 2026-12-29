// Mirrors backend Pydantic schemas (app/schemas/*.py)
export interface Contact { name: string | null; email: string | null; phone: string | null; github: string | null; linkedin: string | null; portfolio: string | null }
export interface Entry { header: string; dates: string; months: number; gpa: string | null; bullets: string[] }
export interface ParsedResume {
  contact: Contact; summary: string | null; skills: Record<string, string[]>;
  education: Entry[]; experience: Entry[]; projects: Entry[];
  certifications: string[]; achievements: string[]; leadership: string[];
  sections_found: string[]; total_experience_months: number; all_bullets: string[];
  has_degree: boolean; word_count: number;
}
export type Priority = "high" | "medium" | "low";
export interface SubScore { name: string; score: number; weight: number; priority: Priority; explanation: string; problems: string[]; fixes: string[] }
export interface ATSReport { overall: number; grade: string; subscores: SubScore[]; top_priorities: string[] }
export interface DocumentMeta { filename: string; source_type: string; pages: number; has_tables: boolean; is_scanned: boolean; warnings: string[] }
export interface AnalysisResponse { id?: number | null; document: DocumentMeta; parsed: ParsedResume; ats: ATSReport }

export interface SkillGap { skill: string; category: string; importance: "required" | "preferred" }
export interface KeywordHeat { keyword: string; jd_count: number; resume_count: number; status: "present" | "partial" | "missing" }
export interface RequirementCoverage { requirement: string; best_match: string; similarity: number; status: "strong" | "partial" | "missing" }
export interface MatchResult {
  match_percent: number; verdict: string; semantic_similarity: number; embedding_backend: string;
  components: { skills: number | null; keywords: number | null; semantic: number; experience: number | null };
  matching_skills: string[]; missing_required: SkillGap[]; missing_preferred: SkillGap[]; extra_skills: string[];
  missing_keywords: string[]; recommended_keywords: string[]; keyword_heatmap: KeywordHeat[];
  requirement_coverage: RequirementCoverage[];
  experience_gap: { required_years: number | null; resume_years: number; gap_years: number; note: string };
  suggestions: string[]; job: { title: string | null; required_years: number | null };
}

export interface BulletFix { original: string; improved: string; reason: string }
export interface AIFeedback {
  summary: string; strengths: string[]; weaknesses: string[]; missing_skills: string[]; missing_keywords: string[];
  grammar_issues: { text: string; issue: string; fix: string }[]; passive_voice: BulletFix[]; weak_bullets: BulletFix[];
  better_action_verbs: { weak: string; strong: string }[]; formatting_suggestions: string[]; industry_recommendations: string[];
}

export interface RewriteResult { target_role: string; resume_markdown: string; changes: string[]; placeholders_to_fill: string[] }
export interface InterviewQuestion { category: string; difficulty: string; question: string; why_asked: string; answer_outline: string; follow_up: string | null }
export interface InterviewSet { questions: InterviewQuestion[] }

// Values must match the backend enums exactly (FastAPI parses form enums by value).
export const TARGET_ROLES = ["Software Engineer", "Backend Developer", "Frontend Developer", "Full Stack Developer", "AI Engineer", "ML Engineer", "Data Scientist", "Python Developer", "DevOps Engineer", "Cloud Engineer", "Cybersecurity", "Internship", "Startup", "FAANG"] as const;
export const COVER_STYLES = ["professional", "startup", "corporate", "internship", "research", "faang"] as const;
export const QUESTION_CATEGORIES = ["HR", "Behavioral", "Technical", "Resume-based", "Python", "FastAPI", "SQL", "NLP", "Machine Learning", "AI", "Coding"] as const;
export const DIFFICULTIES = ["easy", "medium", "hard"] as const;

export interface User { id: number; email: string; name: string | null; is_verified: boolean; created_at: string }
export interface HistoryItem { id: number; filename: string; candidate_name: string | null; overall: number; grade: string; created_at: string; match_count: number }
export interface SavedAnalysis extends AnalysisResponse { created_at: string; matches: { id: number; job_title: string | null; match_percent: number; created_at: string }[] }
export interface Comparison { base_id: number; other_id: number; overall_before: number; overall_after: number; overall_change: number; subscores: { name: string; before: number; after: number; change: number }[] }
