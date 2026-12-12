"""Voice-note transcription with Whisper (faster-whisper, CTranslate2).

WhatsApp voice notes are Ogg/Opus; faster-whisper decodes them through PyAV, so
no separate ffmpeg install is needed. The model detects Tamil, Hindi or English
by itself. Install with ``pip install '.[voice]'``.
"""

from __future__ import annotations

import io
from functools import lru_cache


class VoiceUnavailable(Exception):
    pass


@lru_cache
def _model(size: str):
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise VoiceUnavailable("Voice is not installed. Run: pip install '.[voice]'") from e
    return WhisperModel(size, device="auto", compute_type="int8")


def transcribe(audio: bytes, model_size: str = "small") -> dict:
    model = _model(model_size)
    segments, info = model.transcribe(io.BytesIO(audio), beam_size=5, vad_filter=True)
    text = " ".join(s.text.strip() for s in segments).strip()
    return {
        "text": text,
        "language": info.language,
        "probability": round(info.language_probability, 3),
    }
