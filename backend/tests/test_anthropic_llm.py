"""Checks the Claude request shape and response handling without calling the API."""

import json

import anthropic
import httpx2

from app.agent.graph import answer_question
from app.agent.llm import AnthropicLLM
from app.agent.toolspecs import ToolContext


def fake_api(responses, seen):
    def handler(request: httpx2.Request) -> httpx2.Response:
        seen.append((request.headers, json.loads(request.content)))
        return httpx2.Response(200, json=responses.pop(0))

    return handler


def message(content, stop_reason, usage=(1200, 60)):
    return {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {
            "input_tokens": usage[0],
            "output_tokens": usage[1],
            "cache_read_input_tokens": 0,
        },
    }


async def test_claude_tool_loop(settings, retriever, http):
    seen = []
    responses = [
        message(
            [
                {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": "search_advisories",
                    "input": {"query": "maize fall armyworm spray"},
                }
            ],
            "tool_use",
        ),
        message(
            [
                {
                    "type": "text",
                    "text": "Spray emamectin benzoate 5 SG at 0.4 g per litre into the whorl [S1].",
                }
            ],
            "end_turn",
        ),
    ]
    client = anthropic.AsyncAnthropic(
        api_key="test",
        http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(fake_api(responses, seen))),
    )
    llm = AnthropicLLM(settings, client=client)
    ctx = ToolContext(settings=settings, retriever=retriever, http=http)
    res = await answer_question(llm, ctx, "मक्का में फॉल आर्मीवर्म", model_for_cost="claude-opus-5-5")

    headers, first = seen[0]
    assert first["model"] == "claude-opus-5-5"
    assert first["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in headers["anthropic-beta"]
    assert first["output_config"] == {"effort": "low"}
    assert "Reply in Hindi" in first["system"]
    assert {t["name"] for t in first["tools"]} >= {"search_advisories", "get_weather"}

    second = seen[1][1]
    assert second["messages"][1]["content"][0]["type"] == "tool_use"
    assert second["messages"][2]["content"][0]["tool_use_id"] == "toolu_1"

    assert res["citations"][0]["doc_id"] == "maize-fall-armyworm"
    assert res["usage"]["input_tokens"] == 2400
    assert res["usage"]["cost_usd"] == round((2400 * 4 + 120 * 20) / 1e6, 6)


async def test_claude_refusal_is_handled(settings, retriever, http):
    seen = []
    client = anthropic.AsyncAnthropic(
        api_key="test",
        http_client=httpx2.AsyncClient(
            transport=httpx2.MockTransport(fake_api([message([], "refusal")], seen))
        ),
    )
    llm = AnthropicLLM(settings, client=client)
    ctx = ToolContext(settings=settings, retriever=retriever, http=http)
    res = await answer_question(llm, ctx, "something")
    assert res["answer"].startswith("Sorry")
    assert not res["citations"]
