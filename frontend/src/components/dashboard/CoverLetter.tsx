import { Loader2, PenLine, Square } from "lucide-react";
import { useRef, useState } from "react";
import { ApiError, asApiError, streamCoverLetter } from "../../lib/api";
import { useCached, useResume } from "../../lib/ResumeContext";
import { COVER_STYLES } from "../../lib/types";
import { ErrorNote } from "../ui/bits";
import { Choice, CopyDownload, Field, inputCls } from "./shared";

export default function CoverLetter() {
  const { file, jd, setJd } = useResume();
  const [saved, setSaved] = useCached<string>("letter");
  const [text, setText] = useState(saved ?? "");
  const [style, setStyle] = useState<(typeof COVER_STYLES)[number]>("professional");
  const [company, setCompany] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<ApiError | null>(null);
  const abort = useRef<AbortController | null>(null);
  const tooShort = jd.trim().length < 50;

  const generate = async () => {
    abort.current = new AbortController();
    setBusy(true); setErr(null); setText("");
    let acc = "";
    try {
      await streamCoverLetter(file as File, jd, style, company, (t) => { acc += t; setText(acc); }, abort.current.signal);
    } catch (e) {
      if ((e as Error)?.name !== "AbortError") setErr(asApiError(e));
    } finally { setBusy(false); if (acc) setSaved(acc); }
  };

  return (
    <div className="space-y-5">
      <div className="card space-y-5 p-5">
        <Field label="Job description" htmlFor="cl-jd">
          <textarea id="cl-jd" rows={6} value={jd} onChange={(e) => setJd(e.target.value)} className={`${inputCls} resize-y`} placeholder="Paste the posting. Shared with the Job match tab." />
        </Field>
        <div className="grid gap-5 sm:grid-cols-[1fr_2fr]">
          <Field label="Company (optional)" htmlFor="cl-co"><input id="cl-co" value={company} onChange={(e) => setCompany(e.target.value)} className={inputCls} placeholder="Acme" /></Field>
          <Field label="Style"><Choice label="Cover letter style" options={COVER_STYLES} value={style} onChange={setStyle} /></Field>
        </div>
        <div className="flex justify-end gap-2">
          {busy && <button className="btn-ghost" onClick={() => abort.current?.abort()}><Square size={14} />Stop</button>}
          <button className="btn-primary" disabled={busy || tooShort || !file} onClick={() => void generate()}>
            {busy ? <Loader2 size={16} className="animate-spin" /> : <PenLine size={16} />}{busy ? "Writing" : "Write cover letter"}
          </button>
        </div>
        {tooShort && <p className="-mt-2 text-right text-xs text-zinc-500">Paste at least 50 characters of the job description.</p>}
      </div>

      {err && <ErrorNote message={err.message} />}

      {text && (
        <div className="card p-5" aria-live="polite">
          <div className="mb-4 flex items-center justify-between gap-3"><h3 className="text-base font-medium">Your cover letter</h3>{!busy && <CopyDownload text={text} filename="cover-letter.txt" />}</div>
          <p className="whitespace-pre-wrap text-sm leading-7 text-zinc-200">{text}{busy && <span className="ml-0.5 inline-block h-4 w-1.5 translate-y-0.5 animate-pulse bg-white" />}</p>
          {!busy && <p className="mt-4 text-xs text-zinc-500">Read it through and edit before sending. Check every claim is true for you.</p>}
        </div>
      )}
    </div>
  );
}
