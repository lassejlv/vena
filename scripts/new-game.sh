#!/bin/sh
# Make a new game.
#   new-game.sh orbit              inside this workspace, from games/starter
#   new-game.sh orbit ~/orbit      in a folder of its own, from template/. It uses the
#                                  commit of Vena that is checked out here
# VENA_URL names another copy of Vena for a game of its own, such as file:///path/to/vena.
set -eu
from=$PWD
cd "$(dirname "$0")/.."
name=${1:-}
case "$name" in
    ''|[!a-z]*|*[!a-z0-9_]*)
        echo "Choose a name starting with a lowercase letter. Use lowercase letters, digits and underscores." >&2
        exit 2 ;;
esac
if [ "$#" -gt 2 ] || [ "${#name}" -gt 123 ]; then
    echo "Usage: scripts/new-game.sh my_game [folder] (123 characters or fewer)" >&2
    exit 2
fi
if [ "$#" -eq 2 ]; then
    case "$name" in vena|std) echo "The name $name is taken. Choose another." >&2; exit 2 ;; esac
    case "$2" in /*) to=$2 ;; *) to=$from/$2 ;; esac
    if [ -e "$to" ]; then echo "$to exists already. Choose a new folder." >&2; exit 1; fi
    url=${VENA_URL:-https://github.com/lassejlv/vena}
    rev=$(git rev-parse HEAD)
    mkdir -p "$to/assets/levels/$name"
    for file in package.blood main.blood game.blood screens.blood game_tests.blood README.md pack.sh pack.ps1 .gitignore; do
        sed -e "s/mygame/$name/g" -e "s/My game/$name/g" -e "s|url: \"[^\"]*\", branch: \"main\"|url: \"$url\", rev: \"$rev\"|" "template/$file" > "$to/$file"
    done
    chmod +x "$to/pack.sh"
    cp template/assets/levels/mygame/* "$to/assets/levels/$name/"
    cd "$to"
    blood pkg lock || { echo "Blood could not fetch Vena $rev from $url. Is that commit pushed?" >&2; exit 1; }
    blood test --release
    printf '\nMade %s\nRun   cd "%s" && blood run %s.main --release\nPack  ./pack.sh\n' "$to" "$to" "$name"
    exit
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
