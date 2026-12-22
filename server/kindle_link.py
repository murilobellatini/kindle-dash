"""Two-way link with the Kindle over the home Wi-Fi: it sends its log, the Pi can send it three commands.

Pi side:  python3 kindle_link.py log             show what the Kindle last reported
          python3 kindle_link.py send restart    (restart | refresh | exit)
The Kindle asks for the command every 20 s; only these words are ever accepted."""
import json
import sys
import time
from pathlib import Path

HOME = Path.home() / ".config" / "kindle-wall"
LOG = HOME / "kindle.log"
COMMAND = HOME / "kindle_cmd.json"
ACTIONS = {"restart", "refresh", "exit"}  # restart the wall screen, redraw now, leave to the normal Kindle
LOG_MAX = 30000  # bytes kept


def save_log(raw: bytes) -> bool:
    """Keep the log the Kindle sent (the end of it); False if it is empty."""
    text = raw[-LOG_MAX:].decode("utf-8", "replace").strip()
    if not text:
        return False
    HOME.mkdir(parents=True, exist_ok=True)
    LOG.write_text(f"[received {time.strftime('%d %H:%M:%S')}]\n{text}\n")
    return True


def send(action: str) -> bool:
    """Leave one command for the Kindle; False if it is not one of the three."""
    if action not in ACTIONS:
        return False
    HOME.mkdir(parents=True, exist_ok=True)
    COMMAND.write_text(json.dumps({"seq": time.time_ns() // 1000, "action": action}))
    return True


def read_command() -> dict:
    """The last command (the Kindle runs each seq once)."""
    try:
        return json.loads(COMMAND.read_text())
    except (OSError, ValueError):
        return {"seq": 0, "action": ""}


def main() -> int:
    """Small command line for me."""
    args = sys.argv[1:]
    if args[:1] == ["log"]:
        print(LOG.read_text() if LOG.exists() else "nothing yet")
        return 0
    if args[:1] == ["send"] and len(args) == 2:
        ok = send(args[1])
        print("sent" if ok else f"unknown command (use: {', '.join(sorted(ACTIONS))})")
        return 0 if ok else 1
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
