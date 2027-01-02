#!/bin/sh
# Uses the host GPU without opening a game window or playing audio.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/review
if [ "$(uname -s)" = Darwin ]; then export MTL_DEBUG_LAYER=1; fi
./build/lab --verify
./build/lab --demo --time 2.15 --snapshot build/review/impact.png
./build/lab --scene cradle --time 0.1 --snapshot build/review/cradle.png
./build/lab --scene motor --debug --time 2.5 --snapshot build/review/motor.png
./build/lab --scene traverse --demo --time 4.2 --snapshot build/review/traverse.png
./build/vena --time 0 --snapshot build/review/beacon-rest.png
./build/vena --time 1.94 --snapshot build/review/beacon-wave.png
./build/vena --scene wave --count 10000 --time 2 --snapshot build/review/instances.png
./build/vena --scene cube --no-shadows --no-bloom --samples 1 --snapshot build/review/materials.png
./build/vena --scene surfaces --snapshot build/review/surfaces.png
./build/vena --scene surfaces --quality low --snapshot build/review/surfaces-low.png
./build/vena --scene effects --time 2.32 --snapshot build/review/effects.png
./build/vena --scene effects --time 2.32 --quality low --snapshot build/review/effects-low.png
./build/vena --scene compare --time 1.2 --snapshot build/review/compare.png
./build/vena --scene vault --snapshot build/review/vault.png
./build/vena --scene court --snapshot build/review/court.png
# Lights, shadows, motion, smoothing and the eye against known answers. A few minutes without a GPU.
./build/vena --check-lights
./build/vena --check-picture
./build/relay --snapshot build/review/ready.png
./build/relay --demo --time 9.5 --snapshot build/review/race.png
./build/relay --demo --time 45 --snapshot build/review/finish.png > build/review/result.txt
grep -F 'Phase.Won / 24 gates' build/review/result.txt
./build/relay --level examples/relay/assets/levels/relay/canyon-sprint.level.json --demo --time 40 --snapshot build/review/canyon.png > build/review/canyon.txt
grep -F 'Phase.Won / 14 gates' build/review/canyon.txt
./build/relay --cycle 100
./build/trail --snapshot build/review/trail-start.png
./build/trail --demo --time 10.8 --snapshot build/review/trail-gaps.png
./build/trail --demo --time 21.5 --snapshot build/review/trail-ferry.png
./build/trail --replay examples/trail/assets/replays/quarry.replay --time 120 --snapshot build/review/trail-finish.png > build/review/trail.txt
grep -F 'Phase.Finished / 8 checkpoints / 0 falls' build/review/trail.txt
./build/vigil --snapshot build/review/vigil-start.png
./build/vigil --demo --time 6.6 --snapshot build/review/vigil-lamp.png
./build/vigil --demo --time 22.7 --snapshot build/review/vigil-bolt.png
./build/vigil --demo --time 42.6 --snapshot build/review/vigil-fight.png
./build/vigil --replay examples/vigil/assets/replays/ruin.replay --time 90 --snapshot build/review/vigil-fire.png > build/review/vigil.txt
grep -F 'Phase.Won / 2 checkpoints / 0 defeats' build/review/vigil.txt
if cmp -s build/review/beacon-rest.png build/review/beacon-wave.png; then
    echo "Expected the animation to change the rendered pose" >&2
    exit 1
fi
for scene in impact cradle motor traverse beacon-rest beacon-wave instances materials surfaces surfaces-low effects effects-low compare vault court ready race finish canyon trail-start trail-gaps trail-ferry trail-finish vigil-start vigil-lamp vigil-bolt vigil-fight vigil-fire; do
    frame="build/review/$scene.png"
    test -s "$frame"
    dimensions=$(od -An -tx1 -j16 -N8 "$frame" | tr -d '[:space:]')
    test "$dimensions" = '00000500000002d0' || { echo "Bad PNG dimensions in $frame" >&2; exit 1; }
done
# The run behind scripts/budget.sh, cut short: it opens, draws, measures and writes.
./build/vigil --tour build/review/tour.txt --frames 200 --width 480 --height 270 --spans
grep -q '^vigil  *work  *80 ' build/review/tour.txt || { sed -n 1,12p build/review/tour.txt; exit 1; }
if ./build/vena --model build/review/nonexistent.glb --snapshot build/review/invalid.png; then
    echo "A missing model should be rejected" >&2
    exit 1
fi
if ./build/relay --level assets/beacon.glb --snapshot build/review/invalid.png; then
    echo "A file that is not a level should be rejected" >&2
    exit 1
fi
if ./build/trail --level build/review/nonexistent.level.json --snapshot build/review/invalid.png; then
    echo "A missing level should be rejected" >&2
    exit 1
fi
if ./build/trail --replay examples/trail/assets/levels/trail/quarry.level.json --snapshot build/review/invalid.png; then
    echo "A file that is not a recording should be rejected" >&2
    exit 1
fi
echo "Desktop captures passed. Inspect the frames in build/review."
