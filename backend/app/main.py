"""FastAPI app: web chat API, voice and photo endpoints, and the WhatsApp webhook."""

from __future__ import annotations

import json
import logging
from contextlib import asynccontextmanager
from typing import Annotated

import httpx
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from . import __version__
from .agent.graph import answer_question
from .agent.llm import LLM, make_llm
from .agent.toolspecs import ToolContext
from .channels.whatsapp import WhatsAppClient, format_for_whatsapp, parse_webhook, verify_signature
from .config import Settings, get_settings
from .rag.index import get_retriever
from .voice import VoiceUnavailable, transcribe

log = logging.getLogger("krishimitra")

MAX_UPLOAD = 10 * 1024 * 1024


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.http = httpx.AsyncClient(timeout=settings.http_timeout)
    app.state.llm = make_llm(settings)
    get_retriever()  # build the index at startup, not on the first question
    yield
    await app.state.http.aclose()


app = FastAPI(title="KrishiMitra", version=__version__, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


def settings_dep() -> Settings:
    return get_settings()


SettingsDep = Annotated[Settings, Depends(settings_dep)]


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    language: str | None = Field(default=None, pattern="^(ta|hi|en)$")
    sensors: dict | None = None


async def _run(
    request: Request,
    settings: Settings,
    question: str,
    lang: str | None = None,
    image: bytes | None = None,
    sensors: dict | None = None,
) -> dict:
    llm: LLM = request.app.state.llm
    ctx = ToolContext(
        settings=settings,
        retriever=get_retriever(),
        http=request.app.state.http,
        image=image,
        sensors=sensors,
    )
    return await answer_question(
        llm,
        ctx,
        question,
        lang,  # type: ignore[arg-type]
        settings.max_agent_steps,
        settings.anthropic_model,
    )


@app.get("/api/health")
async def health(request: Request, settings: SettingsDep) -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "llm": request.app.state.llm.name,
        "store": settings.store,
        "chunks": get_retriever().store.count(),
        "leaf_model": settings.leaf_model_path.exists(),
    }


@app.post("/api/chat")
async def chat(body: ChatRequest, request: Request, settings: SettingsDep) -> dict:
    return await _run(request, settings, body.message, body.language, sensors=body.sensors)


async def _read(upload: UploadFile) -> bytes:
    data = await upload.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File too large (max 10 MB)")
    return data


@app.post("/api/chat/photo")
async def chat_photo(
    request: Request,
    settings: SettingsDep,
    image: Annotated[UploadFile, File()],
    message: Annotated[str, Form()] = "What is wrong with this leaf?",
    language: Annotated[str | None, Form()] = None,
) -> dict:
    return await _run(request, settings, message, language, image=await _read(image))


@app.post("/api/chat/voice")
async def chat_voice(
    request: Request,
    settings: SettingsDep,
    audio: Annotated[UploadFile, File()],
    image: Annotated[UploadFile | None, File()] = None,
) -> dict:
    try:
        heard = transcribe(await _read(audio), settings.whisper_model)
    except VoiceUnavailable as e:
        raise HTTPException(503, str(e)) from e
    if not heard["text"]:
        raise HTTPException(422, "Could not hear any speech in the recording")
    lang = heard["language"] if heard["language"] in ("ta", "hi", "en") else None
    img = await _read(image) if image else None
    result = await _run(request, settings, heard["text"], lang, image=img)
    return {**result, "transcript": heard}


@app.post("/api/search")
async def search(body: ChatRequest, settings: SettingsDep) -> dict:
    hits = get_retriever().search(body.message, k=settings.top_k)
    return {"results": [h.to_dict() for h in hits]}


# --- WhatsApp -----------------------------------------------------------------


@app.get("/webhooks/whatsapp", response_class=PlainTextResponse)
async def whatsapp_verify(request: Request, settings: SettingsDep) -> str:
    p = request.query_params
    if (
        p.get("hub.mode") == "subscribe"
        and p.get("hub.verify_token") == settings.whatsapp_verify_token
    ):
        return p.get("hub.challenge", "")
    raise HTTPException(403, "Verification failed")


@app.post("/webhooks/whatsapp")
async def whatsapp_incoming(
    request: Request, background: BackgroundTasks, settings: SettingsDep
) -> dict:
    body = await request.body()
    if not verify_signature(
        settings.whatsapp_app_secret, body, request.headers.get("X-Hub-Signature-256")
    ):
        raise HTTPException(401, "Bad signature")
    messages = parse_webhook(json.loads(body or b"{}"))
    # Acknowledge at once (Meta retries slow webhooks) and answer in the background.
    for msg in messages:
        background.add_task(_handle_whatsapp, request, settings, msg)
    return {"received": len(messages)}


async def _handle_whatsapp(request: Request, settings: Settings, msg) -> None:
    wa = WhatsAppClient(
        settings.whatsapp_token,
        settings.whatsapp_phone_number_id,
        settings.whatsapp_api_version,
        request.app.state.http,
    )
    try:
        question, image, lang = msg.text, None, None
        if msg.kind == "audio":
            heard = transcribe(await wa.download_media(msg.media_id), settings.whisper_model)
            question = heard["text"]
            lang = heard["language"] if heard["language"] in ("ta", "hi", "en") else None
        elif msg.kind == "image":
            image = await wa.download_media(msg.media_id)
            question = msg.text or "What is wrong with this leaf? What should I do?"
        elif msg.kind == "other" or not question:
            await wa.send_text(
                msg.sender,
                "Please send a text, a voice note or a leaf photo. தமிழ் / हिंदी / English",
                msg.message_id,
            )
            return
        result = await _run(request, settings, question, lang, image=image)
        await wa.send_text(msg.sender, format_for_whatsapp(result), msg.message_id)
    except Exception:  # never let one bad message kill the worker
        log.exception("WhatsApp message %s failed", msg.message_id)
        try:
            await wa.send_text(msg.sender, "Sorry, something went wrong. Please try again.")
        except httpx.HTTPError:
            pass
