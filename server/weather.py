"""Weather from Open-Meteo and the plain advice shown on the wall screen."""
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
    low: float
    high: float
    feels_low: float
    rain_chance: int
    slots: list[tuple[str, float, str]]  # clock time, temperature, icon name


def fetch(lat: float, lon: float) -> Forecast:
    """Download the forecast for one place."""
    query = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 2,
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
    temps = hours["temperature_2m"][span]
    return Forecast(
        now=now["temperature_2m"], feels=now["apparent_temperature"], code=now["weather_code"],
        low=min(temps), high=max(temps), feels_low=min(hours["apparent_temperature"][span]),
        rain_chance=max(hours["precipitation_probability"][span]),
        slots=[(hours["time"][i][11:16], hours["temperature_2m"][i], kind(hours["weather_code"][i], bool(hours["is_day"][i])))
               for i in range(start + 3, start + 13, 3)],
    )


def clothing(feels_low: float) -> str:
    """Advice based on the coldest it will feel."""
    if feels_low < 3:
        return "Wear a warm coat"
    if feels_low < 10:
        return "Wear a jacket"
    if feels_low < 18:
        return "A sweater is enough"
    return "T-shirt weather"


def umbrella(rain_chance: int) -> str:
    """Advice based on the highest chance of rain."""
    return "Take an umbrella" if rain_chance >= RAIN_LIMIT else "No umbrella needed"


def kind(code: int, day: bool = True) -> str:
    """Group a WMO weather code into one icon name."""
    if code <= 1:
        return "sun" if day else "moon"
    if code <= 48:
        return "cloud"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    return "rain"
