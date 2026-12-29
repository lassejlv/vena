#!/bin/sh
# Requires the live Metal device on an Apple silicon Mac. No windows or audio.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build/review
export MTL_DEBUG_LAYER=1
./build/vena --time 0 --snapshot build/review/beacon-rest.png
./build/vena --time 1.94 --snapshot build/review/beacon-wave.png
./build/vena --scene wave --count 10000 --time 2 --snapshot build/review/instances.png
./build/vena --scene cube --no-shadows --no-bloom --samples 1 --snapshot build/review/materials.png
./build/relay --snapshot build/review/ready.png
./build/relay --demo --time 9.5 --snapshot build/review/race.png
./build/relay --demo --time 45 --snapshot build/review/finish.png > build/review/result.txt
grep -F 'Phase.Won / 24 gates' build/review/result.txt
if cmp -s build/review/beacon-rest.png build/review/beacon-wave.png; then
    echo "Expected the animation to change the rendered pose" >&2
    exit 1
fi
for frame in build/review/*.png; do
    test -s "$frame"
    sips -g pixelWidth -g pixelHeight "$frame" | grep -q 'pixelWidth: 1280'
done
if ./build/vena --model build/review/nonexistent.glb --snapshot build/review/invalid.png; then
    echo "A missing model should be rejected" >&2
    exit 1
fi
echo "Metal captures passed. Inspect the frames in build/review."
