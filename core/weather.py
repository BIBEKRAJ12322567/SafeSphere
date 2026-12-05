"""Live weather and disaster risk advisory using Open-Meteo (no API key needed)."""

import json
import urllib.error
import urllib.request

from django.core.cache import cache

from config.choices import PUNJAB_DISTRICTS

from .districts import district_coords

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    80: "Rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with hail",
}

DISTRICT_LABELS = dict(PUNJAB_DISTRICTS)


def compute_advisory(temp_c, precipitation_mm, wind_kmh):
    """Return (advisory_text, bootstrap_badge_color) based on weather thresholds."""
    if precipitation_mm >= 15:
        return "High Flood / Waterlogging Risk", "danger"
    if temp_c >= 42:
        return "Severe Heatwave Risk", "danger"
    if wind_kmh >= 45:
        return "High Wind / Storm Advisory", "warning"
    if precipitation_mm >= 5:
        return "Moderate Rain Advisory", "warning"
    return "Normal Conditions", "success"


def fetch_district_weather(district_key="ludhiana", timeout=2.0):
    """Fetch and cache current weather for a Punjab district, with offline fallback."""
    key = district_key if district_key in DISTRICT_LABELS else "ludhiana"
    label = DISTRICT_LABELS[key]
    cache_key = f"safesphere_weather_{key}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    lat, lng = district_coords(key)
    url = (
        f"https://api.open-meteo.com/v1/forecast"
        f"?latitude={lat}&longitude={lng}"
        f"&current=temperature_2m,precipitation,wind_speed_10m,weather_code"
        f"&timezone=Asia%2FKolkata"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "SafeSphere/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        current = payload.get("current", {})
        temp = float(current.get("temperature_2m", 0.0))
        precip = float(current.get("precipitation", 0.0))
        wind = float(current.get("wind_speed_10m", 0.0))
        code = int(current.get("weather_code", 0))
        advisory, badge = compute_advisory(temp, precip, wind)
        result = {
            "available": True,
            "district_key": key,
            "district_label": label,
            "temperature_c": round(temp, 1),
            "precipitation_mm": round(precip, 1),
            "wind_kmh": round(wind, 1),
            "condition": WEATHER_CODES.get(code, "Weather update"),
            "advisory": advisory,
            "badge": badge,
        }
        cache.set(cache_key, result, 900)  # 15 minutes
        return result
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return {
            "available": False,
            "district_key": key,
            "district_label": label,
            "advisory": "Live weather feed unavailable offline",
            "badge": "secondary",
        }
