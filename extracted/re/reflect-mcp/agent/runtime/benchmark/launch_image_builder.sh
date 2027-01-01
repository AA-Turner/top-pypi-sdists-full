#!/usr/bin/env bash
# Launch build_benchmark_image.py detached from the calling process tree.
#
# Uses setsid to create a new process session so the builder outlives the
# wake that calls this script. stdin is closed, stdout/stderr appended to
# image-build.log.
#
# Usage: bash launch_image_builder.sh [--variant default|benchmark-web]
# After this script exits, the builder is running independently.
# With no flag it builds the default image and uses image-build.log and
# image-builder.pid as before; another variant gets its own log and PID
# file (image-build-<variant>.log, image-builder-<variant>.pid).

set -euo pipefail

VARIANT="default"
if [ "${1:-}" = "--variant" ]; then
    VARIANT="${2:?--variant needs a value}"
fi
case "$VARIANT" in
    default) SUFFIX="" ;;
    benchmark-web) SUFFIX="-benchmark-web" ;;
    *) echo "unknown variant: $VARIANT" >&2; exit 2 ;;
esac

SCRIPT="$(dirname "$0")/build_benchmark_image.py"
STATE="/mnt/ext/reflection/agent/runtime/tracks/benchmarks-runner/state"
LOG="$STATE/image-build${SUFFIX}.log"
PID_FILE="$STATE/image-builder${SUFFIX}.pid"

# Truncate log for a fresh run
> "$LOG"

# Launch in a new session (setsid) so SIGHUP/SIGTERM from the parent wake
# process group does NOT propagate to the builder.
# stdin from /dev/null prevents any TTY attach.
setsid python3 -u "$SCRIPT" --variant "$VARIANT" < /dev/null >> "$LOG" 2>&1 &
PID=$!

echo "Builder launched detached: PID=$PID"
echo "$PID" > "$PID_FILE"
echo "PID written to $PID_FILE"

# Give it 3 seconds to start and not immediately crash
sleep 3

if kill -0 "$PID" 2>/dev/null; then
    echo "PID $PID confirmed running. Build in progress."
    echo "Log: $LOG"
else
    echo "ERROR: Builder process $PID died within 3 seconds."
    echo "--- Last lines of log ---"
    tail -20 "$LOG"
    exit 1
fi
