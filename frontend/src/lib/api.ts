import axios, { AxiosError } from "axios";
import type {
  AIFeedback,
  AnalysisResponse,
  Comparison,
  HistoryItem,
  InterviewSet,
  MatchResult,
  RewriteResult,
  SavedAnalysis,
  User,
} from "./types";

const BASE =
  import.meta.env.VITE_API_URL || "http://localhost:8000";

console.log("API BASE URL:", BASE);

const http = axios.create({
  baseURL: BASE,
  timeout: 120_000,
});

// ---- auth token ----
const KEY = "ra_token";

let token: string | null = null;

try {
  token = localStorage.getItem(KEY);
} catch {}

export const getToken = () => token;

export function setToken(t: string | null) {
  token = t;

  try {
    if (t) {
      localStorage.setItem(KEY, t);
    } else {
      localStorage.removeItem(KEY);
    }
  } catch {}
}

http.interceptors.request.use((config) => {
  if (token) {
    config.headers.set(
      "Authorization",
      `Bearer ${token}`
    );
  }

  return config;
});


// ---- errors ----

export interface ApiError {
  code: string;
  message: string;
}


export function toApiError(e: unknown): ApiError {

  const err =
    e as AxiosError<{
      error?: string;
      message?: string;
      detail?: unknown;
    }>;


  if (err.response) {

    const data = err.response.data;


    if (data?.error && data?.message) {
      return {
        code: data.error,
        message: data.message,
      };
    }


    if (typeof data?.detail === "string") {
      return {
        code: "bad_request",
        message: data.detail,
      };
    }


    if (err.response.status >= 500) {
      return {
        code: "server_error",
        message:
          "Server error occurred. Check backend logs.",
      };
    }


    return {
      code: `http_${err.response.status}`,
      message:
        `Request failed (${err.response.status})`,
    };
  }


  if (err.code === "ECONNABORTED") {
    return {
      code: "timeout",
      message:
        "Request timeout. Try again.",
    };
  }


  return {
    code: "network",
    message:
      "Cannot connect to backend server.",
  };
}


export function asApiError(e: unknown): ApiError {

  if (axios.isAxiosError(e)) {
    return toApiError(e);
  }

  return {
    code: "unknown",
    message: String(e),
  };
}


// ---- multipart form ----

const form = (
  file: File,
  extra: Record<string, string> = {}
) => {

  const f = new FormData();

  f.append("file", file);

  Object.entries(extra).forEach(([key, value]) => {
    f.append(key, value);
  });

  return f;
};


// ---- Resume ----

export const analyzeResume = (file: File) =>
  http
    .post<AnalysisResponse>(
      "/resume/analyze",
      form(file)
    )
    .then((r) => r.data);


export const matchResume = (
  file: File,
  job_description: string,
  analysisId?: number | null
) =>
  http
    .post<MatchResult>(
      "/match",
      form(file, {
        job_description,
        ...(analysisId
          ? { analysis_id: String(analysisId) }
          : {}),
      })
    )
    .then((r) => r.data);



export const aiFeedback = (file: File) =>
  http
    .post<AIFeedback>(
      "/ai/feedback",
      form(file)
    )
    .then((r) => r.data);



export const rewriteResume = (
  file: File,
  target_role: string,
  job_description: string
) =>
  http
    .post<RewriteResult>(
      "/ai/rewrite",
      form(file, {
        target_role,
        ...(job_description.trim()
          ? { job_description }
          : {}),
      })
    )
    .then((r) => r.data);



export const interviewQuestions = (
  file: File,
  categories: string[],
  difficulty: string,
  count: number
) => {

  const f = form(file, {
    difficulty,
    count: String(count),
  });


  categories.forEach((c) =>
    f.append("categories", c)
  );


  return http
    .post<InterviewSet>(
      "/ai/interview",
      f
    )
    .then((r) => r.data);
};