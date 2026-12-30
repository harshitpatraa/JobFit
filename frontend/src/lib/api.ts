import axios, { AxiosError } from "axios";
import type { AIFeedback, AnalysisResponse, Comparison, HistoryItem, InterviewSet, MatchResult, RewriteResult, SavedAnalysis, User } from "./types";

/** Accepts "https://api.example.com", "api.example.com" or the full ".../api/v1" and returns a working base URL. */
export function apiBase(raw?: string): string {
  const v = (raw ?? "").trim().replace(/\/+$/, "");
  if (!v) return "/api/v1";
  const abs = /^https?:\/\//i.test(v) || v.startsWith("/") ? v : `https://${v}`;
  return /\/api\/v1$/.test(abs) ? abs : `${abs}/api/v1`;
}
const BASE: string = apiBase(import.meta.env.VITE_API_URL);
const http = axios.create({ baseURL: BASE, timeout: 120_000 });

// ---- auth token (kept in localStorage; see README for the XSS trade-off vs httpOnly cookies) ----
const KEY = "ra_token";
let token: string | null = null;
try { token = localStorage.getItem(KEY); } catch { /* storage blocked */ }
export const getToken = () => token;
export function setToken(t: string | null) {
  token = t;
  try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY); } catch { /* ignore */ }
}
http.interceptors.request.use((cfg) => { if (token) cfg.headers.set("Authorization", `Bearer ${token}`); return cfg; });

export interface ApiError { code: string; message: string }

export function asApiError(e: unknown): ApiError {
  if (axios.isAxiosError(e)) return toApiError(e); // AxiosError also has .code/.message, so check it first
  const o = e as Partial<ApiError>;
  return typeof o?.code === "string" && typeof o?.message === "string" ? (o as ApiError) : toApiError(e);
}

/** Normalises backend errors ({error,message}), FastAPI {detail}, and network failures. */
export function toApiError(e: unknown): ApiError {
  const err = e as AxiosError<{ error?: string; message?: string; detail?: unknown }>;
  if (err.response) {
    const d = err.response.data;
    const raw: unknown = err.response.data;
    const wrongHost = typeof raw === "string" && raw.trimStart().startsWith("<"); // an HTML page answered, not our API
    if (wrongHost || err.response.status === 405 || (err.response.status === 404 && (d as { detail?: unknown })?.detail === "Not Found"))
      return { code: "api_unreachable", message: `The app couldn't find its API at ${err.config?.baseURL ?? "/api/v1"}. If the frontend is hosted separately from the backend, set VITE_API_URL to the backend's address and rebuild.` };
    if (d?.error && d?.message) return { code: d.error, message: d.message };
    if (typeof d?.detail === "string") return { code: "bad_request", message: d.detail };
    if (Array.isArray(d?.detail)) {  // FastAPI validation errors: surface the first specific problem
      const first = d.detail[0] as { loc?: (string | number)[]; msg?: string } | undefined;
      const field = String(first?.loc?.[first.loc.length - 1] ?? "").replace(/_/g, " ");
      const msg = (first?.msg ?? "").replace(/^Value error,\s*/, "");
      return { code: "validation", message: msg ? `${field ? field[0].toUpperCase() + field.slice(1) + ": " : ""}${msg}` : "Some inputs were invalid." };
    }
    if (err.response.status >= 500) return { code: "server_error", message: "The server hit an unexpected error. The details are in the backend terminal window." };
    return { code: "http_" + err.response.status, message: `Request failed (${err.response.status}).` };
  }
  if (err.code === "ECONNABORTED") return { code: "timeout", message: "The request took too long. Try again." };
  const base = err.config?.baseURL ?? BASE;
  if (/^https?:\/\//i.test(base))  // deployed: the browser can't tell "down" from "blocked by CORS", so name both
    return { code: "network", message: `Can't reach the server at ${new URL(base).origin}. If it's on free hosting it may be waking up, so wait a minute and try again. If it keeps failing, check that the backend is running and that its FRONTEND_URL / CORS_ORIGINS match this site's address.` };
  return { code: "network", message: "Can't reach the server. Is the backend running on port 8000?" };
}

const form = (file: File, extra: Record<string, string> = {}) => {
  const f = new FormData();
  f.append("file", file);
  Object.entries(extra).forEach(([k, v]) => f.append(k, v));
  return f;
};

export const analyzeResume = (file: File) => http.post<AnalysisResponse>("/resume/analyze", form(file)).then((r) => r.data);
export const matchResume = (file: File, job_description: string, analysisId?: number | null) =>
  http.post<MatchResult>("/match", form(file, { job_description, ...(analysisId ? { analysis_id: String(analysisId) } : {}) })).then((r) => r.data);
export const aiFeedback = (file: File) => http.post<AIFeedback>("/ai/feedback", form(file)).then((r) => r.data);

export const rewriteResume = (file: File, target_role: string, job_description: string) =>
  http.post<RewriteResult>("/ai/rewrite", form(file, { target_role, ...(job_description.trim() ? { job_description } : {}) })).then((r) => r.data);

export const interviewQuestions = (file: File, categories: string[], difficulty: string, count: number) => {
  const f = form(file, { difficulty, count: String(count) });
  categories.forEach((c) => f.append("categories", c));
  return http.post<InterviewSet>("/ai/interview", f).then((r) => r.data);
};

/** Streams a cover letter over server-sent events. fetch is used because axios can't stream in browsers. */
export async function streamCoverLetter(file: File, job_description: string, style: string, company: string,
  onChunk: (t: string) => void, signal: AbortSignal): Promise<void> {
  const res = await fetch(`${BASE}/ai/cover-letter/stream`, { method: "POST", signal, headers: token ? { Authorization: `Bearer ${token}` } : {}, body: form(file, { job_description, style, ...(company.trim() ? { company } : {}) }) });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : null;
    throw { code: body?.error ?? "http_" + res.status, message: body?.message ?? detail ?? `Request failed (${res.status}).` } satisfies ApiError;
  }
  const reader = res.body!.getReader(), dec = new TextDecoder();
  let buf = "";
  const handle = (evt: string) => {
    const lines = evt.split("\n");
    const data = lines.find((l) => l.startsWith("data: "))?.slice(6);
    if (!data || data === "[DONE]") return;
    const obj = JSON.parse(data);
    if (lines[0].startsWith("event: error")) throw { code: obj.error, message: obj.message } satisfies ApiError;
    onChunk(obj.text);
  };
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let i: number;
    while ((i = buf.indexOf("\n\n")) >= 0) { handle(buf.slice(0, i)); buf = buf.slice(i + 2); }
  }
}

// ---- accounts ----
export interface AuthOut { access_token: string; user: User }
export const register = (email: string, password: string, name?: string) =>
  http.post<AuthOut>("/auth/register", { email, password, name: name || null }).then((r) => r.data);
export const login = (email: string, password: string) => http.post<AuthOut>("/auth/login", { email, password }).then((r) => r.data);
export const googleSignIn = (credential: string) => http.post<AuthOut>("/auth/google", { credential }).then((r) => r.data);
export const fetchMe = () => http.get<User>("/auth/me").then((r) => r.data);
export const verifyEmail = (t: string) => http.post<User>("/auth/verify-email", { token: t }).then((r) => r.data);
export const resendVerification = () => http.post("/auth/resend-verification").then((r) => r.data);
export const forgotPassword = (email: string) => http.post("/auth/forgot-password", { email }).then((r) => r.data);
export const resetPassword = (t: string, new_password: string) => http.post("/auth/reset-password", { token: t, new_password }).then((r) => r.data);
export const deleteAccount = () => http.delete("/auth/me").then((r) => r.data);

// ---- history ----
export const listHistory = () => http.get<HistoryItem[]>("/history").then((r) => r.data);
export const getSaved = (id: number) => http.get<SavedAnalysis>(`/history/${id}`).then((r) => r.data);
export const deleteSaved = (id: number) => http.delete(`/history/${id}`).then((r) => r.data);
export const compareSaved = (base: number, other: number) => http.get<Comparison>("/history/compare", { params: { base, other } }).then((r) => r.data);

/** Free hosts put idle servers to sleep. Poking /health as soon as the page opens starts the wake-up early. */
export function wakeBackend(): void {
  if (!/^https?:\/\//i.test(BASE)) return; // local dev uses the Vite proxy
  fetch(new URL("/health", BASE).href, { mode: "no-cors", cache: "no-store" }).catch(() => undefined);
}
