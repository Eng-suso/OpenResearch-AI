import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { UiMessage } from "../state/useChat";
import { AttachmentChip } from "./AttachmentChip";
import { IconArrowDown, IconCopy, IconTrash } from "./Icons";
import { Markdown } from "./Markdown";

const JUMP_PX = 120;
const PIN_OFFSET = 68;

export function MessageList({ messages, loading, onDelete, onCopy }: {
  messages: UiMessage[];
  loading: boolean;
  onDelete: (id: string) => void;
  onCopy: (id: string) => void;
}) {
  const scroller = useRef<HTMLDivElement>(null);
  const inner = useRef<HTMLDivElement>(null);
  const spacer = useRef<HTMLDivElement>(null);
  const pinTarget = useRef<number | null>(null);
  const lastUserRef = useRef<HTMLDivElement>(null);
  const prevUserId = useRef<string | undefined>(undefined);
  const [showJump, setShowJump] = useState(false);
  const [announce, setAnnounce] = useState("");

  const last = messages[messages.length - 1];
  const lastUser = messages.findLast((m) => m.role === "user");
  const lastUserId = lastUser && (lastUser.key ?? lastUser.id);
  const lastUserIndex = messages.findLastIndex((m) => m.role === "user");

  // The spacer lets a just-sent message sit at the top while the reply is still short.
  // It shrinks as the reply grows, so nothing on screen moves.
  const fitSpacer = () => {
    const el = scroller.current;
    if (!el || !inner.current || !spacer.current) return;
    const need = pinTarget.current === null ? 0 : pinTarget.current + el.clientHeight - inner.current.offsetHeight;
    spacer.current.style.height = Math.max(0, need) + "px";
  };

  const updateJump = () => {
    const el = scroller.current;
    if (!el || !inner.current) return;
    setShowJump(inner.current.offsetHeight - (el.scrollTop + el.clientHeight) > JUMP_PX);
  };

  const jump = () => {
    const el = scroller.current;
    if (el && inner.current) el.scrollTo({ top: inner.current.offsetHeight - el.clientHeight, behavior: "smooth" });
  };

  useLayoutEffect(() => {
    const el = scroller.current;
    if (!el || lastUserId === prevUserId.current) return;
    const first = prevUserId.current === undefined;
    prevUserId.current = lastUserId;

    if (first) {
      // Opening a conversation: start at the latest message.
      pinTarget.current = null;
      fitSpacer();
      el.scrollTop = el.scrollHeight;
      return;
    }
    const userEl = lastUserRef.current;
    if (!userEl) return;
    const top = userEl.getBoundingClientRect().top - el.getBoundingClientRect().top + el.scrollTop;
    pinTarget.current = Math.max(0, top - PIN_OFFSET);
    fitSpacer();
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollTo({ top: pinTarget.current, behavior: reduce ? "auto" : "smooth" });
  }, [lastUserId]);

  useLayoutEffect(() => {
    fitSpacer();
    updateJump();
  }, [last?.content]);

  // Screen readers hear one announcement per finished reply, not every token.
  const prevStatus = useRef(last?.status);
  useEffect(() => {
    const was = prevStatus.current;
    prevStatus.current = last?.status;
    if (last?.role !== "assistant" || (was !== "streaming" && was !== "pending")) return;
    if (last.status === "error") setAnnounce("Risposta non riuscita.");
    else if (!last.status) setAnnounce("Risposta completata.");
  }, [last?.status, last?.role]);

  return (
    <div className="thread" ref={scroller} onScroll={updateJump}>
      <div className="thread-inner" ref={inner} aria-busy={loading}>
        {loading && messages.length === 0 ? (
          <div className="thread-loading" aria-label="Caricamento">
            <span className="typing">
              <i />
              <i />
              <i />
            </span>
          </div>
        ) : (
          messages.map((m, i) =>
            m.role === "user" ? (
              <div key={m.key ?? m.id} className="msg user" ref={i === lastUserIndex ? lastUserRef : undefined}>
                {m.attachments.length > 0 && (
                  <div className="chips end">
                    {m.attachments.map((a) => (
                      <AttachmentChip key={a.id} name={a.name} mime={a.mime} size={a.size} />
                    ))}
                  </div>
                )}
                <div className="bubble-row">
                  <button type="button" className="icon-btn sm bubble-edit" onClick={() => onDelete(m.id)} aria-label="Elimina messaggio">
                    <IconTrash width={16} height={16} />
                  </button>
                  <div className="bubble">{m.content}</div>
                </div>
              </div>
            ) : (
              <div key={m.id} className={"msg assistant" + (m.status === "streaming" ? " streaming" : "")}>
                <Markdown text={m.content} streaming={m.status === "streaming"} />
                {m.status !== "streaming" && <div className="msg-tools">
                  <button type="button" className="icon-btn sm" onClick={() => onCopy(m.id)} aria-label="Copia risposta">
                    <IconCopy width={16} height={16} />
                  </button>
                  <button type="button" className="icon-btn sm" onClick={() => onDelete(m.id)} aria-label="Elimina risposta">
                    <IconTrash width={16} height={16} />
                  </button>
                </div>}
              </div>
            ),
          )
        )}
      </div>
      <div ref={spacer} aria-hidden="true" />
      <p className="sr-only" aria-live="polite">
        {announce}
      </p>
      <button
        type="button"
        className={"jump" + (showJump ? " visible" : "")}
        onClick={jump}
        aria-label="Vai all'ultimo messaggio"
        tabIndex={showJump ? 0 : -1}
      >
        <IconArrowDown width={18} height={18} />
      </button>
    </div>
  );
}
