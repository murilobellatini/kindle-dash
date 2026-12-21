"""Put the TV board on the Chromecast whenever it wakes up with nothing to show."""
import time
from pathlib import Path

HOST = ("192.168.178.70", 8009, None, None, "TV Room")
BOARD = "http://192.168.178.43:3987/{token}/tv.html"
IDLE_APPS = {None, "", "E8C28D3C"}  # nothing running, or the Chromecast's own idle pictures
EVERY = 30  # seconds between looks


BOARD_APP = "84912283"  # DashCast, the app that shows the board


def should_show(app_id: str | None, stand_by: bool | None = False, tv_here: bool | None = True) -> bool:
    """True when the TV is on, showing the Chromecast, and nothing of its own runs.

    A sleeping Chromecast or a TV on another input is never woken up."""
    return app_id in IDLE_APPS and stand_by is not True and tv_here is not False


def show_board(cast, quiet: bool = False) -> None:
    """Open the board page on the Chromecast (quiet: without starting the music)."""
    from pychromecast.controllers.dashcast import DashCastController
    token = (Path.home() / ".config/kindle-wall/token").read_text().strip()
    dash = DashCastController()
    cast.register_handler(dash)
    dash.load_url(BOARD.format(token=token) + ("?quiet" if quiet else ""), force=True)


_last = None


def log(line: str, only_if_new: bool = False) -> None:
    """Print a timestamped line; quiet repeats of the same state are skipped."""
    global _last
    if only_if_new and line == _last:
        return
    _last = line
    print(f"{time.strftime('%d %H:%M:%S')} {line}", flush=True)


def look(force: bool = False, quiet: bool = False, restart: bool = False) -> None:
    """One look: show the board if the TV is on and idle (or when forced by the remote button)."""
    import pychromecast
    cast = pychromecast.get_chromecast_from_host(HOST)
    try:
        cast.wait(timeout=15)
        status = cast.status
        seen = (status.app_id, status.is_stand_by, status.is_active_input)
        on_board = status.app_id == BOARD_APP and not status.is_stand_by
        show = (force and not on_board) or (restart and force) or should_show(*seen)
        log(f"app={seen[0]} standby={seen[1]} input={seen[2]} -> {'CAST board' if show else 'leave alone'}" + (" (remote)" if force else ""), only_if_new=not show)
        if show:
            if restart and status.app_id == BOARD_APP:
                cast.quit_app()  # a board left running while the TV slept: start it fresh
                time.sleep(2)
            show_board(cast, quiet)
            time.sleep(5)
    finally:
        cast.disconnect()


def main() -> None:
    """Look again and again; a Chromecast that is off (TV off) is simply not there."""
    while True:
        try:
            look()
        except Exception as error:  # off, asleep or network hiccup: try again later
            log(f"unreachable ({type(error).__name__})", only_if_new=True)
        time.sleep(EVERY)


if __name__ == "__main__":
    import sys
    look(force=True, quiet="--quiet" in sys.argv, restart="--restart" in sys.argv) if "--now" in sys.argv else main()
