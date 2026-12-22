#!/usr/bin/env sh
# Leave the wall screen and give the normal Kindle back. Safe to run twice; only touches our own processes.
DIR="$(dirname "$0")"
# a saved pid can be stale (the file survives a power cycle): kill it only if it still is our script
if [ -f "$DIR/dash.pid" ]; then
  pid=$(cat "$DIR/dash.pid")
  case "$(tr '\0' ' ' <"/proc/$pid/cmdline" 2>/dev/null)" in *dash.sh*) kill "$pid" 2>/dev/null ;; esac
fi
rm -f "$DIR/dash.pid" "$DIR/listener.pid"
pkill -f "watchdog.sh" 2>/dev/null
pkill -f "dash.sh" 2>/dev/null                              # also an old loop that wrote no pid file
pkill -f "lipc-wait-event -m com.lab126.powerd" 2>/dev/null # the power listener and its pipe
# "quiet" = only stop the old loop (used by start.sh): do not touch the Kindle screen or you get an Application Error box
[ "$1" = quiet ] && exit 0
lipc-set-prop com.lab126.powerd preventScreenSaver 0 2>/dev/null
lipc-set-prop com.lab126.appmgrd start app://com.lab126.booklet.home 2>/dev/null
exit 0
