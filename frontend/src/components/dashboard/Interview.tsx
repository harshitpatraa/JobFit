import { useMutation } from "@tanstack/react-query";
import { ChevronDown, Loader2, MessagesSquare } from "lucide-react";
import { useState } from "react";
import { interviewQuestions, toApiError } from "../../lib/api";
import { useCached, useResume } from "../../lib/ResumeContext";
import { DIFFICULTIES, InterviewQuestion, InterviewSet, QUESTION_CATEGORIES } from "../../lib/types";
import { ErrorNote } from "../ui/bits";
import { Choice, Field } from "./shared";

function Q({ q }: { q: InterviewQuestion }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="border-b border-ink-line last:border-0">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)} className="flex w-full items-start gap-3 py-4 text-left">
        <span className="chip mt-0.5 shrink-0">{q.category}</span>
        <span className="flex-1 text-sm text-zinc-100">{q.question}</span>
        <ChevronDown size={16} className={`mt-1 shrink-0 text-zinc-500 transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div className="space-y-3 pb-5 pl-1 text-sm">
          <div><p className="text-xs text-zinc-500">Why it's asked</p><p className="mt-0.5 text-zinc-300">{q.why_asked}</p></div>
          <div><p className="text-xs text-zinc-500">How to answer</p><p className="mt-0.5 whitespace-pre-wrap text-zinc-300">{q.answer_outline}</p></div>
          {q.follow_up && <div><p className="text-xs text-zinc-500">Likely follow-up</p><p className="mt-0.5 text-zinc-300">{q.follow_up}</p></div>}
        </div>
      )}
    </div>
  );
}

export default function Interview() {
  const { file } = useResume();
  const [result, setResult] = useCached<InterviewSet>("interview");
  const [cats, setCats] = useState<string[]>(["Resume-based", "Technical"]);
  const [difficulty, setDifficulty] = useState<(typeof DIFFICULTIES)[number]>("medium");
  const [count, setCount] = useState(8);
  const mut = useMutation({ mutationFn: () => interviewQuestions(file as File, cats, difficulty, count), onSuccess: setResult });
  const err = mut.isError ? toApiError(mut.error) : null;
  const toggle = (c: string) => setCats((cur) => (cur.includes(c) ? cur.filter((x) => x !== c) : [...cur, c]));

  return (
    <div className="space-y-5">
      <div className="card space-y-5 p-5">
        <Field label="Question types">
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Question types">
            {QUESTION_CATEGORIES.map((c) => (
              <button key={c} type="button" aria-pressed={cats.includes(c)} onClick={() => toggle(c)}
                className={`rounded-full border px-3 py-1.5 text-sm transition ${cats.includes(c) ? "border-white bg-white text-black" : "border-ink-line text-zinc-400 hover:border-white/30 hover:text-white"}`}>{c}</button>
            ))}
          </div>
        </Field>
        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="Difficulty"><Choice label="Difficulty" options={DIFFICULTIES} value={difficulty} onChange={setDifficulty} /></Field>
          <Field label={`Number of questions: ${count}`} htmlFor="iq-count">
            <input id="iq-count" type="range" min={3} max={20} value={count} onChange={(e) => setCount(Number(e.target.value))} className="w-full accent-white" />
          </Field>
        </div>
        <div className="flex justify-end">
          <button className="btn-primary" disabled={mut.isPending || !file || cats.length === 0} onClick={() => mut.mutate()}>
            {mut.isPending ? <Loader2 size={16} className="animate-spin" /> : <MessagesSquare size={16} />}{mut.isPending ? "Preparing questions" : "Generate questions"}
          </button>
        </div>
      </div>
      {err && <ErrorNote message={err.message} />}
      {result && <div className="card px-5">{result.questions.map((q) => <Q key={q.question} q={q} />)}</div>}
    </div>
  );
}
