"""Agent tools: JSON schemas for the model, and the code that runs them."""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

import httpx

from ..config import Settings
from ..rag.retriever import HybridRetriever
from ..tools import irrigation, leaf, mandi, weather
from ..tools.weather import ToolError


@dataclass
class ToolContext:
    settings: Settings
    retriever: HybridRetriever
    http: httpx.AsyncClient
    image: bytes | None = None
    sensors: dict | None = None
    # Advisory chunks returned so far, numbered S1, S2, ... across the conversation turn.
    sources: list[dict] = field(default_factory=list)

    def add_sources(self, hits: list[dict]) -> list[dict]:
        tagged = []
        for h in hits:
            existing = next((s for s in self.sources if s["chunk_id"] == h["chunk_id"]), None)
            if existing is None:
                existing = {**h, "tag": f"S{len(self.sources) + 1}"}
                self.sources.append(existing)
            tagged.append(existing)
        return tagged


Handler = Callable[[dict, ToolContext], Awaitable[dict]]


@dataclass
class Tool:
    name: str
    description: str
    schema: dict
    handler: Handler

    def to_api(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.schema,
            "strict": True,
        }


def _obj(props: dict, required: list[str]) -> dict:
    return {
        "type": "object",
        "properties": props,
        "required": required,
        "additionalProperties": False,
    }


async def _search(args: dict, ctx: ToolContext) -> dict:
    hits = ctx.retriever.search(args["query"], k=ctx.settings.top_k)
    if not hits:
        return {"results": [], "note": "No advisory covers this. Do not guess; say so."}
    tagged = ctx.add_sources([h.to_dict() for h in hits])
    return {
        "results": [
            {
                "tag": s["tag"],
                "title": s["title"],
                "section": s["section"],
                "source": s["source"],
                "text": s["text"],
            }
            for s in tagged
        ]
    }


async def _weather(args: dict, ctx: ToolContext) -> dict:
    return await weather.get_weather(args["district"], args.get("days", 3), client=ctx.http)


async def _mandi(args: dict, ctx: ToolContext) -> dict:
    return await mandi.get_mandi_price(
        args["crop"],
        args.get("market", ""),
        args.get("state", ""),
        api_key=ctx.settings.data_gov_api_key,
        client=ctx.http,
    )


async def _diagnose(args: dict, ctx: ToolContext) -> dict:
    if not ctx.image:
        raise ToolError("No photo is attached. Ask the farmer to send a photo of the leaf.")
    clf = leaf.get_classifier(str(ctx.settings.leaf_model_path), str(ctx.settings.leaf_labels_path))
    return leaf.diagnose_leaf(ctx.image, clf)


async def _irrigation(args: dict, ctx: ToolContext) -> dict:
    readings = {**(ctx.sensors or {}), **{k: v for k, v in args.items() if v is not None}}
    if "soil_moisture_pct" not in readings:
        raise ToolError("No soil moisture reading available. Ask for the sensor value.")
    return irrigation.irrigation_advice(**readings)


TOOLS: list[Tool] = [
    Tool(
        "search_advisories",
        "Search the crop advisory library (ICAR, TNAU and state agriculture department "
        "advisories) for crop practices, pests, diseases, fertiliser, seeds, irrigation and "
        "schemes. Returns passages tagged S1, S2, ... that you must cite. Write the query in "
        "English with the crop and the problem, e.g. 'paddy blast management'.",
        _obj({"query": {"type": "string", "description": "Search query in English"}}, ["query"]),
        _search,
    ),
    Tool(
        "get_weather",
        "Current weather and a daily forecast (temperature, rain, rain chance, evapotranspiration) "
        "for an Indian district or town, from Open-Meteo.",
        _obj(
            {
                "district": {"type": "string", "description": "District or town, e.g. 'Madurai'"},
                "days": {"type": "integer", "description": "Forecast days, 1 to 7"},
            },
            ["district", "days"],
        ),
        _weather,
    ),
    Tool(
        "get_mandi_price",
        "Today's wholesale (mandi) prices from Agmarknet, in rupees per quintal. Use the English "
        "commodity name, e.g. 'Tomato', 'Paddy(Dhan)(Common)', 'Onion', 'Cotton'.",
        _obj(
            {
                "crop": {"type": "string"},
                "market": {"type": "string", "description": "Market name, or empty for any"},
                "state": {"type": "string", "description": "State name, or empty for any"},
            },
            ["crop", "market", "state"],
        ),
        _mandi,
    ),
    Tool(
        "diagnose_leaf",
        "Diagnose a disease from the leaf photo the farmer attached, using the MMNet image model. "
        "Returns crop, disease, confidence and alternatives.",
        _obj({}, []),
        _diagnose,
    ),
    Tool(
        "irrigation_advice",
        "Decide whether to irrigate now and how much water to give, from IoT sensor readings. "
        "Readings sent with the message are filled in automatically; pass values the farmer "
        "states in the message, and null for the rest.",
        _obj(
            {
                "crop": {"type": "string"},
                "soil_moisture_pct": {"type": ["number", "null"]},
                "temperature_c": {"type": ["number", "null"]},
                "humidity_pct": {"type": ["number", "null"]},
                "rain_forecast_mm": {"type": ["number", "null"]},
            },
            ["crop", "soil_moisture_pct", "temperature_c", "humidity_pct", "rain_forecast_mm"],
        ),
        _irrigation,
    ),
]

TOOLS_BY_NAME = {t.name: t for t in TOOLS}


async def run_tool(name: str, args: dict[str, Any], ctx: ToolContext) -> tuple[dict, bool]:
    """Run a tool. Returns (result, is_error); errors are returned to the model, not raised."""
    tool = TOOLS_BY_NAME.get(name)
    if tool is None:
        return {"error": f"Unknown tool {name}"}, True
    try:
        return await tool.handler(args, ctx), False
    except ToolError as e:
        return {"error": str(e)}, True
    except httpx.HTTPError as e:
        return {"error": f"{name} is unavailable right now ({type(e).__name__})."}, True


def as_text(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)
