import { motion } from "framer-motion";
import { BarChart3, Bot, FileSearch, Grid3x3, ListChecks, ShieldCheck } from "lucide-react";
import { useState } from "react";

const FEATURES = [
  { icon: BarChart3, title: "ATS score with 13 checks", body: "Formatting, keywords, impact, action verbs and more. Each check explains what's wrong and how to fix it." },
  { icon: FileSearch, title: "Job description match", body: "Paste a posting and see which required skills you have, which you lack, and how closely your bullets support each requirement." },
  { icon: Grid3x3, title: "Keyword heatmap", body: "See exactly which terms from the job appear in your resume, which only nearly match, and which are missing." },
  { icon: Bot, title: "AI feedback", body: "Your weakest bullets rewritten using only facts from your resume. Missing numbers are flagged, never invented." },
  { icon: ListChecks, title: "Structured parsing", body: "Contact details, skills, education, experience and projects are pulled out so you can check what a recruiter's system sees." },
  { icon: ShieldCheck, title: "You control your data", body: "Signed out, your file is analysed and discarded. Signed in, only the extracted results are saved to your history, and you can delete them or your whole account at any time." },
];

export function Features() {
  return (
    <section id="features" className="mx-auto max-w-6xl scroll-mt-24 px-6 py-24">
      <h2 className="max-w-xl text-3xl font-semibold tracking-tight sm:text-4xl">Everything a recruiter's software checks, explained</h2>
      <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map(({ icon: Icon, title, body }) => (
          <div key={title} className="card p-6 transition duration-200 hover:border-white/25 hover:bg-white/[0.03]">
            <Icon size={20} className="text-zinc-300" />
            <h3 className="mt-5 font-medium">{title}</h3>
            <p className="mt-2 text-sm leading-relaxed text-zinc-400">{body}</p>
          </div>
        ))}
      </div>
    </section>
  );
}

const STEPS = [
  ["Upload", "PDF, DOCX, TXT or Markdown. Text is extracted, and multi-column PDFs are handled."],
  ["Parse", "Sections, contact details, skills and dated entries are identified."],
  ["Score", "Thirteen weighted checks produce your ATS score and a ranked fix list."],
  ["Match", "Compare against a job description for skill gaps and keyword coverage."],
  ["Improve", "Get an AI review and rewritten bullets."],
];

export function Workflow() {
  return (
    <section id="how" className="mx-auto max-w-6xl scroll-mt-24 px-6 py-24">
      <h2 className="max-w-xl text-3xl font-semibold tracking-tight sm:text-4xl">From file to fix list in one pass</h2>
      <ol className="relative mt-12 space-y-0 border-l border-ink-line pl-8">
        {STEPS.map(([t, b], i) => (
          <motion.li key={t} className="relative pb-10 last:pb-0" initial={{ opacity: 0.2 }} whileInView={{ opacity: 1 }} viewport={{ once: true, margin: "-20% 0px" }}>
            <span className="absolute -left-[41px] grid h-5 w-5 place-items-center rounded-full border border-white/40 bg-black text-[10px]">{i + 1}</span>
            <h3 className="font-medium">{t}</h3>
            <p className="mt-1 max-w-lg text-sm text-zinc-400">{b}</p>
          </motion.li>
        ))}
      </ol>
    </section>
  );
}

const STACK = ["React", "TypeScript", "Vite", "Tailwind CSS", "Framer Motion", "Recharts", "FastAPI", "Pydantic", "pdfplumber", "PyMuPDF", "scikit-learn", "RapidFuzz", "sentence-transformers", "Gemini"];

export function Stack() {
  return (
    <section className="mx-auto max-w-6xl px-6 py-16">
      <p className="mb-5 text-sm text-zinc-500">Built with</p>
      <div className="flex flex-wrap gap-2">{STACK.map((s) => <span key={s} className="chip">{s}</span>)}</div>
    </section>
  );
}

const FAQ = [
  ["Is my resume stored?", "The original file never is. If you're signed out, nothing is kept. If you're signed in, the extracted results (which include text from your resume) are saved to your history so you can track progress, and you can delete them or your account whenever you like. AI features send your resume text to Google's Gemini API. Google's terms for free-tier keys may allow it to use prompts to improve its products, so check them (or use a paid key) if that matters to you."],
  ["Does a high ATS score guarantee interviews?", "No. Real applicant tracking systems vary, so this score is a reliable checklist of common problems, not a prediction of any one system's ranking."],
  ["Will it invent achievements for me?", "No. Rewrites only use facts already in your resume, and places where a number would help are marked [add metric] for you to fill in truthfully."],
  ["My PDF says it looks scanned.", "The file has little selectable text. Export a text-based PDF from your editor. OCR for scanned files is planned."],
  ["Which files work?", "PDF, DOCX, TXT and Markdown up to 5 MB."],
];

export function Faq() {
  const [open, setOpen] = useState<number | null>(0);
  return (
    <section id="faq" className="mx-auto max-w-3xl scroll-mt-24 px-6 py-24">
      <h2 className="text-3xl font-semibold tracking-tight sm:text-4xl">Questions</h2>
      <div className="mt-10 divide-y divide-ink-line border-y border-ink-line">
        {FAQ.map(([q, a], i) => (
          <div key={q}>
            <button type="button" aria-expanded={open === i} onClick={() => setOpen(open === i ? null : i)} className="flex w-full items-center justify-between gap-4 py-5 text-left font-medium">
              {q}<span className="text-zinc-500">{open === i ? "−" : "+"}</span>
            </button>
            {open === i && <p className="pb-5 text-sm leading-relaxed text-zinc-400">{a}</p>}
          </div>
        ))}
      </div>
    </section>
  );
}
