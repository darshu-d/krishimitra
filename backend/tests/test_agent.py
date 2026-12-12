import json

from app.agent.graph import answer_question
from app.agent.llm import AgentTurn, ToolCall
from app.agent.toolspecs import TOOLS, ToolContext


def ctx(settings, retriever, http, **kw):
    return ToolContext(settings=settings, retriever=retriever, http=http, **kw)


async def test_offline_advisory_answer_is_cited(settings, retriever, http):
    from app.agent.offline import OfflineLLM

    res = await answer_question(
        OfflineLLM(),
        ctx(settings, retriever, http),
        "Wheat leaves have yellow powdery stripes. What should I spray?",
    )
    assert res["grounded"]
    assert res["citations"][0]["doc_id"] == "wheat-yellow-rust"
    assert "propiconazole" in res["answer"].lower()
    assert "[S1]" in res["answer"]


async def test_offline_routes_weather_and_price(settings, retriever, http):
    from app.agent.offline import OfflineLLM

    res = await answer_question(
        OfflineLLM(),
        ctx(settings, retriever, http),
        "Will it rain in Madurai? Also tomato price in Madurai mandi",
    )
    called = {t["tool"] for t in res["tools"]}
    assert {"get_weather", "get_mandi_price"} <= called
    assert "Open-Meteo" in res["answer"] and "Agmarknet" in res["answer"]


async def test_offline_says_when_it_does_not_know(settings, retriever, http):
    from app.agent.offline import OfflineLLM

    res = await answer_question(
        OfflineLLM(), ctx(settings, retriever, http), "Which saffron variety is best for Kashmir?"
    )
    assert not res["citations"]
    assert "KVK" in res["answer"]


async def test_language_is_detected(settings, retriever, http):
    from app.agent.offline import OfflineLLM

    res = await answer_question(
        OfflineLLM(), ctx(settings, retriever, http), "மக்காச்சோளத்தில் படைப்புழு தாக்குதல்"
    )
    assert res["language"] == "ta"


class ScriptedLLM:
    """Plays back Claude-style turns, recording what it was sent."""

    name = "scripted"

    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []

    async def step(self, system, messages, tools):
        self.seen.append((system, [dict(m) for m in messages], tools))
        return self.turns.pop(0)


def tool_turn(*calls):
    content = [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in calls]
    return AgentTurn("", list(calls), content, {"input_tokens": 1000, "output_tokens": 50})


async def test_tool_loop_feeds_results_back_and_keeps_used_citations(settings, retriever, http):
    llm = ScriptedLLM(
        [
            tool_turn(
                ToolCall("t1", "search_advisories", {"query": "paddy blast"}),
                ToolCall("t2", "get_weather", {"district": "Thanjavur", "days": 2}),
            ),
            AgentTurn(
                "Spray tricyclazole 0.6 g per litre [S1]. Rain is likely on Sunday.",
                [],
                [{"type": "text", "text": "..."}],
                {"input_tokens": 2000, "output_tokens": 80},
            ),
        ]
    )
    res = await answer_question(
        llm, ctx(settings, retriever, http), "நெல் குலை நோய்", model_for_cost="claude-opus-5-5"
    )
    # System prompt asks for the farmer's language.
    assert "Reply in Tamil" in llm.seen[0][0]
    # Both tool results come back in one user message, in call order.
    results = llm.seen[1][1][-1]["content"]
    assert [r["tool_use_id"] for r in results] == ["t1", "t2"]
    assert json.loads(results[0]["content"])["results"][0]["tag"] == "S1"
    # Only S1 is cited, so only S1 is returned as a citation.
    assert [c["tag"] for c in res["citations"]] == ["S1"]
    assert res["usage"]["input_tokens"] == 3000
    assert res["usage"]["cost_usd"] > 0


async def test_tool_errors_are_reported_to_the_model(settings, retriever, http):
    llm = ScriptedLLM(
        [
            tool_turn(ToolCall("t1", "diagnose_leaf", {})),
            AgentTurn("Please send a photo.", [], [{"type": "text", "text": "..."}]),
        ]
    )
    res = await answer_question(llm, ctx(settings, retriever, http), "what is wrong with my leaf")
    result = llm.seen[1][1][-1]["content"][0]
    assert result["is_error"] is True
    assert "photo" in json.loads(result["content"])["error"]
    assert res["tools"][0]["error"] is True


async def test_agent_loop_is_capped(settings, retriever, http):
    loop = [tool_turn(ToolCall(f"t{i}", "search_advisories", {"query": "x"})) for i in range(10)]
    llm = ScriptedLLM(loop)
    res = await answer_question(llm, ctx(settings, retriever, http), "loop", max_steps=3)
    assert len(llm.seen) == 3
    assert "could not finish" in res["answer"]


def test_tool_schemas_are_strict():
    for t in TOOLS:
        api = t.to_api()
        assert api["strict"] is True
        assert api["input_schema"]["additionalProperties"] is False
        assert set(api["input_schema"]["required"]) == set(api["input_schema"]["properties"])
