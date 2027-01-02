#!/bin/sh
# Every game contains parts of Blood's standard library, so every package
# carries the notices of the toolchain pinned in workspace.blood.
set -eu
cd "$(dirname "$0")/.."
dest=${1:?Use scripts/notices.sh FOLDER}
pin=$(sed -n 's/^ *toolchain: *"\([^"]*\)".*/\1/p' workspace.blood)
blood=$(readlink -f "$(command -v blood)")
from="$(dirname "$blood")/../v$pin"
for file in LICENSE THIRD-PARTY-NOTICES.md UNICODE-LICENSE.txt; do
    test -s "$from/$file" || { echo "Missing Blood $pin notice: $from/$file" >&2; exit 1; }
done
cp "$from/LICENSE" "$dest/BLOOD-LICENSE.txt"
cp "$from/THIRD-PARTY-NOTICES.md" "$dest/BLOOD-THIRD-PARTY-NOTICES.md"
cp "$from/UNICODE-LICENSE.txt" "$dest/UNICODE-LICENSE.txt"
# The HUD fonts are part of the program.
cp vena/fonts/LICENSE.md "$dest/FONT-LICENSES.md"
# SDL opens the window on Windows and Linux. Vigil's credits name this file everywhere.
cp vena/licenses/SDL-LICENSE.txt "$dest/SDL-LICENSE.txt"
# Vena's own. It asks for no line in the credits. docs/release.md says where it belongs.
if [ -f vena/LICENSE ]; then cp vena/LICENSE "$dest"/VENA-LICENSE.txt
else echo 'There is no vena/LICENSE yet, so nobody else may pass this on. See docs/release.md.' >&2; fi
