#!/bin/bash
# What can happen to a window while somebody plays: another size, another screen,
# a computer that sleeps, and a sound device that goes away. In the same container
# as upgrade-check.sh, so the GPU, the screen and the sound are all software.
# A sleeping computer is a process that is stopped for 20 seconds.
#
#   window-check.sh PACKAGE      pictures go to build/window
set -euo pipefail
cd "$(dirname "$0")/.."
package=${1:?Use scripts/window-check.sh PACKAGE}
if [ "${2:-}" != inside ]; then
    stage=build/window
    rm -rf "$stage"
    mkdir -p "$stage/game" "$stage/out"
    chmod 777 "$stage/out"
    tar xzf "$package" -C "$stage/game" --strip-components=1
    docker build -q -t vigil-player - < scripts/player.dockerfile > /dev/null
    exec docker run --rm --network none --user player -v "$PWD/scripts/window-check.sh:/scripts/check.sh:ro" \
        -v "$PWD/$stage/game:/game:ro" -v "$PWD/$stage/out:/out" vigil-player bash /scripts/check.sh /game inside
fi

export DISPLAY=:7 XDG_RUNTIME_DIR=/tmp/run
mkdir -m 700 "$XDG_RUNTIME_DIR"
# Unlike Xvfb, this virtual screen can change its size.
Xvnc :7 -geometry 1280x800 -depth 24 -SecurityTypes None -localhost > /tmp/screen.log 2>&1 &
sound() { pulseaudio -n --daemonize=yes --exit-idle-time=-1 -L module-native-protocol-unix -L 'module-null-sink sink_name=first' -L 'module-null-sink sink_name=second' 2> /dev/null; }
sound
sleep 2
fail() { echo "$*" >&2; cat /tmp/game.log >&2; exit 1; }
alive() { kill -0 "$game" 2> /dev/null || fail "The game ended: $*"; }
picture() { # name, width, height
    # A scene can be dark for a moment. A window that is not drawn stays one color.
    for _ in $(seq 10); do
        import -window "$window" "/out/$1.png"
        size=$(identify -format '%w %h' "/out/$1.png")
        test "$size" = "$2 $3" || fail "$1 is $size"
        colors=$(identify -format '%k' "/out/$1.png")
        if [ "$colors" -gt 1000 ]; then break; fi
        sleep 2
    done
    test "$colors" -gt 1000 || fail "$1 is empty"
    alive "$1"
    echo "$1: $2 x $3, drawn"
}
playing() { pactl list short sink-inputs | wc -l; }

/game/Vigil --pilot --files /tmp/player --width 480 --height 270 > /tmp/game.log 2>&1 &
game=$!
for _ in $(seq 60); do window=$(xdotool search --onlyvisible --name '^Vigil$' 2> /dev/null | tail -1) && [ -n "$window" ] && break; sleep 1; done
xdotool windowfocus "$window"
xdotool windowmove "$window" 0 0
sleep 6
for key in Escape Return; do xdotool keydown $key; sleep 0.4; xdotool keyup $key; sleep 0.6; done
sleep 5
for size in '640 360' '360 240' '900 260' '360 600' '480 270'; do
    set -- $size
    xdotool windowsize "$window" "$1" "$2"
    sleep 4
    picture "size-$1x$2" "$1" "$2"
done
for i in $(seq 40); do xdotool windowsize "$window" $((400+i*5)) $((250+i*3)); sleep 0.05; done
xdotool windowsize "$window" 480 270
sleep 3
picture size-dragged 480 270

xrandr --size 640x480
sleep 4
picture screen-smaller 480 270
xrandr --size 1280x800
sleep 4
picture screen-back 480 270

kill -STOP "$game"
sleep 20
kill -CONT "$game"
sleep 4
picture after-sleep 480 270

test "$(playing)" = 1 || fail "No sound before"
pactl unload-module module-null-sink 2> /dev/null || true
sleep 3
alive "without sinks"
echo "every sound device gone: $(playing) streams, still running"
pactl load-module module-null-sink sink_name=third > /dev/null
sleep 3
echo "a new one: $(playing) streams"
pulseaudio --kill
sleep 5
picture sound-service-gone 480 270
sound
sleep 3
echo "the service back: $(playing) streams"

xdotool keydown Escape; sleep 0.4; xdotool keyup Escape; sleep 1
xdotool keydown Up; sleep 0.4; xdotool keyup Up; sleep 0.6
xdotool keydown Return; sleep 0.4; xdotool keyup Return
for _ in $(seq 40); do kill -0 "$game" 2> /dev/null || break; sleep 1; done
wait "$game" || fail "It ended with an error"
cat /tmp/game.log
test ! -e /tmp/player/running.log || fail "It did not end well"
echo "Window check passed."
