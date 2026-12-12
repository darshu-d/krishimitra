import { useState } from "react";
import type { ChatResult, Citation } from "./api";
import { TOOL_LABELS, UI } from "./i18n";

const CITE = /(\[S\d+\])/g;

/** Renders answer text, turning [S1] markers into buttons that open the source. */
export function AnswerText({ text, onCite }: { text: string; onCite: (tag: string) => void }) {
  return (
    <p className="answer">
      {text.split(CITE).map((part, i) => {
        const m = part.match(/^\[(S\d+)\]$/);
        if (m) {
          return (
            <button key={i} className="cite" onClick={() => onCite(m[1])} aria-label={`source ${m[1]}`}>
              {m[1]}
            </button>
          );
        }
        return <span key={i}>{part}</span>;
      })}
    </p>
  );
}

export function Answer({ result }: { result: ChatResult }) {
  const t = UI[result.language] ?? UI.en;
  const [open, setOpen] = useState<string | null>(null);
  const opened: Citation | undefined = result.citations.find((c) => c.tag === open);

  return (
    <div className="bubble bot">
      {result.transcript && (
        <p className="heard">
          🎙 {t.heard}: “{result.transcript.text}”
        </p>
      )}
      <AnswerText text={result.answer} onCite={(tag) => setOpen(open === tag ? null : tag)} />
      {!result.grounded && <p className="warn">{t.unsure}</p>}

      {result.citations.length > 0 && (
        <div className="sources">
          <span className="label">{t.sources}:</span>
          {result.citations.map((c) => (
            <button key={c.tag} className={`chip ${open === c.tag ? "on" : ""}`}
              onClick={() => setOpen(open === c.tag ? null : c.tag)}>
              {c.tag} · {c.title}
            </button>
          ))}
        </div>
      )}
      {opened && (
        <blockquote className="passage">
          <strong>{opened.title}{opened.section ? ` — ${opened.section}` : ""}</strong>
          <span className="src">{opened.source}</span>
          <p>{opened.text}</p>
        </blockquote>
      )}

      <div className="meta">
        {result.tools.map((tr, i) => (
          <span key={i} className={`tool ${tr.error ? "err" : ""}`} title={JSON.stringify(tr.input)}>
            {TOOL_LABELS[tr.tool] ?? tr.tool}
          </span>
        ))}
        <span className="timing">{(result.latency_ms / 1000).toFixed(1)} s</span>
      </div>
    </div>
  );
}
