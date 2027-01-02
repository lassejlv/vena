#!/bin/sh
# Installs the pinned toolchain on a clean macOS or Ubuntu machine, as CI does.
# Every download is checked against a hash in this file.
#   ci-setup.sh           Blood, and on Linux SDL3, software Vulkan and the shader tools
#   ci-setup.sh package   Blood, and what scripts/ci-linux-package.sh needs
#
# Then put $HOME/.blood/bin in front of PATH. CI gets that by itself.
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

if [ "$(uname -s)" != Linux ]; then exit; fi
sdl=3.4.22
release=https://github.com/libsdl-org/SDL/releases/download/release-$sdl
fetch "SDL3-$sdl.tar.gz" "$release/SDL3-$sdl.tar.gz" 60311d7eb782ba4db8dcf29c01c25e04071973a464a31dd96016dcdbe3ec9427

if [ "${1:-}" = package ]; then
    zig=zig-x86_64-linux-0.15.2
    fetch "$zig.tar.xz" "https://ziglang.org/download/0.15.2/$zig.tar.xz" 02aa270f183da276e5b5920b1dac44a63f1a49e55050ebde3aecc9eb82f93239
    fetch "SDL3-devel-$sdl-VC.zip" "$release/SDL3-devel-$sdl-VC.zip" 8e2abf2c6a0d91593b1cc9af6da5368f916da7fc8defae1bb1921247ba30954b
    if [ ! -d "$CACHE/$zig" ]; then tar xJf "$CACHE/$zig.tar.xz" -C "$CACHE"; fi
    if [ ! -d "$CACHE/sdk" ]; then unzip -q "$CACHE/SDL3-devel-$sdl-VC.zip" -d "$CACHE/sdk"; fi
    # The package has to start on systems as old as glibc 2.31, so SDL is built on one.
    if [ ! -f "$CACHE/old-sdl/libSDL3.so.0" ]; then
        mkdir -p "$CACHE/old-sdl"
        cp scripts/sdl-no-sink.patch "$CACHE/"
        docker run --rm -v "$CACHE:/cache" ubuntu@sha256:8feb4d8ca5354def3d8fce243717141ce31e2c428701f6682bd2fafe15388214 sh -ec '
            apt-get update -qq
            DEBIAN_FRONTEND=noninteractive apt-get install -y -qq build-essential cmake ninja-build pkg-config \
                libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxtst-dev \
                libxkbcommon-dev libpulse-dev libasound2-dev libdbus-1-dev libudev-dev > /dev/null 2>&1
            tar xzf "/cache/SDL3-$0.tar.gz" -C /tmp
            patch -d "/tmp/SDL3-$0" -p1 < /cache/sdl-no-sink.patch
            cmake -S "/tmp/SDL3-$0" -B /tmp/b -G Ninja -DCMAKE_BUILD_TYPE=Release -DSDL_TESTS=OFF \
                -DSDL_EXAMPLES=OFF -DSDL_STATIC=OFF -DSDL_WAYLAND=OFF > /dev/null
            ninja -C /tmp/b > /dev/null
            strip --strip-unneeded -o /cache/old-sdl/libSDL3.so.0 /tmp/b/libSDL3.so.0
            chown -R "$1" /cache/old-sdl' "$sdl" "$(id -u):$(id -g)"
    fi
    exit
fi

sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq mesa-vulkan-drivers libvulkan1 xvfb cmake ninja-build \
    pkg-config clang lld libclang-rt-18-dev glslc spirv-cross spirv-tools libx11-dev libxext-dev libxrandr-dev \
    libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxtst-dev libxkbcommon-dev libwayland-dev libdecor-0-dev \
    libpulse-dev libasound2-dev libdbus-1-dev libudev-dev > /dev/null
if [ ! -d "$CACHE/sdl-$sdl" ]; then
    work=$(mktemp -d)
    tar xzf "$CACHE/SDL3-$sdl.tar.gz" -C "$work"
    cmake -S "$work/SDL3-$sdl" -B "$work/build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DSDL_TESTS=OFF \
        -DSDL_EXAMPLES=OFF -DSDL_STATIC=OFF -DCMAKE_INSTALL_PREFIX="$work/out" > /dev/null
    ninja -C "$work/build" install > /dev/null
    mv "$work/out" "$CACHE/sdl-$sdl"
    rm -rf "$work"
fi
# `blood test` drops LD_LIBRARY_PATH, so the system has to know the folder.
echo "$CACHE/sdl-$sdl/lib" | sudo tee /etc/ld.so.conf.d/vena-sdl.conf > /dev/null
sudo ldconfig
if [ -n "${GITHUB_ENV:-}" ]; then echo "LIBRARY_PATH=$CACHE/sdl-$sdl/lib" >> "$GITHUB_ENV"; fi
