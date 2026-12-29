import { useMutation } from "@tanstack/react-query";
import { Loader2, Sparkles } from "lucide-react";
import { ReactNode } from "react";
import { aiFeedback, toApiError } from "../../lib/api";
import { useResume } from "../../lib/ResumeContext";
import type { AIFeedback as FB, BulletFix } from "../../lib/types";
import { ErrorNote, SectionTitle } from "../ui/bits";

const List = ({ title, items }: { title: string; items: string[] }) =>
  items.length ? (
    <div className="card p-5"><SectionTitle>{title}</SectionTitle>
      <ul className="list-disc space-y-2 pl-4 text-sm text-zinc-300">{items.map((i) => <li key={i}>{i}</li>)}</ul></div>
  ) : null;

const Fixes = ({ title, items }: { title: string; items: BulletFix[] }) =>
  items.length ? (
    <div className="card p-5"><SectionTitle>{title}</SectionTitle>
      <div className="space-y-4">{items.map((b) => (
        <div key={b.original} className="space-y-2 text-sm">
          <p className="text-zinc-500 line-through decoration-zinc-700">{b.original}</p>
          <p className="rounded-lg border border-white/20 bg-white/[0.04] px-3 py-2 text-zinc-100">{b.improved}</p>
          <p className="text-xs text-zinc-500">{b.reason}</p>
        </div>))}
      </div>
    </div>
  ) : null;

function Chips({ title, items }: { title: string; items: ReactNode[] }) {
  return items.length ? <div className="card p-5"><SectionTitle>{title}</SectionTitle><div className="flex flex-wrap gap-1.5">{items}</div></div> : null;
}

function View({ f }: { f: FB }) {
  return (
    <div className="space-y-5">
      <div className="card g-border p-6"><p className="text-lg leading-relaxed text-zinc-100">{f.summary}</p></div>
      <div className="grid gap-5 lg:grid-cols-2"><List title="Strengths" items={f.strengths} /><List title="Weaknesses" items={f.weaknesses} /></div>
      <Fixes title="Weak bullets, rewritten" items={f.weak_bullets} />
      <Fixes title="Passive voice" items={f.passive_voice} />
      {f.grammar_issues.length > 0 && (
        <div className="card p-5"><SectionTitle>Grammar</SectionTitle>
          <div className="space-y-3 text-sm">{f.grammar_issues.map((g) => (
            <div key={g.text}><p className="text-zinc-300">"{g.text}"</p><p className="text-xs text-zinc-500">{g.issue}. Try: {g.fix}</p></div>))}</div></div>
      )}
      <div className="grid gap-5 lg:grid-cols-2">
        <Chips title="Missing skills" items={f.missing_skills.map((s) => <span key={s} className="chip border-dashed">{s}</span>)} />
        <Chips title="Missing keywords" items={f.missing_keywords.map((s) => <span key={s} className="chip border-dashed">{s}</span>)} />
      </div>
      {f.better_action_verbs.length > 0 && (
        <div className="card p-5"><SectionTitle>Stronger verbs</SectionTitle>
          <div className="flex flex-wrap gap-2">{f.better_action_verbs.map((v) => (
            <span key={v.weak} className="chip"><span className="text-zinc-500 line-through">{v.weak}</span><span className="mx-1.5 text-zinc-600">to</span><span className="text-white">{v.strong}</span></span>))}</div></div>
      )}
      <div className="grid gap-5 lg:grid-cols-2"><List title="Formatting" items={f.formatting_suggestions} /><List title="Industry recommendations" items={f.industry_recommendations} /></div>
    </div>
  );
}

export default function AIFeedback() {
  const { file, feedback, setFeedback } = useResume();
  const mut = useMutation({ mutationFn: () => aiFeedback(file as File), onSuccess: setFeedback });
  const err = mut.isError ? toApiError(mut.error) : null;

  return (
    <div className="space-y-5">
      {!feedback && (
        <div className="card g-border flex flex-col items-start gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">
          <div><h3 className="font-medium">Get AI feedback</h3>
            <p className="mt-1 max-w-xl text-sm text-zinc-400">A written review of your resume, with your weakest bullets rewritten. It only uses facts already on your resume and marks missing numbers as [add metric].</p></div>
          <button className="btn-primary shrink-0" disabled={mut.isPending || !file} onClick={() => mut.mutate()}>
            {mut.isPending ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}{mut.isPending ? "Reading your resume" : "Generate feedback"}
          </button>
        </div>
      )}
      {err && <ErrorNote message={err.message} />}
      {feedback && <View f={feedback} />}
    </div>
  );
}
