"""Weather for the Weather view: the next 12 hours and the next 7 days (Open-Meteo, DWD model)."""
import datetime as dt
import json
import time
import urllib.parse
import urllib.request

import weather

CACHE: dict = {"at": 0.0, "data": None}
MAX_AGE = 600


def parse(data: dict) -> dict:
    """Turn the API answer into what the view draws."""
    now, hours, daily = data["current"], data["hourly"], data["daily"]
    start = hours["time"].index(now["time"][:13] + ":00")
    span = range(start, start + 12)
    return {
        "now": round(now["temperature_2m"]), "feels": round(now["apparent_temperature"]),
        "kind": weather.kind(now["weather_code"], bool(hours["is_day"][start])),
        "wind": round(max(hours["wind_speed_10m"][start:start + 12])),
        "sun": (daily["sunrise"][0][11:16], daily["sunset"][0][11:16]),
        "hours": [{"h": hours["time"][i][11:13].lstrip("0") or "0", "t": round(hours["temperature_2m"][i]),
                   "kind": weather.kind(hours["weather_code"][i], bool(hours["is_day"][i])),
                   "mm": round(hours["precipitation"][i], 1)} for i in span],
        "days": [{"name": dt.date.fromisoformat(daily["time"][i]).strftime("%a"),
                  "kind": weather.kind(daily["weather_code"][i]), "hi": round(daily["temperature_2m_max"][i]),
                  "lo": round(daily["temperature_2m_min"][i]), "mm": round(daily["precipitation_sum"][i])}
                 for i in range(7)],
    }


def fetch(lat: float = 48.137, lon: float = 11.575) -> dict:
    """The forecast, kept for ten minutes; the old one stays if the download fails."""
    if CACHE["data"] and time.time() - CACHE["at"] < MAX_AGE:
        return CACHE["data"]
    query = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 7, "models": "icon_seamless",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,sunrise,sunset",
        "current": "temperature_2m,apparent_temperature,weather_code",
        "hourly": "temperature_2m,precipitation,weather_code,is_day,wind_speed_10m",
    })
    try:
        with urllib.request.urlopen(f"{weather.API}?{query}", timeout=20) as reply:
            CACHE.update(at=time.time(), data=parse(json.load(reply)))
    except (OSError, ValueError, KeyError) as error:
        if not CACHE["data"]:
            raise
        print(f"weather view: using the old forecast ({error})")
    return CACHE["data"]
