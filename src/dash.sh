#!/usr/bin/env sh
DEBUG=${DEBUG:-false}
[ "$DEBUG" = true ] && set -x

DIR="$(dirname "$0")"
DASH_PNG="$DIR/dash.png"
FETCH_DASHBOARD_CMD="$DIR/local/fetch-dashboard.sh"
LOW_BATTERY_CMD="$DIR/local/low-battery.sh"

REFRESH_SCHEDULE=${REFRESH_SCHEDULE:-"2,32 8-17 * * MON-FRI"}
FULL_DISPLAY_REFRESH_RATE=${FULL_DISPLAY_REFRESH_RATE:-0}
SLEEP_SCREEN_INTERVAL=${SLEEP_SCREEN_INTERVAL:-3600}
RTC=/sys/devices/platform/mxc_rtc.0/wakeup_enable

LOW_BATTERY_REPORTING=${LOW_BATTERY_REPORTING:-false}
LOW_BATTERY_THRESHOLD_PERCENT=${LOW_BATTERY_THRESHOLD_PERCENT:-10}

STAY_AWAKE=${STAY_AWAKE:-false} # true: never suspend (needs USB power)
RETRY_AFTER=${RETRY_AFTER:-60}  # seconds to wait after a failed update
num_refresh=0
updated=false
round_ok=false

init() {
  if [ -z "$TIMEZONE" ] || [ -z "$REFRESH_SCHEDULE" ]; then
    echo "Missing required configuration."
    echo "Timezone: ${TIMEZONE:-(not set)}."
    echo "Schedule: ${REFRESH_SCHEDULE:-(not set)}."
    exit 1
  fi

  echo "Starting dashboard with $REFRESH_SCHEDULE refresh..."

  /etc/init.d/framework stop
  initctl stop webreader >/dev/null 2>&1
  echo powersave >/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
  lipc-set-prop com.lab126.powerd preventScreenSaver 1
}

prepare_sleep() {
  echo "Preparing sleep"

  /usr/sbin/eips -f -g "$DIR/sleeping.png"

  # Give screen time to refresh
  sleep 2

  # Ensure a full screen refresh is triggered after wake from sleep
  num_refresh=$FULL_DISPLAY_REFRESH_RATE
}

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

# Write what the Wi-Fi looks like to the log, so a failure explains itself
wifi_report() {
  echo "Wi-Fi report: cmState=$(lipc-get-prop com.lab126.wifid cmState 2>&1) wireless=$(lipc-get-prop com.lab126.cmd wirelessEnable 2>&1)"
  ifconfig wlan0 2>&1 | head -3
  wpa_cli -i wlan0 status 2>&1 | head -4
}

# Get Wi-Fi back by itself. Each round tries a stronger fix; false if it never came back
ensure_wifi() {
  for round in 1 2 3 4; do
    run_with_timeout 30 "$DIR/wait-for-wifi.sh" "$WIFI_TEST_IP" && return 0
    echo "Wi-Fi is down (round $round)"
    wifi_report
    case $round in
      1) lipc-set-prop com.lab126.cmd wirelessEnable 1 >/dev/null 2>&1 ;;                      # plain switch on
      2) lipc-set-prop com.lab126.cmd wirelessEnable 0 >/dev/null 2>&1; sleep 5
         lipc-set-prop com.lab126.cmd wirelessEnable 1 >/dev/null 2>&1 ;;                      # the real on/off switch
      3) wpa_cli -i wlan0 reassociate >/dev/null 2>&1; wpa_cli -i wlan0 reconnect >/dev/null 2>&1 ;;
      4) lipc-set-prop com.lab126.wifid enable 0 >/dev/null 2>&1; sleep 3
         lipc-set-prop com.lab126.wifid enable 1 >/dev/null 2>&1 ;;
    esac
    sleep 15
  done
  return 1
}

refresh_dashboard() {
  echo "Refreshing dashboard"
  if ! ensure_wifi; then
    echo "No Wi-Fi, trying again in ${RETRY_AFTER}s"
    return 1
  fi

  run_with_timeout 90 "$FETCH_DASHBOARD_CMD" "$DASH_PNG"
  fetch_status=$?

  if [ "$fetch_status" -ne 0 ]; then
    echo "Not updating screen, fetch-dashboard returned $fetch_status"
    return 1
  fi

  if [ "$num_refresh" -eq "$FULL_DISPLAY_REFRESH_RATE" ]; then
    num_refresh=0

    # trigger a full refresh once in every 4 refreshes, to keep the screen clean
    echo "Full screen refresh"
    /usr/sbin/eips -f -g "$DASH_PNG"
  else
    echo "Partial screen refresh"
    /usr/sbin/eips -g "$DASH_PNG"
  fi

  num_refresh=$((num_refresh + 1))
  updated=true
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

# Set a wake timer and read it back; false if no timer could be confirmed
set_alarm() {
  if [ -w "$RTC" ]; then
    [ "$(cat "$RTC")" -eq 0 ] && echo -n "$1" >"$RTC"
    [ "$(cat "$RTC")" -ne 0 ] && return 0
  fi
  for alarm in /sys/class/rtc/rtc*/wakealarm; do
    [ -w "$alarm" ] || continue
    echo 0 >"$alarm"
    echo "+$1" >"$alarm"
    [ -n "$(cat "$alarm")" ] && return 0
  done
  return 1
}

# Stay awake until one update worked, then suspend; never suspend without a timer
rtc_sleep() {
  duration=$1

  if [ "$DEBUG" != true ] && [ "$updated" = true ] && [ "$round_ok" = true ] && [ "$STAY_AWAKE" != true ] && set_alarm "$duration"; then
    echo "mem" >/sys/power/state
  else
    # a failed round or STAY_AWAKE: no suspend (waking up is what breaks the Wi-Fi), try again soon
    [ "$round_ok" != true ] && duration=$RETRY_AFTER
    sleep "$duration"
  fi
}

main_loop() {
  while true; do
    log_battery_stats

    next_wakeup_secs=$("$DIR/next-wakeup" --schedule="$REFRESH_SCHEDULE" --timezone="$TIMEZONE")

    if [ "$next_wakeup_secs" -gt "$SLEEP_SCREEN_INTERVAL" ] && [ "$updated" = true ]; then
      action="sleep"
      prepare_sleep
    else
      action="suspend"
      round_ok=false
      refresh_dashboard && round_ok=true
    fi

    # take a bit of time before going to sleep, so this process can be aborted
    sleep 10

    echo "Going to $action, next wakeup in ${next_wakeup_secs}s"

    rtc_sleep "$next_wakeup_secs"
  done
}

init
main_loop
