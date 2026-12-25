import { useEffect, useImperativeHandle, useLayoutEffect, useRef, useState, type KeyboardEvent, type Ref } from "react";
import { ApiError, MESSAGE_MAX_CHARS, UPLOAD_MAX_BYTES, type Attachment } from "../chatTypes";
import { getDraft, setDraft } from "../lib/drafts";
import { AttachmentChip } from "./AttachmentChip";
import { IconArrowUp, IconPaperclip, IconStop } from "./Icons";

interface Pending {
  key: string;
  file: File;
  state: "uploading" | "done" | "error";
  attachment?: Attachment;
  ctrl: AbortController;
}

export interface ComposerHandle {
  addFiles: (files: FileList | File[]) => void;
  focus: () => void;
  setPrompt: (prompt: string) => void;
}

interface Props {
  ref?: Ref<ComposerHandle>;
  /** Conversation the draft belongs to; switching it swaps the text. */
  draftKey: string;
  streaming: boolean;
  onUpload: (file: File, signal: AbortSignal) => Promise<Attachment>;
  onSend: (text: string, attachments: Attachment[]) => Promise<void>;
  onStop: () => void;
  onError: (text: string) => void;
  /** Arrow-up in an empty composer opens the last message for editing. */
  onEditLast?: () => void;
}

const MAX_HEIGHT = 220;
const EXTENSIONS = [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt", ".md", ".tsv", ".ods", ".odt"];
const ACCEPT = EXTENSIONS.join(",");

export function Composer({ ref, draftKey, streaming, onUpload, onSend, onStop, onError, onEditLast }: Props) {
  const [text, setText] = useState(() => getDraft(draftKey));
  const [sending, setSending] = useState(false);
  const [files, setFiles] = useState<Pending[]>([]);
  const area = useRef<HTMLTextAreaElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const uploads = useRef(new Set<AbortController>());

  useEffect(() => {
    const pending = uploads.current;
    return () => {
      pending.forEach((ctrl) => ctrl.abort());
      pending.clear();
    };
  }, []);

  useLayoutEffect(() => {
    const el = area.current!;
    el.style.height = "auto";
    el.style.height = Math.min(el.scrollHeight, MAX_HEIGHT) + "px";
  }, [text]);

  // Load the draft of the conversation just opened and put the cursor at its end.
  useEffect(() => {
    const draft = getDraft(draftKey);
    setText(draft);
    const el = area.current;
    if (el) {
      el.focus();
      el.setSelectionRange(draft.length, draft.length);
    }
  }, [draftKey]);

  const edit = (value: string) => {
    setText(value);
    setDraft(draftKey, value);
  };

  const upload = (p: Pending) => {
    uploads.current.add(p.ctrl);
    onUpload(p.file, p.ctrl.signal)
      .then((attachment) => setFiles((f) => f.map((x) => (x.key === p.key ? { ...x, state: "done", attachment } : x))))
      .catch((e) => {
        if (p.ctrl.signal.aborted || (e as Error).name === "AbortError") return;
        setFiles((f) => f.map((x) => (x.key === p.key ? { ...x, state: "error" } : x)));
        onError(e instanceof ApiError ? e.message : `Caricamento di ${p.file.name} non riuscito.`);
      })
      .finally(() => uploads.current.delete(p.ctrl));
  };

  const addFiles = (list: FileList | File[]) => {
    for (const file of Array.from(list)) {
      if (!EXTENSIONS.some((extension) => file.name.toLowerCase().endsWith(extension))) {
        onError(`${file.name}: formato non supportato. Usa PDF, Word, Excel, CSV o un formato testuale supportato.`);
        continue;
      }
      if (file.size > UPLOAD_MAX_BYTES) {
        onError(`${file.name} supera 10 MB.`);
        continue;
      }
      const p: Pending = { key: crypto.randomUUID(), file, state: "uploading", ctrl: new AbortController() };
      setFiles((f) => [...f, p]);
      upload(p);
    }
  };

  const retryFile = (key: string) => {
    const old = files.find((x) => x.key === key);
    if (!old) return;
    const p: Pending = { ...old, state: "uploading", ctrl: new AbortController() };
    setFiles((f) => f.map((x) => (x.key === key ? p : x)));
    upload(p);
  };

  useImperativeHandle(ref, () => ({
    addFiles,
    focus: () => area.current?.focus(),
    setPrompt: (prompt) => {
      setText(prompt);
      setDraft(draftKey, prompt);
      area.current?.focus();
    },
  }));

  const removeFile = (key: string) =>
    setFiles((f) => {
      f.find((x) => x.key === key)?.ctrl.abort();
      return f.filter((x) => x.key !== key);
    });

  const uploading = files.some((f) => f.state === "uploading");
  const failed = files.some((f) => f.state === "error");
  const trimmed = text.trim();
  const tooLong = text.length > MESSAGE_MAX_CHARS;
  const canSend = !sending && !streaming && !uploading && !failed && !tooLong && trimmed.length > 0;

  const submit = async () => {
    if (!canSend) return;
    setSending(true);
    try {
      await onSend(trimmed, files.flatMap((f) => f.attachment ? [f.attachment] : []));
      edit("");
      setFiles([]);
    } catch (error) {
      onError(error instanceof Error ? error.message : "Invio non riuscito.");
    } finally {
      setSending(false);
    }
  };

  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "ArrowUp" && text === "" && onEditLast) {
      e.preventDefault();
      onEditLast();
      return;
    }
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <form
      className="composer"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      {files.length > 0 && (
        <div className="chips">
          {files.map((f) => (
            <AttachmentChip
              key={f.key}
              name={f.file.name}
              mime={f.file.type}
              size={f.file.size}
              state={f.state === "done" ? undefined : f.state}
              onRemove={() => removeFile(f.key)}
              onRetry={() => retryFile(f.key)}
            />
          ))}
        </div>
      )}

      <div className="composer-row">
        <button type="button" className="icon-btn" aria-label="Allega file" onClick={() => picker.current?.click()}>
          <IconPaperclip />
        </button>
        <input
          ref={picker}
          type="file"
          accept={ACCEPT}
          multiple
          hidden
          onChange={(e) => {
            if (e.target.files) addFiles(e.target.files);
            e.target.value = "";
          }}
        />

        <textarea
          ref={area}
          className="composer-input"
          rows={1}
          value={text}
          placeholder="Scrivi una domanda di ricerca…"
          aria-label="Messaggio"
          onChange={(e) => edit(e.target.value)}
          onKeyDown={onKey}
          onPaste={(e) => {
            if (e.clipboardData.files.length) {
              e.preventDefault();
              addFiles(e.clipboardData.files);
            }
          }}
        />

        {streaming ? (
          <button type="button" className="send-btn" onClick={onStop} aria-label="Interrompi risposta">
            <IconStop />
          </button>
        ) : (
          <button type="submit" className="send-btn" disabled={!canSend} aria-label="Invia">
            <IconArrowUp />
          </button>
        )}
      </div>

      {failed && <p className="composer-note">Riprova o rimuovi l'allegato non caricato per inviare.</p>}

      {text.length > MESSAGE_MAX_CHARS * 0.9 && (
        <p className={"composer-count" + (tooLong ? " over" : "")}>
          {text.length.toLocaleString("it-IT")} / {MESSAGE_MAX_CHARS.toLocaleString("it-IT")}
        </p>
      )}
    </form>
  );
}
