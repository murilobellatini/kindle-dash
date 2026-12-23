"""Serve the wall picture on the home network only, under one secret path."""
import datetime as dt
import http.server
import ipaddress
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import remote
import check_songs
import kindle_link
import tvdata
import wall
import wallviews

HOME = Path.home() / ".config" / "kindle-wall"
HERE = Path(__file__).parent
PICTURE = HOME / "dash.png"
MAX_AGE = 600  # seconds before the picture is drawn again
LOCK = threading.Lock()


TV_FILES = {"tv.html": "text/html; charset=utf-8", "tv.json": "application/json", "skyline.js": "text/javascript"}  # the TV board, same secret path


def allowed(path: str, client: str, token: str) -> bool:
    """Only the exact secret path, only from a private address."""
    names = ("dash.png", *TV_FILES, "cmd", "state", "kcmd", "log")
    return path.split("?")[0] in [f"/{token}/{name}" for name in names] and ipaddress.ip_address(client).is_private


def battery_level(header: str | None) -> str:
    """The Kindle's charge from its request, such as "88%"; empty if missing or odd."""
    digits = (header or "").removesuffix("%")
    return digits if digits.isdecimal() and len(digits) <= 3 and int(digits) <= 100 else ""


def refresh(battery: str = "") -> None:
    """Draw a new picture if the old one is stale; keep the old one if drawing fails."""
    with LOCK:
        stored = HOME / "battery"
        changed = bool(battery) and (not stored.exists() or stored.read_text() != battery)
        if battery:
            stored.write_text(battery)
        if not changed and PICTURE.exists() and time.time() - PICTURE.stat().st_mtime < MAX_AGE:
            return
        draft = HOME / "draft.png"
        command = [sys.executable, str(HERE / "render.py"), "--out", str(draft), "--events", str(HOME / "events.json"), "--groceries", str(HOME / "groceries.json")]
        if stored.exists():
            command += ["--battery", stored.read_text()]
        try:
            subprocess.run(command, check=True, timeout=90)
            draft.replace(PICTURE)
        except (subprocess.SubprocessError, OSError) as error:
            print(f"{dt.datetime.now():%H:%M} not drawn: {error}", file=sys.stderr)


def refresh_board() -> None:
    """Rewrite the TV board's data if it is stale; keep the old one if that fails."""
    path = HOME / "tv.json"
    with LOCK:
        music = HOME / "music.json"  # a changed song list must reach the TV at once
        fresh = path.exists() and time.time() - path.stat().st_mtime < MAX_AGE - 60
        if fresh and not (music.exists() and music.stat().st_mtime > path.stat().st_mtime):
            return
        check_songs.start_in_background()  # new songs are tested before the TV may play them
        try:
            path.write_text(json.dumps(tvdata.build(dt.datetime.now())))
        except (OSError, ValueError, KeyError) as error:
            print(f"{dt.datetime.now():%H:%M} board not updated: {error}", file=sys.stderr)


class Handler(http.server.BaseHTTPRequestHandler):
    """GET of the picture, everything else is not found."""

    token = ""

    def do_GET(self) -> None:  # noqa: N802
        if not allowed(self.path, self.client_address[0], self.token):
            self.send_error(404)
            return
        name = self.path.split("?")[0].rsplit("/", 1)[1]
        if name == "cmd":
            self.send_json(remote.read_command())
            return
        if name in ("state", "log"):
            self.send_error(405)
            return
        if name == "kcmd":
            wall.current()  # a peek that ran out goes back to Home and tells the Kindle
            self.send_json(kindle_link.read_command())
            return
        if name in TV_FILES:
            if name == "tv.json":
                refresh_board()
                if not (HOME / "tv.json").exists():
                    self.send_error(503)
                    return
                self.send_json({**json.loads((HOME / "tv.json").read_text()), "resume": remote.resume_point()})
                return
            self.send_file((HERE if name in ("tv.html", "skyline.js") else HOME) / name, TV_FILES[name])
            return
        refresh(battery_level(self.headers.get("X-Battery")))
        view = wall.current()["view"]
        shown = wallviews.picture(view) if view != "home" else None
        self.send_file(shown or PICTURE, "image/png")

    def do_POST(self) -> None:  # noqa: N802
        """The TV tells where it is in the show."""
        size = int(self.headers.get("Content-Length") or 0)
        is_log = self.path.endswith("/log")
        limit = kindle_link.LOG_MAX * 2 if is_log else 2000
        if not allowed(self.path, self.client_address[0], self.token) or not (is_log or self.path.endswith("/state")) or size > limit:
            self.send_error(404)
            return
        body = self.rfile.read(size)
        saved = kindle_link.save_log(body) if is_log else remote.save_state(body)
        self.send_response(204 if saved else 400)
        self.end_headers()

    def send_json(self, data: dict) -> None:
        """One JSON answer."""
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path: Path, kind: str) -> None:
        """One file, or "not ready" if it was never made."""
        if not path.exists():
            self.send_error(503)
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args: object) -> None:
        """Keep the secret path out of the logs."""


def main() -> None:
    """Run on the address and port given as arguments."""
    Handler.token = (HOME / "token").read_text().strip()
    http.server.ThreadingHTTPServer((sys.argv[1], int(sys.argv[2])), Handler).serve_forever()


if __name__ == "__main__":
    main()
