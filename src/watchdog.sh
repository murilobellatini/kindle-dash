#!/usr/bin/env sh
# Self-heal: if dash.sh stops beating for 15 min, restart it; if it is still dead 15 min later, restart the Kindle.
DIR="$(dirname "$0")"
BEAT=/tmp/kindle-dash.beat # in RAM: wiped by a restart, never on the USB drive
STRIKE="$DIR/watchdog.strike"
LOG="$DIR/logs/dash.log"
LIMIT=${WATCHDOG_LIMIT:-900}

while true; do
  sleep 60
  now=$(date +%s)
  last=$(cat "$BEAT" 2>/dev/null)
  case $last in '' | *[!0-9]*) last=$now ;; esac # no beat yet: the loop is still starting
  if [ $((now - last)) -le "$LIMIT" ]; then
    rm -f "$STRIKE"
    continue
  fi
  if [ -f "$STRIKE" ]; then
    echo "$(date) watchdog: still frozen after a restart, restarting the Kindle" >>"$LOG"
    rm -f "$STRIKE"
    sync
    /sbin/reboot
    exit 0
  fi
  echo "$(date) watchdog: loop frozen for $((now - last))s, restarting it" >>"$LOG"
  echo "$now" >"$STRIKE"
  date +%s >"$BEAT" # give the new loop a fresh 15 min
  "$DIR/start.sh" # start.sh stops this watchdog too: the new loop starts a new one
  exit 0
done
