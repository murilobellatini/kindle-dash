# Kindle wall: Wi-Fi must be on, and the screen must never trap Murilo

Status: spec v2 (2026-12-22), reviewed by Opus (verdict: change). Step A (Wi-Fi, no suspend, warnings, event log) first; step B (power-button exit action) after 24 h of logged events. Code: `src/dash.sh`, device copy `/mnt/us/dashboard/`.

## Facts (from the device log, `dashboard/logs/dash.log`)
- Kindle Paperwhite, jailbroken, no KUAL folder. Started by `/mnt/us/dashboard/start.sh`. Wi-Fi is the Fritz!Box 7583 (5 GHz).
- `dash.sh` loop: wake, ping 1.1.1.1, fetch picture from the Pi over HTTP, draw with `eips`, suspend to RAM with an RTC alarm (about every 30 min).
- After a wake from suspend the Wi-Fi often does not come back ("Network unreachable"). It worked on fresh starts and right after Murilo connected the Wi-Fi by hand. Since 2026-12-21 00:37 most wakes failed.
- v1 fix (already on the device, unproven): 4 recovery rounds. Two of them switch Wi-Fi OFF and on (`com.lab126.cmd wirelessEnable 0`, `wifid enable 0`). Murilo says: do not switch Wi-Fi off.
- Leaving the wall screen today needs a 40 s power hold. `/etc/init.d/framework` does not exist on this firmware, so `dash.sh init` never stops the Kindle UI; the UI keeps running behind the picture.
- Not testable from the Pi: only the device log and Murilo's eyes tell us if it worked. Commands may differ by firmware; every call must be safe if missing.

## Hint from Murilo (2026-12-22)
On the wall screen (the white view) **swiping down does nothing**. Nothing in this design may rely on a swipe or a touch. The only inputs are the power button and the USB cable. Warning pictures therefore say "press the power button" and never "swipe".

## Requirements (Murilo)
1. Wi-Fi stays ON. The dashboard never turns it off, not on update, not as a "fix".
2. Before every update, check the Wi-Fi is really connected (associated and the Pi answers). Reconnect gently only (reassociate, ask the connection manager to connect), never off/on.
3. Leave and return without a 40 s reset: one press of the power button leaves the wall screen and shows the normal Kindle home; starting it again is one command.
4. If something needed is missing (Wi-Fi never connects, no saved network, config missing, Pi unreachable), show a clear warning on the e-ink screen in plain words and what to do ("Wi-Fi problem: open Settings, connect to the home Wi-Fi. This screen retries by itself."). It must clear itself when fixed.
5. Robust: no step may hang; a failed round never kills the loop; every decision is logged.

## Design
A. **Keep Wi-Fi up**: because suspend is what drops it, default `STAY_AWAKE=true` (no suspend to RAM). Kindle runs on USB power; if the battery is below 20% and it is not charging, fall back to suspend with a warning. Idle CPU governor `powersave`, screen only redrawn on update.
B. **Pre-flight before each update** (`preflight_wifi`): (1) `cmState` / `wpa_cli status` says CONNECTED and ping to the Pi (not 1.1.1.1) works; (2) if not: gentle ladder, each step then 20 s wait: `wpa_cli reassociate`, `wpa_cli reconnect`, `lipc-set-prop com.lab126.wifid cmConnect <saved ssid>`; never `enable 0` / `wirelessEnable 0`; (3) still down: draw the warning screen (D) and retry every 60 s; keep the old picture otherwise.
C. **Exit and return**: background listener on powerd events (`lipc-wait-event com.lab126.powerd`), logs every event name seen (discovery), and on a power-button press: stop the loop, set `preventScreenSaver 0`, bring the normal home screen back, exit. Return: `start.sh` (a plain script; Murilo needs one way to run it, see Open questions). A `stop.sh` that also restores the UI.
D. **Warning screens** via `eips` text (no image needed, works with no Wi-Fi): clear screen, big plain lines (what is wrong, what to do, time of last good update). Screens: no Wi-Fi, Pi not answering, config missing, low battery. Redraw only when the message changes.
E. **Start-up check** in `start.sh`: needs `local/env.sh`, `next-wakeup`, `xh`, fetch script; if missing show screen "config missing" and exit.
F. **Pi side** (done): phone alert after 75 min without a request.

## Open questions for the reviewer
- Is STAY_AWAKE the right default, or can Wi-Fi be kept alive in suspend (wake-on-wlan, `powerd` settings)?
- Which exit mechanism is most reliable on a stopped-framework Kindle (power event, touch, a file flag)? What must be restored on exit?
- How should Murilo start it with no KUAL (search-bar command, KUAL install, `documents` script)?
- Failure modes we missed; anything unsafe to run blind on the device.

## Tests
Shell functions are checked on the Pi with stubs (`sh -n`, fake `lipc-*`, fake `ping`). On the device: read the log after 24 h; success = at least 40 successful updates in 24 h, zero Wi-Fi switch-offs in the log, power-button exit works once.

## Review v1 (Opus) and what we did
- Delete the suspend path entirely (wifid never hears the resume): done. Low battery shows "plug me in" instead.
- Ladder only ever turns Wi-Fi on / reassociates / reconnects; never off: done. Ping the Pi, not 1.1.1.1: done in env.sh.
- Keep the framework running, no `stop framework`: done. Exit = kill loop and listener by saved PID, `preventScreenSaver 0`, start the home booklet: `stop.sh`.
- Power events are logged first; `POWER_EXIT=true` switches the action on after we have seen the real event name (step B).
- Warnings are PNGs from the Pi (`server/make_warnings.py`), text fallback via `eips`.
- Log capped at 500 KB. Never touch wifid profiles, never `mntroot rw`, never edit /etc.
- Start without KUAL: the repo has `KUAL/`; installing KUAL is a later, separate step.
