#!/usr/bin/env sh
DEBUG=${DEBUG:-false}
[ "$DEBUG" = true ] && set -x

DIR="$(dirname "$0")"
ENV_FILE="$DIR/local/env.sh"
LOG_FILE="$DIR/logs/dash.log"

mkdir -p "$(dirname "$LOG_FILE")"

# a second start must not run two loops
"$DIR/stop.sh" quiet >/dev/null 2>&1

# shellcheck disable=SC1090
[ -f "$ENV_FILE" ] && . "$ENV_FILE"

# everything the loop needs must be here, or show the "setup missing" picture
for needed in "$DIR/dash.sh" "$DIR/next-wakeup" "$DIR/xh" "$DIR/local/fetch-dashboard.sh" "$ENV_FILE"; do
  if [ ! -f "$needed" ]; then
    echo "$(date) missing: $needed" >>"$LOG_FILE"
    [ -f "$DIR/warn-config.png" ] && /usr/sbin/eips -f -g "$DIR/warn-config.png"
    exit 1
  fi
done

if [ "$DEBUG" = true ]; then
  "$DIR/dash.sh"
else
  "$DIR/dash.sh" >>"$LOG_FILE" 2>&1 &
fi
