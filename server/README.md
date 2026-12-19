# Wall screen

The Pi draws weather, advice and the week as one PNG; the Kindle only shows it.

    python server/render.py --out dash.png

Needs Playwright with Chromium. Put real events in your own file and pass `--events`; never commit it.
