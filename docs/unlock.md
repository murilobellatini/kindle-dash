# Unlock guide: Paperwhite 10th gen, 5.18.1.1.1

Source: https://kindlemodding.org/jailbreaking/Sanctuary/ (read 2026-12-19). Re-read it on the day.
Files are on the Pi: `/mnt/nvme/kindle-unlock-files`. Backup: `~/kindle-backup-copy`.
Allow one hour. Nothing here has been tried on this Kindle yet.

## Before
1. Kindle charged. Keep airplane mode on.
2. Block updates: follow https://kindlemodding.org/jailbreaking/prevent-auto-update/ (filler files, done from the Pi).

## Unlock (your taps)
1. Turn Wi-Fi on. Three dots > Web Browser.
2. Open `http://sanctuary.skyvincent.com/scroll` (http). If it says the software is too new: stop.
3. Open `http://sanctuary.skyvincent.com/`. Wait for the ID, up to 20 minutes.
4. Type the ID exactly (0-9, A-F), tap Connect. Wait for "Downloads Done".
5. Close the browser. Keep Wi-Fi on.
6. Three dots > Settings > Help > Getting Started. Text appearing means success.
If anything differs: stop, do not reset or update the Kindle.

## After (Pi, over USB)
1. Delete filler files and any `update*.bin` or `update.bin.tmp.partial`.
2. Copy `kindle/backup-system.sh` to `documents/`, run it from the library, copy `system-backup/` to the NVMe.
3. Screen app: unpack `kindle-dash-*.tgz` to `dashboard/`, copy `kindle/start-wall-screen.sh` to `documents/`.
4. KUAL and MRPI are saved but probably not needed (scriptlets replace them). SSH is not needed.

## Still to adapt on the device
- kindle-dash was tested on a Kindle 4: screen stop/start and wake timer lines in `dash.sh` may need changes.
- `local/fetch-dashboard.sh` needs the address of the picture on the Pi (not set up yet).
- `local/env.sh`: timezone Europe/Berlin, hourly schedule.

## Going back
Restart the Kindle to leave the wall screen. Removing the unlock is not guaranteed
(see https://kindlemodding.org/jailbreaking/faq/unjailbreaking.html, not yet read).
