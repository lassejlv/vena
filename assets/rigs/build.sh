#!/bin/sh
# Rebuilds assets/warden.glb, assets/sentry.glb and assets/keeper.glb with the pinned Blender release.
# Usage: assets/rigs/build.sh [warden|sentry|keeper]. Set BLENDER to use a copy you already have.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
version=4.5.18
sum=1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad
if [ -z "${BLENDER:-}" ]; then
    cache="${XDG_CACHE_HOME:-$HOME/.cache}/vena-blender"
    BLENDER="$cache/blender-$version-linux-x64/blender"
    if [ ! -x "$BLENDER" ]; then
        mkdir -p "$cache"
        file="$cache/blender-$version-linux-x64.tar.xz"
        curl -fL -o "$file" "https://download.blender.org/release/Blender4.5/blender-$version-linux-x64.tar.xz"
        echo "$sum  $file" | sha256sum -c -
        tar xf "$file" -C "$cache"
        rm "$file"
    fi
fi
"$BLENDER" -b --version | grep -q "^Blender $version" || { echo "Expected Blender $version" >&2; exit 1; }
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
for name in ${1:-warden sentry keeper}; do
    title=$(echo "$name" | cut -c1 | tr a-z A-Z)$(echo "$name" | cut -c2-)
    "$BLENDER" -b --factory-startup --python-exit-code 1 --python "$here/build.py" -- "$name" "$out"
    mv "$out/$name.glb" "$here/../$name.glb"
    mv "$out/$title.blend" "$here/$title.blend"
done
