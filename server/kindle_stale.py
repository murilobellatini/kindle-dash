"""Alert on the phone when the Kindle stopped asking for pictures (it needs a restart: hold power 40 s).

Run every 15 minutes by kindle-wall-stale.timer. Alerts once per outage."""
import subprocess
import time
from pathlib import Path

HOME = Path.home() / ".config" / "kindle-wall"
LAST_ASK = HOME / "battery"  # rewritten on every request from the Kindle
SENT = HOME / "stale.sent"
LIMIT = 75 * 60  # the Kindle asks every 30 min
NOTIFY = Path.home() / "projects" / "overheat" / "notify.py"


def is_stale(last_ask: float, now: float) -> bool:
    """True when the Kindle has been silent too long."""
    return now - last_ask > LIMIT


def main() -> None:
    """Alert once when stale; clear the mark when the Kindle is back."""
    try:
        last = LAST_ASK.stat().st_mtime
    except OSError:
        return
    if not is_stale(last, time.time()):
        SENT.unlink(missing_ok=True)
        return
    if SENT.exists():
        return
    SENT.touch()
    subprocess.run(["python3", str(NOTIFY), "yellow", "Kindle wall stuck", "--done", "No picture request for over 75 min",
                    "--you", "Hold the Kindle power button 40 s, then it fixes itself"], timeout=30, check=False)


if __name__ == "__main__":
    main()
