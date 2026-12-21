"""What the TV board shows, as one JSON object read by tv.html."""
import datetime as dt
import json
import re
import sys
import urllib.request
from xml.etree import ElementTree
from pathlib import Path

import quote
import check_songs
import render
import weather

HOME = Path.home() / ".config" / "kindle-wall"
LAT, LON = 48.137, 11.575
HOURLY = (f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&timezone=auto&forecast_days=7"
          "&hourly=temperature_2m,precipitation_probability,precipitation"
          "&daily=sunrise,sunset,weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum")
# Feeds per region. "good" feeds only publish good news (used first, no word filter);
# "plain" feeds are normal news, kept only if they pass the word filter.
NEWS = {"good": [], "plain": ["https://www.deutschland.de/en/rss.xml", "https://www.thelocal.de/feed/"]}  # Germany, English
MUNICH = {"good": [], "plain": ["https://www.merkur.de/muenchen/rssfeed.rdf", "https://www.tz.de/muenchen/rssfeed.rdf",
                                "https://rss.sueddeutsche.de/rss/Muenchen"]}
BRAZIL = {"good": ["https://www.sonoticiaboa.com.br/feed/"],
          "plain": ["https://g1.globo.com/rss/g1/turismo-e-viagem/", "https://g1.globo.com/rss/g1/ciencia-e-saude/"]}
OLYMPIAPARK = "https://www.olympiapark.de/de/veranstaltungen"
DIGEST = ("News-Überblick", "Nachrichten des Tages", "Today in Germany")  # the daily summary entry says nothing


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


GLOOM = (
    "kill", "dead", "death", "die", "dies", "murder", "attack", "war ", "bomb", "shoot", "shot", "crash", "fire", "flood",
    "terror", "crisis", "crime", "arrest", "stab", "rape", "abuse", "victim", "injur", "threat", "strike", "scandal",
    "fraud", "cuts", "layoff", "recession", "inflation", "collapse", "missing", "drown", "explosion", "hostage", "trial",
    "tot", "tod ", "stirbt", "getötet", "mord", "angriff", "krieg", "unfall", "brand", "messer", "festnahme", "opfer",
    "gewalt", "razzia", "pleite", "streik", "krise", "verletzt", "leiche", "polizei", "prozess", "anschlag",
    "morre", "morte", "mort", "assassin", "ataque", "guerra", "acidente", "incêndio", "preso", "prisão", "tiro",
    "fogo", "condena", "interdi", "cobranças", "indevid", "obdachlos", "säge", "fällen", "struggle", "strain", "tax",
    "problem", "warn", "danger", "gefahr", "warnung", "sorge", "kritik", "klage", "streit", "stau", "sperrung", "ausfall",
    "crime", "violência", "vítima", "ferido", "tragédia", "roubo", "operação", "denúncia", "corrupção", "polícia",
)


GOOD = (
    "win", "won", "wins", "record", "new", "open", "launch", "festival", "award", "prize", "love", "happy", "best", "free",
    "help", "rescue", "saved", "grow", "success", "celebrat", "welcome", "gift", "hope", "wonder", "discover", "cure",
    "eröffn", "neu", "sieg", "gewinn", "preis", "fest", "freude", "rettet", "hilft", "erfolg", "rekord", "wunder", "schön",
    "vence", "venceu", "ganha", "recorde", "inaugura", "festa", "prêmio", "campe", "sucesso", "alegria", "solidari", "melhor",
)


def is_gloomy(title: str) -> bool:
    """True when a headline carries bad news (death, crime, war, accidents, money trouble)."""
    low = f" {title.lower()} "
    return any(word in low for word in GLOOM)


def real_news(titles: list[str]) -> list[str]:
    """Headlines without the daily summary entry and without bad news."""
    calm = [t for t in titles if not any(word in t for word in DIGEST) and not is_gloomy(t)]
    return sorted(calm, key=lambda t: not any(word in t.lower() for word in GOOD))


def feed_titles(url: str) -> list[str]:
    """Raw headlines of an RSS feed; none when it cannot be read."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=20) as reply:
            return rss_titles(reply.read(), 40)
    except (OSError, ElementTree.ParseError):
        return []


def feed_news(region: dict, count: int = 1) -> list[str]:
    """Headlines for a region: good-news feeds first, then filtered normal news (both pass the word filter)."""
    good = [t for url in region["good"] for t in feed_titles(url) if not is_gloomy(t)]  # the safety net applies here too
    plain = real_news([t for url in region["plain"] for t in feed_titles(url)])
    return (good + plain)[:count]


def city_events(page: str, today: dt.date, count: int = 4) -> list[dict]:
    """The next events listed as schema.org data in a web page, soonest first."""
    found = []
    for block in re.findall(r"<script[^>]*ld\+json[^>]*>(.*?)</script>", page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        for node in (data if isinstance(data, list) else [data] + data.get("@graph", [])):
            for item in node.get("itemListElement", []) if node.get("@type") == "ItemList" else []:
                if not item or not item.get("startDate"):
                    continue
                start = dt.date.fromisoformat(item["startDate"][:10])
                end = dt.date.fromisoformat((item.get("endDate") or item["startDate"])[:10])
                if end >= today:
                    day = "Today" if start <= today else f"{start:%a} {start.day} {start:%b}"
                    found.append((start, {"day": day, "title": item.get("name", "").strip(),
                                          "place": (item.get("location") or {}).get("name", "")}))
    return [event for _, event in sorted(found, key=lambda pair: pair[0])][:count]


def munich_events(today: dt.date) -> list[dict]:
    """What is on at the Olympiapark; nothing when the page cannot be read."""
    try:
        with urllib.request.urlopen(OLYMPIAPARK, timeout=20) as reply:
            found = city_events(reply.read().decode("utf-8", "ignore"), today)
    except OSError as error:
        print(f"city events: page not read ({error})", file=sys.stderr)  # lands in the journal
        return []
    if not found:
        print("city events: page read but nothing found, did it change?", file=sys.stderr)
    return found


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
    news = [{"where": where, "title": title} for where, titles in
            (("Munich", feed_news(MUNICH)), ("Germany", feed_news(NEWS)), ("Brasil", feed_news(BRAZIL))) for title in titles]
    events = read("events.json")
    words, author = quote.today(now.date())
    day = 8 <= now.hour < 17
    return {
        "now": round(forecast.now), "feels": round(forecast.feels), "rain": forecast.rain_chance,
        "kind": forecast.wet_kind, "icon": render.icon(weather.kind(forecast.code, day), 100),
        "sunrise": data["daily"]["sunrise"][0][11:], "sunset": data["daily"]["sunset"][0][11:],
        "hours": next_hours(data, now),
        "days": week_days(data["daily"]), "news": news, "city": munich_events(now.date()),
        "events": upcoming(events, now.date()), "countdown": countdown(events, now.date()),
        "quote": words, "author": author, "music": check_songs.playable(read("music.json")),
    }
