import { useEffect, useRef, useState } from "react";
import type { Attachment, Conversation, Message } from "../chatTypes";
import { titleFrom } from "../lib/text";
import { post, request, sessionPath, type ApiDocument, type SessionStatus } from "../sessionApi";

export type UiMessage = Message & {
  key?: string;
  status?: "pending" | "streaming" | "error";
  error?: string;
  retryAt?: number;
  interrupted?: boolean;
};

export interface Toast {
  id: number;
  text: string;
  action?: { label: string; run: () => void };
}

const activeStatuses = ["queued", "running", "awaiting_sources"];

export function useChat() {
  const [threads, setThreads] = useState<Conversation[]>([]);
  const [sessions, setSessions] = useState<Record<string, SessionStatus>>({});
  const [activeId, setActiveId] = useState<string | null>(null);
  const [reports, setReports] = useState<Record<string, string>>({});
  const [toast, setToast] = useState<Toast | null>(null);
  const draft = useRef<Promise<SessionStatus> | null>(null);
  const active = threads.find((thread) => thread.id === activeId);
  const current = activeId ? sessions[activeId] : undefined;
  const showToast = ({ text }: { text: string }) => setToast({ id: Date.now(), text });
  const reportError = (error: unknown) =>
    showToast({ text: error instanceof Error ? error.message : "Richiesta non riuscita." });

  function apply(snapshot: SessionStatus) {
    setSessions((previous) => previous[snapshot.id]?.revision > snapshot.revision
      ? previous : { ...previous, [snapshot.id]: snapshot });
  }

  useEffect(() => {
    if (!activeId) return;
    const path = sessionPath(activeId);
    const controller = new AbortController();
    const events = new EventSource(`${path}/events`);
    events.addEventListener("status", (event: MessageEvent<string>) => apply(JSON.parse(event.data)));
    events.addEventListener("deleted", () => events.close());
    void request<SessionStatus>(`${path}/status`, { signal: controller.signal }).then(apply).catch(() => {});
    return () => {
      controller.abort();
      events.close();
    };
  }, [activeId]);

  function ensureSession() {
    if (current) return Promise.resolve(current);
    draft.current ??= post<SessionStatus>("/api/sessions").catch((error: unknown) => {
      draft.current = null;
      throw error;
    });
    return draft.current;
  }

  async function send(text: string, attachments: Attachment[]) {
    const session = await ensureSession();
    const snapshot = await post<SessionStatus>(`${sessionPath(session.id)}/research`, {
      question: text,
      attachment_ids: attachments.map(({ id }) => id),
    });
    const now = new Date().toISOString();
    setThreads((previous) => {
      const existing = previous.find(({ id }) => id === session.id);
      return [{
        id: session.id, title: existing?.title ?? titleFrom(text),
        created_at: existing?.created_at ?? now, updated_at: now,
      }, ...previous.filter(({ id }) => id !== session.id)];
    });
    apply(snapshot);
    setActiveId(session.id);
    draft.current = null;
  }

  async function upload(file: File, signal: AbortSignal): Promise<Attachment> {
    const session = await ensureSession();
    const document = await request<ApiDocument>(
      `${sessionPath(session.id)}/files?filename=${encodeURIComponent(file.name)}`,
      { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: file, signal },
    );
    return { ...document, mime: file.type };
  }

  async function remove(id: string) {
    try {
      await request<void>(sessionPath(id), { method: "DELETE" });
      setThreads((previous) => previous.filter((thread) => thread.id !== id));
      setActiveId((previous) => previous === id ? null : previous);
      setSessions((previous) => {
        const updated = { ...previous };
        delete updated[id];
        return updated;
      });
    } catch (error) {
      reportError(error);
    }
  }

  async function stop() {
    if (!activeId) return;
    try {
      apply(await post<SessionStatus>(`${sessionPath(activeId)}/cancel`));
    } catch (error) {
      reportError(error);
    }
  }

  const threadPath = current?.thread_id ? `${sessionPath(current.id)}/threads/${current.thread_id}` : null;

  async function deleteFromThread(suffix: string) {
    if (!threadPath || !current) return;
    try {
      await request<void>(threadPath + suffix, { method: "DELETE" });
      apply(await request<SessionStatus>(`${sessionPath(current.id)}/status`));
    } catch (error) {
      reportError(error);
    }
  }

  async function copyMessage(id: string) {
    if (!threadPath) return;
    try {
      const { content } = await post<{ content: string }>(`${threadPath}/messages/${id}/copy`);
      await navigator.clipboard.writeText(content);
      showToast({ text: "Risposta copiata." });
    } catch (error) {
      reportError(error);
    }
  }

  async function approveSources() {
    if (!current) return;
    try {
      apply(await post<SessionStatus>(`${sessionPath(current.id)}/sources/approve`, {
        source_ids: current.source_ids,
      }));
    } catch (error) {
      reportError(error);
    }
  }

  async function loadReport() {
    if (!current) return;
    try {
      const { report } = await request<{ report: string }>(`${sessionPath(current.id)}/report`);
      setReports((previous) => ({ ...previous, [current.id]: report }));
    } catch (error) {
      reportError(error);
    }
  }

  function rename(id: string, title: string) {
    setThreads((previous) => previous.map((thread) => thread.id === id ? { ...thread, title } : thread));
  }

  function select(id: string | null) {
    if (activeId !== id) {
      const abandoned = draft.current;
      draft.current = null;
      void abandoned?.then(({ id }) => request<void>(sessionPath(id), { method: "DELETE" })).catch(() => {});
    }
    setActiveId(id);
  }

  return {
    active, activeId, conversations: threads, current,
    messages: [
      ...(current?.messages ?? []).map((message) => ({
        ...message, attachments: message.attachments.map((file) => ({ ...file, mime: "" })),
      })),
      ...(current?.partial_reply ? [{
        ...current.partial_reply, attachments: [], status: "streaming" as const,
      }] : []),
    ],
    loadingList: false, loadingMessages: false,
    streaming: activeStatuses.includes(current?.status ?? ""),
    streamingIds: new Set(Object.values(sessions).filter(({ status }) => activeStatuses.includes(status)).map(({ id }) => id)),
    select, send, remove, rename, upload, stop, toast, showToast,
    deleteThread: () => deleteFromThread(""),
    deleteMessage: (id: string) => deleteFromThread(`/messages/${id}`),
    copyMessage, approveSources, loadReport,
    report: current?.status === "completed" ? reports[current.id] : undefined,
    dismissToast: () => setToast(null),
  };
}
