"""LLM backends behind one small interface.

``AnthropicLLM`` calls Claude with tool use. ``OfflineLLM`` (offline.py) is a
deterministic stand-in so the whole pipeline runs and is testable without an
API key.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from ..config import Settings


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict[str, Any]


@dataclass
class AgentTurn:
    text: str
    tool_calls: list[ToolCall]
    assistant_content: Any  # appended to the transcript unchanged
    usage: dict[str, int] = field(default_factory=dict)
    stop_reason: str = ""


class LLM(Protocol):
    name: str

    async def step(self, system: str, messages: list[dict], tools: list[dict]) -> AgentTurn: ...


# Rough cost table (USD per million tokens) for the cost-per-query figure.
PRICES = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


def estimate_cost_usd(model: str, usage: dict[str, int]) -> float:
    inp, out = PRICES.get(model, (0.0, 0.0))
    cached = usage.get("cache_read_input_tokens", 0)
    return round(
        (
            usage.get("input_tokens", 0) * inp
            + cached * inp * 0.1
            + usage.get("output_tokens", 0) * out
        )
        / 1e6,
        6,
    )


class AnthropicLLM:
    def __init__(self, settings: Settings, client=None) -> None:
        import anthropic

        self.client = client or anthropic.AsyncAnthropic()
        self.model = settings.anthropic_model
        self.effort = settings.anthropic_effort
        self.name = f"anthropic:{self.model}"

    async def step(self, system: str, messages: list[dict], tools: list[dict]) -> AgentTurn:
        resp = await self.client.beta.messages.create(
            model=self.model,
            max_tokens=16000,
            system=system,
            tools=tools,
            messages=messages,
            output_config={"effort": self.effort},
            cache_control={"type": "ephemeral"},
            # If a safety classifier declines, re-run on a fallback model in the same call.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        text = "".join(b.text for b in resp.content if b.type == "text")
        calls = [
            ToolCall(b.id, b.name, dict(b.input)) for b in resp.content if b.type == "tool_use"
        ]
        if resp.stop_reason == "refusal":
            text = text or "Sorry, I can't help with that request."
            calls = []
        u = resp.usage
        usage = {
            "input_tokens": u.input_tokens or 0,
            "output_tokens": u.output_tokens or 0,
            "cache_read_input_tokens": u.cache_read_input_tokens or 0,
        }
        return AgentTurn(text, calls, resp.content, usage, resp.stop_reason or "")


def make_llm(settings: Settings) -> LLM:
    if settings.llm_provider == "anthropic":
        return AnthropicLLM(settings)
    from .offline import OfflineLLM

    return OfflineLLM()
