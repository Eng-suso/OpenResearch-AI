import { ApiError } from "./chatTypes";

// Wire models published by FastAPI from backend/session_api.py.
export interface ApiDocument {
  id: string;
  name: string;
  size: number;
}

export interface SessionStatus {
  id: string;
  thread_id: string | null;
  status: string;
  revision: number;
  documents: ApiDocument[];
  messages: { id: string; role: "user" | "assistant"; content: string; created_at: string; attachments: ApiDocument[] }[];
  source_ids: string[];
  partial_reply?: SessionStatus["messages"][number] | null;
}

export const sessionPath = (id: string) => `/api/sessions/${id}`;

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, "request_failed",
      typeof body?.detail === "string" ? body.detail : `Errore API (${response.status})`);
  }
  return response.status === 204 ? undefined as T : response.json();
}

export function post<T>(path: string, body?: unknown) {
  return request<T>(path, {
    method: "POST",
    ...(body === undefined ? {} : {
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  });
}
