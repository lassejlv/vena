#!/bin/sh
# The Linux package that players get, started once on a clean and older system.
# Run scripts/ci-setup.sh package first.
set -eu
cd "$(dirname "$0")/.."
CACHE=${CACHE:-$HOME/.cache/vena-ci}
export PATH="$CACHE/zig-x86_64-linux-0.15.2:$PATH" VENA_PLATFORMS=linux
export SDL3_WINDOWS_SDK="$CACHE/sdk/SDL3-3.4.22" SDL3_LINUX_LIBRARY="$CACHE/old-sdl/libSDL3.so.0"
./scripts/cross-desktop.sh
tar czf build/Vena-linux-x64.tar.gz -C build linux-x64
docker run --rm --network none --read-only -v "$PWD/build/linux-x64:/game:ro" debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c /game/Lab --verify
