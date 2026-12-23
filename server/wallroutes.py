"""The phone page for the Kindle wall: routes added to the TV remote (same Google login, `/tv/wall`)."""
import io
import json
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw

import kindle_link
import wall

HERE = Path(__file__).parent
PYTHON = Path.home() / "projects/fitgo/.venv/bin/python"  # has the browser that draws the views
FILES = {"": ("wallpage.html", "text/html; charset=utf-8"), "wall.js": ("wall.js", "text/javascript")}
ICON = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='14' fill='#141a3d'/>"
        "<rect x='19' y='9' width='26' height='46' rx='4' fill='#fff'/><rect x='23' y='15' width='18' height='3' fill='#141a3d'/>"
        "<rect x='23' y='22' width='18' height='2' fill='#141a3d'/><rect x='23' y='27' width='12' height='2' fill='#141a3d'/>"
        "<circle cx='32' cy='46' r='4' fill='#ffc46b'/></svg>")
MANIFEST = {"name": "Kindle wall", "short_name": "Kindle wall", "start_url": "./", "display": "standalone",
            "background_color": "#0a1130", "theme_color": "#0a1130",
            "icons": [{"src": "icon.png", "sizes": "180x180", "type": "image/png"}, {"src": "icon.svg", "sizes": "any", "type": "image/svg+xml"}]}
Reply = tuple[int, bytes, str]


def icon_png() -> bytes:
    """The home-screen icon (180 px) drawn like the SVG."""
    img = Image.new("RGB", (180, 180), "#141a3d")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((53, 25, 127, 155), radius=11, fill="#ffffff")
    for top, width in ((42, 50), (62, 50), (76, 34)):
        draw.rectangle((65, top, 65 + width, top + 6), fill="#141a3d")
    draw.ellipse((78, 118, 102, 142), fill="#ffc46b")
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


WARM: dict = {"at": 0.0, "rev": "", "proc": None}


def warm(rev: str) -> None:
    """Draw all pictures in the background, once per change, so the previews are ready when the page asks."""
    proc = WARM["proc"]
    if (WARM["rev"] == rev and time.time() - WARM["at"] < 540) or (proc and proc.poll() is None):
        return
    WARM.update(rev=rev, at=time.time(), proc=subprocess.Popen([str(PYTHON), str(HERE / "wallviews.py"), "all"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))


def state() -> dict:
    """What the page needs: the wall state, the views and how long ago the Kindle asked."""
    now = time.time()
    try:
        seen = int(now - (kindle_link.HOME / "battery").stat().st_mtime)
    except OSError:
        seen = 99999
    current = wall.current()
    try:
        waiting = kindle_link.COMMAND.stat().st_mtime > (kindle_link.HOME / "battery").stat().st_mtime
        since = int(now - kindle_link.COMMAND.stat().st_mtime)
    except OSError:
        waiting, since = False, 0
    warm(wall.content_key(current))
    return {**current, "now": now, "waiting": waiting, "since": since, "ck": wall.content_key(current), "seen": seen, "views": [{"id": v, "name": wall.NAMES[v], "empty": wall.is_empty(v, wall.load())} for v in wall.VIEWS]}


def picture(view: str, example: bool = False) -> Reply:
    """PNG of one view for the phone (Home is the wall picture itself)."""
    state = wall.load()
    key = f"{view}-example" if example and wall.is_empty(view, state) else view
    ready, stamp = kindle_link.HOME / f"wall-{key}.png", kindle_link.HOME / f"wall-{key}.rev"
    if view == "home":
        path = kindle_link.HOME / "dash.png"
    elif ready.exists() and stamp.exists() and stamp.read_text() == wall.content_key(state) and time.time() - ready.stat().st_mtime < 600:
        path = ready  # already drawn: no need to start the browser
    else:
        done = subprocess.run([str(PYTHON), str(HERE / "wallviews.py"), view, *(["example"] if example else [])], capture_output=True, text=True, timeout=120, check=False)
        path = Path(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else None
    if not path or not path.exists():
        return 503, b"{}", "application/json"
    return 200, path.read_bytes(), "image/png"


def get(path: str) -> Reply | None:
    """Answer a GET under /wall, or None if the path is not ours."""
    path, _, query = path.partition("?")
    path_has_example = "example" in query
    if path in ("/wall", "/wall/"):
        return 200, (HERE / FILES[""][0]).read_bytes(), FILES[""][1]
    if not path.startswith("/wall/"):
        return None
    name = path[len("/wall/"):]
    if name in FILES:
        return 200, (HERE / FILES[name][0]).read_bytes(), FILES[name][1]
    if name == "api":
        return 200, json.dumps(state()).encode(), "application/json"
    if name == "icon.svg":
        return 200, ICON.encode(), "image/svg+xml"
    if name == "icon.png":
        return 200, icon_png(), "image/png"
    if name == "manifest.json":
        return 200, json.dumps(MANIFEST).encode(), "application/manifest+json"
    if name.startswith("pic/") and name.endswith(".png") and name[4:-4] in wall.VIEWS:
        return picture(name[4:-4], example=path_has_example)
    return 404, b"{}", "application/json"


def act(body: dict) -> bool:
    """Run one phone action (only these words)."""
    action = str(body.get("action", ""))
    print(f"{time.strftime('%d %H:%M:%S')} wall {action} {body.get('view', '')}", flush=True)
    if action in kindle_link.ACTIONS:
        return kindle_link.send(action)
    handlers = {
        "show": lambda: wall.show(str(body.get("view", "")), bool(body.get("back"))),
        "note": lambda: wall.set_note(body.get("text"), body.get("from")),
        "note_clear": wall.clear_note,
        "todo_add": lambda: wall.change_todos("add", body.get("text"), body.get("owner")),
        "todo_toggle": lambda: wall.change_todos("toggle", body.get("index")),
        "todo_clear": lambda: wall.change_todos("clear"),
        "settings": lambda: wall.settings(body.get("peek"), body.get("hidden"), body.get("count")),
    }
    return handlers[action]() if action in handlers else False
