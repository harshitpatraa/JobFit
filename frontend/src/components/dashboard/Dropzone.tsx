import { FileText, UploadCloud } from "lucide-react";
import { DragEvent, useRef, useState } from "react";

const OK = [".pdf", ".docx", ".txt", ".md"];
const MAX_MB = 5;

export default function Dropzone({ onFile, disabled }: { onFile: (f: File) => void; disabled?: boolean }) {
  const [drag, setDrag] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);

  const take = (f?: File) => {
    if (!f) return;
    const ext = "." + (f.name.split(".").pop() ?? "").toLowerCase();
    if (!OK.includes(ext)) return setErr(`${ext} files aren't supported yet. Use PDF, DOCX, TXT or MD.`);
    if (f.size > MAX_MB * 1024 * 1024) return setErr(`That file is over ${MAX_MB} MB.`);
    setErr(null); onFile(f);
  };
  const drop = (e: DragEvent) => { e.preventDefault(); setDrag(false); if (!disabled) take(e.dataTransfer.files[0]); };

  return (
    <div>
      <button type="button" disabled={disabled} onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={drop}
        className={`g-border group relative flex w-full flex-col items-center gap-3 rounded-2xl bg-ink-card px-6 py-12 text-center transition duration-200 hover:shadow-glow disabled:opacity-50 ${drag ? "shadow-glow bg-white/[0.06]" : ""}`}>
        <span className="grid h-12 w-12 place-items-center rounded-xl border border-ink-line bg-white/[0.04] transition group-hover:border-white/30">
          {drag ? <FileText size={22} /> : <UploadCloud size={22} />}
        </span>
        <span className="text-base font-medium">{drag ? "Drop to analyze" : "Drop your resume here, or click to choose a file"}</span>
        <span className="text-sm text-zinc-500">PDF, DOCX, TXT or Markdown, up to {MAX_MB} MB</span>
      </button>
      <input ref={input} type="file" hidden accept={OK.join(",")} onChange={(e) => { take(e.target.files?.[0]); e.target.value = ""; }} />
      {err && <p role="alert" className="mt-3 text-sm text-zinc-300">{err}</p>}
    </div>
  );
}
