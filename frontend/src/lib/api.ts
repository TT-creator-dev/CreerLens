import type {
  Analysis,
  Application,
  GapRequirementOut,
  Job,
  LLMInfo,
  Plan,
  Resume,
  UsageSummary,
  User,
} from "../types";

const TOKEN_KEY = "creerlens_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const resp = await fetch(`/api/v1${path}`, { ...init, headers });
  if (resp.status === 204) return undefined as T;

  const isJson = resp.headers.get("content-type")?.includes("application/json");
  const payload = isJson ? await resp.json() : await resp.text();

  if (!resp.ok) {
    const detail =
      typeof payload === "string"
        ? payload
        : (payload?.detail ?? payload?.message ?? "请求失败，请稍后重试");
    if (resp.status === 401 && typeof window !== "undefined") {
      setToken(null);
    }
    throw new ApiError(resp.status, typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return payload as T;
}

export const api = {
  register(input: { email: string; password: string; display_name: string; role: string }) {
    return request<{ access_token: string; user: User }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },
  login(input: { email: string; password: string }) {
    return request<{ access_token: string; user: User }>("/auth/login", {
      method: "POST",
      body: JSON.stringify(input),
    });
  },
  me() {
    return request<User>("/auth/me");
  },

  listJobs(q = "") {
    return request<Job[]>(`/jobs${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  },
  getJob(id: number) {
    return request<Job>(`/jobs/${id}`);
  },

  listResumes() {
    return request<Resume[]>("/resumes");
  },
  getResume(id: number) {
    return request<Resume>(`/resumes/${id}`);
  },
  uploadResume(file: File) {
    const form = new FormData();
    form.append("file", file);
    return request<Resume>("/resumes", { method: "POST", body: form });
  },

  listApplications() {
    return request<Application[]>("/applications");
  },
  apply(job_id: number, resume_id: number) {
    return request<Application>("/applications", {
      method: "POST",
      body: JSON.stringify({ job_id, resume_id }),
    });
  },

  analyze(applicationId: number, force = false) {
    return request<Analysis>(`/applications/${applicationId}/analyze?force=${force}`, {
      method: "POST",
    });
  },
  getAnalysis(id: number) {
    return request<Analysis>(`/analyses/${id}`);
  },
  listAnalyses() {
    return request<Analysis[]>("/analyses");
  },
  createPlan(
    analysisId: number,
    input: { weekly_hours: number; target_weeks: number; level: string; focus?: string[] },
  ) {
    return request<Plan>(`/analyses/${analysisId}/plan`, {
      method: "POST",
      body: JSON.stringify(input),
    });
  },
  gapRequirement(analysisId: number, gapName: string) {
    return request<GapRequirementOut>(`/analyses/${analysisId}/gap-requirement`, {
      method: "POST",
      body: JSON.stringify({ gap_name: gapName }),
    });
  },
  getPlan(id: number) {
    return request<Plan>(`/plans/${id}`);
  },
  listPlans(analysisId: number) {
    return request<Plan[]>(`/analyses/${analysisId}/plans`);
  },

  llmInfo() {
    return request<LLMInfo>("/system/llm");
  },
  usage() {
    return request<UsageSummary>("/system/usage");
  },

  async download(path: string, filename: string) {
    const token = getToken();
    const resp = await fetch(`/api/v1${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) throw new ApiError(resp.status, "导出失败");
    const blob = await resp.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  },

  /** 带鉴权拉取 HTML，再在新标签页打开（window.open 无法自带 Authorization 头）。 */
  async openHtml(path: string) {
    const token = getToken();
    const resp = await fetch(`/api/v1${path}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!resp.ok) throw new ApiError(resp.status, "导出失败");
    const html = await resp.text();
    const url = URL.createObjectURL(new Blob([html], { type: "text/html;charset=utf-8" }));
    window.open(url, "_blank");
  },
};