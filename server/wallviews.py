"""Pictures of the extra wall views (Weather, Us, To-do, Message), same look as Home."""
import datetime as dt
import fcntl
import html
import json
from pathlib import Path

import quote
import render
import wall
import wallweather
import week

HOME = wall.kindle_link.HOME
CSS = """
*{box-sizing:border-box;margin:0}body{width:1072px;height:1448px;background:#fff;color:#000;font-family:"DejaVu Sans",Verdana,sans-serif}
.p{padding:84px 72px 40px;height:100%;display:flex;flex-direction:column}
.hd{display:flex;justify-content:space-between;align-items:baseline;padding-bottom:22px;border-bottom:5px solid #000}.hd b{font-size:60px}.hd span{font-size:44px}
.rl{border:0;border-top:2px solid #000;margin:0}.rk{border:0;border-top:5px solid #000;margin:0}
.hero{display:flex;align-items:center;justify-content:space-around;padding:2px 0;font-size:38px;line-height:1.3}.hero .n{font-size:190px;font-weight:700;line-height:1}
.two{display:flex;padding:24px 0}.two>div{flex:1}
.cap{font-size:34px;letter-spacing:6px;font-weight:700;margin-bottom:14px}.t{font-size:40px;line-height:1.45;display:flex;justify-content:space-between}.t i{font-style:normal;color:#666}
.q{text-align:center;padding:24px 0 8px;font:italic 44px "DejaVu Serif",Georgia,serif;border-top:2px solid #000}.q b{display:block;font:700 36px "DejaVu Sans",sans-serif;margin-top:6px}
.ft{text-align:center;font-size:32px;color:#444;padding-top:14px}
.bar{height:34px;border:4px solid #000;margin:8px 0 18px}.bar i{display:block;height:100%;background:#000}
.mid{flex:1;display:flex;flex-direction:column;justify-content:center;text-align:center}
.cols{display:flex;gap:6px;align-items:flex-end;border-bottom:2px solid #000}.cols>div{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%}
.lbl{display:flex;text-align:center}.lbl span{flex:1}
.row{padding:20px 0;border-bottom:2px solid #000;align-items:baseline;gap:30px}.row span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}.row i{flex:none}
"""


def esc(text: object) -> str:
    """Safe text for the page."""
    return html.escape(str(text))


def header(left: str, right: str) -> str:
    """The title row with the thick rule."""
    return f'<div class="hd"><b>{esc(left)}</b><span>{esc(right)}</span></div>'


def footer(now: dt.datetime, battery: str) -> str:
    """The last line, like Home."""
    return f'<div class="ft">{"Battery " + battery + "% · " if battery else ""}Updated {now:%H:%M}</div>'


def quote_block(now: dt.datetime) -> str:
    """Today's quote."""
    words, author = quote.today(now.date())
    return f'<div class="q">“{esc(words)}”<b>{esc(author)}</b></div>'


def weather_view(now: dt.datetime, battery: str) -> str:
    """Now, next 12 hours (sky, temperature bars, rain in mm) and next 7 days (sky, high and low bars)."""
    data = wallweather.fetch()
    ic = lambda kind, size: render.icon(kind, size)  # noqa: E731
    hours, days = data["hours"], data["days"]
    lo, hi = min(h["t"] for h in hours), max(h["t"] for h in hours)
    bars = "".join(
        f'<div><div style="font-size:30px;margin-bottom:4px">{h["t"]}°</div>'
        f'<div style="width:56%;background:#000;height:{15 + (h["t"] - lo) / max(hi - lo, 1) * 70:.0f}%"></div></div>' for h in hours)
    top, bottom = max(d["hi"] for d in days) + 1, min(d["lo"] for d in days) - 3
    y = lambda v: (top - v) / (top - bottom) * 100  # noqa: E731
    columns = "".join(
        f'<div style="position:relative"><div style="position:absolute;left:32%;right:32%;top:{y(d["hi"]):.1f}%;bottom:{100 - y(d["lo"]):.1f}%;background:#000"></div>'
        f'<div style="position:absolute;width:100%;text-align:center;font-size:30px;top:calc({y(d["hi"]):.1f}% - 36px)">{d["hi"]}°</div>'
        f'<div style="position:absolute;width:100%;text-align:center;font-size:30px;color:#555;top:calc({y(d["lo"]):.1f}% + 4px)">{d["lo"]}°</div></div>' for d in days)
    total = sum(h["mm"] for h in hours)
    return (f'<div class="p" style="padding-top:70px">{header("Munich", now.strftime("%A, %-d %B"))}'
            f'<div class="hero"><div class="n">{data["now"]}°</div>{ic(data["kind"], 150)}'
            f'<div>Feels {data["feels"]}°<br>Wind {data["wind"]} km/h<br>Sun {data["sun"][0]} – {data["sun"][1]}</div></div><hr class="rk">'
            f'<div class="cap" style="margin:14px 0 6px">NEXT 12 HOURS</div>'
            f'<div class="lbl">{"".join(f"<span>{ic(h["kind"], 58)}</span>" for h in hours)}</div>'
            f'<div class="cols" style="height:200px;margin-top:4px">{bars}</div>'
            f'<div class="lbl" style="font-size:26px;color:#555;margin-top:4px">{"".join(f"<span>{h["h"]}h</span>" for h in hours)}</div>'
            f'<div class="lbl" style="font-size:28px;margin-top:2px">{"".join(f"<span>{h["mm"]:g}</span>" for h in hours)}</div>'
            f'<div style="font-size:24px;color:#555;text-align:right">rain, mm per hour · total {total:.1f} mm</div>'
            f'<hr class="rk" style="margin-top:14px"><div class="cap" style="margin:14px 0 4px">NEXT 7 DAYS</div>'
            f'<div class="lbl">{"".join(f"<span>{ic(d["kind"], 64)}</span>" for d in days)}</div>'
            f'<div class="cols" style="height:250px;gap:10px;margin-top:4px;align-items:stretch">{columns}</div>'
            f'<div class="lbl" style="font-size:30px;margin-top:6px">{"".join(f"<span>{d["name"]}<br><span style=\"font-size:24px;color:#555\">{d["mm"]} mm</span></span>" for d in days)}</div>'
            f'<div style="flex:1;min-height:20px"></div>{footer(now, battery)}</div>')


def count_text(count: dict, today: dt.date) -> tuple[str, str]:
    """Days to the countdown date: the big number and its caption."""
    try:
        left = (dt.date.fromisoformat(count["date"]) - today).days
    except ValueError:
        return "–", "set a countdown in Setup"
    return (str(left), f'day{"" if left == 1 else "s"} to {count["label"] or "go"}') if left >= 0 else ("0", f'{count["label"] or "It"} is here')


def us_view(now: dt.datetime, battery: str, state: dict) -> str:
    """Countdown, the next dates and the first open to-dos."""
    big, caption = count_text(state["count"], now.date())
    try:
        events = json.loads((HOME / "events.json").read_text())
    except (OSError, ValueError):
        events = []
    nxt = "".join(f'<div class="t"><span>{esc(e["title"][:28])}</span><i>{esc((e["day"] + " " + e["time"]).strip() or "")}</i></div>'
                  for e in _first_events(events, now.date()))
    todo = [t for t in state["todos"] if not t["done"]][:3]
    mine = "".join(f'<div class="t" style="font-size:44px;padding:8px 0"><span>☐ {esc(t["t"])}</span><i>{esc(t["o"])}</i></div>' for t in todo) or '<div class="t"><i>Nothing open</i></div>'
    return (f'<div class="p">{header("Us", now.strftime("%A, %-d %B"))}'
            + (f'<div class="hero" style="padding:10px 0"><div class="n" style="font-size:240px">{big}</div><div style="font-size:50px">{esc(caption)}</div></div><hr class="rk">' if state["count"]["date"] else "")
            + f'<div style="padding:24px 0"><div class="cap">NEXT</div>{nxt or "<div class=t><i>Nothing planned</i></div>"}</div><hr class="rk">'
            f'<div style="flex:1;display:flex;flex-direction:column;justify-content:center"><div class="cap">TO DO TOGETHER</div>{mine}</div>'
            f'{quote_block(now)}{footer(now, battery)}</div>')


def _first_events(events: list[dict], today: dt.date) -> list[dict]:
    """The next three events with their day name."""
    out: list[dict] = []
    day = ""
    for row in week.rows(events, today, room=6):
        day = row["day"] or day
        if row["time"] or row["title"] and not row["title"].startswith("+"):
            out.append({"title": row["title"], "day": day if row.get("first") else "", "time": row["time"]})
    return out[:3]


def todo_view(now: dt.datetime, battery: str, state: dict) -> str:
    """Open to-dos (at most 8) and the last done ones; one line each."""
    open_, done = [t for t in state["todos"] if not t["done"]], [t for t in state["todos"] if t["done"]]

    def line(t: dict, size: int, pad: int) -> str:
        mark = f'☑ <s>{esc(t["t"])}</s>' if t["done"] else f'☐ {esc(t["t"])}'
        return f'<div class="t row" style="font-size:{size}px;padding:{pad}px 0"><span>{mark}</span><i style="font-size:{size * 0.72:.0f}px">{esc(t["o"])}</i></div>'
    more = f'<div class="t" style="font-size:40px;color:#555;padding:14px 0">+ {len(open_) - 8} more</div>' if len(open_) > 8 else ""
    body = "".join(line(t, 52, 20) for t in open_[:8]) or '<div class="t" style="font-size:52px;padding:30px 0"><span>All done</span></div>'
    return (f'<div class="p">{header("To-do", "Murilo & Bruna")}<div class="cap" style="margin-top:24px">OPEN · {len(open_)}</div>{body}{more}'
            f'<div style="flex:1"></div><div class="cap">DONE · {len(done)}</div>{"".join(line(t, 40, 8) for t in done[-2:])}'
            f'<div style="height:24px"></div>{footer(now, battery)}</div>')


def note_view(now: dt.datetime, battery: str, state: dict) -> str:
    """The message in big type, who sent it and when."""
    note = state["note"]
    text = note["text"] or "No message"
    size = 64 if len(text) > 90 else 84 if len(text) > 45 else 108
    sender = f'From {esc(note["from"])} · {esc(note["at"])}' if note["text"] else ""
    return (f'<div class="p">{header("Message", now.strftime("%A, %-d %B"))}'
            f'<div class="mid" style="font-size:{size}px;font-weight:700;line-height:1.25;padding:0 10px;{"" if note["text"] else "color:#888;font-weight:400"}">{esc(text)}</div>'
            f'<div class="ft" style="font-size:36px;padding-bottom:20px">{sender}</div><hr class="rk">'
            f'<div style="padding:20px 0;font-size:36px;text-align:center">{esc(now.strftime("%A, %-d %B"))}</div>{footer(now, battery)}</div>')


def markup(view: str, state: dict, now: dt.datetime, battery: str) -> str:
    """The whole page of one view."""
    body = {"weather": lambda: weather_view(now, battery), "us": lambda: us_view(now, battery, state),
            "todo": lambda: todo_view(now, battery, state), "note": lambda: note_view(now, battery, state)}[view]()
    return f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"


SAMPLE = {"note": {"text": "Dinner at 19:00, back soon", "from": "Bruna", "at": "18:05"},
          "todos": [{"t": "Pay the invoice", "o": "Murilo", "done": False}, {"t": "Book the Lisbon taxi", "o": "Bruna", "done": False},
                    {"t": "Renew the passport", "o": "Murilo", "done": False}, {"t": "Buy gifts", "o": "Murilo", "done": True}],
          "count": {"label": "Lisbon", "date": (dt.date.today() + dt.timedelta(days=2)).isoformat()}}


def picture(view: str, sample: bool = False) -> Path | None:
    """The PNG of a view, redrawn when the state changed or it is older than ten minutes; None if drawing fails.

    `sample` draws it with example data (only for previews of empty views)."""
    state = wall.load()
    if sample and wall.is_empty(view, state):
        state = {**state, **{k: v for k, v in SAMPLE.items() if k in state}}
        view_key = f"{view}-example"
    else:
        view_key = view
    out = HOME / f"wall-{view_key}.png"
    stamp = HOME / f"wall-{view_key}.rev"
    fresh = out.exists() and stamp.exists() and stamp.read_text() == wall.content_key(state) and dt.datetime.now().timestamp() - out.stat().st_mtime < 600
    if fresh:
        return out
    with (HOME / "wall.lock").open("w") as lock:  # the Kindle service and the phone page both draw
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _draw(view, state, out, stamp)


def _draw(view: str, state: dict, out: Path, stamp: Path) -> Path | None:
    """Draw one view now (called with the file lock held)."""
    if out.exists() and stamp.exists() and stamp.read_text() == wall.content_key(state) and dt.datetime.now().timestamp() - out.stat().st_mtime < 600:
        return out
    battery = (HOME / "battery").read_text() if (HOME / "battery").exists() else ""
    try:
        draft = out.with_suffix(".draft.png")
        render.shoot(markup(view, state, dt.datetime.now(), battery), draft)
        draft.replace(out)
        stamp.write_text(wall.content_key(state))
    except Exception as error:  # noqa: BLE001 - a failed drawing keeps the old picture
        print(f"{dt.datetime.now():%H:%M} view {view} not drawn: {error}")
        return out if out.exists() else None
    return out


def main() -> None:
    """`python wallviews.py <view>`: draw one view now and print the picture's path."""
    import sys
    args = sys.argv[1:]
    if args == ["all"]:  # warm every picture the phone page shows
        state = wall.load()
        for name in wall.VIEWS[1:]:
            picture(name)
            if wall.is_empty(name, state):
                picture(name, sample=True)
        return
    ok = args and args[0] in wall.VIEWS and args[0] != "home"
    path = picture(args[0], sample=args[1:] == ["example"]) if ok else None
    print(path or "")
    sys.exit(0 if path else 1)


if __name__ == "__main__":
    main()
