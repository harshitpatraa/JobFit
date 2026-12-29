import { motion } from "framer-motion";
import { RotateCcw } from "lucide-react";
import { useState } from "react";
import AIFeedback from "../components/dashboard/AIFeedback";
import CoverLetter from "../components/dashboard/CoverLetter";
import Interview from "../components/dashboard/Interview";
import Rewrite from "../components/dashboard/Rewrite";
import Dropzone from "../components/dashboard/Dropzone";
import JobMatch from "../components/dashboard/JobMatch";
import Overview from "../components/dashboard/Overview";
import { ErrorNote, Skeleton } from "../components/ui/bits";
import { useResume } from "../lib/ResumeContext";

const TABS = [["overview", "Overview"], ["match", "Job match"], ["ai", "AI feedback"], ["rewrite", "Rewrite"], ["letter", "Cover letter"], ["interview", "Interview prep"]] as const;
type Tab = (typeof TABS)[number][0];

export default function Analyze() {
  const { file, analysis, analyzing, error, run, reset } = useResume();
  const [tab, setTab] = useState<Tab>("overview");

  if (analyzing) {
    return (
      <main className="mx-auto max-w-6xl space-y-5 px-6 py-12" aria-busy="true" aria-live="polite">
        <p className="text-sm text-zinc-400">Reading {file?.name ?? "your resume"}…</p>
        <div className="grid gap-5 lg:grid-cols-[320px_1fr]"><Skeleton className="h-72" /><Skeleton className="h-72" /></div>
        <Skeleton className="h-72" />
      </main>
    );
  }

  if (!analysis) {
    return (
      <main className="mx-auto max-w-2xl px-6 py-20">
        <h1 className="text-3xl font-semibold tracking-tight">Upload your resume</h1>
        <p className="mb-8 mt-2 text-zinc-400">You'll get an ATS score, a ranked list of fixes, and tools to match it to a job.</p>
        {error && <div className="mb-5"><ErrorNote message={error.message} /></div>}
        <Dropzone onFile={(f) => void run(f)} />
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-6xl px-6 py-10">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">{analysis.parsed.contact.name ?? "Your resume"}</h1>
          <p className="mt-1 text-sm text-zinc-500">{analysis.id ? "Saved to your history · " : ""}{analysis.document.filename} · {analysis.document.pages} page{analysis.document.pages === 1 ? "" : "s"} · {analysis.parsed.word_count} words</p>
        </div>
        <button className="btn-ghost" onClick={reset}><RotateCcw size={15} />Analyze another</button>
      </div>

      <div role="tablist" aria-label="Analysis sections" className="mb-8 flex max-w-full overflow-x-auto rounded-xl border border-ink-line bg-ink-card p-1 sm:inline-flex">
        {TABS.map(([id, label]) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
            className={`relative shrink-0 whitespace-nowrap rounded-lg px-4 py-2 text-sm transition ${tab === id ? "text-black" : "text-zinc-400 hover:text-white"}`}>
            {tab === id && <motion.span layoutId="tab-pill" className="absolute inset-0 rounded-lg bg-white" transition={{ type: "spring", stiffness: 500, damping: 40 }} />}
            <span className="relative">{label}</span>
          </button>
        ))}
      </div>

      <div role="tabpanel">
        {tab === "overview" && <Overview data={analysis} />}
        {tab !== "overview" && !file && (
          <div className="card mx-auto max-w-xl space-y-5 p-6">
            <p className="text-sm text-zinc-300">This is a saved analysis. Your original file isn't stored, so upload it again to use this tool.</p>
            <Dropzone onFile={(f) => void run(f)} />
          </div>
        )}
        {file && tab === "match" && <JobMatch />}
        {file && tab === "ai" && <AIFeedback />}
        {file && tab === "rewrite" && <Rewrite />}
        {file && tab === "letter" && <CoverLetter />}
        {file && tab === "interview" && <Interview />}
      </div>
    </main>
  );
}
