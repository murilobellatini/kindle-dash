"""Phone remote for the TV board (port 3024, `/tv/`). Behind the Google login (nginx).

Lists the shows, tells the TV what to play. The TV picks the command up within 4 seconds.
Run: python3 tvremote.py  (TVREMOTE_PORT)
"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import remote

PAGE = Path(__file__).with_name("tvremote.html")
MUSIC = remote.HOME / "music.json"


def shows() -> list[dict]:
    """The shows the TV can play."""
    try:
        return [{"id": song["id"], "artist": song["artist"]} for song in json.loads(MUSIC.read_text())]
    except (OSError, ValueError, KeyError):
        return []


def overview() -> dict:
    """What the page needs: the shows and where the TV is."""
    return {"shows": shows(), "now": remote.read_state()}


def act(body: dict) -> bool:
    """Run one button press; a show must be one we know."""
    action, video = str(body.get("action", "")), str(body.get("id", ""))
    if action == "play" and video not in {show["id"] for show in shows()}:
        return False
    return remote.send(action, video)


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
        if self.path in ("/", ""):
            self.reply(200, PAGE.read_bytes(), "text/html; charset=utf-8")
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
        ok = self.path == "/api/act" and isinstance(body, dict) and act(body)
        self.reply(200 if ok else 400, b"{}")

    def log_message(self, *args: object) -> None:
        """Quiet."""


def main() -> None:
    """Listen on the local port only; nginx puts the login in front."""
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("TVREMOTE_PORT", "3024"))), Handler).serve_forever()


if __name__ == "__main__":
    main()
