"""Irrigation advice from IoT sensor readings.

A transparent rule-based model (no LLM) so the numbers are explainable:
compare volumetric soil moisture with the crop's refill point, adjust for
heat and expected rain, and return a decision with reasons. Thresholds are
typical values for loam soils; calibrate them for your sensor and soil.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CropProfile:
    refill_pct: float  # irrigate below this soil moisture (%)
    full_pct: float  # field capacity target (%)
    root_depth_cm: float


CROPS: dict[str, CropProfile] = {
    "paddy": CropProfile(refill_pct=40, full_pct=55, root_depth_cm=20),
    "rice": CropProfile(refill_pct=40, full_pct=55, root_depth_cm=20),
    "tomato": CropProfile(refill_pct=25, full_pct=35, root_depth_cm=40),
    "chilli": CropProfile(refill_pct=24, full_pct=34, root_depth_cm=40),
    "banana": CropProfile(refill_pct=28, full_pct=38, root_depth_cm=50),
    "cotton": CropProfile(refill_pct=20, full_pct=32, root_depth_cm=60),
    "groundnut": CropProfile(refill_pct=18, full_pct=30, root_depth_cm=40),
    "maize": CropProfile(refill_pct=22, full_pct=34, root_depth_cm=60),
    "wheat": CropProfile(refill_pct=22, full_pct=34, root_depth_cm=60),
    "sugarcane": CropProfile(refill_pct=26, full_pct=38, root_depth_cm=60),
    "vegetables": CropProfile(refill_pct=25, full_pct=35, root_depth_cm=30),
}
DEFAULT = CropProfile(refill_pct=24, full_pct=34, root_depth_cm=40)


def irrigation_advice(
    soil_moisture_pct: float,
    crop: str = "vegetables",
    temperature_c: float | None = None,
    humidity_pct: float | None = None,
    rain_forecast_mm: float = 0.0,
) -> dict:
    profile = CROPS.get(crop.strip().lower(), DEFAULT)
    reasons: list[str] = []
    refill = profile.refill_pct

    if temperature_c is not None and temperature_c >= 35:
        refill += 3
        reasons.append(f"Hot day ({temperature_c:.0f} °C): irrigating a little earlier.")
    if humidity_pct is not None and humidity_pct >= 85:
        reasons.append("Very humid: keep leaves dry to limit fungal disease; water at the base.")

    deficit_pct = max(0.0, profile.full_pct - soil_moisture_pct)
    # 1 % volumetric moisture over 1 cm of soil = 0.1 mm of water.
    water_mm = round(deficit_pct * profile.root_depth_cm * 0.1, 1)

    if soil_moisture_pct >= refill:
        decision = "skip"
        reasons.insert(
            0,
            f"Soil moisture {soil_moisture_pct:.0f}% is above the "
            f"{refill:.0f}% refill point for {crop}.",
        )
        water_mm = 0.0
    elif rain_forecast_mm >= max(10.0, water_mm * 0.8):
        decision = "wait_for_rain"
        reasons.insert(
            0,
            f"Soil is dry ({soil_moisture_pct:.0f}%) but {rain_forecast_mm:.0f} mm "
            "of rain is forecast; check again after the rain.",
        )
    else:
        decision = "irrigate"
        reasons.insert(
            0,
            f"Soil moisture {soil_moisture_pct:.0f}% is below the "
            f"{refill:.0f}% refill point for {crop}.",
        )
        if rain_forecast_mm > 0:
            water_mm = max(0.0, round(water_mm - rain_forecast_mm, 1))
            reasons.append(f"Reduced by the {rain_forecast_mm:.0f} mm of rain forecast.")

    return {
        "decision": decision,
        "water_mm": water_mm,
        "litres_per_sq_m": water_mm,  # 1 mm over 1 m² is 1 litre
        "target_moisture_pct": profile.full_pct,
        "reasons": reasons,
        "source": "KrishiMitra rule-based irrigation model",
    }
