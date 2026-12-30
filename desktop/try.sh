#!/bin/sh
# Freezes and pictures a stand-in game on an X display and checks what happened.
#   YOMIBENTO_INVISIBLE=1 desktop/try.sh /path/to/try
# Run it only on a display nobody is looking at: it opens a full-screen window. The program is built
# from desktop/try. On KDE Wayland it also needs a .desktop entry, or the picture comes from Spectacle.
[ "$YOMIBENTO_INVISIBLE" = 1 ] || { echo "Refusing: set YOMIBENTO_INVISIBLE=1 on a display nobody is using."; exit 2; }
bin=$(realpath "$1") || exit 2
here=$(dirname "$(realpath "$0")")
dir=$(mktemp -d) || exit 2
game=
trap '[ -n "$game" ] && kill -CONT $game 2>/dev/null; [ -n "$game" ] && kill $game 2>/dev/null; rm -rf "$dir"' EXIT
failed=0

check() { if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; failed=1; fi; }
count() { cut -d' ' -f2 "$dir/$1"; }
pid() { cut -d' ' -f1 "$dir/$1"; }
state() { cut -d')' -f2 "/proc/$(pid "$1")/stat" | cut -d' ' -f2; }
moving() { a=$(count "$1"); sleep 0.4; [ "$(count "$1")" != "$a" ]; }
start() {
    [ -n "$game" ] && kill $game 2>/dev/null && wait $game 2>/dev/null
    rm -f "$dir/game" "$dir/child"
    python3 -I "$here/try/game.py" "$dir" "$1" & game=$!
    sleep 1.5
}

start tree
echo "look"
"$bin" info
"$bin" capture "" "$dir/shot.rgba"
check "the picture has red, green and blue where the window has them" 'python3 -I - "$dir/shot.rgba" <<PY
import sys
d = open(sys.argv[1], "rb").read()
w = 1920
at = lambda x: tuple(d[(200 * w + x) * 4:(200 * w + x) * 4 + 4])
got = [at(300), at(960), at(1600)]
print("      pixels", got)
sys.exit(got != [(255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)])
PY'
[ -n "$2" ] && cp "$dir/shot.rgba" "$2"
check "the file is for this user only" '[ "$(stat -c %a "$dir/shot.rgba")" = 600 ]'

echo "freeze and resume"
"$bin" freeze 3 > "$dir/out" & holder=$!
sleep 1
check "game stopped" '[ "$(state game)" = T ] && ! moving game'
check "its child stopped" '[ "$(state child)" = T ] && ! moving child'
wait $holder
sed 's/^/      /' "$dir/out"
check "both move again" 'moving game && moving child'

echo "kill -9 of the side that froze"
"$bin" freeze 30 > "$dir/out" & holder=$!
sleep 1
check "stopped" '[ "$(state game)" = T ] && [ "$(state child)" = T ]'
kill -9 $holder
wait $holder 2>/dev/null
sleep 0.5
check "both move again" 'moving game && moving child'
check "no guard left" '! pgrep -f " guard $holder " >/dev/null'

echo "time limit"
"$bin" freeze 5 1 > "$dir/out" & holder=$!
sleep 0.5
check "stopped" '[ "$(state game)" = T ]'
sleep 1.5
check "moves again while the other side still holds it" 'kill -0 $holder && moving game'
wait $holder

echo "kill -9 of the guard, then resume"
"$bin" freeze 3 > "$dir/out" & holder=$!
sleep 1
pkill -9 -f " guard $holder "
wait $holder
check "resume woke them anyway" 'moving game && moving child'

echo "the guard asked to end"
"$bin" freeze 4 > "$dir/out" & holder=$!
sleep 1
pkill -TERM -f " guard $holder "
sleep 0.5
check "it wakes them first, while the other side still holds them" 'kill -0 $holder && moving game && moving child'
wait $holder

if python3 -I -c 'import ctypes; ctypes.CDLL("libXRes.so.1")' 2>/dev/null; then
    echo "a window that claims another process"
    export GAME_CLAIMS=1
    start ""
    unset GAME_CLAIMS
    "$bin" info > "$dir/out"
    check "the process behind the window is found" 'grep -q "window pid $(pid game) " "$dir/out"'
fi

echo "a window that is not full screen"
start window
"$bin" freeze 1 > "$dir/out"; code=$?
tail -n 1 "$dir/out" | sed 's/^/      /'
check "refused" '[ $code = 3 ] && moving game'

[ $failed = 0 ] && echo "all good" || echo "SOMETHING FAILED"
exit $failed
