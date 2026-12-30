#!/bin/sh
# Runs the strip in an invisible KDE desktop (KWin with XWayland) with a fake worker, takes
# pictures and measures the memory and processor time it takes while waiting.
#   try.sh [BINARY] [OUTPUT_FOLDER]
here=$(cd "$(dirname "$0")" && pwd)
bin=$(realpath "${1:-$here/../yomibento}")
out=$(realpath -m "${2:-/tmp/yomibento-try}")
mkdir -p "$out/data"

if [ -z "$YOMIBENTO_INSIDE" ]; then
	# KWin runs this script again as its session, with its own DISPLAY. It gets settings folders of
	# its own: a nested KWin otherwise writes into the real desktop's files.
	export YOMIBENTO_INSIDE=1 XDG_CONFIG_HOME="$out/settings" XDG_STATE_HOME="$out/settings" XDG_CACHE_HOME="$out/cache"
	mkdir -p "$XDG_CONFIG_HOME"
	unset DISPLAY WAYLAND_DISPLAY
	timeout 90 dbus-run-session kwin_wayland --virtual --width 1920 --height 1080 --xwayland --no-lockscreen ${YOMIBENTO_KWIN_ARGS:-} \
		--socket "yomibento-try-$$" --exit-with-session "sh -c 'exec sh \"$here/try.sh\" \"$bin\" \"$out\" >\"$out/report.txt\" 2>&1'" >"$out/desktop.log" 2>&1
	cat "$out/report.txt"
	exit 0
fi
case "$DISPLAY" in "" | :0 | :1) echo "no display of our own: $DISPLAY"; exit 1 ;; esac

# A short folder: a Unix socket's path may only be about 100 characters.
real=$XDG_RUNTIME_DIR
mine=$(mktemp -d "$real/yomibento-try.XXXXXX")
export XDG_RUNTIME_DIR="$mine" YOMIBENTO_DATA="$out/data"
export YOMIBENTO_WORKER="sh $here/testdata/fake-worker.sh" YOMIBENTO_FOREGROUND=1
export WAYLAND_DISPLAY="$real/$WAYLAND_DISPLAY" QT_QPA_PLATFORM=wayland
# Never the user's display: stop unless this one is the 1920x1080 desktop made above.
xwininfo -root | grep -q 'Width: 1920' || { echo "no invisible desktop"; exit 1; }
python3 -I "$here/testdata/game.py" & game=$!
sleep 1.5

start() { FAKE=$1 "$bin" & app=$!; sleep 0.5; }
stop() { "$bin" quit; wait $app 2>/dev/null; }
picture() { spectacle -b -n -f -o "$out/$1.png" 2>/dev/null; }
memory() { awk '/^Pss:/ { p=$2 } /^Private_Dirty:/ { d=$2 } END { printf "%s: Pss %d kB, private dirty %d kB\n", what, p, d }' what="$1" "/proc/$app/smaps_rollup"; }
ticks() { awk '{ print $14 + $15 }' "/proc/$app/stat"; }

start short
picture welcome
sleep 6.5
memory "waiting after start"
# Time from the command to a window on screen.
t0=$(date +%s%N)
"$bin" read
i=0; until xwininfo -root -tree | grep -q '"Yomibento"' || [ $i -ge 200 ]; do sleep 0.01; i=$((i + 1)); done
echo "read to visible (with the picture of the screen): $((($(date +%s%N) - t0) / 1000000)) ms"
sleep 1.5
memory "strip open"
picture short
"$bin" toggle
sleep 1
memory "waiting after a reading"
before=$(ticks); sleep 5
echo "processor ticks in 5 idle seconds: $(($(ticks) - before))"
stop
kill $game
rm -rf "$mine"
