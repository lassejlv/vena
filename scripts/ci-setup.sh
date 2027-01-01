#!/bin/sh
# Installs the pinned toolchain on a clean macOS or Ubuntu machine, as CI does.
# Every download is checked against a hash in this file.
# Run it once, then put $HOME/.blood/bin in front of PATH. CI gets that by itself.
#
# CACHE is the folder that CI keeps between runs.
set -eu
cd "$(dirname "$0")/.."
CACHE=${CACHE:-$HOME/.cache/vena-ci}
pin=$(sed -n 's/^ *toolchain: *"\([^"]*\)".*/\1/p' workspace.blood)
mkdir -p "$CACHE"

fetch() { # file, url, hash
    if [ ! -f "$CACHE/$1" ]; then curl -fsSL --retry 3 -o "$CACHE/$1.part" "$2"; mv "$CACHE/$1.part" "$CACHE/$1"; fi
    echo "$3  $CACHE/$1" | shasum -a 256 -c - || { rm -f "$CACHE/$1"; exit 1; }
}

case "$pin $(uname -sm)" in
    "0.0.26 Darwin arm64") host=macos-arm64 hash=d057a989731a975d68da322a5cee546b72dff5a0553ae9a7df0bf3cdbe2bf028 ;;
    "0.0.26 Linux x86_64") host=linux-x86_64 hash=48d8559540831112ae35d5699db990eec5176566eee8e3ac29505fd34e62c1e6 ;;
    *) echo "No hash for Blood $pin on $(uname -sm) in scripts/ci-setup.sh" >&2; exit 1 ;;
esac
archive=blood-$pin-$host.tar.gz
fetch "$archive" "https://github.com/anomalyco/blood/releases/download/v$pin/$archive" "$hash"
fetch "install-$pin.sh" "https://raw.githubusercontent.com/anomalyco/blood/v$pin/tools/install/install.sh" \
    274a4dcb8b763c0f565110f77aa764f26b1d46dd071cbed569ecf195ede8adb3
echo "$hash  $archive" > "$CACHE/SHA256SUMS.txt"
sh "$CACHE/install-$pin.sh" --version "$pin" --archive "$CACHE/$archive" --checksums "$CACHE/SHA256SUMS.txt"
PATH="$HOME/.blood/bin:$PATH"
export PATH BLOOD_TOOLCHAIN_AUTO=0
if [ -n "${GITHUB_PATH:-}" ]; then
    echo "$HOME/.blood/bin" >> "$GITHUB_PATH"
    echo BLOOD_TOOLCHAIN_AUTO=0 >> "$GITHUB_ENV"
fi
blood --version
