"""What the phone remote and the TV board tell each other, through two small files."""
import json
import re
import time
from pathlib import Path

HOME = Path.home() / ".config" / "kindle-wall"
STATE = HOME / "player.json"  # where the TV is in the show
COMMAND = HOME / "cmd.json"  # the last thing the remote asked for
ACTIONS = {"play", "next", "pause", "resume", "reload", "view"}
RESUME_HOURS = 12  # an older place in a show is not worth going back to
VIDEO = re.compile(r"^[\w-]{11}$")


def save_state(raw: bytes, now: float | None = None) -> bool:
    """Keep what the TV reports; False if it is not a valid report."""
    try:
        data = json.loads(raw)
        seconds, video = int(data["at"]), str(data["id"])
    except (ValueError, KeyError, TypeError):
        return False
    if not VIDEO.match(video) or not 0 <= seconds < 3 * 86400:
        return False
    state = {"id": video, "at": seconds, "title": str(data.get("title", ""))[:200], "view": str(data.get("view", "hidden"))[:6], "saved": now or time.time()}
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state))
    return True


def read_state() -> dict | None:
    """The last report, or None if there is none."""
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return None


def resume_point(now: float | None = None) -> dict | None:
    """Where to carry on after a restart: the last report if it is recent."""
    state = read_state()
    fresh = state and (now or time.time()) - state.get("saved", 0) < RESUME_HOURS * 3600
    return state if fresh and state["at"] > 5 else None


def send(action: str, video: str = "") -> bool:
    """Leave a command for the TV; False if it is not one we know."""
    if action not in ACTIONS or (action == "play" and not VIDEO.match(video)):
        return False
    HOME.mkdir(parents=True, exist_ok=True)
    COMMAND.write_text(json.dumps({"seq": time.time_ns(), "action": action, "id": video}))
    return True


def read_command() -> dict:
    """The last command, or an empty first one."""
    try:
        return json.loads(COMMAND.read_text())
    except (OSError, ValueError):
        return {"seq": 0, "action": "", "id": ""}
