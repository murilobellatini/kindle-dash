"""Phone remote for the TV board (port 3024, `/tv/`). Behind the Google login (nginx).

Lists the shows, tells the TV what to play. The TV picks the command up within 4 seconds.
Run: python3 tvremote.py  (TVREMOTE_PORT)
"""
import json
import os
import subprocess
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import check_songs
import remote
import wallroutes

PAGE = Path(__file__).with_name("tvremote.html")
SKYLINE = Path(__file__).with_name("skyline.js")
MUSIC = remote.HOME / "music.json"
CATT_PYTHON = Path.home() / ".local/share/catt-venv/bin/python"
WATCHER = "kindle-wall-tvwatch.service"  # shows the board when the Chromecast wakes
CALENDAR = "kindle-wall-fetch.timer"  # reads the calendar with AI every 3 hours


def systemctl(*args: str) -> subprocess.CompletedProcess:
    """One `systemctl --user` call."""
    return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True, timeout=20, check=False)


def paused() -> bool:
    """True while the board does not start by itself."""
    return systemctl("is-enabled", WATCHER).stdout.strip() != "enabled"


def hold(on: bool) -> bool:
    """Pause (or restart) the auto-start and the calendar reading; it stays so when the Pi restarts."""
    for unit in (WATCHER, CALENDAR):
        if systemctl("disable" if on else "enable", "--now", unit).returncode:
            return False
    if on:
        remote.send("pause")
    return True


def shows() -> list[dict]:
    """The shows the TV can play."""
    try:
        return [{"id": song["id"], "artist": song["artist"], "style": song.get("style", "More")} for song in check_songs.playable(json.loads(MUSIC.read_text()))]
    except (OSError, ValueError, KeyError):
        return []


def overview() -> dict:
    """What the page needs: the shows and where the TV is."""
    return {"shows": shows(), "now": remote.read_state(), "paused": paused()}


def act(body: dict) -> bool:
    """Run one button press; a show must be one we know."""
    action, video = str(body.get("action", "")), str(body.get("id", ""))
    print(f"{time.strftime('%d %H:%M:%S')} button {action} {video}", flush=True)  # lands in the journal
    if action in ("hold", "release"):
        return hold(action == "hold")
    if action == "play" and video not in {show["id"] for show in shows()}:
        return False
    if action in ("play", "start"):  # the only buttons that may switch the TV on
        subprocess.Popen([str(CATT_PYTHON), str(Path(__file__).with_name("tvwatch.py")), "--now"] + (["--quiet", "--restart"] if action == "start" else []), stdout=None, stderr=None)
    return True if action == "start" else remote.send(action, video)


class Handler(BaseHTTPRequestHandler):
    """The page, the overview and the buttons."""

    def reply(self, code: int, body: bytes, kind: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        wall_reply = wallroutes.get(self.path)
        if wall_reply:
            self.reply(*wall_reply)
        elif self.path in ("/", ""):
            self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/skyline.js":
            self.reply(200, SKYLINE.read_bytes(), "text/javascript")
        elif self.path == "/api":
            self.reply(200, json.dumps(overview()).encode())
        else:
            self.reply(404, b"{}")

    def do_POST(self) -> None:  # noqa: N802
        size = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(min(size, 2000)))
        except ValueError:
            body = {}
        if self.path == "/wall/act":
            self.reply(200 if isinstance(body, dict) and wallroutes.act(body) else 400, b"{}")
            return
        ok = self.path == "/api/act" and isinstance(body, dict) and act(body)
        self.reply(200 if ok else 400, b"{}")

    def log_message(self, *args: object) -> None:
        """Quiet."""


def main() -> None:
    """Listen on the local port only; nginx puts the login in front."""
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("TVREMOTE_PORT", "3024"))), Handler).serve_forever()


if __name__ == "__main__":
    main()
