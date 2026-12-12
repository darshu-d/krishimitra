"""Weather lookup with the free Open-Meteo API (no key needed)."""

from __future__ import annotations

import httpx

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


class ToolError(Exception):
    """A tool failed in a way the agent should be told about."""


async def get_weather(district: str, days: int = 3, *, client: httpx.AsyncClient) -> dict:
    days = max(1, min(int(days), 7))
    geo = await client.get(
        GEOCODE_URL, params={"name": district, "count": 1, "countryCode": "IN", "language": "en"}
    )
    geo.raise_for_status()
    results = geo.json().get("results") or []
    if not results:
        raise ToolError(f"Could not find a place called '{district}' in India.")
    place = results[0]

    fc = await client.get(
        FORECAST_URL,
        params={
            "latitude": place["latitude"],
            "longitude": place["longitude"],
            "current": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,"
            "precipitation_probability_max,et0_fao_evapotranspiration",
            "timezone": "Asia/Kolkata",
            "forecast_days": days,
        },
    )
    fc.raise_for_status()
    data = fc.json()
    daily = data.get("daily", {})
    forecast = [
        {
            "date": d,
            "temp_max_c": daily["temperature_2m_max"][i],
            "temp_min_c": daily["temperature_2m_min"][i],
            "rain_mm": daily["precipitation_sum"][i],
            "rain_chance_pct": daily["precipitation_probability_max"][i],
            "et0_mm": daily["et0_fao_evapotranspiration"][i],
        }
        for i, d in enumerate(daily.get("time", []))
    ]
    return {
        "place": ", ".join(p for p in (place.get("name"), place.get("admin1")) if p),
        "current": data.get("current", {}),
        "forecast": forecast,
        "source": "Open-Meteo (open-meteo.com)",
    }
