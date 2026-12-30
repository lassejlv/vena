# Warden and Sentry

Two original characters, built from Python by Blender. Nothing here is downloaded.

```sh
assets/rigs/build.sh           # both, about 25 seconds
assets/rigs/build.sh warden    # one
```

The script fetches Blender 4.5.18 LTS for Linux x64 and checks its SHA-256 (`1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad`). Set `BLENDER` to use a copy you have. The same sources give the same GLB, byte for byte. The `.blend` files are there to look at. Edits to them are lost at the next build.

| File | Holds |
|---|---|
| `warden.py`, `sentry.py` | Bones, mesh, colors and the 13 clips of one character |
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

Extra nodes on both: `neck`, `toe`, `shoulder`, `fingers`, `tips` and `thumb`. The front and hip panels of Warden's robe hang from the leg bones, so they follow a leg that foot placement corrects.
