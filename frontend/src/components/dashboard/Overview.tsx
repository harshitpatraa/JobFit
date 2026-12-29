import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, ChevronDown } from "lucide-react";
import { useState } from "react";
import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip } from "recharts";
import type { AnalysisResponse, SubScore } from "../../lib/types";
import Gauge from "../ui/Gauge";
import { Bar, PriorityChip, SectionTitle } from "../ui/bits";

const SHORT: Record<string, string> = { "Action Verbs": "Verbs", Consistency: "Consist.", Readability: "Readable", Experience: "Exp." };
const CAT_LABEL: Record<string, string> = {
  programming_languages: "Languages", frameworks: "Frameworks", databases: "Databases", cloud_devops: "Cloud & DevOps",
  ai_ml: "AI & ML", tools: "Tools", cs_fundamentals: "CS fundamentals", soft_skills: "Soft skills",
};

function SubRow({ s }: { s: SubScore }) {
  const [open, setOpen] = useState(false);
  const detail = s.problems.length > 0 || s.fixes.length > 0;
  return (
    <div className="border-b border-ink-line last:border-0">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex w-full items-center gap-4 py-3.5 text-left">
        <span className="w-28 shrink-0 text-sm text-zinc-200 sm:w-36">{s.name}</span>
        <Bar value={s.score} className="flex-1" />
        <span className="w-9 text-right text-sm tabular-nums text-zinc-300">{s.score}</span>
        <span className="hidden w-16 sm:block"><PriorityChip p={s.priority} /></span>
        <ChevronDown size={16} className={`shrink-0 text-zinc-500 transition ${open ? "rotate-180" : ""}`} />
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: "auto", opacity: 1 }} exit={{ height: 0, opacity: 0 }} className="overflow-hidden">
            <div className="space-y-3 pb-4 pl-1 text-sm text-zinc-400">
              <p>{s.explanation} <span className="text-zinc-600">Weight {Math.round(s.weight * 100)}%.</span></p>
              {detail ? (
                <div className="grid gap-3 sm:grid-cols-2">
                  <div><p className="mb-1 text-xs text-zinc-500">What's holding it back</p><ul className="list-disc space-y-1 pl-4 text-zinc-300">{s.problems.map((p) => <li key={p}>{p}</li>)}</ul></div>
                  <div><p className="mb-1 text-xs text-zinc-500">How to fix it</p><ul className="list-disc space-y-1 pl-4 text-zinc-300">{s.fixes.map((p) => <li key={p}>{p}</li>)}</ul></div>
                </div>
              ) : <p className="text-zinc-500">Nothing to fix here.</p>}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export default function Overview({ data }: { data: AnalysisResponse }) {
  const { ats, parsed, document: doc } = data;
  const radar = ats.subscores.map((s) => ({ axis: SHORT[s.name] ?? s.name, score: s.score }));
  const ordered = [...ats.subscores].sort((a, b) => a.score - b.score);
  const skillEntries = Object.entries(parsed.skills);

  return (
    <div className="space-y-5">
      {doc.warnings.length > 0 && (
        <div className="card flex gap-3 p-4 text-sm text-zinc-300">
          <AlertTriangle size={18} className="mt-0.5 shrink-0 text-zinc-400" />
          <ul className="space-y-1">{doc.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
        <div className="card g-border flex flex-col items-center gap-3 p-6">
          <Gauge value={ats.overall} size={210} caption="ATS score" sublabel={ats.grade} />
          <p className="text-center text-sm text-zinc-400">ATS score across {ats.subscores.length} weighted checks</p>
        </div>
        <div className="card p-5">
          <SectionTitle hint="Fix these first">Top priorities</SectionTitle>
          {ats.top_priorities.length ? (
            <ol className="space-y-3">
              {ats.top_priorities.map((t, i) => (
                <li key={t} className="flex gap-3 text-sm text-zinc-300">
                  <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full border border-white/30 text-xs">{i + 1}</span>{t}
                </li>
              ))}
            </ol>
          ) : <p className="text-sm text-zinc-400">No major issues found. This resume is in good shape.</p>}
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card p-5">
          <SectionTitle>Score profile</SectionTitle>
          <div className="h-72" role="img" aria-label="Radar chart of the 13 ATS subscores">
            <ResponsiveContainer>
              <RadarChart data={radar} outerRadius="72%">
                <PolarGrid stroke="#262626" />
                <PolarAngleAxis dataKey="axis" tick={{ fill: "#8a8a8a", fontSize: 11 }} />
                <Tooltip contentStyle={{ background: "#0d0d0d", border: "1px solid #262626", borderRadius: 12, color: "#fff", fontSize: 12 }} />
                <Radar dataKey="score" stroke="#fff" strokeWidth={1.5} fill="#fff" fillOpacity={0.14} isAnimationActive />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card p-5">
          <SectionTitle hint={`${skillEntries.reduce((n, [, v]) => n + v.length, 0)} detected`}>Skills found</SectionTitle>
          {skillEntries.length ? (
            <div className="space-y-3">
              {skillEntries.map(([cat, list]) => (
                <div key={cat}>
                  <p className="mb-1.5 text-xs text-zinc-500">{CAT_LABEL[cat] ?? cat}</p>
                  <div className="flex flex-wrap gap-1.5">{list.map((s) => <span key={s} className="chip">{s}</span>)}</div>
                </div>
              ))}
            </div>
          ) : <p className="text-sm text-zinc-400">No known skills were detected. Add a Skills section with the exact tool names.</p>}
        </div>
      </div>

      <div className="card px-5 py-2">
        <div className="py-3"><SectionTitle hint="Select a row for details">All checks, weakest first</SectionTitle></div>
        {ordered.map((s) => <SubRow key={s.name} s={s} />)}
      </div>

      <div className="card grid gap-4 p-5 text-sm sm:grid-cols-4">
        {[["Name", parsed.contact.name], ["Email", parsed.contact.email], ["Phone", parsed.contact.phone], ["GitHub", parsed.contact.github]].map(([k, v]) => (
          <div key={k as string}><p className="text-xs text-zinc-500">{k}</p><p className="mt-0.5 truncate text-zinc-200">{v ?? "Not found"}</p></div>
        ))}
        <div className="sm:col-span-4"><p className="text-xs text-zinc-500">Sections detected</p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">{parsed.sections_found.map((s) => <span key={s} className="chip capitalize">{s}</span>)}</div></div>
      </div>
    </div>
  );
}
