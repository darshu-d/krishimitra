import { useEffect, useRef, useState } from "react";
import { askPhoto, askText, askVoice, type ChatResult, type Lang } from "./api";
import { Answer } from "./Answer";
import { EXAMPLES, UI } from "./i18n";

type Turn =
  | { role: "user"; text: string; image?: string }
  | { role: "bot"; result: ChatResult }
  | { role: "error"; text: string };

export default function App() {
  const [lang, setLang] = useState<Lang>("en");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [text, setText] = useState("");
  const [photo, setPhoto] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [recording, setRecording] = useState(false);
  const recorder = useRef<MediaRecorder | null>(null);
  const bottom = useRef<HTMLDivElement>(null);
  const t = UI[lang];

  useEffect(() => {
    // Braces matter: newer browsers return a Promise from scrollIntoView, and React
    // would try to call a returned value as the effect's cleanup function.
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns, busy]);

  async function run(userTurn: Turn, call: () => Promise<ChatResult>) {
    setTurns((ts) => [...ts, userTurn]);
    setBusy(true);
    try {
      const result = await call();
      if (result.language) setLang(result.language);
      setTurns((ts) => [...ts, { role: "bot", result }]);
    } catch (e) {
      setTurns((ts) => [...ts, { role: "error", text: (e as Error).message }]);
    } finally {
      setBusy(false);
    }
  }

  function send(question = text) {
    const q = question.trim();
    if (busy || (!q && !photo)) return;
    const img = photo;
    setText("");
    setPhoto(null);
    if (img) {
      run({ role: "user", text: q, image: URL.createObjectURL(img) }, () => askPhoto(img, q, lang));
    } else {
      run({ role: "user", text: q }, () => askText(q));
    }
  }

  async function toggleRecording() {
    if (recording) {
      recorder.current?.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      const parts: Blob[] = [];
      rec.ondataavailable = (e) => parts.push(e.data);
      rec.onstop = () => {
        stream.getTracks().forEach((tr) => tr.stop());
        setRecording(false);
        const img = photo;
        setPhoto(null);
        const audio = new Blob(parts, { type: rec.mimeType });
        run({ role: "user", text: "🎙 …", image: img ? URL.createObjectURL(img) : undefined },
          () => askVoice(audio, img ?? undefined));
      };
      recorder.current = rec;
      rec.start();
      setRecording(true);
    } catch (e) {
      setTurns((ts) => [...ts, { role: "error", text: `Microphone: ${(e as Error).message}` }]);
    }
  }

  return (
    <div className="app">
      <header>
        <div>
          <h1>🌾 {t.title}</h1>
          <p>{t.subtitle}</p>
        </div>
        <select value={lang} onChange={(e) => setLang(e.target.value as Lang)} aria-label="language">
          <option value="ta">தமிழ்</option>
          <option value="hi">हिंदी</option>
          <option value="en">English</option>
        </select>
      </header>

      <main>
        {turns.length === 0 && (
          <div className="examples">
            {EXAMPLES[lang].map((q) => (
              <button key={q} onClick={() => send(q)}>{q}</button>
            ))}
          </div>
        )}
        {turns.map((turn, i) =>
          turn.role === "user" ? (
            <div key={i} className="bubble user">
              {turn.image && <img src={turn.image} alt="leaf" />}
              {turn.text}
            </div>
          ) : turn.role === "bot" ? (
            <Answer key={i} result={turn.result} />
          ) : (
            <div key={i} className="bubble error">⚠️ {turn.text}</div>
          ),
        )}
        {busy && <div className="bubble bot thinking">{t.thinking}</div>}
        <div ref={bottom} />
      </main>

      <footer>
        {photo && (
          <div className="attached">
            🍃 {photo.name} <button onClick={() => setPhoto(null)} aria-label="remove photo">✕</button>
          </div>
        )}
        <form onSubmit={(e) => { e.preventDefault(); send(); }}>
          <label className="icon" title={t.photo}>
            📷
            <input type="file" accept="image/*" capture="environment" hidden
              onChange={(e) => setPhoto(e.target.files?.[0] ?? null)} />
          </label>
          <input value={text} onChange={(e) => setText(e.target.value)} placeholder={t.placeholder}
            disabled={busy} />
          <button type="button" className={`icon ${recording ? "rec" : ""}`} onClick={toggleRecording}
            disabled={busy} title={recording ? t.stop : t.record}>
            {recording ? "⏹" : "🎙"}
          </button>
          <button type="submit" disabled={busy || (!text.trim() && !photo)}>{t.send}</button>
        </form>
      </footer>
    </div>
  );
}
