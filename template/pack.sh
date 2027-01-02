#!/bin/sh
# Builds the game and puts everything a player needs into build/package.
#   macOS  build/package/My game.app, signed for this Mac only
#   Linux  build/package/mygame/, started with its file "mygame"
# On Windows use pack.ps1.
set -eu
cd "$(dirname "$0")"
game=mygame
title="My game"
id=com.example.$(echo $game | tr _ -)
version=$(sed -n 's/^ *version: "\([^"]*\)".*/\1/p' package.blood | head -1)

blood pkg fetch > /dev/null
vena=$(blood pkg info vena | sed -n 's/^ *cached: //p')
pin=$(sed -n 's/^ *toolchain: "\([^"]*\)".*/\1/p' package.blood | head -1)
blood=$(dirname "$(readlink -f "$(command -v blood)")")/../v$pin
out=build/package
rm -rf "$out"

notices() { # folder. Blood's library, SDL, the fonts and Vena are part of every game.
    cp "$blood/LICENSE" "$1/BLOOD-LICENSE.txt"
    cp "$blood/THIRD-PARTY-NOTICES.md" "$1/BLOOD-THIRD-PARTY-NOTICES.md"
    cp "$blood/UNICODE-LICENSE.txt" "$1/UNICODE-LICENSE.txt"
    cp "$vena/fonts/LICENSE.md" "$1/FONT-LICENSES.md"
    cp "$vena/licenses/SDL-LICENSE.txt" "$1/SDL-LICENSE.txt"
    # Blood's package cache lets only its owner read them.
    chmod 644 "$1"/*LICENSE* "$1"/*NOTICES*
    if [ -f "$vena/LICENSE" ]; then install -m 644 "$vena/LICENSE" "$1/VENA-LICENSE.txt"
    else echo "Vena has no licence yet. Ask its author before you give this package to anyone." >&2; fi
}

if [ "$(uname -s)" = Darwin ]; then
    app="$out/$title.app"
    mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
    blood build "$game.main" --release --opt 3 -o "$app/Contents/MacOS/$game"
    cp -R assets "$app/Contents/Resources/assets"
    cat > "$app/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>$title</string>
  <key>CFBundleDisplayName</key><string>$title</string>
  <key>CFBundleIdentifier</key><string>$id</string>
  <key>CFBundleExecutable</key><string>$game</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>$version</string>
  <key>CFBundleVersion</key><string>$version</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSPrincipalClass</key><string>NSApplication</string>
  <key>LSApplicationCategoryType</key><string>public.app-category.games</string>
</dict></plist>
PLIST
    notices "$app/Contents/Resources"
    plutil -lint "$app/Contents/Info.plist"
    codesign --force --sign - "$app"
    echo "Built $app"
    exit
fi

dest="$out/$game"
mkdir -p "$dest"
blood build "$game.main" --release --opt 3 -o "$dest/$game.bin"
cp -R assets "$dest/assets"
# SDL opens the window. The copy beside the game saves players from installing it.
sdl=$(ldd "$dest/$game.bin" | sed -n 's/.*libSDL3\.so\.0 => \([^ ]*\).*/\1/p')
test -f "$sdl" || { echo "libSDL3.so.0 is not installed, see docs/start.md in Vena" >&2; exit 1; }
cp -L "$sdl" "$dest/libSDL3.so.0"
cat > "$dest/$game" <<'RUN'
#!/bin/sh
here=$(dirname "$(readlink -f "$0")")
LD_LIBRARY_PATH="$here${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" exec "$here/$(basename "$0").bin" "$@"
RUN
chmod +x "$dest/$game"
notices "$dest"
echo "Built $dest. It runs on systems with this glibc or a newer one: $(ldd --version | sed -n 1p)"
