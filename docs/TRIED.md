# What we tried (Kindle wall screen)

Goal: the Kindle shows the Pi's picture all day without help. Read this before trying a fix, then add a line.

## Timeline (from git, 2026-12-20 to 12-22)

| When | Try | Result |
|---|---|---|
| 12-20 | Refresh every 30 min all day, never show the sleeping screen | Wi-Fi still dropped |
| 12-22 08:08 | Time limits on every Wi-Fi step, phone alert after 75 min silent | Alert works; loop still dies |
| 12-22 08:44 | Switch Wi-Fi off and on when down | Not enough |
| 12-22 10:31 | Wi-Fi report in the log, stronger recovery | Showed `PENDING`, no saved network |
| 12-22 10:40 | Never suspend, gentle checks, warning pictures | Fewer drops, loop still stalls |
| 12-22 11:32 | Warn only after 3 failures, gentler steps | Fewer false warnings |
| 12-22 12:51 | Start must not open the home app | Fixed the error box |
| 12-22 13:03 | Log upload to the Pi, 3 remote commands | Gave us the Pi-side log |
| 12-22 14:03 | Watchdog: restart loop, then the Kindle | Untested; a restart loses the wall screen (no autostart) |
| 12-22 14:12 / 14:25 | Log saved Wi-Fi + uptime each cycle, status line each minute | Gave the evidence below |
| 12-22 14:42 | Start the loop detached from the launcher | Unproven |

## Evidence (device log, 2026-12-22)

- The loop stalls after a refresh and never refreshes again: 13:11, 14:13 (three times). The Kindle home screen shows instead.
- 15:00: `Wi-Fi saved: 0 network(s), uptime 143s`. The Kindle had just restarted and had **forgotten its Wi-Fi**. `wifid.conf` was rewritten at 14:18 and 18:08.
- 18:2x: Wi-Fi connected, but the Pi answered `Host is unreachable`, and the fetch was killed.
- Several restarts in one day, most of them hard (power hold); the Kindle also restarted on its own.

## Causes we suspect (not proven)

1. The Kindle's own software (home screen, power manager) takes the screen back and kills or freezes our loop.
2. Saved Wi-Fi is lost after a hard restart (the profile is not written to flash in time).
3. Wi-Fi connected but the Pi unreachable: the Kindle's radio goes to sleep or the router drops it.

## Not tried yet

- Kindle on a wall adapter with a router-side fixed IP and Wi-Fi power save off (check `iwconfig wlan0` in the diag log first).
- A boot hook (jailbreak `runme`/KUAL autostart) so the wall screen returns after any restart without a tap.
- Plain replacement: old tablet or phone with the page in a browser, or an e-ink screen on the Pi (no Wi-Fi or boot problems).

## 12-22 evening: two new tries (unproven until a day passes)

- Stop the Kindle home screen (`stop lab126_gui`) while the wall runs; `stop.sh` starts it again. On when `STOP_UI=true` in the device `env.sh`.
- Put the Wi-Fi back from the device-only `local/wifi.env` whenever the Kindle has 0 saved networks.

## Logs (all delete themselves)

- Kindle `logs/dash.log`: cut to 500 KB; one `tick` line a minute; uploaded to the Pi every minute.
- Kindle `logs/diag-YYYYMMDD.log`: signal, pings to router and Pi, kernel and system log tails, boot id, every 5 min; only the 2 newest days stay.
- Pi `~/.config/kindle-wall/kindle-history/YYYYMMDD.log`: new lines of each upload; only the 2 newest days stay. Read it when the Kindle is dead.
