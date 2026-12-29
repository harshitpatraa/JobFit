import { useMutation } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";
import { matchResume, toApiError } from "../../lib/api";
import { useResume } from "../../lib/ResumeContext";
import type { MatchResult } from "../../lib/types";
import Gauge from "../ui/Gauge";
import { Bar, ErrorNote, SectionTitle } from "../ui/bits";

const HEAT: Record<string, string> = {
  present: "border-white bg-white text-black",
  partial: "border-white/50 bg-white/15 text-white",
  missing: "border-dashed border-zinc-700 text-zinc-500",
};

function Results({ m }: { m: MatchResult }) {
  const comps: [string, number | null][] = [["Skills", m.components.skills], ["Keywords", m.components.keywords], ["Semantic fit", m.components.semantic], ["Experience", m.components.experience]];
  return (
    <div className="space-y-5">
      <div className="grid gap-5 lg:grid-cols-[320px_1fr]">
        <div className="card g-border flex flex-col items-center gap-3 p-6">
          <Gauge value={m.match_percent} size={210} caption="Match" sublabel={m.verdict} />
        </div>
        <div className="card space-y-4 p-5">
          <SectionTitle>How the match was scored</SectionTitle>
          {comps.map(([k, v]) => (
            <div key={k} className="flex items-center gap-4 text-sm">
              <span className="w-28 text-zinc-300">{k}</span>
              {v === null ? <span className="text-zinc-600">Not specified in the job description</span> : <><Bar value={v} className="flex-1" /><span className="w-10 text-right tabular-nums text-zinc-300">{Math.round(v)}</span></>}
            </div>
          ))}
          <p className="text-xs text-zinc-600">Semantic engine: {m.embedding_backend === "minilm" ? "MiniLM embeddings" : "TF-IDF similarity (install the ML extras for MiniLM)"}.</p>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card p-5">
          <SectionTitle hint={`${m.matching_skills.length} matched`}>Skills you already have</SectionTitle>
          <div className="flex flex-wrap gap-1.5">{m.matching_skills.length ? m.matching_skills.map((s) => <span key={s} className="chip border-white/30 text-white">{s}</span>) : <p className="text-sm text-zinc-400">None of the job's skills were found.</p>}</div>
        </div>
        <div className="card p-5">
          <SectionTitle hint={`${m.missing_required.length} required, ${m.missing_preferred.length} nice-to-have`}>Skill gap</SectionTitle>
          <div className="flex flex-wrap gap-1.5">
            {m.missing_required.map((g) => <span key={g.skill} className="chip border-white/60 text-white" title="Required">{g.skill}</span>)}
            {m.missing_preferred.map((g) => <span key={g.skill} className="chip border-dashed text-zinc-400" title="Nice to have">{g.skill}</span>)}
            {!m.missing_required.length && !m.missing_preferred.length && <p className="text-sm text-zinc-400">No gaps detected.</p>}
          </div>
          <p className="mt-3 text-xs text-zinc-600">Solid outline: required. Dashed: nice to have.</p>
        </div>
      </div>

      <div className="card p-5">
        <SectionTitle hint="Terms from the job description">Keyword heatmap</SectionTitle>
        <div className="flex flex-wrap gap-2">
          {m.keyword_heatmap.map((k) => (
            <span key={k.keyword} className={`rounded-lg border px-2.5 py-1.5 text-sm ${HEAT[k.status]}`} title={`${k.status}: ${k.jd_count}× in job, ${k.resume_count}× in resume`}>{k.keyword}</span>
          ))}
        </div>
        <p className="mt-3 text-xs text-zinc-600">Filled: present. Light: close variant. Dashed: missing.</p>
      </div>

      {m.requirement_coverage.length > 0 && (
        <div className="card px-5 py-2">
          <div className="py-3"><SectionTitle hint="Best-matching line from your resume">Requirement coverage</SectionTitle></div>
          {m.requirement_coverage.map((c) => (
            <div key={c.requirement} className="border-b border-ink-line py-3 last:border-0">
              <div className="flex items-center gap-3"><p className="flex-1 text-sm text-zinc-200">{c.requirement}</p><span className="w-24 text-right text-xs capitalize text-zinc-500">{c.status}</span></div>
              <Bar value={c.similarity} className="mt-2" />
              {c.status !== "missing" && <p className="mt-2 truncate text-xs text-zinc-500">Closest: {c.best_match}</p>}
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card p-5"><SectionTitle>Experience gap</SectionTitle>
          <p className="text-sm text-zinc-300">{m.experience_gap.note}</p>
          {m.experience_gap.required_years !== null && <p className="mt-2 text-xs text-zinc-500">Required {m.experience_gap.required_years} yr, formal experience on resume {m.experience_gap.resume_years} yr.</p>}
        </div>
        <div className="card p-5"><SectionTitle>What to do next</SectionTitle>
          {m.suggestions.length ? <ul className="list-disc space-y-2 pl-4 text-sm text-zinc-300">{m.suggestions.map((s) => <li key={s}>{s}</li>)}</ul> : <p className="text-sm text-zinc-400">Nothing to add. This resume covers the posting well.</p>}
        </div>
      </div>
    </div>
  );
}

export default function JobMatch() {
  const { file, match, setMatch, jd, setJd, analysis } = useResume();
  const mut = useMutation({ mutationFn: () => matchResume(file as File, jd, analysis?.id), onSuccess: setMatch });
  const tooShort = jd.trim().length < 50;

  return (
    <div className="space-y-5">
      <div className="card p-5">
        <label htmlFor="jd" className="mb-2 block text-sm font-medium">Paste the job description</label>
        <textarea id="jd" value={jd} onChange={(e) => setJd(e.target.value)} rows={8} placeholder="Include the requirements and nice-to-have sections for the best results."
          className="w-full resize-y rounded-xl border border-ink-line bg-black px-4 py-3 text-sm text-zinc-200 placeholder:text-zinc-600 focus:border-white/40" />
        <div className="mt-3 flex items-center justify-between gap-3">
          <span className="text-xs text-zinc-500">{tooShort ? "At least 50 characters" : `${jd.length} characters`}</span>
          <button className="btn-primary" disabled={tooShort || mut.isPending || !file} onClick={() => mut.mutate()}>
            {mut.isPending && <Loader2 size={16} className="animate-spin" />}Match my resume
          </button>
        </div>
      </div>
      {mut.isError && <ErrorNote message={toApiError(mut.error).message} />}
      {match && <Results m={match} />}
    </div>
  );
}
