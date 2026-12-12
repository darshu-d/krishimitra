"""A deterministic, rule-based stand-in for the LLM.

It plans tool calls from keywords and composes an extractive answer from tool
results, with the same transcript format as Claude. It is not a chatbot: it
exists so tests, CI, the eval harness and a key-less demo exercise the real
graph, tools and retrieval end to end.
"""

from __future__ import annotations

import json
import re

from ..lang import GLOSSARY, expand_query
from ..rag.rerank import content_terms
from .llm import AgentTurn, ToolCall

WEATHER_WORDS = {"weather", "rain", "forecast", "temperature", "மழை", "வானிலை", "बारिश", "मौसम"}
PRICE_WORDS = {"price", "rate", "mandi", "market", "விலை", "சந்தை", "भाव", "दाम", "मंडी"}
IRRIGATION_WORDS = {
    "irrigate",
    "irrigation",
    "water",
    "moisture",
    "நீர்ப்பாசனம்",
    "தண்ணீர்",
    "सिंचाई",
    "पानी",
}

PLACES = [
    "Ariyalur",
    "Chengalpattu",
    "Chennai",
    "Coimbatore",
    "Cuddalore",
    "Dharmapuri",
    "Dindigul",
    "Erode",
    "Kallakurichi",
    "Kanchipuram",
    "Kanyakumari",
    "Karur",
    "Krishnagiri",
    "Madurai",
    "Mayiladuthurai",
    "Nagapattinam",
    "Namakkal",
    "Nilgiris",
    "Perambalur",
    "Pudukkottai",
    "Ramanathapuram",
    "Ranipet",
    "Salem",
    "Sivaganga",
    "Tenkasi",
    "Thanjavur",
    "Theni",
    "Thoothukudi",
    "Tiruchirappalli",
    "Trichy",
    "Tirunelveli",
    "Tirupattur",
    "Tiruppur",
    "Tiruvallur",
    "Tiruvannamalai",
    "Tiruvarur",
    "Vellore",
    "Viluppuram",
    "Virudhunagar",
    "Bengaluru",
    "Mysuru",
    "Hyderabad",
    "Guntur",
    "Nashik",
    "Pune",
    "Nagpur",
    "Indore",
    "Bhopal",
    "Jaipur",
    "Lucknow",
    "Kanpur",
    "Varanasi",
    "Patna",
    "Ludhiana",
    "Amritsar",
    "Karnal",
    "Delhi",
    "Kolkata",
    "Ahmedabad",
    "Rajkot",
    "Kochi",
    "Thrissur",
    "Palakkad",
]
TAMIL_PLACES = {
    "மதுரை": "Madurai",
    "தஞ்சாவூர்": "Thanjavur",
    "கோயம்புத்தூர்": "Coimbatore",
    "சேலம்": "Salem",
    "திருச்சி": "Tiruchirappalli",
    "ஈரோடு": "Erode",
    "திருநெல்வேலி": "Tirunelveli",
    "சென்னை": "Chennai",
}
HINDI_PLACES = {
    "लखनऊ": "Lucknow",
    "पटना": "Patna",
    "जयपुर": "Jaipur",
    "इंदौर": "Indore",
    "नासिक": "Nashik",
    "भोपाल": "Bhopal",
    "दिल्ली": "Delhi",
    "करनाल": "Karnal",
}

CROPS = [
    "paddy",
    "rice",
    "wheat",
    "tomato",
    "onion",
    "potato",
    "cotton",
    "maize",
    "banana",
    "groundnut",
    "chilli",
    "sugarcane",
    "turmeric",
    "coconut",
    "mustard",
    "black gram",
]
AGMARK_NAMES = {
    "paddy": "Paddy(Dhan)(Common)",
    "rice": "Rice",
    "black gram": "Black Gram (Urd Beans)(Whole)",
}


ACTION_Q = re.compile(
    r"\b(what|how|which|should|spray|control|manage|do|prevent|cure|dose)\b|"
    r"என்ன|எப்படி|क्या|कैसे|कौन",
    re.I,
)
ACTION_S = re.compile(
    r"\b(spray|apply|use|treat|install|release|remove|grow|plant|drain|avoid)\b", re.I
)


def _has(words: set[str], text: str) -> bool:
    low = text.lower()
    return any(w in low for w in words)


def _place(text: str) -> str:
    for native, eng in {**TAMIL_PLACES, **HINDI_PLACES}.items():
        if native in text:
            return eng
    for p in PLACES:
        if re.search(rf"\b{p}\b", text, re.I):
            return p
    return ""


def _crop(text: str) -> str:
    expanded = expand_query(text).lower()
    for c in CROPS:
        if re.search(rf"\b{c}\b", expanded):
            return c
    return ""


def _sentences(text: str) -> list[str]:
    out = []
    for line in text.splitlines():  # bullet points and lines are sentence boundaries too
        line = re.sub(r"\s+", " ", line).strip(" -")
        out += [p.strip() for p in re.split(r"(?<=[.!?])\s+", line) if len(p.strip()) > 20]
    return out


class OfflineLLM:
    name = "offline"

    def __init__(self) -> None:
        self._n = 0

    def _call(self, name: str, args: dict) -> ToolCall:
        self._n += 1
        return ToolCall(f"offline_{self._n}", name, args)

    def plan(self, question: str, has_image: bool, has_sensors: bool) -> list[ToolCall]:
        calls: list[ToolCall] = []
        place, crop = _place(question), _crop(question)
        if has_image:
            calls.append(self._call("diagnose_leaf", {}))
        if _has(WEATHER_WORDS, question) and place:
            calls.append(self._call("get_weather", {"district": place, "days": 3}))
        if _has(PRICE_WORDS, question) and crop:
            calls.append(
                self._call(
                    "get_mandi_price",
                    {"crop": AGMARK_NAMES.get(crop, crop.title()), "market": place, "state": ""},
                )
            )
        if has_sensors or (_has(IRRIGATION_WORDS, question) and re.search(r"\d+\s*%", question)):
            m = re.search(r"(\d+(?:\.\d+)?)\s*%", question)
            calls.append(
                self._call(
                    "irrigation_advice",
                    {
                        "crop": crop or "vegetables",
                        "soil_moisture_pct": float(m.group(1)) if m else None,
                        "temperature_c": None,
                        "humidity_pct": None,
                        "rain_forecast_mm": None,
                    },
                )
            )
        live_only = calls and not has_image and len(content_terms(expand_query(question))) <= 4
        if not live_only:
            calls.append(self._call("search_advisories", {"query": expand_query(question)}))
        return calls

    async def step(self, system: str, messages: list[dict], tools: list[dict]) -> AgentTurn:
        first = messages[-1]
        question = first["content"] if isinstance(first["content"], str) else ""
        if question:  # first turn: plan
            has_image = "[photo attached]" in question
            has_sensors = "[sensor readings attached]" in question
            q = question.split("\n[")[0]
            calls = self.plan(q, has_image, has_sensors)
            content = [
                {"type": "tool_use", "id": c.id, "name": c.name, "input": c.input} for c in calls
            ]
            return AgentTurn("", calls, content, stop_reason="tool_use")

        # Tool results are in: maybe a follow-up search after a diagnosis, else answer.
        results = self._collect(messages)
        diag = results.get("diagnose_leaf")
        searched = [m for m in results.get("_all", []) if m[0] == "search_advisories"]
        if diag and "error" not in diag and not diag.get("healthy") and len(searched) == 0:
            call = self._call(
                "search_advisories", {"query": f"{diag['crop']} {diag['disease']} management"}
            )
            return AgentTurn(
                "",
                [call],
                [{"type": "tool_use", "id": call.id, "name": call.name, "input": call.input}],
                stop_reason="tool_use",
            )
        text = self.compose(messages[0]["content"], results)
        return AgentTurn(text, [], [{"type": "text", "text": text}], stop_reason="end_turn")

    @staticmethod
    def _collect(messages: list[dict]) -> dict:
        names: dict[str, str] = {}
        out: dict = {"_all": []}
        for m in messages:
            if m["role"] == "assistant":
                for b in m["content"]:
                    if b.get("type") == "tool_use":
                        names[b["id"]] = b["name"]
            elif isinstance(m["content"], list):
                for b in m["content"]:
                    if b.get("type") == "tool_result":
                        name = names.get(b["tool_use_id"], "")
                        data = json.loads(b["content"])
                        out["_all"].append((name, data))
                        if name == "search_advisories":
                            out.setdefault(name, []).extend(data.get("results", []))
                        else:
                            out[name] = data
        return out

    @staticmethod
    def compose(question: str, results: dict) -> str:
        question = question.split("\n[")[0]
        parts: list[str] = []
        d = results.get("diagnose_leaf")
        if d:
            if "error" in d:
                parts.append(f"Photo diagnosis unavailable: {d['error']}")
            elif d.get("healthy"):
                parts.append(
                    f"The {d['crop']} leaf looks healthy "
                    f"({d['confidence']:.0%} confidence, MMNet model)."
                )
            else:
                sure = "" if d.get("confident") else " I am not sure; please send a clearer photo."
                parts.append(
                    f"Diagnosis: {d['crop']} {d['disease']} "
                    f"({d['confidence']:.0%} confidence, MMNet model).{sure}"
                )
        w = results.get("get_weather")
        if w:
            if "error" in w:
                parts.append(f"Weather unavailable: {w['error']}")
            else:
                days = "; ".join(
                    f"{f['date']}: {f['temp_min_c']}-{f['temp_max_c']} °C, rain {f['rain_mm']} mm "
                    f"({f['rain_chance_pct']}% chance)"
                    for f in w["forecast"]
                )
                parts.append(f"Weather for {w['place']} (Open-Meteo): {days}.")
        p = results.get("get_mandi_price")
        if p:
            if "error" in p:
                parts.append(f"Mandi prices unavailable: {p['error']}")
            else:
                rows = "; ".join(
                    f"{r['market']} ({r['district']}): Rs {r['modal_price']:.0f}"
                    for r in p["prices"][:3]
                    if r["modal_price"] is not None
                )
                parts.append(f"{p['crop']} modal prices per quintal (Agmarknet): {rows}.")
        i = results.get("irrigation_advice")
        if i:
            if "error" in i:
                parts.append(f"Irrigation advice unavailable: {i['error']}")
            else:
                parts.append(
                    f"Irrigation: {i['decision'].replace('_', ' ')}, "
                    f"{i['water_mm']} mm. {' '.join(i['reasons'])}"
                )

        hits = results.get("search_advisories", [])
        if hits:
            q = content_terms(expand_query(question))
            asks_action = bool(ACTION_Q.search(question)) or not q
            top_doc = hits[0]["title"]
            scored = []
            for rank, h in enumerate(hits[:3]):
                for s in _sentences(h["text"]):
                    overlap = len(q & content_terms(s))
                    action = asks_action and bool(ACTION_S.search(s))
                    # Prefer the best document, sentences that share words with the question,
                    # and, for "what should I do" questions, concrete actions with doses.
                    score = (
                        overlap + 1.5 * action + (1 if h["title"] == top_doc else 0) - 0.1 * rank
                    )
                    if overlap or action:
                        scored.append((score, h["tag"], s))
            scored.sort(key=lambda x: -x[0])
            seen = set()
            for _, tag, s in scored[:5]:
                if s not in seen:
                    seen.add(s)
                    parts.append(f"{s} [{tag}]")
        elif "search_advisories" in {n for n, _ in results.get("_all", [])} and not parts:
            parts.append(
                "I could not find this in the advisories I have. Please contact your "
                "nearest Krishi Vigyan Kendra (KVK) or agriculture officer."
            )
        if not parts:
            parts.append(
                "I could not find this in the advisories I have. Please contact your "
                "nearest Krishi Vigyan Kendra (KVK) or agriculture officer."
            )
        return "\n".join(parts)


__all__ = ["OfflineLLM", "GLOSSARY"]
