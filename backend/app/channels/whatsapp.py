"""WhatsApp Cloud API: webhook parsing, signature check, media download, replies."""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass

import httpx

GRAPH = "https://graph.facebook.com"


@dataclass
class IncomingMessage:
    sender: str
    kind: str  # text | audio | image | other
    text: str = ""
    media_id: str = ""
    message_id: str = ""


def verify_signature(app_secret: str, body: bytes, header: str | None) -> bool:
    """Check X-Hub-Signature-256. Skipped (True) when no app secret is configured."""
    if not app_secret:
        return True
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def parse_webhook(payload: dict) -> list[IncomingMessage]:
    out: list[IncomingMessage] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            for m in change.get("value", {}).get("messages", []) or []:
                kind = m.get("type", "other")
                msg = IncomingMessage(
                    sender=m.get("from", ""), kind=kind, message_id=m.get("id", "")
                )
                if kind == "text":
                    msg.text = m.get("text", {}).get("body", "")
                elif kind in ("audio", "image"):
                    media = m.get(kind, {})
                    msg.media_id = media.get("id", "")
                    msg.text = media.get("caption", "")
                else:
                    msg.kind = "other"
                out.append(msg)
    return out


class WhatsAppClient:
    def __init__(
        self, token: str, phone_number_id: str, version: str, http: httpx.AsyncClient
    ) -> None:
        self.token, self.phone_number_id, self.version, self.http = (
            token,
            phone_number_id,
            version,
            http,
        )

    @property
    def _auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    async def download_media(self, media_id: str) -> bytes:
        meta = await self.http.get(f"{GRAPH}/{self.version}/{media_id}", headers=self._auth)
        meta.raise_for_status()
        blob = await self.http.get(meta.json()["url"], headers=self._auth)
        blob.raise_for_status()
        return blob.content

    async def send_text(self, to: str, body: str, reply_to: str = "") -> None:
        payload: dict = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": body[:4096], "preview_url": False},
        }
        if reply_to:
            payload["context"] = {"message_id": reply_to}
        r = await self.http.post(
            f"{GRAPH}/{self.version}/{self.phone_number_id}/messages",
            headers=self._auth,
            json=payload,
        )
        r.raise_for_status()


def format_for_whatsapp(result: dict) -> str:
    """Answer text plus a short numbered source list WhatsApp can show."""
    text = result["answer"]
    if result.get("citations"):
        lines = [
            f"[{c['tag']}] {c['title']}" + (f" ({c['source']})" if c.get("source") else "")
            for c in result["citations"]
        ]
        text += "\n\nSources:\n" + "\n".join(lines)
    return text
