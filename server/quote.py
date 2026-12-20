"""One quote a day from quotes.json, no repeat until all were shown."""
import datetime as dt
import json
from pathlib import Path

STEP = 263  # a prime, so consecutive days jump across the list and still visit every entry


def today(day: dt.date, quotes: list[list[str]] | None = None) -> tuple[str, str]:
    """The (words, author) pair for one date."""
    quotes = quotes or json.loads((Path(__file__).parent / "quotes.json").read_text())
    words, author = quotes[day.toordinal() * STEP % len(quotes)]
    return words, author
