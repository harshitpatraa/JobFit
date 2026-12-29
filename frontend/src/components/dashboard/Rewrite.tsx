import { useMutation } from "@tanstack/react-query";
import { Loader2, Wand2 } from "lucide-react";
import { useState } from "react";
import { rewriteResume, toApiError } from "../../lib/api";
import { useCached, useResume } from "../../lib/ResumeContext";
import { RewriteResult, TARGET_ROLES } from "../../lib/types";
import { ErrorNote, SectionTitle } from "../ui/bits";
import { Choice, CopyDownload, Field, inputCls } from "./shared";

export default function Rewrite() {
  const { file, jd, setJd } = useResume();
  const [result, setResult] = useCached<RewriteResult>("rewrite");
  const [role, setRole] = useState<(typeof TARGET_ROLES)[number]>("Backend Developer");
  const mut = useMutation({ mutationFn: () => rewriteResume(file as File, role, jd), onSuccess: setResult });
  const err = mut.isError ? toApiError(mut.error) : null;

  return (
    <div className="space-y-5">
      <div className="card space-y-5 p-5">
        <Field label="Target role"><Choice label="Target role" options={TARGET_ROLES} value={role} onChange={setRole} /></Field>
        <Field label="Job description (optional)" htmlFor="rw-jd">
          <textarea id="rw-jd" rows={5} value={jd} onChange={(e) => setJd(e.target.value)} className={`${inputCls} resize-y`} placeholder="Paste a posting to tailor the wording to it. Shared with the Job match tab." />
        </Field>
        <div className="flex items-center justify-between gap-3">
          <p className="text-xs text-zinc-500">Only facts already on your resume are used. Missing numbers are marked [add metric].</p>
          <button className="btn-primary shrink-0" disabled={mut.isPending || !file} onClick={() => mut.mutate()}>
            {mut.isPending ? <Loader2 size={16} className="animate-spin" /> : <Wand2 size={16} />}{mut.isPending ? "Rewriting" : "Rewrite resume"}
          </button>
        </div>
      </div>

      {err && <ErrorNote message={err.message} />}

      {result && (
        <>
          {result.placeholders_to_fill.length > 0 && (
            <div className="card g-border p-5">
              <SectionTitle hint="Complete these truthfully before sending">Fill in these placeholders</SectionTitle>
              <ul className="list-disc space-y-1.5 pl-4 text-sm text-zinc-300">{result.placeholders_to_fill.map((p) => <li key={p}>{p}</li>)}</ul>
            </div>
          )}
          <div className="card p-5">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <h3 className="text-base font-medium">Rewritten for {result.target_role}</h3>
              <CopyDownload text={result.resume_markdown} filename="resume-rewrite.md" />
            </div>
            <pre className="max-h-[560px] overflow-auto whitespace-pre-wrap rounded-xl border border-ink-line bg-black p-4 text-sm leading-relaxed text-zinc-200">{result.resume_markdown}</pre>
          </div>
          {result.changes.length > 0 && (
            <div className="card p-5"><SectionTitle>What changed</SectionTitle>
              <ul className="list-disc space-y-1.5 pl-4 text-sm text-zinc-300">{result.changes.map((c) => <li key={c}>{c}</li>)}</ul></div>
          )}
        </>
      )}
    </div>
  );
}
