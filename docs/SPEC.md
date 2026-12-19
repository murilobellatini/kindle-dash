# SPEC: Kindle wall screen

## Flow
```mermaid
sequenceDiagram
    participant Kindle
    participant Pi
    participant Sources as Weather, calendar, groceries
    Kindle->>Pi: wake, GET /<secret>/dash.png (home Wi-Fi)
    Pi->>Sources: fetch if the picture is older than 10 min
    Sources-->>Pi: data, or an error
    Pi-->>Kindle: grayscale PNG 1072x1448
    Kindle->>Kindle: draw, set wake timer, sleep
```

## State today
- Built and tested on the Pi only: picture (option A), advice rules, home-only server.
- Not built: config file, real calendar and groceries, pause, offline notice, Kindle side.
- Never run on a Kindle.

## Config (`~/.config/kindle-wall/`, mode 600, never in git)
`config.toml`, with `config.example.toml` in the repo:

| Key | Example | Meaning |
|---|---|---|
| city, lat, lon, timezone | Berlin | place shown and forecast |
| calendar_name, calendar_url | Home, secret iCal address | one calendar only |
| todoist_token, todoist_project | (secret), Groceries | grocery list |
| address, port | 192.168.x.y, 3987 | home network only |

The token file stays separate. Clothing thresholds stay in code, with tests.

## Acceptance criteria
| # | Given / When / Then | Proof |
|---|---|---|
| 1 | Given only config.toml, when the server starts, then city, calendar name and data come from it. A missing or wrong key names itself and stops. | unit |
| 2 | Given a calendar with all-day, timed, repeating and multi-day events in another timezone, then the week shows each on the right days. | unit, fixture .ics |
| 3 | Given the calendar or grocery source fails, then the last good list shows, marked "old" after 6 h; weather still updates. Never "Nothing planned" for an error. | unit with fakes |
| 4 | Given the weather source fails, then the last picture is served unchanged. | unit |
| 5 | Given a long title or many entries, then nothing overlaps the footer and a "+N more" line appears. | render test, all cases |
| 6 | Given a wrong path, a public or loopback address, or a proxied request, then 404. The secret is never logged. | unit |
| 7 | Given any fetch, then the answer takes under 1 s: a timer draws the picture, the server only sends the file. | unit, curl |
| 8 | Given the Kindle cannot reach the Pi, then it keeps the last picture and writes "Offline HH:MM" on it as text. | manual |
| 9 | Given the screen app is running, then `dashboard/logs/dash.log` shows 18 of 18 updates (06:00 to 23:00) for two days. | manual, log |
| 10 | Given a restart (power button, 40 s), then the normal Kindle is back. | manual |
| 11 | Given 3 days running, then measured battery use projects to at least 7 days, else change the schedule or keep it plugged in. | manual |
| 13 | Given the wake timer cannot be set and read back, then the app never suspends the Kindle (it waits awake and logs why). | shell test with a fake path |
| 12 | Given the repo before upload, then no name, address, email, calendar entry or serial is in files or history. | scan script |

## Releases
1. **R1 Real data** (no Kindle needed): config file (also city and calendar name, nothing hard-coded), iCal reader (library `recurring-ical-events`), Todoist reader, stale and error handling, drawing by timer. Remove the chart option and the quiet-day layout. AC 1-7.
2. **R2 Kindle** (owner present): unlock, then adapt the app. AC 8-11, 13.
   - First run with `DEBUG=true` (no suspend).
   - Find the wake timer on this model (`ls /sys/class/rtc`); suspend only if it was set and read back.
   - `WIFI_TEST_IP` = the Pi, schedule `0 6-23 * * *`, timezone from config.
   - Check the screen-service stop command and that the start item appears in the library (else use KUAL).
3. **R3 Share**: README with photos, setup, licence credit. Keep the original project's history; rewrite only our commits (`git filter-repo`: no-reply author, replace personal strings), then scan the whole history. AC 12. Upload and pull request only after the owner says so.

Later, if wanted: a pause switch (unplugging works for now).

## Unlock (R2)
Method: [Sanctuary](https://kindlemodding.org/jailbreaking/Sanctuary/), for firmware 5.18.1.1.1. Steps in [unlock.md](unlock.md). Re-read the page on the day.
- **Updates stay blocked**: Sanctuary says it blocks them itself. Confirm that on the device before removing the filler file, because the screen uses Wi-Fi every hour.
- **Gate before**: files backed up, updates blocked ([method](https://kindlemodding.org/jailbreaking/prevent-auto-update/): delete `update*.bin`, leave 50-90 MB free with a filler file), an hour free.
- **Stop rule**: anything differs from the guide: stop. No reset, no update.
- **Undo** ([source](https://kindlemodding.org/jailbreaking/faq/unjailbreaking.html)): re-enable updates, install official firmware of the same or newer version, factory reset (erases the Kindle).
- **No system backup**: the [backup method](https://kindlemodding.org/jailbreaking/Legacy/backing-up/backing-up.html) does not work on this model.
- **Risks**: the method may stop working; a failed step can leave the Kindle unusable (rare, no figure found); the exploit page is plain http from a third party; keep nothing private on the Kindle and consider signing out of the Amazon account afterwards.

## Security
- Home network only, secret path, GET of one file. No port forwarded, no tunnel.
- Plain http: anyone on the home Wi-Fi who sees the traffic sees the picture.
- The Todoist token opens the whole account; it lives only on the Pi.
- A lost Kindle holds the secret path, useless outside the home.

## Not decided
- Keep it plugged in, or charge weekly (decide after AC 11).
