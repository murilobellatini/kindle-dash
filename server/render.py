"""Draw the wall screen as a grayscale PNG sized for a Kindle Paperwhite."""
import argparse
import datetime as dt
import html
import json
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

import chart
import quote
import week
import weather

SIZE = {"width": 1072, "height": 1448}
HERE = Path(__file__).parent
CLOUD = '<path d="M28 74h46a17 17 0 0 0 2-34 24 24 0 0 0-46-4 19 19 0 0 0-2 38z"/>'
ICONS = {
    "sun": '<circle cx="50" cy="50" r="18"/><path d="M50 12v10M50 78v10M12 50h10M78 50h10'
           'M23 23l7 7M70 70l7 7M77 23l-7 7M30 70l-7 7"/>',
    "cloud": CLOUD,
    "moon": '<path d="M62 16a36 36 0 1 0 22 52 30 30 0 0 1-22-52z"/>',
    "rain": CLOUD + '<path d="M36 82l-4 10M52 82l-4 10M68 82l-4 10"/>',
    "snow": CLOUD + '<path d="M36 82v16M29 86l14 8M43 86l-14 8M66 82v16M59 86l14 8M73 86l-14 8"/>',
    "partly": '<circle cx="66" cy="30" r="13"/><path d="M66 6v5M90 30h-5M83 13l-4 4M49 13l4 4"/>'
              '<path fill="#fff" d="M20 82h44a15 15 0 0 0 2-30 22 22 0 0 0-42-3 17 17 0 0 0-4 33z"/>',
}


def icon(name: str, size: int) -> str:
    """One line icon as inline SVG."""
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" fill="none" stroke="#000" '
            f'stroke-width="5" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def rain_lines(chance: int, mm: float) -> str:
    """Millimetres above percent; "dry" fills both lines."""
    if not (chance or mm):
        return '<small class="dry">dry</small>'
    return f"<small>{weather.millimetres(mm)}</small><small>{chance}%</small>"


def page(city: str, forecast: weather.Forecast, events: list[dict], now: dt.datetime,
         groceries: list[str] | None = None,
         style: str = "days", battery: int | None = None) -> str:
    """Fill the template."""
    groceries = groceries or []
    wet = forecast.rain_chance >= weather.RAIN_LIMIT
    since = weather.millimetres(forecast.amount) + (f" from {forecast.rain_from}" if wet else " in 12 hours")
    days = "".join(f"<div><b>{name}</b>{icon(image, 110)}<span>{round(high)}° <i>{round(low)}°</i></span>"
                   f"{rain_lines(chance, mm)}</div>"
                   for name, image, high, low, chance, mm in forecast.days)
    found = week.rows(events, now.date(), room=6 if style == "chart" else 11)
    rows = "".join(
        (f'<li class="day">{e["day"]}</li>' if e["day"] else "")
        + f'<li><span>{html.escape(e["title"])}</span><i>{html.escape(e["time"])}</i></li>'
        for e in found) or "<li>Nothing planned</li>"
    shown = groceries if len(groceries) <= 7 else groceries[:6] + [f"+{len(groceries) - 6} more"]
    buy = "".join(f"<li><span>{html.escape(item)}</span></li>" for item in shown) or "<li>Nothing</li>"
    if style == "chart":
        high, low = forecast.today
        points = [("Today", weather.kind(forecast.code), high, low)] + [d[:4] for d in forecast.days]
        days = chart.draw([(n, icon(i, 60), h, lo) for n, i, h, lo in points])
    calm = "calm" if len(found) <= 3 and len(shown) <= 3 else ""
    words, author = quote.today(now.date())
    values = {
        "style": style,
        "calm": calm,
        "city": html.escape(city), "date": now.strftime("%A, %-d %B"),
        "icon": icon(weather.kind(forecast.code, now.hour in range(8, 17)), 180),
        "now": round(forecast.now), "wide": " wide" if len(str(round(forecast.now))) > 2 else "",
        "feels": round(forecast.feels),
        "quote": html.escape(words), "author": html.escape(author), "windy": " · windy" if forecast.wind >= weather.WINDY else "",
        "days": days,
        "chance": forecast.rain_chance, "kind": forecast.wet_kind, "since": since,
        "battery": "" if battery is None else f"Battery {battery}% · ",
        "events": rows, "groceries": buy, "updated": now.strftime("%H:%M"),
    }
    text = (HERE / "screen.html").read_text()
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", str(value))
    return text


def shoot(markup: str, out: Path) -> None:
    """Screenshot the page at Kindle size."""
    with sync_playwright() as play:
        browser = play.chromium.launch()
        tab = browser.new_page(viewport=SIZE)
        tab.set_content(markup)
        tab.add_style_tag(content="html{filter:grayscale(1)}")
        tab.screenshot(path=str(out))
        browser.close()
    Image.open(out).convert("L").save(out)  # the Kindle wants grayscale without alpha


def main() -> None:
    """Command line entry."""
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--city", default="Munich")
    args.add_argument("--lat", type=float, default=48.137)
    args.add_argument("--lon", type=float, default=11.575)
    args.add_argument("--events", type=Path, default=HERE / "events.sample.json")
    args.add_argument("--groceries", type=Path, default=HERE / "groceries.sample.json")
    args.add_argument("--style", choices=("days", "chart"), default="days")
    args.add_argument("--battery", type=int)
    args.add_argument("--out", type=Path, default=Path("dash.png"))
    opts = args.parse_args()
    events = json.loads(opts.events.read_text())
    markup = page(opts.city, weather.fetch(opts.lat, opts.lon), events, dt.datetime.now(), json.loads(opts.groceries.read_text()), opts.style, opts.battery)
    shoot(markup, opts.out)


if __name__ == "__main__":
    main()
