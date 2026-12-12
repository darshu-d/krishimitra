"""Canned responses for Open-Meteo and data.gov.in.

Used by the tests and by the evaluation harness so results are reproducible and
do not depend on the network or an API key. Run the eval with ``--live`` to use
the real APIs instead.
"""

from __future__ import annotations

import httpx

PLACES = {
    "madurai": ("Madurai", "Tamil Nadu", 9.92, 78.12),
    "thanjavur": ("Thanjavur", "Tamil Nadu", 10.79, 79.14),
    "nashik": ("Nashik", "Maharashtra", 20.0, 73.79),
    "lucknow": ("Lucknow", "Uttar Pradesh", 26.85, 80.95),
}


def _weather(request: httpx.Request) -> httpx.Response:
    p = request.url.params
    if request.url.host.startswith("geocoding"):
        hit = PLACES.get(p.get("name", "").lower())
        if not hit:
            return httpx.Response(200, json={"generationtime_ms": 0.1})
        name, admin1, lat, lon = hit
        return httpx.Response(
            200,
            json={"results": [{"name": name, "admin1": admin1, "latitude": lat, "longitude": lon}]},
        )
    days = int(p.get("forecast_days", 3))
    return httpx.Response(
        200,
        json={
            "current": {
                "temperature_2m": 31.2,
                "relative_humidity_2m": 68,
                "precipitation": 0.0,
                "wind_speed_10m": 9.4,
            },
            "daily": {
                "time": [f"2026-12-{12 + i:02d}" for i in range(days)],
                "temperature_2m_max": [31.5, 30.8, 29.9, 30.2, 31.0, 31.4, 31.1][:days],
                "temperature_2m_min": [22.1, 22.4, 21.8, 21.5, 22.0, 22.3, 22.6][:days],
                "precipitation_sum": [0.0, 4.2, 12.6, 0.4, 0.0, 0.0, 1.1][:days],
                "precipitation_probability_max": [10, 45, 80, 20, 5, 5, 15][:days],
                "et0_fao_evapotranspiration": [4.1, 3.6, 2.8, 3.9, 4.2, 4.3, 4.0][:days],
            },
        },
    )


MANDI = {
    "Tomato": [
        ("Madurai", "Madurai", "Tamil Nadu", 1800, 2600, 2200),
        ("Oddanchatram", "Dindigul", "Tamil Nadu", 1600, 2400, 2000),
    ],
    "Onion": [
        ("Lasalgaon", "Nashik", "Maharashtra", 1500, 2350, 2100),
        ("Nashik", "Nashik", "Maharashtra", 1400, 2300, 2000),
    ],
    "Cotton": [("Adoni", "Kurnool", "Andhra Pradesh", 6900, 7450, 7200)],
}


def _mandi(request: httpx.Request) -> httpx.Response:
    p = request.url.params
    crop = p.get("filters[commodity]", "")
    market = p.get("filters[market]", "")
    rows = [r for r in MANDI.get(crop, []) if not market or r[0] == market]
    return httpx.Response(
        200,
        json={
            "records": [
                {
                    "market": m,
                    "district": d,
                    "state": s,
                    "commodity": crop,
                    "variety": "Local",
                    "arrival_date": "12/12/2026",
                    "min_price": str(lo),
                    "max_price": str(hi),
                    "modal_price": str(mo),
                }
                for m, d, s, lo, hi, mo in rows
            ]
        },
    )


def handler(request: httpx.Request) -> httpx.Response:
    host = request.url.host
    if "open-meteo" in host:
        return _weather(request)
    if host == "api.data.gov.in":
        return _mandi(request)
    return httpx.Response(404, json={"error": f"no mock for {host}"})


def mock_client() -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))
