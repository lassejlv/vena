# Warden, Sentry and Keeper

Three original characters, built from Python by Blender. Nothing here is downloaded.

```sh
assets/rigs/build.sh           # all three, about 45 seconds
assets/rigs/build.sh warden    # one
```

The script fetches Blender 4.5.18 LTS for Linux x64 and checks its SHA-256 (`1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad`). Set `BLENDER` to use a copy you have. The same sources give the same GLB, byte for byte. The `.blend` files are there to look at. Edits to them are lost at the next build.

| File | Holds |
|---|---|
| `warden.py`, `sentry.py`, `keeper.py` | Bones, mesh, colors and clips of one character |
| `motion.py` | Leg and arm reach, the walk cycle, loose cloth |
| `shapes.py` | Mesh parts and baked contact shading |
| `build.py`, `trim.py` | Blender file, GLB export and repacking |

## Numbers for the game

Metres and seconds, 60 ticks a second. Positions are in the model's own space: x right, y up, -z forward. No clip moves the root.

| | Warden | Sentry |
|---|---|---|
| Height without the weapon | 1.78 | 1.70 |
| `walk` pace | 1.5 m/s | 1.1 m/s |
| `run` pace | 5.0 m/s | 3.4 m/s |
| Footfalls, left / right | 0 / half of the loop | 0 / half of the loop |
| `swing` wind-up, hit window, recovery in ticks | 21, 8, 31 | 53, 5, 56 |
| `swing` hit window | 0.350 to 0.467 | 0.883 to 0.950 |
| `swing` strongest moment | 0.400, straight ahead, 1.46 out, 1.06 up | 0.950, on the ground, 1.13 out |
| `cast` release | 0.283 (tick 17) | 0.650 (tick 39) |
| `interact` grip, pull, let go | 0.50, 0.60 to 0.86, 1.00 | 0.72, 0.84 to 1.18, 1.34 |
| `interact` hand at the grip | (-0.13, 1.18, -0.57) | (-0.19, 1.17, -0.66) |
| `land` deepest | 0.09 | 0.11 |
| `defeat` at rest | 2.0 | 2.3 |

| Clip | Warden | Sentry | |
|---|---:|---:|---|
| `idle` | 4.00 | 5.00 | loop |
| `walk` | 0.933 | 1.10 | loop |
| `run` | 0.60 | 0.633 | loop |
| `stop` | 0.55 | 0.75 | ends in `idle` |
| `jump` | 0.40 | 0.40 | leaves the ground at 0, ends in `fall` |
| `fall` | 0.80 | 0.80 | loop |
| `land` | 0.50 | 0.70 | touches down at 0, ends in `idle` |
| `swing` | 1.00 | 1.90 | `idle` to `idle` |
| `aim` | 3.00 | 4.00 | loop, weapon points forward |
| `cast` | 0.80 | 1.40 | `aim` to `aim` |
| `interact` | 1.45 | 1.90 | left hand, `idle` to `idle` |
| `hurt` | 0.55 | 0.60 | hit from the front, `idle` to `idle` |
| `defeat` | 2.20 | 2.60 | hold the last frame |

Sentry has three more, made for Vigil:

| Clip | Seconds | |
|---|---:|---|
| `sweep` | 2.25 | Flat, right to left. Out to the side by 0.42, hits from 0.80 to 0.95, bent over the maul until 1.67. 48, 9 and 78 ticks |
| `lunge` | 2.433 | Overhead with a leap. Up by 0.60, off the ground at 0.88, down at 1.205, stuck until 1.70. 53, 21 and 72 ticks. The game moves the body |
| `ward` | 2.00 | Loop. The maul across the chest, for the upper body over any walk |

Extra nodes on both: `neck`, `toe`, `shoulder`, `fingers`, `tips` and `thumb`. The front and hip panels of Warden's robe hang from the leg bones, so they follow a leg that foot placement corrects.

## Keeper

The opponent at the end of Vigil, 2.7 m tall without its pole. Same bone names and the same 13 clips. Its `swing` is the blow that comes straight down. It has no root motion either, and the clips of its attacks are as long as the attacks in `keeper.blood`. 47 bones, 21,364 triangles, 3.26 MB.

| | |
|---|---|
| `walk` and `run` pace | 1.5 and 2.9 m/s |
| Footfalls, left / right | 0 / half of the loop |
| Pole from grip to bell | 1.75 m. The bell hangs 0.32 m below it and is 0.53 m wide |
| Middle of the bell, from the middle of the body | 2.7 m out in `swing`, 2.5 m in `toll` at a height of 0.65 to 1.4 m, 0.7 m in `ring` |

| Clip | Seconds | Warning, blow and recovery in ticks | |
|---|---:|---:|---|
| `swing` | 2.717 | 60, 7, 96 | Straight up and behind its head, then down. It pulls twice at the stuck bell |
| `toll` | 2.30 | 60, 12, 66 | Flat, right to left. Far out to its right first, the cage turned away |
| `ring` | 2.083 | 78, 5, 42 | The pole turned over, the bell low, both hands high. On its toes, then into the floor |
| `gale` | 6.30 | 174, 54, 150 | Arms wide, leaning further and further back, then all of it out. Hangs on its pole |
| `listen` | 4.00 | loop | Head aslant, a hand at its ear, the bell held out low. For the upper body over any walk |
| `pinned` | 1.60 | loop | Something heavy on its back |
| `change` | 2.60 | | Folds over the cage, then stands up to its full height |
| `defeat` | 2.80 | | Puts the pole down and kneels. Ends in `give` |
| `give` | 4.00 | loop | On its knees with both hands out |

More nodes: `shutter.L` and `shutter.R` are the doors of the cage. They are shut in every clip, and the game turns them about their own y axis, up to 2.05 radians. `coat_*` and `tail_*` are the eight tails of its coat.

A pose may hold `laid`, which puts the weapon down somewhere instead of in the right hand.
