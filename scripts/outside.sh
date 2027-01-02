#!/bin/sh
# Proves that Vena works for a game outside this repository: makes one from template/ in a
# clean folder, with a clean package cache, from the commit that is checked out here. Then
# tests it, packs it, and starts the package from somewhere else.
#   outside.sh          leaves nothing behind
#   outside.sh FOLDER   keeps the game there
set -eu
cd "$(dirname "$0")/.."
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
to=${1:-$work/outside_game}
git diff --quiet HEAD -- vena || echo "Changes in vena/ that are not committed are not part of this check." >&2

# The same as from GitHub, without waiting for a push.
export VENA_URL="file://$root" BLOOD_PKG_ALLOW_LOCAL=1 BLOOD_PKG_CACHE="$work/packages"
unset BLOOD_DB
./scripts/new-game.sh outside_game "$to"
cd "$to"
blood check
blood lint outside_game
./pack.sh

if [ "$(uname -s)" = Darwin ]; then game="build/package/outside_game.app/Contents/MacOS/outside_game"
else game="build/package/outside_game/outside_game"; fi
game=$PWD/$game
# Without a screen a picture can still be drawn.
if [ "$(uname -s)" = Linux ] && [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then export SDL_VIDEO_DRIVER=offscreen; fi
picture=$PWD/build/picture.png
cd /
"$game" --snapshot "$picture"
# A picture of one color is a few kilobytes.
test "$(wc -c < "$picture")" -gt 30000 || { echo "The picture is empty: $picture" >&2; exit 1; }
if [ -n "${DISPLAY:-}" ]; then
    # In a window, with a folder of its own for what it saves.
    "$game" --files "$work/files" --mute --frames 30
    echo "A window opened and closed again."
fi
if "$game" --level "$work/none.level.json" --snapshot "$work/none.png" 2> "$work/said"; then echo "A missing level should be refused" >&2; exit 1; fi
grep -q none.level.json "$work/said"
echo "A game outside the repository builds, passes its tests and starts from its package."
