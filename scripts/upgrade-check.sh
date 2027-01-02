#!/bin/bash
# Plays an old version of Vigil until it has a saved game, puts a new one in its
# place, goes back, and removes it, in windows, in a Debian container without
# developer tools and network. Linux only, and slow: it draws in software.
#
#   upgrade-check.sh OLD NEW     each a package, or a folder with Vigil in it
#
# The pictures in build/upgrade show what each version found.
set -euo pipefail
cd "$(dirname "$0")/.."
old=${1:?Use scripts/upgrade-check.sh OLD NEW} new=${2:?Use scripts/upgrade-check.sh OLD NEW}
if [ "${3:-}" != inside ]; then
    stage=build/upgrade
    rm -rf "$stage"
    mkdir -p "$stage/out"
    chmod 777 "$stage/out"
    for side in old new; do
        from=${!side}
        mkdir "$stage/$side"
        if [ -d "$from" ]; then cp -R "$from/." "$stage/$side/"; else tar xzf "$from" -C "$stage/$side" --strip-components=1; fi
    done
    docker build -q -t vigil-player - <<'IMAGE' > /dev/null
FROM debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c
RUN apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends mesa-vulkan-drivers \
    libvulkan1 libx11-6 libxext6 libxcursor1 libxi6 libxfixes3 libxrandr2 libxss1 libxkbcommon0 xvfb xdotool imagemagick x11-xserver-utils procps
RUN useradd -m player
IMAGE
    exec docker run --rm --network none --user player -v "$PWD/scripts/upgrade-check.sh:/scripts/check.sh:ro" \
        -v "$PWD/$stage/old:/old:ro" -v "$PWD/$stage/new:/new:ro" -v "$PWD/$stage/out:/out" vigil-player bash /scripts/check.sh /old /new inside
fi

export DISPLAY=:7
Xvfb :7 -screen 0 800x600x24 > /tmp/xvfb.log 2>&1 &
sleep 2
home=$HOME/.local/share/Vena/vigil
game=$HOME/Games/Vigil
save=$home/saves/slot-one.save
say() { echo; echo "== $*"; }
install() { rm -rf "$game"; mkdir -p "$game"; cp -R "$1/." "$game/"; }
start() { # options
    "$game/Vigil" --mute --width 480 --height 270 "$@" > /tmp/game.log 2>&1 &
    game_id=$!
    window=
    for _ in $(seq 60); do window=$(xdotool search --onlyvisible --name '^Vigil$' 2>/dev/null | tail -1) && [ -n "$window" ] && break; sleep 1; done
    test -n "$window" || { cat /tmp/game.log; exit 1; }
    xdotool windowfocus "$window"
    sleep 6
}
press() { for key in "$@"; do xdotool keydown "$key"; sleep 0.4; xdotool keyup "$key"; sleep 0.6; done; }
picture() { import -window "$window" "/out/$1.png"; }
leave() { # Pause, then the last row
    press Escape
    picture "$1"
    press Up Return
    for _ in $(seq 40); do kill -0 "$game_id" 2>/dev/null || { wait "$game_id"; cat /tmp/game.log; return; }; sleep 1; done
    echo "The game does not end" >&2
    exit 1
}
# What the save holds, without the time.
place() { tail -n +3 "$1" | sed -E 's/"(seconds|health)":[0-9.e-]+/"\1":_/g'; }

say "The old version, until it has lit a lantern"
install "$1"
start --pilot --files "$home"
press Escape Return
for _ in $(seq 400); do if [ -s "$save" ] && grep -q checkpoint- "$save"; then break; fi; sleep 1; done
leave 1-old-paused
cat "$save"; echo
first=$(place "$save")

say "The new version in its place"
install "$2"
"$game/Vigil" --status
start
picture 2-new-title
press Return
sleep 12
picture 3-new-continued
leave 4-new-paused
cat "$save"; echo
test "$(place "$save")" = "$first" || { echo "The new version changed the place" >&2; exit 1; }

say "Back to the old version, which reads what the new one saved"
install "$1"
start
picture 5-old-title
press Return
sleep 12
picture 6-old-continued
leave 7-old-paused
cat "$save"; echo
test "$(place "$save")" = "$first" || { echo "The old version changed the place" >&2; exit 1; }

say "The new version once more, then removed"
install "$2"
start
press Return
sleep 8
leave 8-new-again
rm -rf "$game"
find "$HOME" -newer /tmp/xvfb.log -type f | sort | tee /out/left.txt
echo "Upgrade and way back passed."
