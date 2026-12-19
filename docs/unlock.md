# Unlock guide: Paperwhite 10th gen, 5.18.1.1.1

Source: https://kindlemodding.org/jailbreaking/Sanctuary/ (read 2026-12-19). Re-read it on the day.
Have the unlock files and a backup of the Kindle's files ready on the computer.
Allow one hour. Nothing here has been tried on this Kindle yet.

## Before
0. Reserve the computer's address in the router: the Kindle needs it.
1. Kindle charged. Keep airplane mode on.
2. Block updates: follow https://kindlemodding.org/jailbreaking/prevent-auto-update/ (filler files, done from the Pi).

## Unlock (your taps)
0. Eject the Kindle from the computer and unplug it (its screen is locked while connected).
1. Turn airplane mode off, join Wi-Fi. Three dots > Web Browser.
2. Open `http://sanctuary.skyvincent.com/scroll` (http). If it says the software is too new: stop.
3. Open `http://sanctuary.skyvincent.com/`. Wait for the ID, up to 20 minutes.
4. Type the ID exactly (0-9, A-F), tap Connect. Wait for "Downloads Done".
5. Close the browser. Keep Wi-Fi on.
6. Three dots > Settings > Help > Getting Started. Text appearing means success.
If anything differs: stop, do not reset or update the Kindle.

## After (over USB)
1. Delete any `update*.bin` or `update.bin.tmp.partial`.
2. Keep the filler files on the Kindle for good: a second block against updates.
3. Screen app: unpack `kindle-dash-*.tgz` to `dashboard/`, copy `kindle/start-wall-screen.sh` to `documents/`.
4. First start with `DEBUG=true` in `local/env.sh`, so the Kindle cannot fall asleep for good.
5. After one good update, set `DEBUG=false` and start the app again, or it never sleeps.
6. If the start item does not show in the library, install KUAL. SSH is not needed.

## Still to adapt on the device
- kindle-dash was tested on a Kindle 4: screen stop/start and wake timer lines in `dash.sh` may need changes.
- `local/fetch-dashboard.sh` needs the address of the picture on the Pi (not set up yet).
- `local/env.sh`: timezone your timezone, hourly schedule.

## Going back
Hold power 40 seconds to leave the wall screen. Removing the unlock: re-enable updates, install official
firmware of the same or newer version, then factory reset (erases the Kindle).
See https://kindlemodding.org/jailbreaking/faq/unjailbreaking.html
