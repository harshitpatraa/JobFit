import { Loader2, Trash2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { ErrorNote, SectionTitle, Skeleton } from "../components/ui/bits";
import { asApiError, compareSaved, deleteSaved, getSaved, listHistory } from "../lib/api";
import { useAuth } from "../lib/AuthContext";
import { useResume } from "../lib/ResumeContext";
import type { Comparison, HistoryItem } from "../lib/types";

// SQLite returns timestamps without a zone; treat them as UTC like PostgreSQL does.
const when = (iso: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
const fmt = (iso: string) => when(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });

export default function History() {
  const { user, loading, removeAccount } = useAuth();
  const { loadSaved } = useResume();
  const nav = useNavigate();
  const [items, setItems] = useState<HistoryItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [picked, setPicked] = useState<number[]>([]);
  const [cmp, setCmp] = useState<Comparison | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState<number | "cmp" | "acct" | null>(null);

  useEffect(() => { if (user) listHistory().then(setItems).catch((e) => setError(asApiError(e).message)); }, [user]);

  const trend = useMemo(() => [...(items ?? [])].reverse().map((i) => ({ date: fmt(i.created_at), score: i.overall })), [items]);

  if (loading) return <main className="mx-auto max-w-6xl px-6 py-12"><Skeleton className="h-64" /></main>;
  if (!user) return <Navigate to="/login" replace />;

  const open = async (id: number) => { setBusy(id); try { loadSaved(await getSaved(id)); nav("/analyze"); } catch (e) { setError(asApiError(e).message); setBusy(null); } };
  const remove = async (id: number) => {
    try { await deleteSaved(id); setItems((c) => c?.filter((i) => i.id !== id) ?? null); setPicked((p) => p.filter((x) => x !== id)); setCmp(null); }
    catch (e) { setError(asApiError(e).message); }
  };
  const toggle = (id: number) => { setCmp(null); setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : p.length >= 2 ? [p[1], id] : [...p, id])); };
  const runCompare = async () => {
    const [a, b] = items!.filter((i) => picked.includes(i.id)).sort((x, y) => when(x.created_at).getTime() - when(y.created_at).getTime());
    setBusy("cmp"); try { setCmp(await compareSaved(a.id, b.id)); } catch (e) { setError(asApiError(e).message); } finally { setBusy(null); }
  };

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-6 py-10">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div><h1 className="text-2xl font-semibold tracking-tight">History</h1><p className="mt-1 text-sm text-zinc-500">{user.email}</p></div>
        <Link to="/analyze" className="btn-primary">Analyze a resume</Link>
      </div>
      {error && <ErrorNote message={error} />}

      {items === null ? <Skeleton className="h-64" /> : items.length === 0 ? (
        <div className="card p-10 text-center text-sm text-zinc-400">Nothing saved yet. Analyze a resume while signed in and it will show up here.</div>
      ) : (
        <>
          <div className="card p-5">
            <SectionTitle hint="ATS score over time">Progress</SectionTitle>
            {trend.length < 2 ? <p className="text-sm text-zinc-400">Analyze an updated version of your resume to see your score trend.</p> : (
              <div className="h-56" role="img" aria-label="Line chart of ATS score across your analyses">
                <ResponsiveContainer>
                  <LineChart data={trend} margin={{ left: -20, right: 8, top: 8 }}>
                    <CartesianGrid stroke="#1B1B1B" vertical={false} />
                    <XAxis dataKey="date" tick={{ fill: "#6b6b6b", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <YAxis domain={[0, 100]} tick={{ fill: "#6b6b6b", fontSize: 11 }} axisLine={false} tickLine={false} />
                    <Tooltip contentStyle={{ background: "#0d0d0d", border: "1px solid #262626", borderRadius: 12, color: "#fff", fontSize: 12 }} />
                    <Line type="monotone" dataKey="score" stroke="#fff" strokeWidth={2} dot={{ r: 3, fill: "#fff" }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          <div className="card px-5 py-2">
            <div className="flex items-center justify-between py-3">
              <SectionTitle hint={picked.length === 2 ? "" : "Select two to compare"}>Saved analyses</SectionTitle>
              <button className="btn-ghost !py-2" disabled={picked.length !== 2 || busy === "cmp"} onClick={runCompare}>{busy === "cmp" && <Loader2 size={15} className="animate-spin" />}Compare</button>
            </div>
            {items.map((i) => (
              <div key={i.id} className="flex items-center gap-3 border-t border-ink-line py-3.5">
                <input type="checkbox" aria-label={`Select ${i.filename} for comparison`} checked={picked.includes(i.id)} onChange={() => toggle(i.id)} className="h-4 w-4 accent-white" />
                <button type="button" onClick={() => open(i.id)} className="min-w-0 flex-1 text-left">
                  <p className="truncate text-sm text-zinc-100">{i.candidate_name ?? i.filename}</p>
                  <p className="truncate text-xs text-zinc-500">{i.filename} · {fmt(i.created_at)}{i.match_count ? ` · ${i.match_count} job match${i.match_count > 1 ? "es" : ""}` : ""}</p>
                </button>
                {busy === i.id && <Loader2 size={15} className="animate-spin text-zinc-500" />}
                <span className="w-24 text-right text-sm tabular-nums text-zinc-300">{i.overall} <span className="text-xs text-zinc-500">{i.grade}</span></span>
                <button type="button" aria-label={`Delete ${i.filename}`} onClick={() => remove(i.id)} className="rounded-lg p-2 text-zinc-500 transition hover:bg-white/5 hover:text-white"><Trash2 size={16} /></button>
              </div>
            ))}
          </div>

          {cmp && (
            <div className="card g-border p-5">
              <SectionTitle>{cmp.overall_before} → {cmp.overall_after} ({cmp.overall_change >= 0 ? "+" : ""}{cmp.overall_change})</SectionTitle>
              <div className="grid gap-x-8 gap-y-2 sm:grid-cols-2">
                {[...cmp.subscores].sort((a, b) => b.change - a.change).map((s) => (
                  <div key={s.name} className="flex items-center justify-between border-b border-ink-line py-2 text-sm">
                    <span className="text-zinc-300">{s.name}</span>
                    <span className="tabular-nums text-zinc-500">{s.before} → <span className="text-zinc-200">{s.after}</span> <span className={s.change === 0 ? "text-zinc-600" : s.change > 0 ? "text-white" : "text-zinc-500"}>({s.change > 0 ? "+" : ""}{s.change})</span></span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      <div className="card p-5">
        <SectionTitle>Your data</SectionTitle>
        <p className="mb-4 text-sm text-zinc-400">Only extracted results (including text from your resume) are saved, never the original file. Deleting your account removes all of it immediately.</p>
        {confirmDelete ? (
          <div className="flex flex-wrap items-center gap-3">
            <span className="text-sm text-zinc-200">This cannot be undone.</span>
            <button className="btn-primary" disabled={busy === "acct"} onClick={async () => { setBusy("acct"); try { await removeAccount(); nav("/"); } catch (e) { setError(asApiError(e).message); setBusy(null); } }}>Yes, delete everything</button>
            <button className="btn-ghost" onClick={() => setConfirmDelete(false)}>Cancel</button>
          </div>
        ) : <button className="btn-ghost" onClick={() => setConfirmDelete(true)}>Delete my account</button>}
      </div>
    </main>
  );
}
