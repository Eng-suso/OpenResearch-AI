import { SUGGESTIONS } from "../config";

export function EmptyState({ onPick }: { onPick: (prompt: string) => void }) {
  return (
    <div className="empty">
      <span className="hero-mark" aria-hidden="true">✦</span>
      <h1 className="headline">Cosa vuoi indagare?</h1>
      <p className="lead">Parti da una domanda di ricerca o scegli un esempio.</p>
      <ul className="suggestions">
        {SUGGESTIONS.map((s, i) => (
          <li key={s.title} style={{ animationDelay: `${120 + i * 60}ms` }}>
            <button type="button" className="card suggestion" onClick={() => onPick(s.prompt)}>
              <span className="suggestion-title">{s.title}</span>
              <span className="suggestion-text">{s.prompt}</span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
