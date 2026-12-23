"""State of the wall: which view the Kindle shows, the message, the to-dos and the settings.

The phone page changes it; `serve.py` draws the picture of the chosen view.
A view stays on the Kindle until you change it; with "back to Home" on it returns after a few minutes.
"""
import hashlib
import json
import threading
import time
from pathlib import Path

import kindle_link

FILE = kindle_link.HOME / "wall.json"
LOCK = threading.RLock()
VIEWS = ("home", "weather", "us", "todo", "note")
NAMES = {"home": "Home", "weather": "Weather", "us": "Us", "todo": "To-do", "note": "Message"}
PEEKS = (5, 10, 30)  # minutes before "back to Home" returns
OWNERS = ("Murilo", "Bruna")
MAX_TODOS, MAX_TEXT = 40, 60
DEFAULT = {"view": "home", "until": 0, "peek": 10, "hidden": [], "rev": 0,
           "note": {"text": "", "from": "Murilo", "at": ""},
           "todos": [], "count": {"label": "", "date": ""}}


def load() -> dict:
    """The saved state on top of the defaults."""
    try:
        saved = json.loads(FILE.read_text())
    except (OSError, ValueError):
        saved = {}
    return {**DEFAULT, **(saved if isinstance(saved, dict) else {})}


def save(state: dict) -> dict:
    """Write the state; every write gets a new revision so pictures know to redraw."""
    state["rev"] = time.time_ns() // 1000
    kindle_link.HOME.mkdir(parents=True, exist_ok=True)
    draft = FILE.with_suffix(".tmp")
    draft.write_text(json.dumps(state))
    draft.replace(FILE)
    return state


def current() -> dict:
    """The state; a peek that ran out goes back to Home and the Kindle is told to redraw."""
    with LOCK:
        state = load()
        if state["view"] != "home" and state["until"] and time.time() > state["until"]:
            state.update(view="home", until=0)
            save(state)
            kindle_link.send("refresh")
        return state


def show(view: str, back: bool = False) -> bool:
    """Put a view on the Kindle; it stays unless `back` (then Home returns after the peek minutes). False if unknown or off."""
    with LOCK:
        state = load()
        if view not in VIEWS or (view != "home" and view in state["hidden"]):
            return False
        wait = state["peek"] * 60 if back and view != "home" else 0
        state.update(view=view, until=time.time() + wait if wait else 0)
        save(state)
    return kindle_link.send("refresh")


def clean(text: object, limit: int = MAX_TEXT) -> str:
    """One short line of plain text."""
    return " ".join(str(text).split())[:limit]


def set_note(text: object, sender: object) -> bool:
    """Put a message on the wall and keep it there."""
    text = clean(text, 140)
    if not text:
        return False
    with LOCK:
        state = load()
        state["note"] = {"text": text, "from": sender if sender in OWNERS else OWNERS[0], "at": time.strftime("%H:%M")}
        save(state)
    return show("note")


def clear_note() -> bool:
    """Remove the message; the wall goes back to Home if it showed it."""
    with LOCK:
        state = load()
        state["note"] = {**DEFAULT["note"]}
        gone = state["view"] == "note"
        if gone:
            state.update(view="home", until=0)
        save(state)
    return kindle_link.send("refresh")


def change_todos(action: str, value: object = "", owner: object = "") -> bool:
    """add (text, owner), toggle (index), clear (drop the done ones); then peek at the list."""
    with LOCK:
        state = load()
        todos = state["todos"]
        if action == "add" and clean(value) and len(todos) < MAX_TODOS:
            todos.append({"t": clean(value), "o": owner if owner in OWNERS else OWNERS[0], "done": False})
        elif action == "toggle" and isinstance(value, int) and 0 <= value < len(todos):
            todos[value]["done"] = not todos[value]["done"]
        elif action == "clear":
            state["todos"] = [t for t in todos if not t["done"]]
        else:
            return False
        save(state)
    return show("todo")


def settings(peek: object = None, hidden: object = None, count: object = None) -> bool:
    """Peek minutes, switched-off views and the countdown (label + date)."""
    with LOCK:
        state = load()
        if peek in PEEKS:
            state["peek"] = peek
        if isinstance(hidden, list):
            state["hidden"] = [v for v in hidden if v in VIEWS and v != "home"]
            if state["view"] in state["hidden"]:
                state.update(view="home", until=0)
        if isinstance(count, dict):
            state["count"] = {"label": clean(count.get("label", ""), 30), "date": clean(count.get("date", ""), 10)}
        save(state)
    return kindle_link.send("refresh")


def is_empty(view: str, state: dict) -> bool:
    """True when a view has nothing of yours in it yet (the phone then shows an example)."""
    return {"note": not state["note"]["text"], "todo": not state["todos"], "us": not state["count"]["date"]}.get(view, False)


def content_key(state: dict) -> str:
    """Changes only when what the pictures show changes (not when the view or the peek time does)."""
    shown = {k: state[k] for k in ("note", "todos", "count")}
    return hashlib.md5(json.dumps(shown, sort_keys=True).encode()).hexdigest()[:12]
