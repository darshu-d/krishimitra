"""The agent as a LangGraph state machine.

    prepare ──► agent ──(tool calls?)──► tools ──► agent ... ──► finalize ──► END

* ``prepare`` detects the language and builds the first user message (noting
  any attached photo or sensor readings).
* ``agent`` asks the LLM what to do next: call tools, or answer.
* ``tools`` runs every requested tool concurrently and returns all results in
  one message, so the model can ask for weather, prices and an advisory search
  in a single turn.
* ``finalize`` keeps only the citations the answer actually uses and flags
  answers with no grounding.

The loop is capped by ``max_agent_steps`` so a confused model cannot loop forever.
"""

from __future__ import annotations

import asyncio
import re
import time
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from ..lang import LANG_NAMES, Lang, detect_language
from .llm import LLM, AgentTurn, estimate_cost_usd
from .prompts import SYSTEM_PROMPT
from .toolspecs import TOOLS, ToolContext, as_text, run_tool


class AgentState(TypedDict, total=False):
    question: str
    lang: Lang
    messages: list[dict[str, Any]]
    last_turn: AgentTurn | None
    steps: int
    tool_log: list[dict[str, Any]]
    usage: dict[str, int]
    answer: str
    citations: list[dict[str, Any]]
    grounded: bool


_CITE = re.compile(r"\[S(\d+)\]")


def build_graph(llm: LLM, ctx: ToolContext, max_steps: int = 6):
    tool_defs = [t.to_api() for t in TOOLS]

    async def prepare(state: AgentState) -> AgentState:
        q = state["question"].strip()
        lang = state.get("lang") or detect_language(q)
        notes = []
        if ctx.image:
            notes.append("[photo attached]")
        if ctx.sensors:
            notes.append(f"[sensor readings attached] {ctx.sensors}")
        content = q + ("\n" + "\n".join(notes) if notes else "")
        return {
            "lang": lang,
            "messages": [{"role": "user", "content": content}],
            "steps": 0,
            "tool_log": [],
            "usage": {},
        }

    async def agent(state: AgentState) -> AgentState:
        system = SYSTEM_PROMPT.format(language=LANG_NAMES[state["lang"]])
        turn = await llm.step(system, state["messages"], tool_defs)
        usage = dict(state["usage"])
        for k, v in turn.usage.items():
            usage[k] = usage.get(k, 0) + v
        return {
            "last_turn": turn,
            "messages": [
                *state["messages"],
                {"role": "assistant", "content": turn.assistant_content},
            ],
            "steps": state["steps"] + 1,
            "usage": usage,
        }

    async def tools(state: AgentState) -> AgentState:
        calls = state["last_turn"].tool_calls  # type: ignore[union-attr]
        started = time.perf_counter()
        results = await asyncio.gather(*(run_tool(c.name, c.input, ctx) for c in calls))
        elapsed = round((time.perf_counter() - started) * 1000)
        blocks, log = [], list(state["tool_log"])
        for call, (result, is_error) in zip(calls, results, strict=True):
            blocks.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.id,
                    "content": as_text(result),
                    "is_error": is_error,
                }
            )
            log.append(
                {
                    "tool": call.name,
                    "input": call.input,
                    "error": is_error,
                    "output": result,
                    "ms": elapsed,
                }
            )
        return {
            "messages": [*state["messages"], {"role": "user", "content": blocks}],
            "tool_log": log,
        }

    async def finalize(state: AgentState) -> AgentState:
        turn = state.get("last_turn")
        answer = (turn.text if turn else "").strip()
        if not answer:
            answer = (
                "Sorry, I could not finish answering. Please ask again, or contact your "
                "nearest Krishi Vigyan Kendra (KVK)."
            )
        used = {f"S{n}" for n in _CITE.findall(answer)}
        citations = [s for s in ctx.sources if s["tag"] in used]
        live = any(not t["error"] and t["tool"] != "search_advisories" for t in state["tool_log"])
        return {"answer": answer, "citations": citations, "grounded": bool(citations) or live}

    def route(state: AgentState) -> str:
        turn = state["last_turn"]
        if turn and turn.tool_calls and state["steps"] < max_steps:
            return "tools"
        return "finalize"

    g = StateGraph(AgentState)
    g.add_node("prepare", prepare)
    g.add_node("agent", agent)
    g.add_node("tools", tools)
    g.add_node("finalize", finalize)
    g.set_entry_point("prepare")
    g.add_edge("prepare", "agent")
    g.add_conditional_edges("agent", route, {"tools": "tools", "finalize": "finalize"})
    g.add_edge("tools", "agent")
    g.add_edge("finalize", END)
    return g.compile()


async def answer_question(
    llm: LLM,
    ctx: ToolContext,
    question: str,
    lang: Lang | None = None,
    max_steps: int = 6,
    model_for_cost: str = "",
) -> dict[str, Any]:
    started = time.perf_counter()
    graph = build_graph(llm, ctx, max_steps)
    init: AgentState = {"question": question}
    if lang:
        init["lang"] = lang
    state = await graph.ainvoke(init)
    usage = state.get("usage", {})
    return {
        "answer": state["answer"],
        "language": state["lang"],
        "citations": state["citations"],
        "grounded": state["grounded"],
        "tools": [{k: t[k] for k in ("tool", "input", "error", "ms")} for t in state["tool_log"]],
        "tool_outputs": {t["tool"]: t["output"] for t in state["tool_log"]},
        "usage": {**usage, "cost_usd": estimate_cost_usd(model_for_cost, usage)},
        "latency_ms": round((time.perf_counter() - started) * 1000),
        "llm": llm.name,
    }
