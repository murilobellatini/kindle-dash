"""Serve the wall picture on the home network only, under one secret path."""
import datetime as dt
import http.server
import ipaddress
import subprocess
import sys
import threading
import time
from pathlib import Path

HOME = Path.home() / ".config" / "kindle-wall"
HERE = Path(__file__).parent
PICTURE = HOME / "dash.png"
MAX_AGE = 600  # seconds before the picture is drawn again
LOCK = threading.Lock()


def allowed(path: str, client: str, token: str) -> bool:
    """Only the exact secret path, only from a private address."""
    return path == f"/{token}/dash.png" and ipaddress.ip_address(client).is_private


def refresh() -> None:
    """Draw a new picture if the old one is stale; keep the old one if drawing fails."""
    with LOCK:
        if PICTURE.exists() and time.time() - PICTURE.stat().st_mtime < MAX_AGE:
            return
        draft = HOME / "draft.png"
        command = [sys.executable, str(HERE / "render.py"), "--out", str(draft), "--calendar", "Baby's",
                   "--events", str(HOME / "events.json"), "--groceries", str(HOME / "groceries.json")]
        try:
            subprocess.run(command, check=True, timeout=90)
            draft.replace(PICTURE)
        except (subprocess.SubprocessError, OSError) as error:
            print(f"{dt.datetime.now():%H:%M} not drawn: {error}", file=sys.stderr)


class Handler(http.server.BaseHTTPRequestHandler):
    """GET of the picture, everything else is not found."""

    token = ""

    def do_GET(self) -> None:  # noqa: N802
        if not allowed(self.path, self.client_address[0], self.token):
            self.send_error(404)
            return
        refresh()
        if not PICTURE.exists():
            self.send_error(503)
            return
        body = PICTURE.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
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
