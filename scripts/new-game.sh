#!/bin/sh
# Copy the working starter game into a new workspace member.
set -eu
cd "$(dirname "$0")/.."
name=${1:-}
case "$name" in
    ''|[!a-z]*|*[!a-z0-9_]*)
        echo "Choose a name starting with a lowercase letter. Use lowercase letters, digits and underscores." >&2
        exit 2 ;;
esac
if [ "$#" -ne 1 ] || [ "${#name}" -gt 123 ]; then
    echo "Usage: scripts/new-game.sh my_game (123 characters or fewer)" >&2
    exit 2
fi
root="games/$name"
if ! mkdir "$root"; then
    echo "Could not create $root. Choose an unused name." >&2
    exit 1
fi
mkdir "$root/src"
for file in package.blood src/main.blood src/game_tests.blood; do
    sed -e "s/game_starter/game_$name/g" -e "s/\"Starter\"/\"$name\"/g" -e "s/\"starter\"/\"$name\"/g" \
        -e "s|games/starter/assets/levels/starter|games/$name/assets/levels/$name|g" "games/starter/$file" > "$root/$file"
done
mkdir -p "$root/assets/levels"
cp -R games/starter/assets/levels/starter "$root/assets/levels/$name"
blood test "game_$name"
printf '\nEdit %s/src/main.blood\nLevel %s/assets/levels/%s/yard.level.json\nRun  blood run game_%s.main --release\nApp  scripts/bundle.sh game %s\n' "$root" "$root" "$name" "$name" "$name"
