# Wall screen

The Pi draws weather, a daily quote, the calendar and groceries as one PNG; the Kindle only shows it.

    python server/render.py --out dash.png

Needs Playwright with Chromium. Put real events in your own file and pass `--events`; never commit it.

## Layout (agreed with the owner)

Top to bottom: city and date; big temperature, icon and three lines at one height; four even forecast columns;
upcoming events and "To buy"; quote; battery and update time, centered.

- Rain: millimetres above percent; "dry" sits centered across both.
- No clock (a live one drains the battery) and no calendar title.
- Icons without labels. The top stays clear for the Kindle's own clock.
- `quotes.json` holds wise people, two lines at most; one a day, no repeats. Source lists are not fact checked.
- Change a mock first, with the longest and emptiest content, and put it on the screen only after a yes.

The Kindle fetches hourly, 6:00 to 23:00, and sends `X-Battery`. The Pi firewall must allow the port from the home network.

## TV board

`server/tv.html` with `tvdata.py`, shown on the Chromecast. The version of 2026-12-20 is **option A** (git tag `tv-option-a`); later designs are compared against it. Only videos that allow embedding play on the page.

The board starts by itself: `tvwatch.py` (user service `kindle-wall-tvwatch`) looks at the Chromecast every 30 s and shows the board when it has nothing running.

## Phone remote

`tvremote.py` (user service `tvremote`, port 3024, public path `/tv/` behind the Google login, tile "TV remote" in the hub). It leaves a command in `~/.config/kindle-wall/cmd.json`; the board looks every 4 s. The board reports where it is every 10 s (`player.json`), so after a restart it carries on from there (up to 12 h later).
