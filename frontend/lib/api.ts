// Typed client for the FastAPI backend.

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const TOKEN_KEY = "mb_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`API ${res.status}: ${detail}`);
  }
  return res.json() as Promise<T>;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  role: string;
  permissions: string[];
}

export async function login(email: string, password: string): Promise<LoginResponse> {
  // OAuth2 password flow expects form-encoded body.
  const body = new URLSearchParams({ username: email, password });
  const res = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body,
  });
  if (!res.ok) throw new Error("Invalid credentials");
  const data = (await res.json()) as LoginResponse;
  setToken(data.access_token);
  return data;
}

export interface ExecutiveKPIs {
  total_campaigns: number;
  total_spend: number;
  avg_ctr: number;
  avg_cpc: number;
  total_conversions: number;
  total_engagement: number;
  best_platform: string;
  by_platform: Array<Record<string, number | string>>;
}

export const getKpis = () => request<ExecutiveKPIs>("/analytics/kpis");
export const getGeo = () => request<any[]>("/analytics/geo");
export const getHealth = () => request<any>("/analytics/health");
export const getSegments = (n = 4) => request<any>(`/analytics/segments?n=${n}`);
export const chat = (question: string, context = "") =>
  request<{ answer: string; llm_live: boolean }>("/chat", {
    method: "POST",
    body: JSON.stringify({ question, context }),
  });
