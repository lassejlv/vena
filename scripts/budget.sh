#!/bin/sh
# Measures Vigil on this machine against its frame budget: 95 of 100 frames
# within 16.67 ms and 99 of 100 within 33.3 ms, at 1920 x 1080 and high quality.
# The autopilot plays the whole game without a window, as fast as it goes.
#
#   budget.sh            measure, twice each way and once with every system
#   budget.sh quick      once each way
#
# Each of the five runs is about 24,500 frames: 2 minutes at 5 ms a frame, 7 at 16.
#
# BIN is the folder with the programs, OUT the folder for the results, GAMES how
# often each run goes through the game. See docs/budget.md.
set -eu
cd "$(dirname "$0")/.."
BIN=${BIN:-build}
OUT=${OUT:-build/budget}
GAMES=${GAMES:-1}
rounds=2
if [ "${1:-}" = quick ]; then rounds=1; fi
mkdir -p "$OUT"
if [ ! -x "$BIN/vigil" ] && command -v blood >/dev/null; then blood build vigil.main --release --opt 3 -o "$BIN/vigil"; fi
if [ "$(uname)" = Darwin ]; then
    about="$(sysctl -n hw.model) / $(sysctl -n machdep.cpu.brand_string) / macOS $(sw_vers -productVersion) / $(pmset -g batt | head -1)"
else
    about="$(uname -srm) / $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2)"
fi
tour() { # name, options
    name=$1
    shift
    echo "$name ..."
    "$BIN/vigil" --tour "$OUT/$name.txt" --width 1920 --height 1080 --games "$GAMES" --files "$OUT/player" "$@" > /dev/null
}
# Turn and turn about, so that a machine that gets warm slows down both.
round=1
while [ $round -le $rounds ]; do
    tour "some-$round"
    tour "all-$round" --all-shadows
    round=$((round+1))
done
tour spans --spans --trace "$OUT/trace.json"

report="$OUT/result.txt"
{
    echo "Vigil's frame budget, $(date -u +%Y-%m-%dT%H:%MZ), $(git rev-parse --short HEAD 2>/dev/null || echo unknown)"
    echo "$about"
    sed -n '/^GPU/,/^Ran/p' "$OUT/some-1.txt" | sed '/^Ran/d'
    echo
    echo "Shadows: some = only squares that changed are drawn again, all = every square in every frame"
    printf '%-9s %-9s %-6s %9s %8s %8s %8s %8s\n' run level what frames p50 p95 p99 most
    for file in "$OUT"/some-?.txt "$OUT"/all-?.txt; do
        name=$(basename "$file" .txt)
        awk -v run="$name" '/^milliseconds/ { on = 1; next } on && NF == 0 { exit }
            on { printf "%-9s %-9s %-6s %9s %8s %8s %8s %8s\n", run, $1, $2, $3, $4, $5, $6, $7 }' "$file"
    done
    echo
    awk 'FNR == 1 { on = 0 } /^milliseconds/ { on = 1; next } on && NF == 0 { on = 0 }
        on && $2 == "frame" { if ($5 > worst95) worst95 = $5; if ($6 > worst99) worst99 = $6 }
        END { printf "Budget, worst level of every run as the game ships: p95 %.2f of 16.67 ms, p99 %.2f of 33.30 ms: %s\n", worst95, worst99,
            (worst95 < 16.67 && worst99 < 33.3) ? "WITHIN" : "OVER" }' "$OUT"/some-?.txt
    for what in gpu frame; do
        awk -v what=$what 'FNR == 1 { on = 0 } /^milliseconds/ { on = 1; next } on && NF == 0 { on = 0 }
            on && $2 == what { if (FILENAME ~ /some-/) { some += $4; n++ } else { all += $4; m++ } }
            END { if (n && m) printf "Shadows, %s p50, mean of the levels: some %.2f ms, all %.2f ms, some / all %.2f\n", what, some/n, all/m, all ? (some/n)/(all/m) : 0 }' "$OUT"/some-?.txt "$OUT"/all-?.txt
    done
    if grep -q "Drawn on the processor\|Mock Device" "$OUT/some-1.txt"; then echo "NOT A RESULT: no graphics card drew these pictures."; fi
    echo "Where the time goes is in spans.txt, and trace.json opens in ui.perfetto.dev."
} > "$report"
cat "$report"
