#!/usr/bin/env sh
# Kindle wall screen loop. Rules (see docs/WIFI-ROBUST-SPEC.md):
#  - Wi-Fi is never switched off, and the Kindle never suspends (suspend is what breaks Wi-Fi)
#  - before each update: is Wi-Fi connected, does the Pi answer? If not: gentle fixes, then a warning picture
#  - nothing may hang: every step has a time limit
DEBUG=${DEBUG:-false}
[ "$DEBUG" = true ] && set -x

DIR="$(dirname "$0")"
DASH_PNG="$DIR/dash.png"
FETCH_DASHBOARD_CMD="$DIR/local/fetch-dashboard.sh"
LOW_BATTERY_CMD="$DIR/local/low-battery.sh"
LOG="$DIR/logs/dash.log"
PIDFILE="$DIR/dash.pid"
BASE_FILE="$DIR/local/pi-base" # device only, holds the secret address of the Pi (never in git)
SEQ_FILE="$DIR/kcmd.seq"

REFRESH_SCHEDULE=${REFRESH_SCHEDULE:-"2,32 8-17 * * MON-FRI"}
FULL_DISPLAY_REFRESH_RATE=${FULL_DISPLAY_REFRESH_RATE:-0}
RETRY_AFTER=${RETRY_AFTER:-60}                 # seconds before trying again after a failed update
LOW_BATTERY_PERCENT=${LOW_BATTERY_PERCENT:-15} # below this: ask to plug in
LOG_MAX_BYTES=${LOG_MAX_BYTES:-500000}
POWER_EXIT=${POWER_EXIT:-false}                # true: one press of the power button leaves the wall screen

LOW_BATTERY_REPORTING=${LOW_BATTERY_REPORTING:-false}
LOW_BATTERY_THRESHOLD_PERCENT=${LOW_BATTERY_THRESHOLD_PERCENT:-10}

num_refresh=0
shown_warning=""
failed_in_a_row=0

init() {
  if [ -z "$TIMEZONE" ] || [ -z "$REFRESH_SCHEDULE" ]; then
    echo "Missing required configuration."
    echo "Timezone: ${TIMEZONE:-(not set)}."
    echo "Schedule: ${REFRESH_SCHEDULE:-(not set)}."
    show_warning config
    exit 1
  fi

  echo "Starting dashboard with $REFRESH_SCHEDULE refresh..."
  echo $$ >"$PIDFILE"

  echo powersave >/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
  lipc-set-prop com.lab126.powerd preventScreenSaver 1 # keeps the radio awake: never idle, never suspend
  start_power_listener
  stop_kindle_ui
  beat
  "$DIR/watchdog.sh" &
}

# Tell the watchdog the loop is alive
beat() { date +%s >/tmp/kindle-dash.beat; }

# Run a command, but give up on it after $1 seconds (a hung Wi-Fi or download must never freeze the loop)
run_with_timeout() {
  limit=$1
  shift
  "$@" &
  job=$!
  (sleep "$limit"; kill "$job" 2>/dev/null) &
  timer=$!
  wait "$job"
  status=$?
  kill "$timer" 2>/dev/null
  return $status
}

# Keep the log small: it lives on the Kindle for weeks
trim_log() {
  [ -f "$LOG" ] || return 0
  size=$(wc -c <"$LOG")
  if [ "$size" -gt "$LOG_MAX_BYTES" ]; then
    tail -c $((LOG_MAX_BYTES / 2)) "$LOG" >"$LOG.tmp" && cat "$LOG.tmp" >"$LOG" && rm -f "$LOG.tmp"
  fi
}

# Show a ready-made warning picture (only when the message changes); falls back to plain text
show_warning() {
  name=$1
  [ "$shown_warning" = "$name" ] && return 0
  shown_warning=$name
  echo "Warning on screen: $name"
  if [ -f "$DIR/warn-$name.png" ]; then
    /usr/sbin/eips -f -g "$DIR/warn-$name.png"
  else
    /usr/sbin/eips -c
    /usr/sbin/eips 2 10 "Problem: $name"
    /usr/sbin/eips 2 12 "Open Settings > Wi-Fi"
  fi
  num_refresh=$FULL_DISPLAY_REFRESH_RATE # the next good picture is drawn with a full refresh
}

# Power button: log every power event (so we learn the names); leave the wall screen when POWER_EXIT=true
start_power_listener() {
  (
    lipc-wait-event -m com.lab126.powerd goingToScreenSaver,outOfScreenSaver,powerButtonPressed,suspending,resuming,readyToSuspend,charging,notCharging 2>/dev/null | while read -r event; do
      echo "$(date) power event: $event"
      if [ "$POWER_EXIT" = true ]; then
        echo "Power button: leaving the wall screen"
        "$DIR/stop.sh"
      fi
    done
  ) &
  echo $! >"$DIR/listener.pid"
}

# Log what Wi-Fi the Kindle remembers, every cycle, so a lost login shows up with a time (also uptime: did the device restart?)
wifi_saved_log() {
  echo "Wi-Fi saved: $(run_with_timeout 10 wpa_cli -i wlan0 list_networks 2>&1 | tail -n +2 | wc -l) network(s), uptime $(cut -d. -f1 /proc/uptime)s"
  ls -l /var/local/wifi /etc/wpa_supplicant* /var/local/system 2>&1 | grep -i "wpa\|wifi\|profile\|conf" | head -8
}

# Detailed snapshot (every 5 min): what a freeze or a lost Wi-Fi looks like from the inside. One file per day, only the 2 newest are kept.
DIAG="$DIR/logs/diag-$(date +%Y%m%d).log"
diag_snapshot() {
  DIAG="$DIR/logs/diag-$(date +%Y%m%d).log"
  ls -t "$DIR"/logs/diag-*.log 2>/dev/null | tail -n +3 | while read -r old; do rm -f "$old"; done
  {
    echo "== $(date) boot=$(cut -c1-8 /proc/sys/kernel/random/boot_id) up=$(cut -d. -f1 /proc/uptime)s load=$(cut -d' ' -f1-3 /proc/loadavg) $(grep MemFree /proc/meminfo | tr -s ' ')"
    echo "procs: dash=$(pgrep -f dash.sh | wc -l) watchdog=$(pgrep -f watchdog.sh | wc -l) gui=$(initctl status lab126_gui 2>&1 | head -1 | cut -c1-40)"
    echo "signal: $(run_with_timeout 5 wpa_cli -i wlan0 signal_poll 2>&1 | tr '\n' ' ' | cut -c1-120)"
    gw=$(route -n 2>/dev/null | awk '$1=="0.0.0.0"{print $2; exit}')
    echo "gateway=$gw ping_gw=$(ping -c1 -W2 "$gw" >/dev/null 2>&1 && echo ok || echo FAIL) ping_pi=$(ping -c1 -W2 "$WIFI_TEST_IP" >/dev/null 2>&1 && echo ok || echo FAIL)"
    echo "dmesg:"
    dmesg 2>/dev/null | tail -n 12 | cut -c1-160
    echo "system log:"
    grep -i "wifid\|wpa\|powerd\|crash\|oom\|watchdog\|lab126_gui\|framework" /var/log/messages 2>/dev/null | grep -v "battinfo\|FRONTLIGHT\|getstatusInt" | tail -n 12 | cut -c1-200
  } >>"$DIAG" 2>&1
}

# One short line per minute while debugging: what is the Kindle doing? (reduce later)
tick_log() {
  echo "tick $(date +%H:%M:%S) up=$(cut -d. -f1 /proc/uptime) wpa=$(wpa_cli -i wlan0 status 2>/dev/null | sed -n 's/^wpa_state=//p') power=$(run_with_timeout 5 lipc-get-prop com.lab126.powerd status 2>&1 | head -1 | cut -c1-60) app=$(run_with_timeout 5 lipc-get-prop com.lab126.appmgrd activeApp 2>&1 | head -1 | cut -c1-60) home=$(pgrep -f booklet 2>/dev/null | wc -l)"
}

# Idea 2: the Kindle sometimes forgets its Wi-Fi (0 saved networks). Put it back from the device-only file local/wifi.env.
wifi_restore() {
  [ -f "$DIR/local/wifi.env" ] || return 0
  count=$(run_with_timeout 10 wpa_cli -i wlan0 list_networks 2>/dev/null | tail -n +2 | wc -l)
  [ "$count" -eq 0 ] 2>/dev/null || return 0
  # shellcheck disable=SC1091
  . "$DIR/local/wifi.env"
  [ -n "$WIFI_SSID" ] && [ -n "$WIFI_PSK" ] || return 0
  echo "Wi-Fi restore: no saved network, adding it again"
  id=$(run_with_timeout 10 wpa_cli -i wlan0 add_network 2>/dev/null | tail -n 1)
  case $id in '' | *[!0-9]*) echo "Wi-Fi restore: add_network failed"; return 1 ;; esac
  run_with_timeout 10 wpa_cli -i wlan0 set_network "$id" ssid "\"$WIFI_SSID\"" >/dev/null 2>&1
  run_with_timeout 10 wpa_cli -i wlan0 set_network "$id" psk "\"$WIFI_PSK\"" >/dev/null 2>&1
  run_with_timeout 10 wpa_cli -i wlan0 enable_network "$id" >/dev/null 2>&1
  run_with_timeout 10 wpa_cli -i wlan0 select_network "$id" >/dev/null 2>&1
  run_with_timeout 10 wpa_cli -i wlan0 save_config >/dev/null 2>&1
  WIFI_PSK=""
  sleep 15
  echo "Wi-Fi restore: done, $(run_with_timeout 10 wpa_cli -i wlan0 list_networks 2>&1 | tail -n +2 | wc -l) network(s) now"
}

# Idea 1: the Kindle home screen takes the screen back and kills the loop. Stop it while the wall runs (STOP_UI=true).
stop_kindle_ui() {
  [ "$STOP_UI" = true ] || return 0
  echo "Kindle UI before: $(initctl status lab126_gui 2>&1 | head -1)"
  initctl status lab126_gui 2>/dev/null | grep -q "start/running" || return 0
  touch "$DIR/ui.stopped"
  stop lab126_gui >/dev/null 2>&1
  echo "Kindle UI stopped: $(initctl status lab126_gui 2>&1 | head -1)"
}

wifi_report() {
  echo "Wi-Fi report: cmState=$(lipc-get-prop com.lab126.wifid cmState 2>&1)"
  ifconfig wlan0 2>&1 | head -3
  wpa_cli -i wlan0 status 2>&1 | head -4
  echo "saved networks:"
  wpa_cli -i wlan0 list_networks 2>&1 | head -5 | cut -c1-60
}

# Is the Kindle on Wi-Fi, and does the Pi answer? Sets wifi_ok / pi_ok
check_network() {
  wifi_ok=false
  pi_ok=false
  if run_with_timeout 20 "$DIR/wait-for-wifi.sh" "$WIFI_TEST_IP"; then
    wifi_ok=true
    pi_ok=true
    return 0
  fi
  # the Pi did not answer: is the Kindle at least connected to the router?
  if wpa_cli -i wlan0 status 2>/dev/null | grep -q "wpa_state=COMPLETED"; then
    wifi_ok=true
  fi
  return 1
}

# Get Wi-Fi back by itself, gently: never off, only on / reconnect. False if it never came back
ensure_wifi() {
  check_network && return 0
  [ "$wifi_ok" = true ] && return 1 # connected to the router: the Pi is the problem, do not touch the Wi-Fi
  for round in 1 2 3; do
    echo "Network is down (round $round)"
    wifi_report
    case $round in
      1) lipc-set-prop com.lab126.cmd wirelessEnable 1 >/dev/null 2>&1 ;;
      2) wpa_cli -i wlan0 enable_network all >/dev/null 2>&1; wpa_cli -i wlan0 reassociate >/dev/null 2>&1 ;;
      3) lipc-set-prop com.lab126.wifid enable 1 >/dev/null 2>&1; wpa_cli -i wlan0 reconnect >/dev/null 2>&1 ;;
    esac
    sleep 20
    check_network && return 0
  done
  return 1
}

refresh_dashboard() {
  echo "Refreshing dashboard"

  if ! ensure_wifi; then
    failed_in_a_row=$((failed_in_a_row + 1))
    # a Kindle that just started needs a few minutes to join the Wi-Fi: warn only after 3 failures in a row
    if [ "$failed_in_a_row" -ge 3 ]; then
      if [ "$wifi_ok" = true ]; then show_warning pi; else show_warning wifi; fi
    fi
    echo "No network ($failed_in_a_row in a row), trying again in ${RETRY_AFTER}s"
    return 1
  fi
  failed_in_a_row=0

  run_with_timeout 90 "$FETCH_DASHBOARD_CMD" "$DASH_PNG"
  fetch_status=$?

  if [ "$fetch_status" -ne 0 ]; then
    echo "Not updating screen, fetch-dashboard returned $fetch_status"
    failed_in_a_row=$((failed_in_a_row + 1))
    [ "$failed_in_a_row" -ge 3 ] && show_warning pi
    return 1
  fi

  shown_warning=""
  if [ "$num_refresh" -ge "$FULL_DISPLAY_REFRESH_RATE" ]; then
    num_refresh=0

    # trigger a full refresh once in every few refreshes, to keep the screen clean
    echo "Full screen refresh"
    /usr/sbin/eips -f -g "$DASH_PNG"
  else
    echo "Partial screen refresh"
    /usr/sbin/eips -g "$DASH_PNG"
  fi

  num_refresh=$((num_refresh + 1))
}

# --- link with the Pi: send our log, obey three words (restart, refresh, exit) ---
push_log() {
  [ -f "$BASE_FILE" ] || return 0
  run_with_timeout 10 "$DIR/xh" --ignore-stdin -q --timeout 8 post "$(cat "$BASE_FILE")/log" --raw "$(tail -n 70 "$LOG" 2>/dev/null; echo '--- diag ---'; tail -n 45 "$DIAG" 2>/dev/null)" >/dev/null 2>&1
}

# Ask the Pi for a command. Returns 0 when the main loop must refresh now.
check_remote() {
  [ -f "$BASE_FILE" ] || return 1
  reply=$(run_with_timeout 10 "$DIR/xh" --ignore-stdin -b --timeout 8 get "$(cat "$BASE_FILE")/kcmd" 2>/dev/null)
  seq=$(echo "$reply" | sed -n 's/.*"seq": *\([0-9][0-9]*\).*/\1/p')
  action=$(echo "$reply" | sed -n 's/.*"action": *"\([a-z]*\)".*/\1/p')
  [ -n "$seq" ] || return 1
  if [ ! -f "$SEQ_FILE" ]; then echo "$seq" >"$SEQ_FILE"; return 1; fi # first time: do not run an old command
  [ "$seq" = "$(cat "$SEQ_FILE")" ] && return 1
  echo "$seq" >"$SEQ_FILE" # remember first, so a restart never repeats the command
  echo "$(date) command from the Pi: $action"
  case $action in
    refresh) return 0 ;;
    restart) push_log; ( "$DIR/start.sh" & ); sleep 5; return 1 ;;
    exit) push_log; "$DIR/stop.sh"; return 1 ;;
  esac
  return 1
}

# Wait $1 seconds, but look at the Pi every 20 s; leave early on "refresh"
wait_with_remote() {
  total=$1
  end=$(($(date +%s) + total)) # real clock: each Pi check takes ~13 s, counting only the sleeps made every wait 60% too long
  ticks=0
  while [ "$(date +%s)" -lt "$end" ]; do
    sleep 20
    beat
    ticks=$((ticks + 1))
    check_remote && return 0
    if [ $((ticks % 3)) -eq 0 ]; then
      tick_log
      [ $((ticks % 15)) -eq 0 ] && diag_snapshot
      push_log
    fi
  done
}

battery_percent() {
  level=$(gasgauge-info -c 2>/dev/null)
  echo "${level%?}"
}

log_battery_stats() {
  battery_level=$(gasgauge-info -c)
  echo "$(date) Battery level: $battery_level."

  if [ "$LOW_BATTERY_REPORTING" = true ]; then
    battery_level_numeric=${battery_level%?}
    if [ "$battery_level_numeric" -le "$LOW_BATTERY_THRESHOLD_PERCENT" ]; then
      "$LOW_BATTERY_CMD" "$battery_level_numeric"
    fi
  fi
}

main_loop() {
  while true; do
    beat
    trim_log
    log_battery_stats
    wifi_saved_log
    wifi_restore
    diag_snapshot

    percent=$(battery_percent)
    charging=$(lipc-get-prop com.lab126.powerd isCharging 2>/dev/null)
    if [ "$charging" != 1 ] && [ -n "$percent" ] && [ "$percent" -lt "$LOW_BATTERY_PERCENT" ] 2>/dev/null; then
      show_warning battery
      sleep "$RETRY_AFTER"
      continue
    fi

    next_wakeup_secs=$("$DIR/next-wakeup" --schedule="$REFRESH_SCHEDULE" --timezone="$TIMEZONE")

    if refresh_dashboard; then
      wait_secs=$next_wakeup_secs
    else
      wait_secs=$RETRY_AFTER
    fi

    case $wait_secs in '' | *[!0-9]*) wait_secs=$RETRY_AFTER ;; esac # next-wakeup failed: never spin
    echo "Waiting ${wait_secs}s (awake, Wi-Fi stays on)"
    push_log
    wait_with_remote "$wait_secs"
  done
}

init
main_loop
