import { useMutation } from "@tanstack/react-query";
import { createContext, ReactNode, useCallback, useContext, useMemo, useState } from "react";
import { analyzeResume, ApiError, toApiError } from "./api";
import type { AIFeedback, AnalysisResponse, MatchResult } from "./types";

interface Ctx {
  file: File | null; analysis: AnalysisResponse | null; analyzing: boolean; error: ApiError | null;
  match: MatchResult | null; feedback: AIFeedback | null;
  jd: string; setJd: (v: string) => void; cache: Record<string, unknown>; setCache: (k: string, v: unknown) => void;
  setMatch: (m: MatchResult | null) => void; setFeedback: (f: AIFeedback | null) => void;
  run: (f: File) => Promise<boolean>; reset: () => void; loadSaved: (a: AnalysisResponse) => void;
}
const ResumeCtx = createContext<Ctx | null>(null);

export function ResumeProvider({ children }: { children: ReactNode }) {
  const [file, setFile] = useState<File | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [match, setMatch] = useState<MatchResult | null>(null);
  const [feedback, setFeedback] = useState<AIFeedback | null>(null);
  const [jd, setJd] = useState("");
  const [cache, setCacheState] = useState<Record<string, unknown>>({});
  const setCache = useCallback((k: string, v: unknown) => setCacheState((c) => ({ ...c, [k]: v })), []);
  const mutation = useMutation({ mutationFn: analyzeResume });

  const run = useCallback(async (f: File) => {
    setFile(f); setError(null); setAnalysis(null); setMatch(null); setFeedback(null); setCacheState({});
    try { setAnalysis(await mutation.mutateAsync(f)); return true; }
    catch (e) { setError(toApiError(e)); return false; }
  }, [mutation]);

  /** Show a saved analysis. Files are never stored, so AI/match tools need a re-upload. */
  const loadSaved = useCallback((a: AnalysisResponse) => { setFile(null); setError(null); setMatch(null); setFeedback(null); setCacheState({}); setAnalysis(a); }, []);

  const reset = useCallback(() => { setFile(null); setAnalysis(null); setError(null); setMatch(null); setFeedback(null); setCacheState({}); }, []);

  const value = useMemo(() => ({ file, analysis, analyzing: mutation.isPending, error, match, feedback, jd, setJd, cache, setCache, setMatch, setFeedback, run, reset, loadSaved }),
    [file, analysis, mutation.isPending, error, match, feedback, jd, cache, setCache, run, reset, loadSaved]);
  return <ResumeCtx.Provider value={value}>{children}</ResumeCtx.Provider>;
}

/** Persist a tab's result across tab switches (keyed per resume; cleared on new upload). */
export function useCached<T>(key: string): [T | null, (v: T) => void] {
  const { cache, setCache } = useResume();
  return [(cache[key] as T) ?? null, (v: T) => setCache(key, v)];
}

export function useResume(): Ctx {
  const c = useContext(ResumeCtx);
  if (!c) throw new Error("useResume must be used inside ResumeProvider");
  return c;
}
