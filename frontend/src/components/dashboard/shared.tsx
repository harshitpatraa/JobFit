import { Check, Copy, Download } from "lucide-react";
import { ReactNode, useState } from "react";

export function CopyDownload({ text, filename }: { text: string; filename: string }) {
  const [done, setDone] = useState(false);
  const copy = async () => { await navigator.clipboard.writeText(text); setDone(true); setTimeout(() => setDone(false), 1500); };
  const download = () => {
    const url = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
    const a = document.createElement("a"); a.href = url; a.download = filename; a.click(); URL.revokeObjectURL(url);
  };
  return (
    <div className="flex gap-2">
      <button type="button" className="btn-ghost !px-3 !py-2" onClick={copy}>{done ? <Check size={15} /> : <Copy size={15} />}{done ? "Copied" : "Copy"}</button>
      <button type="button" className="btn-ghost !px-3 !py-2" onClick={download}><Download size={15} />Download</button>
    </div>
  );
}

export function Field({ label, htmlFor, children }: { label: string; htmlFor?: string; children: ReactNode }) {
  return <div><label htmlFor={htmlFor} className="mb-1.5 block text-sm font-medium text-zinc-200">{label}</label>{children}</div>;
}

export const inputCls = "w-full rounded-xl border border-ink-line bg-black px-4 py-2.5 text-sm text-zinc-200 placeholder:text-zinc-600 focus:border-white/40";

export function Choice<T extends string>({ options, value, onChange, label }: { options: readonly T[]; value: T; onChange: (v: T) => void; label: string }) {
  return (
    <div role="radiogroup" aria-label={label} className="flex flex-wrap gap-1.5">
      {options.map((o) => (
        <button key={o} type="button" role="radio" aria-checked={value === o} onClick={() => onChange(o)}
          className={`rounded-full border px-3 py-1.5 text-sm capitalize transition ${value === o ? "border-white bg-white text-black" : "border-ink-line text-zinc-400 hover:border-white/30 hover:text-white"}`}>{o}</button>
      ))}
    </div>
  );
}
