import {
  EntriesResponse,
  Entry,
  LoginResponse,
  NewEntryPayload,
  UpdateEntryPayload,
  StatsResponse,
} from "./types.js";


const TOKEN_KEY = "devpulse_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(url: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const res = await fetch(url, { ...options, headers });
  if (!res.ok) {
    throw new Error(`API Error (${res.status}): ${res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export async function login(username: string, password: string): Promise<LoginResponse> {
  const data = await request<LoginResponse>("/api/login/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  localStorage.setItem(TOKEN_KEY, data.token);
  return data;
}

export async function getEntries(category?: string): Promise<Entry[]> {
  const url = category
    ? `/api/entries/?category=${encodeURIComponent(category)}`
    : "/api/entries/";
  const data = await request<EntriesResponse>(url);
  return data.entries;
}

export async function createEntry(payload: NewEntryPayload): Promise<Entry> {
  return request<Entry>("/api/entries/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export async function deleteEntry(id: number): Promise<void> {
  await request<{ deleted: number }>(`/api/entries/${id}/`, {
    method: "DELETE",
  });
}

export async function updateEntry(id: number, payload: UpdateEntryPayload): Promise<Entry> {
  return request<Entry>(`/api/entries/${id}/`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}
export async function getStats(): Promise<StatsResponse> {
  return request<StatsResponse>("/api/stats/");
}
