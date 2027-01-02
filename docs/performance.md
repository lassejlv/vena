# Performance

## Look inside a running game

Press **backquote** (the key left of 1) in any Vena window with `debug_keys` on. Nothing is measured until you do. The keys wait while a game asks for [text](input.md#text).

| Key | Does |
|---|---|
| backquote | Show or hide the inspector |
| `[` `]` | Change between frames, object and assets |
| backslash | Start or stop recording a trace, one minute at most |
| backspace | Forget the slowest frame and the counters |

**Frames** shows the last 300 frames as bars, in the colors of their parts, with lines at 16.7 and 33.3 ms. Time spent waiting for the GPU or the screen is gray. Beside them is the slowest frame since the last reset, as a timeline of what ran inside what, without the waiting. On the right are the systems that cost most, and on the left the counters of the open level. The last line on the left is what the inspector itself costs.

**Object** lets go of the pointer. Click something to see its place in the level file, its components, body, meshes, materials, textures and the clips it plays. The game does not see the click.

**Assets** shows what the level and its prefabs need, the largest files and who needs them, what is loaded although nothing in the world shows it, and how all of it compares with the [budget](levels.md#load-a-level-while-the-game-runs), in orange when it is over. Memory on the GPU is worked out from sizes and formats, so a driver may use more.

Vigil keeps the keys to itself. `vigil --debug` opens the inspector there.

The inspector only reads. [Vigil's recorded run](../examples/vigil/src/inspect_tests.blood) ends the same in every bone and every tick with all of it switched on.

## Spans

A span is a named piece of work. The engine has them in every stage, and a game adds its own:

```blood
fn think(mut w: vena.World, mut g: Game, frame: vena.Frame) {
    let span = w.span("game.think")
    defer span.end()
}
app.add_system(.FixedUpdate,think,"think")   // the same name, without writing the span
```

- A dot puts a name inside a group. Keep names the same from frame to frame. The first 127 get a row of their own, the rest count as "other".
- On another thread, copy `w.spans` into the task and call `vena.span_begin(spans,"decode")`. Each thread has its own track. The threads that [load a level](levels.md#load-a-level-while-the-game-runs) show as `load.read`, `load.build` and `load.decode`.
- A failure that skips `end` loses that one span and harms no other.
- Off, a span costs about 1.4 ns. On, about 110 ns.
- Every name shows its **own** time, without the spans inside it. "between spans" is what no span covers.

A game with its own loop calls `World.inspect_frame` once per frame. `World.inspect_levels`, `inspect_systems`, `inspect_entity` and `inspect_assets` return what the view shows, as data.

## Traces

```sh
./build/vigil --demo --review examples/vigil/review/ruin.path --review-trace before.json
./build/vena-inspect rank before.json
./build/vena-inspect compare before.json after.json
```

`make build` builds both programs. The first command plays the game along a [camera path](#review-frames) and records every span. `lab --bench 1000 --trace FILE` does it for physics alone. In a window, backslash writes `vena-trace-1.json` to the folder the game was started in. Open the files in `chrome://tracing` or [ui.perfetto.dev](https://ui.perfetto.dev).

`compare` names what got slower and ends with status 1 if something did:

```text
work                       1.133 to 1.192 ms a frame (+5%), p95 1.580 to 1.736, 0.0 to 0.0 calls
SLOWER  physics.solve              0.453 to 0.558 ms a frame (+23%), p95 0.849 to 1.039, 1.0 to 1.0 calls
```

That is the lab with 13 rounds in the contact solver instead of 10.

- **A performance regression needs both traces**, recorded one after the other on the same machine with nothing else running.
- A system counts as slower when its mean grows by 15 percent and by 0.05 ms, and its quick, usual and slow frames all grew. It also counts when its slowest twentieth grew by half and by 0.5 ms.
- Two traces of the same build differed by up to 23 percent in small systems on a shared cloud machine. Repeat a close result.
- After adding or renaming spans, record both traces again. Otherwise the time only seems to move.
- It warns when the level, GPU, size or number of frames differ, and when nearly everything is slower, which points to the machine.
- Spans add their own cost, so compare a trace with a trace and take absolute times from `--review-timing`.
- SDL 3.4 has no GPU timestamps. Render passes show what the processor needs to record them, not what the GPU needs to draw them.

## Measure a whole game

```sh
./build/vigil --tour tour.txt --spans --trace trace.json     # [--games N] [--minutes N] [--width W] [--height H]
```

The autopilot plays Vigil from the title to the credits without a window, with real loading and saving, as fast as the machine goes. The file has the frame times of every chapter, the own time of every system, what each change of level cost and what was alive after it. `vena.measure_game` does it for your own game. To measure the [frame budget on a real machine](budget.md), run `scripts/budget.sh`.

Three runs of each build in turn with the driver that [draws nothing](#without-a-gpu), on the cloud machine with 4 cores. Medians, in ms of work a frame:

| | Ruin | Cistern | Crown |
|---|---:|---:|---:|
| p50 / p95 / p99 | 0.37 / 0.75 / 1.18 | 0.61 / 1.15 / 2.26 | 0.39 / 0.92 / 1.08 |
| The frame that opens it, before | 8.6 | 12.0 | 7.5 |
| The same with the floor built beside the game | 3.0 | 5.2 | 2.7 |
| Visibility and draw lists | 0.10 | 0.19 | 0.08 |
| Recording the scene pass | 0.09 | 0.05 | 0.03 |
| Particles, trails and marks | 0.03 | 0.06 | 0.02 |
| Sound | 0.03 | 0.04 | 0.03 |
| Interface | 0.03 | 0.01 | 0.07 |
| Sweeps and rays | 0.03 | 0.06 | 0.04 |
| Floor around gates and water that move | 0.01 | 0.06 | 0.00 |

The slowest frames of the Cistern are those in which the water sinks: the floor is cut anew in every tick, 1.8 ms each.

## What runs on other threads

| Work | Where | Why |
|---|---|---|
| Reading, decoding and building a level, and its [navigation mesh](navigation.md#where-the-mesh-comes-from) | `run_game`'s worker, and up to three more for images | With everything on one core, the worst frame of Vigil took 16 to 18 ms, because loading got in the way. With four it took 3 to 5 |
| Saving | A thread of its own | A disk can take any time |
| Systems | One after the other | They [say what they touch](guide.md#schedule). All of Vigil's write the game's own state, so no two could run at once. Without the parts of the engine that they call, they take about 0.1 ms together |
| Islands of bodies in the physics | One thread | Tried on four, with the same result bit for bit. Up to 5,000 moving bodies it was no faster than runs differ, and with 10,000 it saved 8 to 15 percent of 7 ms. Copying the islands cost what the threads won. Vigil moves a handful of bodies |
| Visibility | One thread | 0.08 to 0.19 ms in Vigil, and 0.57 ms with 30,000 objects out of view. Waking threads and putting their lists in order again would cost a large part of that |

A recording ends the same with one thread and with many, which [Vigil's tests](../examples/vigil/src/tools_tests.blood) check across a change of level at 30, 60 and 144 fps.

## What costs most in the recorded runs

Own time of the processor in ms per frame at 60 fps, in the recorded runs at high quality and 480 x 270. Median of five runs on one cloud machine with 4 cores of an AMD EPYC. The Vulkan driver was one that [draws nothing](#without-a-gpu), so these are Vena and SDL alone. A real driver adds its own share to every pass.

| | Vigil | Relay | Trail |
|---|---:|---:|---:|
| Work, mean / p95 | 0.34 / 0.57 | 0.15 / 0.17 | 0.06 / 0.08 |
| Visibility and draw lists | **0.09** | **0.10** | **0.02** |
| Recording the scene pass | **0.07** | 0.00 | 0.00 |
| Particles, trails and marks | 0.03 | 0 | 0 |
| Recording shadow passes | 0.01 | 0.00 | 0.01 |
| Shape sweeps and rays | 0.01 | 0 | 0.00 |
| Placing the hierarchy (`propagate`) | 0.01 | 0.03 | 0.00 |

Bodies that do not move lie in an index, so a query costs the same in a large level. At 10 meters a ray takes about 2 µs among 300 bodies and among 30,000, and a physics step with 16 moving bodies takes 5 to 7 µs. `lab --queries N` measures both. Opening a level builds the index once: 2 ms for 3,000 bodies, 24 ms for 30,000. With 1,000 falling spheres, where everything moves and nobody asks, a tick takes 0.50 ms and the index is about a tenth of it.

Small functions in hot loops need `@inline(always)`. Blood calls them otherwise, and that alone was half of Vigil's frame.

## What the renderer does not do again

- **Places.** `World.propagate` makes a matrix again only when the pose changed or something above it moved. It compares poses, so a game can write them in any way it likes.
- **Objects.** The lists for each pass keep what they know of an object until its place, mesh, material or tint changes.
- **Shadow maps.** Each face of a lamp and each cascade remembers what it was drawn from, and is drawn again only when that differs. A lamp in a room where nobody moves is drawn once. Cascades follow the camera, so they stay only while it stands still or turns. `shadow maps kept` in a timing report counts them.
- **Meshes for depth.** Shadow passes read most meshes out of a few shared buffers, which costs 16 bytes a vertex more on the GPU and makes each of their draws far cheaper. A mesh with more than 16,384 vertices or 65,536 indices, with bones or with a cutout is drawn from its own.

`vena --check-lights` draws a changing world with a renderer that remembers and with a new one for every picture, and fails on the first byte that differs.

## Save on what is small in the picture

Both are off until a game asks, because they change the picture.

```blood
w.assets.set_simpler(tree,[
    vena.SimplerMesh { mesh: tree_rough, below: 0.2 },   // less than a fifth of the picture's height
    vena.SimplerMesh { mesh: tree_card, below: 0.05 },
])
w.detail = vena.Detail { simpler: 1.0, smallest: 0.004 }
```

`simpler` multiplies the sizes, so 2.0 changes to the simpler meshes at half the distance. `smallest` leaves out objects below that size together with their shadows. Simpler meshes can come from a [level file](levels.md#simpler-meshes-for-far-away), a `.glb` with `MSFT_lod`, or the game itself. A mesh that bones carry is never replaced. The change is at once, without a blend, so choose sizes at which it does not show. Reports count both as `simpler` and `tiny` in `Stats`.

Vigil does not use it. It draws 80,000 to 120,000 triangles a frame and 290,000 at most, which is little for a GPU, and each simpler mesh would add a draw.

## Without a GPU

Software Vulkan shares the processor with the game, and its own work is larger than Vena's. To measure Vena alone, use the mock driver of [Vulkan-Tools](https://github.com/KhronosGroup/Vulkan-Tools), which accepts every command and draws nothing. Vigil's whole run then takes 8 seconds instead of 13 minutes.

- Build it with `-DBUILD_ICD=ON`. SDL only takes a driver that reports a conformance version, so let `GetPhysicalDeviceProperties2KHR` in `icd/generated/function_definitions.h` fill `VkPhysicalDeviceDriverProperties.conformanceVersion`.
- Point `VK_DRIVER_FILES` at its JSON file, set `SDL_VIDEO_DRIVER=offscreen` and unset `DISPLAY`.

`prepare.command` is such a case. It takes 0.4 to 0.6 ms with llvmpipe and 0.001 ms with the mock driver. SDL resets the command buffer of an earlier frame there, and Mesa's software driver then frees its commands one by one. The time grows with their number, also when the GPU has been idle, so nothing waits there.

## Reproducing the measurements

Build with the pinned Blood toolchain in release mode. The scripts use optimization level 3. Run GPU commands from a login session with access to the Mac's Metal device. CPU tests and the wave CPU benchmark do not need a display.

```sh
make build
./build/vena --scene wave --count 10000 --bench-cpu --frames 600
./build/vena --scene wave --count 10000 --bench --frames 600
./build/vena --scene wave --count 100000 --samples 1 --bench --frames 180
./build/relay --bench --frames 600
```

## Physics on CPU

```sh
./build/lab --verify
./build/lab --bench 1000
```

The benchmark runs 1,000 awake dynamic spheres bouncing at staggered heights on a plane. Vena reserves contact storage, warms up for 20 ticks, then measures 360 fixed 1/120 s ticks. On the M4, three release runs had p50 values of 0.296, 0.369 and 0.296 ms and p95 values of 0.449, 1.247 and 0.411 ms. Each processed 191,706 contact rows and reported zero Blood heap allocations in the timed loop.

This tests a sparse distribution and ground contacts. Dense stacks, complex geometry, joints and continuous motion can cost more. The lab's replay checks a projectile, a swinging cradle, a powered hinge and a character crossing a checkpoint. Those checks also run without a display.

## Rendering measurements

Observed on an Apple M4 with 24 GB of unified memory. Results vary with display load, thermal state, and resolution. These measurements use the built-in wave scene. The camera sees every cube. Both color and shadow rendering are enabled.

| Scene | Output | Mean GPU time per command buffer | Submission p50 |
|---|---|---:|---:|
| 10,000 animated cubes | 1280 × 720, 4× MSAA | 0.65 ms | 0.43 ms |
| 100,000 animated cubes | 1280 × 720, 1 sample | 3.05 ms | 3.90 ms |

The table reports the median of the first three optimized runs per scene after 30 warmup frames per run. Each scene used one color geometry draw and one shadow draw. Sky, bloom, tone mapping and HUD draws are excluded from that geometry count. The 10,000-cube CPU benchmark measured 0.081 ms of simulation and 0.221 ms of transform propagation and extraction per frame in a separate run, with zero measured Blood heap allocations and zero buffer copies across the timed loop.

In five later 10,000-cube runs, mean GPU times ranged from 3.75 to 4.32 ms and submission p50 ranged from 1.63 to 1.99 ms. The two builds were interleaved again, using the working copy and a clean source extraction. Both saw the slowdown. The cause was not isolated. A repeated CPU test in the clean extraction took 0.126 ms for simulation and 0.337 ms for extraction, still with zero measured allocations and copies. Use the commands above to measure your own workload.

Specializing the rigid opaque pipelines removed joint reads and fragment discard from those draws. In alternating builds the median 10,000-cube GPU time went from 2.49 ms to 0.65 ms. Matching PNGs from the robot, wave and race scenes were byte-identical before and after the change.

## Timing each quality setting

```sh
./build/vigil --demo --review examples/vigil/review/ruin.path --review-timing --review-quality high --review-size 1920x1080
SIZE=1920x1080 ./scripts/review.sh timing
```

The first command plays the game along a [camera path](#review-frames) and writes `timing-high.txt`. The second does it for every game at `low`, `medium` and `high`, and puts the commit on top. Every line is one fact in a fixed order, so `diff` compares two commits. Keep the files of one machine together, because a different GPU, driver or size gives different numbers.

```text
vena-timing 1
scene    examples/vigil/review/ruin.path
gpu      llvmpipe (LLVM 20.1.2, 256 bits)
driver   vulkan, llvmpipe Mesa 25.2.8-0ubuntu0.24.04.5 (LLVM 20.1.2)
size     640 x 360
quality  high: 4x MSAA, 2048 px shadow map
frames   1200, 1/60 s apart, after 30 to warm up
note     NOT A PERFORMANCE RESULT: drawn on the processor, without a GPU
cpu ms   p50 1.868  p95 2.496  p99 2.690
gpu ms   not available: SDL 3.4 has no GPU timestamps
last     885 objects, 59 draws, 72613 triangles, 115 shadow draws
```

- **cpu** is the simulation, the draw lists and the submission of one frame. Waiting for the GPU is left out.
- **gpu** is the time that Metal reports for each command buffer. SDL 3.4's GPU layer has no timestamps, so Windows and Linux say `not available`. SDL's main branch adds them for 3.6 (`SDL_GPUTimestampInfo`). Until then, use the GPU maker's profiler.
- The driver line comes from the driver itself. On a Mac it is the macOS version, which the Metal driver ships with.
- **mean** and **most** count the work of one frame over the path. The counts depend on the scene and the setting and not on the hardware, so they compare settings where there is no GPU to time.
- A path needs at least 100 frames. For p99, take 10 seconds or more.
- The sample above was drawn by Mesa on a processor. It shows the format and says nothing about speed.

## Review frames

A camera path is a text file next to the game that uses it.

```text
vena-path 1
size 480 270
tolerance mean=0.03 patch=0.1
key 20 eye=3.2,3.4,9.5 target=2.65,3.14,8.76 fov=0.98
key 24 eye=1.6,3.3,13.6 target=1.2,3,12.7 fov=0.98
frame 20 lever outline=player
```

| Line | Meaning |
|---|---|
| `key SECONDS eye= target= fov=` | A `vena.ViewKey`. The camera moves in straight lines between keys. Without keys the game's own camera is used |
| `frame SECONDS NAME outline=` | Save this frame, and check the outline of the characters named |
| `size`, `settle` | Pixels, and the frames drawn before each saved one for effects that build up (8) |
| `hud on` | Keep the overlay. It is off so that a changed word does not count as a changed picture |
| `tolerance`, `outline` | What this set has to stay within |

Seconds count simulation from the first tick, which runs at the game's own fixed step. The autopilot or a recording plays the game and the path only looks, so nothing in the simulation changes. The same command works with Metal and Vulkan:

```sh
./build/vigil --demo --review examples/vigil/review/ruin.path --review-out build/frames
./build/vena-review compare examples/vigil/review/ruin.path build/frames          # with the stored references
./build/vena-review compare examples/vigil/review/ruin.path mac-frames linux-frames
./build/vena-review outline examples/vigil/review/ruin.path build/frames
./scripts/review.sh          # all of it for every game, and for Vigil at each quality
./scripts/review.sh update   # store new references after a wanted change
./scripts/review.sh prove    # break frames on purpose and see that the checks notice
```

The capture prints where the camera was as a `key` line. Leave the keys out once to get the game's own views, then copy and change them.

A game takes part with two lines, as in [Vigil](../examples/vigil/src/main.blood): `vena.review_options` before it reads its own arguments, and `vena.review` before its first step.

### Comparing

Both numbers run from 0 to 1 and follow NVIDIA's [FLIP](https://research.nvidia.com/publication/2020-07_flip-difference-evaluator-alternating-images): blur what an eye cannot resolve, then compare color, edges and points. They are not equal to FLIP's own, because an edge may move by less than a pixel here.

- **mean**, over the frame, finds a wrong exposure or color space.
- **patch**, the worst square of a twentieth of the height, finds a missing shadow or object.

| Change | mean | patch |
|---|---:|---:|
| Everything one step of 255 brighter | 0.013–0.019 | 0.03–0.04 |
| Everything two steps brighter | 0.028–0.035 | 0.05–0.06 |
| Five percent brighter | 0.11–0.13 | 0.16–0.20 |
| Everything moved by a fifth of a pixel (`edges`) | 0.001–0.003 | 0.02–0.08 |
| Shadows missing (`shadows`) | 0.02–0.16 | 0.79–0.97 |
| One object missing (`object`) | 0.001–0.010 | 0.16–0.98 |
| Texture moved by a quarter (`texture`) | 0.004 | 0.60 |
| Encoded for the screen twice (`color`) | 0.43–0.56 | 0.66–0.84 |

The defaults are a mean of 0.03 and a patch of 0.16. Set the patch of a new path at about twice what `--review-fault edges` gives. It cannot see a texture that moved by a single pixel or less, or an object only a few pixels wide.

### Outlines

The mask is drawn by the game's renderer with the character white and everything else black, so what stands in front of the character cuts into it. Along its edge the check compares the color just inside with the color just outside. A pixel counts as visible at a distance of 10 in L*a*b*. By default 60 percent of the outline has to be visible, and 15 percent of every side.

## What the timer includes

- `--bench-cpu` runs the application schedule, transform propagation, frustum tests, and draw list construction. Allocation counters come from Blood and exclude graphics-driver allocations.
- `--bench` also uploads any new resources, encodes the render passes, submits work and drains the command queue at the end. Shaders are compiled before warmup. There is no display presentation or audio playback. Each simulation step uses 1/60 s.
- On Metal, GPU time is the mean of `GPUEndTime - GPUStartTime` from completed Metal command buffers. Work can overlap across the three in-flight slots. Measure throughput separately from GPU duration. The SDL backend reports CPU submission and total throughput only, because SDL 3.4's GPU layer has no timestamps.
- Submission p50 and p95 include queue backpressure. Offscreen throughput divides completed frames by total wall time. Neither number is a promise of displayed fps.
- Tab in a live window shows frame rate, visible instances and color geometry draws. Metal includes command time. The window uses the display's backing scale and vsync by default.

## Checks

```sh
make test
blood test --release --asan
make smoke
./scripts/review.sh
```

The smoke test renders real GPU frames. On a Mac it enables Metal API validation. It loads Relay's two levels 100 times through one renderer and checks that live GPU handles repeat exactly. It compares two animated poses, checks the winning state of the automated race and confirms that a missing GLB fails. Examine the images in `build/review/` after any visual change.
