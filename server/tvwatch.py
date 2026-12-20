"""Put the TV board on the Chromecast whenever it wakes up with nothing to show."""
import time
from pathlib import Path

HOST = ("192.168.178.70", 8009, None, None, "TV Room")
BOARD = "http://192.168.178.43:3987/{token}/tv.html"
IDLE_APPS = {None, "", "E8C28D3C"}  # nothing running, or the Chromecast's own idle pictures
EVERY = 30  # seconds between looks


def should_show(app_id: str | None) -> bool:
    """True when the Chromecast has nothing of its own running."""
    return app_id in IDLE_APPS


def show_board(cast) -> None:
    """Open the board page on the Chromecast."""
    from pychromecast.controllers.dashcast import DashCastController
    token = (Path.home() / ".config/kindle-wall/token").read_text().strip()
    dash = DashCastController()
    cast.register_handler(dash)
    dash.load_url(BOARD.format(token=token), force=True)


def look() -> None:
    """One look: connect, and show the board if the Chromecast is idle."""
    import pychromecast
    cast = pychromecast.get_chromecast_from_host(HOST)
    try:
        cast.wait(timeout=15)
        if should_show(cast.status.app_id):
            show_board(cast)
            time.sleep(5)
    finally:
        cast.disconnect()


def main() -> None:
    """Look again and again; a Chromecast that is off (TV off) is simply not there."""
    while True:
        try:
            look()
        except Exception as error:  # off, asleep or network hiccup: try again later
            print(f"{time.strftime('%H:%M')} {type(error).__name__}", flush=True)
        time.sleep(EVERY)


if __name__ == "__main__":
    main()
