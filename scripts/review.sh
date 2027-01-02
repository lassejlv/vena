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
# Mesa's software driver guesses how blurred a texture should be, which no GPU
# does. On a wet floor that shows. This makes it work it out, and changes nothing else.
export GALLIVM_PERF=no_brilinear,no_rho_approx,no_quad_lod,no_aos_sampling

# name, path file, quality and the options that make the game play by itself. The
# references of low and medium are in a folder of their own beside those of high.
paths() {
    echo "vena assets/review/beacon.path high"
    echo "relay examples/relay/review/solar-pass.path high --demo"
    echo "trail examples/trail/review/quarry.path high --demo"
    for quality in high medium low; do echo "vigil examples/vigil/review/ruin.path $quality --demo"; done
    # The overlay has no shadows, outlines or timings to look at.
    case "$mode" in check|update)
        echo "vena assets/review/panels.path high --scene panels"
        echo "relay examples/relay/review/title.path high"
        echo "relay examples/relay/review/finish.path high --demo"
        for screen in title paused credits; do echo "vigil examples/vigil/review/$screen.path high --screen $screen"; done
        for chapter in cistern crown; do echo "vigil examples/vigil/review/$chapter.path high --demo --chapter $chapter"; done ;;
    esac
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
while read -r game path quality options; do
    options="$options --review-quality $quality"
    references=${path%.path}
    label="$game $(basename "$references")"
    frames=$OUT/$game-$(basename "$references")-$quality
    if [ "$quality" != high ]; then label="$label $quality" references=$references-$quality; fi
    case "$mode" in
        check)
            draw "$frames" "$game" "$path" $options
            expect 0 "$label" "$BIN/vena-review" compare "$path" "$references" "$frames"
            if grep -q 'outline=' "$path"; then expect 0 "$label" "$BIN/vena-review" outline "$path" "$frames"; fi
            ;;
        update)
            draw "$frames" "$game" "$path" $options
            mkdir -p "$references"
            for name in $(sed -n 's/^frame [^ ]* \([^ ]*\).*/\1/p' "$path"); do
                cp "$frames/$name.png" "$references/$name.png"
            done
            ;;
        timing)
            if [ "$quality" != high ]; then continue; fi
            commit=$(git describe --always --dirty 2>/dev/null || echo unknown)
            { echo "commit   $commit"; for level in low medium high; do
                echo
                "$BIN/$game" $options --review "$path" --review-out "$OUT/$game" --review-timing --review-quality "$level" --review-size "$SIZE"
            done; } > "$OUT/timing-$game.txt" || failed=1
            cat "$OUT/timing-$game.txt"
            ;;
        prove)
            if [ "$quality" != high ]; then continue; fi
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
