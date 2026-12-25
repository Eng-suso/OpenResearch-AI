import { useEffect, useRef, useState, type DragEvent } from "react";
import { Composer, type ComposerHandle } from "./components/Composer";
import { EmptyState } from "./components/EmptyState";
import { IconAuto, IconMoon, IconPlus, IconSidebar, IconSun } from "./components/Icons";
import { MessageList } from "./components/MessageList";
import { Sidebar } from "./components/Sidebar";
import { ToastView } from "./components/ToastView";
import { APP_NAME } from "./config";
import { useBackendHealth } from "./state/useBackendHealth";
import { useChat } from "./state/useChat";
import { useTheme } from "./state/useTheme";

const BACKEND_LABEL = { connecting: "Connessione API in corso", online: "API connessa", offline: "API non raggiungibile" };

const THEME_LABEL = { system: "Tema: sistema", light: "Tema: chiaro", dark: "Tema: scuro" } as const;

export default function App() {
  const chat = useChat();
  const backend = useBackendHealth();
  const { theme, cycle } = useTheme();
  const composer = useRef<ComposerHandle>(null);
  const [drawer, setDrawer] = useState(false);
  const [dragging, setDragging] = useState(false);
  const dragDepth = useRef(0);

  const title = chat.active?.title ?? APP_NAME;
  useEffect(() => {
    document.title = chat.active ? `${chat.active.title} · ${APP_NAME}` : APP_NAME;
  }, [chat.active]);

  const newChat = () => {
    chat.select(null);
    setDrawer(false);
    composer.current?.focus();
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !e.defaultPrevented) {
        if (drawer) setDrawer(false);
        else if (chat.streaming) chat.stop();
      }
      if ((e.metaKey || e.ctrlKey) && !e.shiftKey && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (matchMedia("(max-width: 860px)").matches) setDrawer(true);
        document.getElementById("chat-search")?.focus();
      }
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key.toLowerCase() === "o") {
        e.preventDefault();
        newChat();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  const hasFiles = (e: DragEvent) => Array.from(e.dataTransfer.types).includes("Files");
  const dropHandlers = {
    onDragEnter: (e: DragEvent) => {
      if (!hasFiles(e)) return;
      dragDepth.current++;
      setDragging(true);
    },
    onDragLeave: (e: DragEvent) => {
      if (!hasFiles(e)) return;
      if (--dragDepth.current === 0) setDragging(false);
    },
    onDragOver: (e: DragEvent) => {
      if (hasFiles(e)) e.preventDefault();
    },
    onDrop: (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      dragDepth.current = 0;
      setDragging(false);
      composer.current?.addFiles(e.dataTransfer.files);
    },
  };

  const ThemeIcon = theme === "light" ? IconSun : theme === "dark" ? IconMoon : IconAuto;
  const empty = chat.messages.length === 0 && !chat.loadingMessages;

  return (
    <div className="app">
      <Sidebar
        conversations={chat.conversations}
        loading={chat.loadingList}
        activeId={chat.activeId}
        streamingIds={chat.streamingIds}
        open={drawer}
        onClose={() => setDrawer(false)}
        onSelect={(id) => {
          chat.select(id);
          setDrawer(false);
        }}
        onNew={newChat}
        onRename={chat.rename}
        onDelete={chat.remove}
      />
      <div className={"scrim" + (drawer ? " visible" : "")} onClick={() => setDrawer(false)} aria-hidden="true" />

      <main className="main" {...dropHandlers}>
        <header className="topbar">
          <button type="button" className="icon-btn only-mobile" aria-label="Apri conversazioni" onClick={() => setDrawer(true)}>
            <IconSidebar />
          </button>
          <p className="topbar-title" title={title}>
            {title}
          </p>
          <div className="topbar-actions">
            <span className="backend-status" role="status">{BACKEND_LABEL[backend]}</span>
            <button type="button" className="icon-btn only-mobile" aria-label="Nuova ricerca" onClick={newChat}>
              <IconPlus />
            </button>
            <button type="button" className="icon-btn" aria-label={THEME_LABEL[theme]} title={THEME_LABEL[theme]} onClick={cycle}>
              <ThemeIcon />
            </button>
          </div>
        </header>

        {empty ? (
          <EmptyState key={chat.activeId ?? "new"} onPick={(prompt) => composer.current?.setPrompt(prompt)} />
        ) : (
          <MessageList
            key={chat.activeId}
            messages={chat.messages}
            loading={chat.loadingMessages}
            onDelete={chat.deleteMessage}
            onCopy={chat.copyMessage}
          />
        )}

        <div className="composer-dock">
          <Composer
            key={chat.activeId ?? "new"}
            ref={composer}
            draftKey={chat.activeId ?? "new"}
            streaming={chat.streaming}
            onUpload={chat.upload}
            onSend={chat.send}
            onStop={chat.stop}
            onError={(text) => chat.showToast({ text })}
          />
          <p className="disclaimer" role="status">
            {chat.current?.status === "queued" && "Ricerca in coda."}
            {chat.current?.status === "running" && "Ricerca in corso."}
            {chat.current?.status === "completed" && "Ricerca completata."}
            {chat.current?.status === "cancelled" && "Ricerca annullata."}
            {chat.current?.status === "failed" && "Ricerca non riuscita. Riprova o controlla i log del backend."}
          </p>
          {chat.current?.status === "awaiting_sources" && (
            <button type="button" className="btn btn-secondary" onClick={chat.approveSources}>
              Approva {chat.current.source_ids.length} fonti
            </button>
          )}
          {chat.current?.status === "completed" && (
            <button type="button" className="btn btn-secondary" onClick={chat.loadReport}>Carica report</button>
          )}
          {chat.current?.thread_id && (
            <button type="button" className="btn btn-outline btn-sm" onClick={chat.deleteThread}>Elimina thread</button>
          )}
          {chat.report && <pre className="research-report">{chat.report}</pre>}
        </div>

        <div className={"dropzone" + (dragging ? " visible" : "")} aria-hidden="true">
          <div className="card dropzone-card">
            <p className="dropzone-title">Rilascia per allegare</p>
            <p className="dropzone-text">PDF, Word, Excel, CSV e altri formati fino a 10 MiB</p>
          </div>
        </div>
      </main>

      <ToastView toast={chat.toast} onDismiss={chat.dismissToast} />
    </div>
  );
}
