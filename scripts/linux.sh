#!/bin/sh
# The native Linux build uses the SDL3 shared library installed on the host.
set -eu
cd "$(dirname "$0")/.."
dest=build/linux
mkdir -p "$dest/assets"
case "${1:-all}" in
    vena) blood build gallery.main --release --opt 3 -o "$dest/Vena"; cp assets/beacon.glb "$dest/assets/" ;;
    lab) blood build lab.main --release --opt 3 -o "$dest/Lab" ;;
    relay) blood build relay.main --release --opt 3 -o "$dest/Relay"; cp -R examples/relay/assets/. "$dest/assets/" ;;
    trail) blood build trail.main --release --opt 3 -o "$dest/Trail"; cp -R examples/trail/assets/. "$dest/assets/" ;;
    vigil)
        blood build vigil.main --release --opt 3 -o "$dest/Vigil"
        cp -R examples/vigil/assets/. "$dest/assets/"
        cp assets/warden.glb assets/sentry.glb assets/keeper.glb "$dest/assets/"
        ;;
    game)
        name=${2:-}
        case "$name" in ''|[!a-z]*|*[!a-z0-9_]*) echo 'Invalid game name' >&2; exit 2 ;; esac
        test -f "games/$name/package.blood" || { echo "No game at games/$name" >&2; exit 1; }
        mkdir -p "$dest/game_$name"
        blood build "game_$name.main" --release --opt 3 -o "$dest/game_$name/$name"
        if [ -d "games/$name/assets" ]; then
            mkdir -p "$dest/game_$name/assets"
            cp -R "games/$name/assets/." "$dest/game_$name/assets/"
        fi
        dest="$dest/game_$name"
        ;;
    all)
        ./scripts/linux.sh vena
        ./scripts/linux.sh relay
        ./scripts/linux.sh trail
        ./scripts/linux.sh vigil
        ./scripts/linux.sh lab
        blood build game_starter.main --release --opt 3 -o "$dest/Starter"
        cp -R games/starter/assets/. "$dest/assets/"
        "$dest/Lab" --verify
        ;;
    *) echo 'Use scripts/linux.sh [relay|trail|vigil|vena|lab|all|game NAME]' >&2; exit 2 ;;
esac
./scripts/notices.sh "$dest"
