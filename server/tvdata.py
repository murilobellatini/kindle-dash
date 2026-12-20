"""What the TV board shows, as one JSON object read by tv.html."""
import datetime as dt
import json
import urllib.request
from xml.etree import ElementTree
from pathlib import Path

import quote
import render
import weather

HOME = Path.home() / ".config" / "kindle-wall"
LAT, LON = 48.137, 11.575
HOURLY = (f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&timezone=auto&forecast_days=7"
          "&hourly=temperature_2m,precipitation_probability,precipitation"
          "&daily=sunrise,sunset,weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum")
NEWS = "https://www.tagesschau.de/api2u/homepage"
MUNICH = "https://rss.sueddeutsche.de/rss/Muenchen"
DIGEST = ("News-Überblick", "Nachrichten des Tages")  # the daily summary entry says nothing


def download(url: str) -> dict:
    """One public JSON answer."""
    with urllib.request.urlopen(url, timeout=20) as reply:
        return json.load(reply)


def optional(url: str) -> dict:
    """A nice-to-have source: empty when it cannot be read."""
    try:
        return download(url)
    except (OSError, ValueError):
        return {}


def rss_titles(xml: bytes, count: int) -> list[str]:
    """The first headlines of an RSS feed."""
    return [item.findtext("title", "").strip() for item in ElementTree.fromstring(xml).iter("item")][:count]


def real_news(titles: list[str]) -> list[str]:
    """Headlines without the daily summary entry."""
    return [t for t in titles if not any(word in t for word in DIGEST)]


def local_news(count: int = 2) -> list[str]:
    """Munich headlines; none when the feed cannot be read."""
    try:
        with urllib.request.urlopen(MUNICH, timeout=20) as reply:
            return real_news(rss_titles(reply.read(), 10))[:count]
    except (OSError, ElementTree.ParseError):
        return []


def week_days(daily: dict) -> list[dict]:
    """Seven days of high, low and rain, today first."""
    return [{"name": "Today" if i == 0 else dt.date.fromisoformat(day).strftime("%a"),
             "icon": render.icon(weather.kind(daily["weather_code"][i]), 100),
             "high": round(daily["temperature_2m_max"][i]), "low": round(daily["temperature_2m_min"][i]),
             "mm": round(daily["precipitation_sum"][i], 1)} for i, day in enumerate(daily["time"])]


def next_hours(data: dict, now: dt.datetime, count: int = 12) -> list[dict]:
    """Temperature and rain chance for the coming hours."""
    hours = data["hourly"]
    start = hours["time"].index(now.strftime("%Y-%m-%dT%H:00")) + 1
    return [{"hour": hours["time"][i][11:13], "temp": round(hours["temperature_2m"][i]),
             "rain": hours["precipitation_probability"][i],
             "mm": hours["precipitation"][i]} for i in range(start, start + count)]


def upcoming(events: list[dict], today: dt.date, room: int = 4) -> list[dict]:
    """The next events from today on, with a short day name."""
    names = {today: "Today", today + dt.timedelta(1): "Tomorrow"}
    later = sorted((e for e in events if e["date"] >= str(today)), key=lambda e: (e["date"], e.get("time", "")))
    out = []
    for event in later[:room]:
        day = dt.date.fromisoformat(event["date"])
        out.append({"day": names.get(day, day.strftime("%a %-d %b")), "time": event.get("time", ""),
                    "title": event["title"]})
    return out


def countdown(events: list[dict], today: dt.date, word: str = "flight") -> dict | None:
    """Days until the next event naming a flight."""
    found = sorted(e["date"] for e in events if word in e["title"].lower() and e["date"] >= str(today))
    return {"days": (dt.date.fromisoformat(found[0]) - today).days, "what": word} if found else None


def read(name: str) -> list:
    """A list file from the config folder, empty if missing."""
    path = HOME / name
    return json.loads(path.read_text()) if path.exists() else []


def build(now: dt.datetime) -> dict:
    """Everything on the board for this moment."""
    forecast = weather.fetch(LAT, LON)
    data = download(HOURLY)
    germany = [item["title"] for item in optional(NEWS).get("news", []) if item.get("title")][:2]
    news = [{"where": "Munich", "title": t} for t in local_news()] + [{"where": "Germany", "title": t} for t in germany]
    events = read("events.json")
    words, author = quote.today(now.date())
    day = 8 <= now.hour < 17
    return {
        "now": round(forecast.now), "feels": round(forecast.feels), "rain": forecast.rain_chance,
        "kind": forecast.wet_kind, "icon": render.icon(weather.kind(forecast.code, day), 100),
        "sunrise": data["daily"]["sunrise"][0][11:], "sunset": data["daily"]["sunset"][0][11:],
        "hours": next_hours(data, now),
        "days": week_days(data["daily"]), "news": news,
        "events": upcoming(events, now.date()), "countdown": countdown(events, now.date()),
        "buy": read("groceries.json")[:5], "quote": words, "author": author, "music": read("music.json"),
    }
