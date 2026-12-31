#!/bin/sh
# Plays every camera path and checks the frames. Build the games and the tool first:
#   make build
#   blood build review.main --release --opt 3 -o build/vena-review
#
#   review.sh          draw, compare with the stored references, check outlines
#   review.sh update   draw and store the frames as the new references
#   review.sh timing   measure each quality setting, SIZE=1280x720
#   review.sh prove    break frames on purpose and see that the checks notice
#
# BIN is the folder with the programs, OUT the folder for the results.
set -eu
cd "$(dirname "$0")/.."
BIN=${BIN:-build}
OUT=${OUT:-build/review/paths}
SIZE=${SIZE:-1280x720}
mode=${1:-check}
failed=0

# name, path file and the options that make the game play by itself
paths() {
    echo "vena assets/review/beacon.path"
    echo "relay examples/relay/review/solar-pass.path --demo"
    echo "trail examples/trail/review/quarry.path --demo"
    echo "vigil examples/vigil/review/ruin.path --demo"
}
draw() { # folder, game, path, options
    folder=$1 game=$2 path=$3
    shift 3
    "$BIN/$game" "$@" --review "$path" --review-out "$folder" > /dev/null
}
# Runs a check that has to end in a status: 0 passed, 1 found something, 2 broken.
expect() { # wanted status, label, command
    wanted=$1 label=$2
    shift 2
    status=0
    text=$("$@" 2>&1) || status=$?
    echo "$text" | sed "s/^/$label  /"
    if [ "$status" != "$wanted" ]; then
        echo "$label  ended with $status, expected $wanted" >&2
        failed=1
    fi
}

mkdir -p "$OUT"
paths > "$OUT/paths.txt"
while read -r game path options; do
    case "$mode" in
        check)
            draw "$OUT/$game" "$game" "$path" $options
            expect 0 "$game" "$BIN/vena-review" compare "$path" "$OUT/$game"
            if grep -q 'outline=' "$path"; then expect 0 "$game" "$BIN/vena-review" outline "$path" "$OUT/$game"; fi
            ;;
        update)
            draw "$OUT/$game" "$game" "$path" $options
            mkdir -p "${path%.path}"
            for name in $(sed -n 's/^frame [^ ]* \([^ ]*\).*/\1/p' "$path"); do
                cp "$OUT/$game/$name.png" "${path%.path}/$name.png"
            done
            ;;
        timing)
            commit=$(git describe --always --dirty 2>/dev/null || echo unknown)
            { echo "commit   $commit"; for quality in low medium high; do
                echo
                "$BIN/$game" $options --review "$path" --review-out "$OUT/$game" --review-timing --review-quality "$quality" --review-size "$SIZE"
            done; } > "$OUT/timing-$game.txt" || failed=1
            cat "$OUT/timing-$game.txt"
            ;;
        prove)
            draw "$OUT/right/$game" "$game" "$path" $options
            for fault in edges shadows object texture color; do
                # Only Beacon has a texture.
                if [ "$fault" = texture ] && [ "$game" != vena ]; then continue; fi
                draw "$OUT/$fault/$game" "$game" "$path" $options --review-fault "$fault"
                wanted=1
                if [ "$fault" = edges ]; then wanted=0; fi
                expect "$wanted" "$game $fault" "$BIN/vena-review" compare "$path" "$OUT/right/$game" "$OUT/$fault/$game"
            done
            if grep -q 'outline=' "$path"; then
                for fault in glare backlight; do
                    draw "$OUT/$fault/$game" "$game" "$path" $options --review-fault "$fault"
                    wanted=0
                    if [ "$fault" = glare ]; then wanted=1; fi
                    expect "$wanted" "$game $fault" "$BIN/vena-review" outline "$path" "$OUT/$fault/$game"
                done
            fi
            ;;
        *) echo 'Use scripts/review.sh [check|update|timing|prove]' >&2; exit 2 ;;
    esac
done < "$OUT/paths.txt"
if [ "$failed" != 0 ]; then echo "Review found a problem. The pictures are in $OUT." >&2; exit 1; fi
echo "Review passed. The pictures are in $OUT."
