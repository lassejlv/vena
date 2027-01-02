#!/bin/bash
# Optional distribution build from a Mac or Linux host. The game itself has
# no Zig dependency. Zig supplies the two sysroots and target linkers.
#   cross-desktop.sh         every program into build/windows-x64 and build/linux-x64
#   cross-desktop.sh vigil   only Vigil, as players get it, into build/vigil-windows-x64 and build/vigil-linux-x64
# VENA_PLATFORMS is "windows linux" unless set.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${SDL3_WINDOWS_SDK:?Set SDL3_WINDOWS_SDK to an absolute path to the extracted SDL3 VC SDK}"
: "${SDL3_LINUX_LIBRARY:?Set SDL3_LINUX_LIBRARY to the absolute path of the x86-64 libSDL3.so.0}"
export BLOOD_CPU=generic
export ZIG_GLOBAL_CACHE_DIR="${ZIG_GLOBAL_CACHE_DIR:-$PWD/build/zig-cache}"
export ZIG_LOCAL_CACHE_DIR="${ZIG_LOCAL_CACHE_DIR:-$PWD/build/zig-local}"
zig="${ZIG:-zig}"
only=${1:-}
case "$only" in
    '') windows=build/windows-x64 linux=build/linux-x64 window_flags= ;;
    # Without this a second, black window for text opens beside the game.
    vigil) windows=build/vigil-windows-x64 linux=build/vigil-linux-x64 window_flags=-Wl,--subsystem,windows; rm -rf "$windows" "$linux" ;;
    *) echo 'Use scripts/cross-desktop.sh [vigil]' >&2; exit 2 ;;
esac
mkdir -p "$windows/assets" "$linux/assets" build/ir
cp "$SDL3_WINDOWS_SDK/lib/x64/SDL3.dll" "$windows/SDL3.dll"
cp -L "$SDL3_LINUX_LIBRARY" "$linux/libSDL3.so.0"
for dir in "$windows" "$linux"; do
    cp "$SDL3_WINDOWS_SDK/LICENSE.txt" "$dir/SDL-LICENSE.txt"
    cp assets/warden.glb assets/sentry.glb assets/keeper.glb "$dir/assets/"
    cp -R examples/vigil/assets/. "$dir/assets/"
    if [ -z "$only" ]; then
        cp assets/beacon.glb "$dir/assets/"
        cp -R examples/relay/assets/. examples/trail/assets/. games/starter/assets/. "$dir/assets/"
    fi
done

build_target() {
    local entry=$1 name=$2 system=$3
    local ir
    ir=$(mktemp -d "build/ir/$system-$name-XXXXXX")
    blood build "$entry" --offline --release --target "$system-x64" --emit ir -o "$ir"
    local flags
    flags=$(sed -n 's/^cflags: //p' "$ir/MANIFEST.txt")
    if [ "$system" = windows ]; then
        flags="$flags --target=x86_64-w64-windows-gnu -Wno-unused-command-line-argument"
    fi
    mkdir -p "$ir/obj"
    export VENA_OBJECTS="$ir/obj" VENA_FLAGS="$flags"
    find "$ir" -name '*.ll' -type f -print0 | xargs -0 -P "${VENA_JOBS:-4}" -n 1 sh -c '
        clang -c $VENA_FLAGS "$0" -o "$VENA_OBJECTS/$(basename "$0").o"'
    if [ "$system" = windows ]; then
        "$zig" cc -target x86_64-windows-gnu -s -o "$windows/$name.exe" "$ir"/obj/*.o \
            -Wl,--gc-sections $window_flags -lws2_32 -lbcrypt -luserenv -lkernel32 -lntdll -ladvapi32 \
            -lshell32 -lole32 -luser32 -liphlpapi -lapi-ms-win-core-synch-l1-2-0 \
            "$SDL3_WINDOWS_SDK/lib/x64/SDL3.lib"
    else
        "$zig" cc -target x86_64-linux-gnu.2.31 -s -o "$linux/$name" "$ir"/obj/*.o \
            -Wl,--gc-sections -lm -ldl -lpthread "$linux/libSDL3.so.0" '-Wl,-rpath,$ORIGIN'
    fi
}

for platform in ${VENA_PLATFORMS:-windows linux}; do
    if [ -n "$only" ]; then build_target vigil.main Vigil "$platform"; continue; fi
    build_target lab.main Lab "$platform"
    build_target relay.main Relay "$platform"
    build_target trail.main Trail "$platform"
    build_target vigil.main Vigil "$platform"
    build_target gallery.main Vena "$platform"
    build_target game_starter.main Starter "$platform"
done
./scripts/notices.sh "$windows"
./scripts/notices.sh "$linux"
# Zig links its own runtime and the MinGW-w64 one into the Windows programs.
zig_lib=$("$zig" env | sed -n 's/.*lib_dir[" ]*[=:] *"\([^"]*\)".*/\1/p')
cp "$zig_lib/libc/mingw/COPYING" "$windows/MINGW-W64-LICENSE.txt"
cp "$(dirname "$zig_lib")/LICENSE" "$windows/ZIG-LICENSE.txt"
