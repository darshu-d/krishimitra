import httpx
import pytest

from app.tools.irrigation import irrigation_advice
from app.tools.mandi import get_mandi_price
from app.tools.weather import ToolError, get_weather


async def test_weather_parses_forecast(http):
    w = await get_weather("Madurai", 3, client=http)
    assert w["place"] == "Madurai, Tamil Nadu"
    assert len(w["forecast"]) == 3
    assert w["forecast"][2]["rain_mm"] == 12.6


async def test_weather_unknown_place(http):
    with pytest.raises(ToolError):
        await get_weather("Atlantis", client=http)


async def test_mandi_prices(http):
    p = await get_mandi_price("tomato", "madurai", api_key="k", client=http)
    assert p["prices"][0]["modal_price"] == 2200
    assert p["unit"] == "Rs per quintal"


async def test_mandi_falls_back_to_any_market(http):
    p = await get_mandi_price("Onion", "Pune", api_key="k", client=http)
    assert {r["market"] for r in p["prices"]} == {"Lasalgaon", "Nashik"}


async def test_mandi_needs_key(http):
    with pytest.raises(ToolError):
        await get_mandi_price("Onion", api_key="", client=http)


async def test_mandi_http_error_surfaces():
    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(500)))
    with pytest.raises(httpx.HTTPStatusError):
        await get_mandi_price("Onion", api_key="k", client=client)


def test_irrigation_decisions():
    assert irrigation_advice(18, "tomato")["decision"] == "irrigate"
    assert irrigation_advice(40, "tomato")["decision"] == "skip"
    assert irrigation_advice(18, "tomato", rain_forecast_mm=60)["decision"] == "wait_for_rain"
    partial = irrigation_advice(18, "tomato", rain_forecast_mm=25)
    assert partial["decision"] == "irrigate" and partial["water_mm"] == pytest.approx(68 - 25)


def test_irrigation_amount_and_heat():
    a = irrigation_advice(20, "banana")
    assert a["water_mm"] == pytest.approx((38 - 20) * 50 * 0.1)
    hot = irrigation_advice(26.5, "tomato", temperature_c=38)
    assert hot["decision"] == "irrigate"  # refill point raised from 25 to 28 on a hot day
