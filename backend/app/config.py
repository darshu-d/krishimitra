"""Runtime settings, read from environment variables (or a .env file)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="KM_", extra="ignore")

    # LLM. "anthropic" calls the Claude API; "offline" is a deterministic rule-based
    # planner and extractive answerer used for tests, CI and demos without a key.
    llm_provider: Literal["anthropic", "offline"] = "offline"
    anthropic_model: str = "claude-opus-5-5"
    anthropic_effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"
    max_agent_steps: int = 6

    # Retrieval
    store: Literal["memory", "postgres"] = "memory"
    database_url: str = "postgresql://krishimitra:krishimitra@localhost:5432/krishimitra"
    embedder: Literal["hash", "fastembed"] = "hash"
    fastembed_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    advisories_dir: Path = ROOT / "data" / "advisories"
    top_k: int = 4
    chunk_size: int = 700
    chunk_overlap: int = 120

    # Tools
    data_gov_api_key: str = ""  # https://data.gov.in -> My Account -> API key
    leaf_model_path: Path = ROOT / "models" / "mmnet.tflite"
    leaf_labels_path: Path = ROOT / "models" / "labels.json"
    http_timeout: float = 10.0

    # Voice
    whisper_model: str = "small"

    # WhatsApp Cloud API
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "krishimitra-verify"
    whatsapp_app_secret: str = ""
    whatsapp_api_version: str = "v21.0"

    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:8080"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
