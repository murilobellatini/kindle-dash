"""Weather from Open-Meteo and the plain advice shown on the wall screen."""
import datetime as dt
import json
import urllib.parse
import urllib.request
from dataclasses import dataclass

API = "https://api.open-meteo.com/v1/forecast"
RAIN_LIMIT = 40  # percent chance from which an umbrella is advised


@dataclass(frozen=True)
class Forecast:
    """What the screen needs for the next 12 hours."""

    now: float
    feels: float
    code: int
    feels_low: float
    rain_chance: int
    rain_from: str  # clock time of the first likely rain or snow, or empty
    wet_kind: str  # "rain" or "snow"
    days: list[tuple[str, str, float, float, int]]  # name, icon, high, low, chance


def fetch(lat: float, lon: float) -> Forecast:
    """Download the forecast for one place."""
    query = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 5,
        "models": "icon_seamless",  # German Weather Service (DWD)
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "current": "temperature_2m,apparent_temperature,weather_code",
        "hourly": "temperature_2m,apparent_temperature,precipitation_probability,weather_code,is_day",
    })
    with urllib.request.urlopen(f"{API}?{query}", timeout=20) as reply:
        return parse(json.load(reply))


def parse(data: dict) -> Forecast:
    """Turn the API answer into a Forecast that starts at the current hour."""
    now, hours = data["current"], data["hourly"]
    start = hours["time"].index(now["time"][:13] + ":00")
    span = slice(start, start + 12)
    rain = hours["precipitation_probability"][span]
    codes, daily = hours["weather_code"][span], data["daily"]
    return Forecast(
        now=now["temperature_2m"], feels=now["apparent_temperature"], code=now["weather_code"],
        feels_low=min(hours["apparent_temperature"][span]), rain_chance=max(rain),
        rain_from=next((hours["time"][start + i][11:16]
                        for i, chance in enumerate(rain) if chance >= RAIN_LIMIT), ""),
        wet_kind="snow" if any(kind(code) == "snow" for code in codes) else "rain",
        days=[(dt.date.fromisoformat(daily["time"][i]).strftime("%a"), kind(daily["weather_code"][i]),
               daily["temperature_2m_max"][i], daily["temperature_2m_min"][i],
               daily["precipitation_probability_max"][i]) for i in range(1, 5)],
    )


def clothing(feels_low: float) -> str:
    """Advice based on the coldest it will feel."""
    if feels_low < 3:
        return "Warm coat"
    if feels_low < 10:
        return "Jacket"
    if feels_low < 18:
        return "Sweater"
    return "T-shirt"


def kind(code: int, day: bool = True) -> str:
    """Group a WMO weather code into one icon name."""
    if code <= 1:
        return "sun" if day else "moon"
    if code <= 48:
        return "cloud"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    return "rain"
