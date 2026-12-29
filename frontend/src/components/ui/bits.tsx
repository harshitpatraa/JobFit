import { ReactNode } from "react";
import type { Priority } from "../../lib/types";

/** Priority is shown by fill style (solid / outline / dim) since the theme is monochrome. */
export function PriorityChip({ p }: { p: Priority }) {
  const styles: Record<Priority, string> = {
    high: "bg-white text-black border-white",
    medium: "border-white/50 text-white",
    low: "border-zinc-800 text-zinc-500",
  };
  return <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium capitalize ${styles[p]}`}>{p}</span>;
}

export function Bar({ value, className = "" }: { value: number; className?: string }) {
  return (
    <div className={`h-1.5 w-full overflow-hidden rounded-full bg-white/10 ${className}`} role="presentation">
      <div className="h-full rounded-full bg-gradient-to-r from-zinc-500 to-white transition-[width] duration-700" style={{ width: `${Math.max(2, Math.min(100, value))}%` }} />
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-2xl bg-white/[0.05] ${className}`} />;
}

export function SectionTitle({ children, hint }: { children: ReactNode; hint?: string }) {
  return (
    <div className="mb-4 flex items-baseline justify-between gap-3">
      <h3 className="text-base font-medium text-zinc-100">{children}</h3>
      {hint && <span className="text-xs text-zinc-500">{hint}</span>}
    </div>
  );
}

export function ErrorNote({ message }: { message: string }) {
  return <div role="alert" className="rounded-xl border border-white/20 bg-white/[0.04] px-4 py-3 text-sm text-zinc-200">{message}</div>;
}
