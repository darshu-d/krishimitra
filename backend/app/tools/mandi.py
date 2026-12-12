"""Mandi (wholesale market) prices from the Agmarknet dataset on data.gov.in.

Dataset: "Current Daily Price of Various Commodities from Various Markets
(Mandi)". Prices are in rupees per quintal (100 kg). Needs a free API key from
https://data.gov.in (set KM_DATA_GOV_API_KEY).
"""

from __future__ import annotations

import httpx

from .weather import ToolError

RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"


async def get_mandi_price(
    crop: str,
    market: str = "",
    state: str = "",
    *,
    api_key: str,
    client: httpx.AsyncClient,
    limit: int = 10,
) -> dict:
    if not api_key:
        raise ToolError("Mandi prices are not configured (KM_DATA_GOV_API_KEY is empty).")
    params: dict[str, str | int] = {
        "api-key": api_key,
        "format": "json",
        "limit": limit,
        "filters[commodity]": crop.strip().title(),
    }
    if market:
        params["filters[market]"] = market.strip().title()
    if state:
        params["filters[state]"] = state.strip().title()
    resp = await client.get(API_URL, params=params)
    resp.raise_for_status()
    records = resp.json().get("records", [])
    if not records and market:
        # Market names vary a lot ("Madurai" vs "Madurai(Uzhavar Sandhai)"); retry without it.
        return await get_mandi_price(crop, "", state, api_key=api_key, client=client, limit=limit)
    if not records:
        raise ToolError(f"No mandi prices found today for {crop}.")
    rows = [
        {
            "market": r.get("market"),
            "district": r.get("district"),
            "state": r.get("state"),
            "variety": r.get("variety"),
            "date": r.get("arrival_date"),
            "min_price": _num(r.get("min_price")),
            "max_price": _num(r.get("max_price")),
            "modal_price": _num(r.get("modal_price")),
        }
        for r in records
    ]
    return {
        "crop": crop,
        "unit": "Rs per quintal",
        "prices": rows,
        "source": "Agmarknet via data.gov.in",
    }


def _num(v: object) -> float | None:
    try:
        return float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
