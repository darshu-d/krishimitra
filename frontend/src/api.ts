export type Lang = "ta" | "hi" | "en";

export interface Citation {
  tag: string;
  doc_id: string;
  title: string;
  section: string;
  source: string;
  url: string;
  text: string;
}

export interface ToolRun {
  tool: string;
  input: Record<string, unknown>;
  error: boolean;
  ms: number;
}

export interface ChatResult {
  answer: string;
  language: Lang;
  citations: Citation[];
  grounded: boolean;
  tools: ToolRun[];
  tool_outputs: Record<string, Record<string, unknown>>;
  latency_ms: number;
  usage: { cost_usd?: number };
  transcript?: { text: string; language: string };
}

async function handle(res: Response): Promise<ChatResult> {
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
    } catch {
      /* keep the status text */
    }
    throw new Error(detail);
  }
  return res.json();
}

export function askText(message: string, language?: Lang): Promise<ChatResult> {
  return fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, language }),
  }).then(handle);
}

export function askPhoto(image: File, message: string, language?: Lang): Promise<ChatResult> {
  const form = new FormData();
  form.append("image", image);
  if (message) form.append("message", message);
  if (language) form.append("language", language);
  return fetch("/api/chat/photo", { method: "POST", body: form }).then(handle);
}

export function askVoice(audio: Blob, image?: File): Promise<ChatResult> {
  const form = new FormData();
  form.append("audio", audio, "voice.webm");
  if (image) form.append("image", image);
  return fetch("/api/chat/voice", { method: "POST", body: form }).then(handle);
}
