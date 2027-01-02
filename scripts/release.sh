#!/bin/sh
# Builds the packages of Vigil that players get, into build/release.
#
#   release.sh                    every package that this machine can build
#   release.sh macos              Needs a Mac
#   release.sh windows linux      Needs Zig and SDL, see docs/release.md
#
# They are unsigned and say so in their names. scripts/sign-macos.sh and
# .github/workflows/release.yml sign them. Nothing is published.
set -eu
cd "$(dirname "$0")/.."
version=$(sed -n 's/^ *version: *"\([^"]*\)".*/\1/p' examples/vigil/package.blood)
commit=$(git rev-parse --short=12 HEAD)
# What is not in a commit cannot be built again.
if [ -n "$(git status --porcelain)" ]; then commit="$commit, with changes"; fi
out=build/release
mkdir -p "$out"
if [ $# = 0 ]; then
    if [ "$(uname -s)" = Darwin ]; then set -- macos; fi
    if [ -n "${SDL3_WINDOWS_SDK:-}" ] && [ -n "${SDL3_LINUX_LIBRARY:-}" ]; then set -- "$@" windows linux
    else echo "Without SDL3_WINDOWS_SDK and SDL3_LINUX_LIBRARY there are no packages for Windows and Linux."; fi
    if [ $# = 0 ]; then exit 1; fi
fi
if [ ! -f LICENSE ]; then echo "There is no LICENSE file, so the packages name no licence for Vigil itself. See docs/release.md."; fi

describe() { # folder for the texts, folder for the assets
    sed -e "s/@VERSION@/$version/" -e "s/@COMMIT@/$commit/" examples/vigil/README.txt > "$1/README.txt"
    if [ -f LICENSE ]; then cp LICENSE "$1/LICENSE.txt"; fi
    printf 'version %s\ncommit %s\n' "$version" "$commit" > "$2/release.txt"
}
checksum() { # a package
    (cd "$out" && shasum -a 256 "$1" > "$1.sha256" && cat "$1.sha256")
}

others=
for system in "$@"; do
    case "$system" in
        macos)
            # What newer systems offer must not be needed on macOS 15.
            export MACOSX_DEPLOYMENT_TARGET=15.0
            ./scripts/bundle.sh vigil
            stage=build/vigil-macos-arm64
            rm -rf "$stage"
            mkdir -p "$stage/Vigil"
            ditto build/Vigil.app "$stage/Vigil/Vigil.app"
            describe "$stage/Vigil" "$stage/Vigil/Vigil.app/Contents/Resources/assets"
            # The same limits as a signed one, so that they are tested.
            codesign --force --options runtime --sign - "$stage/Vigil/Vigil.app"
            codesign --verify --deep --strict "$stage/Vigil/Vigil.app"
            name="Vigil-$version-macos-arm64-unsigned.zip"
            rm -f "$out/$name"
            ditto -c -k --keepParent "$stage/Vigil" "$out/$name"
            checksum "$name" ;;
        windows|linux) others="$others $system" ;;
        *) echo 'Use scripts/release.sh [macos] [windows] [linux]' >&2; exit 2 ;;
    esac
done
if [ -n "$others" ]; then VENA_PLATFORMS=$others ./scripts/cross-desktop.sh vigil; fi
for system in $others; do
    stage=build/vigil-$system-x64
    describe "$stage" "$stage/assets"
    rm -rf "build/stage-$system"
    mkdir -p "build/stage-$system"
    cp -R "$stage" "build/stage-$system/Vigil"
    if [ "$system" = windows ]; then
        name="Vigil-$version-windows-x64-unsigned.zip"
        rm -f "$out/$name"
        (cd "build/stage-$system" && zip -qr -X "../../$out/$name" Vigil)
    else
        name="Vigil-$version-linux-x64.tar.gz"
        tar czf "$out/$name" -C "build/stage-$system" Vigil
    fi
    checksum "$name"
done
