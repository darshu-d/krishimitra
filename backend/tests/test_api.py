import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app import main
from app.channels.whatsapp import format_for_whatsapp, parse_webhook, verify_signature
from app.mock_http import handler


@pytest.fixture
def client(monkeypatch):
    import httpx

    with TestClient(main.app) as c:
        main.app.state.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        yield c


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["chunks"] > 0 and body["llm"] == "offline"


def test_chat(client):
    r = client.post("/api/chat", json={"message": "How do I make vermicompost?"})
    assert r.status_code == 200
    body = r.json()
    assert body["citations"][0]["doc_id"] == "vermicompost"
    assert body["latency_ms"] >= 0


def test_chat_validates_input(client):
    assert client.post("/api/chat", json={"message": ""}).status_code == 422
    assert client.post("/api/chat", json={"message": "hi", "language": "fr"}).status_code == 422


def test_chat_with_sensor_readings(client):
    r = client.post(
        "/api/chat",
        json={
            "message": "Should I irrigate my tomato?",
            "sensors": {"soil_moisture_pct": 15, "crop": "tomato"},
        },
    )
    out = r.json()["tool_outputs"]["irrigation_advice"]
    assert out["decision"] == "irrigate"


def test_photo_without_model_explains(client):
    r = client.post("/api/chat/photo", files={"image": ("leaf.jpg", b"not-an-image", "image/jpeg")})
    assert r.status_code == 200
    assert r.json()["tools"][0] == {
        "tool": "diagnose_leaf",
        "input": {},
        "error": True,
        "ms": r.json()["tools"][0]["ms"],
    }


def test_search(client):
    r = client.post("/api/search", json={"message": "pink bollworm pheromone trap"})
    assert r.json()["results"][0]["doc_id"] == "cotton-pink-bollworm"


def test_whatsapp_verification(client, settings):
    ok = client.get(
        "/webhooks/whatsapp",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": settings.whatsapp_verify_token,
            "hub.challenge": "1158201444",
        },
    )
    assert ok.text == "1158201444"
    bad = client.get(
        "/webhooks/whatsapp", params={"hub.mode": "subscribe", "hub.verify_token": "nope"}
    )
    assert bad.status_code == 403


WEBHOOK = {
    "entry": [
        {
            "changes": [
                {
                    "value": {
                        "messages": [
                            {
                                "from": "919800000001",
                                "id": "wamid.1",
                                "type": "text",
                                "text": {"body": "hello"},
                            },
                            {
                                "from": "919800000002",
                                "id": "wamid.2",
                                "type": "audio",
                                "audio": {"id": "media-9"},
                            },
                            {
                                "from": "919800000003",
                                "id": "wamid.3",
                                "type": "image",
                                "image": {"id": "media-7", "caption": "tomato leaf"},
                            },
                            {
                                "from": "919800000004",
                                "id": "wamid.4",
                                "type": "sticker",
                                "sticker": {},
                            },
                        ]
                    }
                }
            ]
        }
    ]
}


def test_parse_webhook():
    msgs = parse_webhook(WEBHOOK)
    assert [m.kind for m in msgs] == ["text", "audio", "image", "other"]
    assert msgs[1].media_id == "media-9" and msgs[2].text == "tomato leaf"


def test_signature():
    body = b'{"a":1}'
    sig = "sha256=" + hmac.new(b"secret", body, hashlib.sha256).hexdigest()
    assert verify_signature("secret", body, sig)
    assert not verify_signature("secret", body, "sha256=deadbeef")
    assert not verify_signature("secret", body, None)
    assert verify_signature("", body, None)  # not configured: allowed (local testing)


def test_webhook_answers_text_message(client, monkeypatch):
    sent = []

    async def fake_send(self, to, body, reply_to=""):
        sent.append((to, body))

    monkeypatch.setattr("app.channels.whatsapp.WhatsAppClient.send_text", fake_send)
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "919800000001",
                                    "id": "wamid.9",
                                    "type": "text",
                                    "text": {"body": "How to control fall armyworm in maize?"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    r = client.post("/webhooks/whatsapp", content=json.dumps(payload))
    assert r.json() == {"received": 1}
    assert sent and sent[0][0] == "919800000001"
    assert "Sources:" in sent[0][1]


def test_format_for_whatsapp():
    text = format_for_whatsapp(
        {
            "answer": "Do X [S1]",
            "citations": [{"tag": "S1", "title": "Paddy blast", "source": "TNAU"}],
        }
    )
    assert text.endswith("[S1] Paddy blast (TNAU)")
