#!/bin/sh
# Checks a package of Vigil as a player would get it, on a Mac or on Linux:
# unpacks it into a folder with a space and an accent, looks for libraries from
# outside, plays a recorded chapter, and sees what is left behind.
# On Linux all of it runs in a container without developer tools and network.
#
#   release-check.sh PACKAGE
#
# What a pass proves and what not is in docs/release.md.
set -eu
cd "$(dirname "$0")/.."
package=${1:?Use scripts/release-check.sh PACKAGE}
(cd "$(dirname "$package")" && shasum -a 256 -c "$(basename "$package").sha256")
version=$(sed -n 's/^ *version: *"\([^"]*\)".*/\1/p' examples/vigil/package.blood)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
place="$work/Spil på disk"
mkdir -p "$place" "$work/home"
case "$package" in
    *.tar.gz)
        tar xzf "$package" -C "$place"
        game="$place/Vigil"
        needed=$(objdump -p "$game/Vigil" | sed -n 's/^ *NEEDED *//p' | grep -Ev '^(libSDL3\.so\.0|lib(c|m|dl|pthread|rt)\.so\.[0-9]+|ld-linux-x86-64\.so\.2)$' || true)
        needed="$needed$(objdump -p "$game/libSDL3.so.0" | sed -n 's/^ *NEEDED *//p' | grep -Ev '^(lib(c|m|dl|pthread|rt)\.so\.[0-9]+|ld-linux-x86-64\.so\.2)$' || true)"
        test -z "$needed" || { echo "Needs a library from outside: $needed" >&2; exit 1; }
        objdump -T "$game/Vigil" "$game/libSDL3.so.0" | grep -o 'GLIBC_[0-9.]*' | sort -Vu | tail -1
        chmod 777 "$work/home"
        chmod 755 "$work"
        run() { docker run --rm --network none --read-only --user 1234:1234 -e HOME=/home/player -v "$work/home:/home/player" -v "$place:/Spil på disk:ro" \
            debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c "/Spil på disk/Vigil/Vigil" "$@"; } ;;
    *.zip)
        ditto -x -k "$package" "$place"
        game="$place/Vigil/Vigil.app/Contents/MacOS/Vigil"
        outside=$(otool -L "$game" | tail -n +2 | awk '{print $1}' | grep -Ev '^(/usr/lib/|/System/Library/)' || true)
        test -z "$outside" || { echo "Needs a library from outside: $outside" >&2; exit 1; }
        vtool -show-build "$game" | grep -E 'minos|sdk'
        vtool -show-build "$game" | grep -q 'minos 15.0' || { echo "It would not start on macOS 15" >&2; exit 1; }
        codesign --verify --deep --strict "$place/Vigil/Vigil.app"
        # Nobody else's Mac has these folders, and the game has no business on the network.
        rules="(version 1)(allow default)(deny network*)(deny file-read* (subpath \"/opt\")(subpath \"/usr/local\")(subpath \"/Applications\")(subpath \"/Library/Developer\")(subpath \"$HOME/.blood\")(subpath \"$PWD\"))"
        run() { (cd / && HOME="$work/home" sandbox-exec -p "$rules" "$game" "$@"); } ;;
    *) echo 'For Windows use scripts/release-check.ps1' >&2; exit 2 ;;
esac
run --version | tee "$work/version"
grep -F "Vigil $version (" "$work/version" > /dev/null
if grep -F 'built from source' "$work/version"; then echo "The package does not know its commit" >&2; exit 1; fi
for chapter in ruin cistern crown; do
    run --chapter "$chapter" --demo --record "$(if [ "$(uname -s)" = Linux ]; then echo /home/player; else echo "$work/home"; fi)/$chapter.replay" | tee "$work/run"
    grep -Eq 'Phase\.(Won|Playing) / [1-9][0-9]* checkpoints' "$work/run"
    rm -f "$work/home/$chapter.replay"
done
run --status
left=$(find "$work/home" -mindepth 1)
test -z "$left" || { echo "Left behind: $left" >&2; exit 1; }
if [ "$(uname -s)" = Darwin ]; then
    # In a window, ended the hard way. The next start finds its log.
    data="$work/home/Library/Application Support/Vena/vigil"
    (cd / && HOME="$work/home" exec "$game" --mute --width 480 --height 270) &
    window=$!
    sleep 15
    sed 's/^/  /' "$data/running.log"
    kill -SEGV $window
    wait $window 2> /dev/null || true
    run --mute --width 480 --height 270 --frames 30
    run --status | tee "$work/status"
    for part in "Version: $version" 'System: macOS' 'Graphics: ' 'VigilStage.Title' 'blood crash'; do grep -qF "$part" "$work/status" || { echo "The report does not say $part" >&2; exit 1; }; done
    if grep -E "/Users/|$(id -un)" "$work/status"; then echo "The report has a name in it" >&2; exit 1; fi
    echo 'Left:'
    find "$work/home" -type f | sed "s|$work/home/|  |"
fi
echo "$(basename "$package") passed."
