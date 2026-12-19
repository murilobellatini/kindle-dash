"""Group the next seven days of events into the rows that fit on the screen."""
import datetime as dt

PER_DAY = 3

def label(day: dt.date, today: dt.date) -> str:
    """Name of a day as shown on the left."""
    ahead = (day - today).days
    return {0: "Today", 1: "Tomorrow"}.get(ahead, day.strftime("%a %-d"))


def rows(events: list[dict], today: dt.date, room: int) -> list[dict]:
    """At most `room` lines (day headings included), all-day first, "+N more" for the rest."""
    days: dict[dt.date, list[dict]] = {}
    for event in events:
        day = (dt.date.fromisoformat(event["date"]) if "date" in event
               else today + dt.timedelta(days=event["in"]))
        if 0 <= (day - today).days < 7:
            days.setdefault(day, []).append(event)
    out: list[dict] = []
    total = sum(len(found) for found in days.values())
    shown = used = 0
    for day in sorted(days):
        found = sorted(days[day], key=lambda e: e.get("time", ""))
        keep = found if len(found) <= PER_DAY else found[:PER_DAY - 1]
        block = [{"day": "", "title": e["title"], "time": e.get("time", "")} for e in keep]
        if len(found) > len(keep):
            block.append({"day": "", "title": f"+{len(found) - len(keep)} more", "time": ""})
        for row in block:
            row["soon"] = (day - today).days < 2
        spare = room - used - (1 if total - shown > len(found) else 0)
        if len(block) + 1 > spare:
            break
        block[0].update(day=label(day, today), first=True)
        out += block
        used += len(block) + 1
        shown += len(found)
    if total > shown:
        out.append({"day": "", "title": f"+{total - shown} more this week", "time": "", "first": True})
    return out
