#!/bin/sh
# Build ad-hoc signed bundles suitable for running directly on this Mac.
set -eu
cd "$(dirname "$0")/.."
if [ "$(uname -s)" = Linux ]; then exec ./scripts/linux.sh "$@"; fi
mkdir -p build
bundle() {
    name=$1
    entry=$2
    id=$3
    version=$(sed -n 's/^ *version: *"\([^"]*\)".*/\1/p' "examples/$id/package.blood" 2>/dev/null || true)
    root="build/$name.app/Contents"
    mkdir -p "$root/MacOS" "$root/Resources"
    blood build "$entry" --release --opt 3 -o "$root/MacOS/$name"
    cat > "$root/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleIconFile</key><string>AppIcon.icns</string>
  <key>CFBundleName</key><string>$name</string>
  <key>CFBundleDisplayName</key><string>$name</string>
  <key>CFBundleIdentifier</key><string>local.vena.$id</string>
  <key>CFBundleExecutable</key><string>$name</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>${version:-0.2.0}</string>
  <key>CFBundleVersion</key><string>${version:-1}</string>
  <key>LSMinimumSystemVersion</key><string>15.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSPrincipalClass</key><string>NSApplication</string>
  <key>LSApplicationCategoryType</key><string>public.app-category.games</string>
</dict></plist>
PLIST
    icon="assets/icons/$name.icns"
    if [ ! -f "$icon" ]; then icon=assets/icons/Vena.icns; fi
    if [ -f "games/$name/AppIcon.icns" ]; then icon="games/$name/AppIcon.icns"; fi
    cp "$icon" "$root/Resources/AppIcon.icns"
    if [ "$id" = gallery ]; then
        mkdir -p "$root/Resources/assets"
        cp assets/beacon.glb "$root/Resources/assets/"
    elif [ "$id" = relay ] || [ "$id" = trail ] || [ "$id" = vigil ]; then
        ditto "examples/$id/assets" "$root/Resources/assets"
        if [ "$id" = vigil ]; then cp assets/warden.glb assets/sentry.glb assets/keeper.glb "$root/Resources/assets/"; fi
    elif [ -d "games/$name/assets" ]; then
        ditto "games/$name/assets" "$root/Resources/assets"
    fi
    ./scripts/notices.sh "$root/Resources"
    plutil -lint "$root/Info.plist"
    codesign --force --sign - "build/$name.app"
    codesign --verify --strict "build/$name.app"
}
case "${1:-all}" in
    relay) bundle Relay relay.main relay ;;
    trail) bundle Trail trail.main trail ;;
    vigil) bundle Vigil vigil.main vigil ;;
    vena) bundle Vena gallery.main gallery ;;
    lab) bundle "Vena Lab" lab.main lab ;;
    all) bundle "Vena Lab" lab.main lab; bundle Relay relay.main relay; bundle Trail trail.main trail; bundle Vigil vigil.main vigil; bundle Vena gallery.main gallery ;;
    game)
        name=${2:-}
        case "$name" in ''|[!a-z]*|*[!a-z0-9_]*) echo "Select a game in games/" >&2; exit 2 ;; esac
        test -f "games/$name/package.blood" || { echo "No game at games/$name" >&2; exit 1; }
        id=$(printf '%s' "$name" | tr '_' '-')
        bundle "$name" "game_$name.main" "game.$id"
        ;;
    *) echo "Use scripts/bundle.sh [relay|trail|vigil|vena|lab|all|game NAME]" >&2; exit 2 ;;
esac
