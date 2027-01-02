# Vena engine roadmap

**Goal** — A small team can build, debug, package, and ship a polished 3D game on macOS, Windows, and Linux using Blood. A game built outside this repository is the final test.

This is a proposed sequence. Each phase ends with something playable and a test that can fail. The order follows dependencies. There are no calendar promises.

## What works today

Vena is an early, code-first engine. The Blood workspace includes a reusable library, a generated game template, an interactive physics lab, a model viewer, Relay, a hover racer with a complete win and loss loop, Trail, a third-person traversal course, and Vigil, a short game with a title, three chapters, a last encounter and an ending.

| Area | Working baseline | Current constraint |
|---|---|---|
| Runtime | Generational entities, dense component stores, typed game resources, plugins, queued changes and fixed ticks. Levels, navigation meshes and saves are worked out on other threads | Systems execute serially, and say what they touch. Custom stores need explicit cleanup |
| Physics | Rigid bodies, mesh and compound colliders, multi-point contacts, joints, motors, sensors, sleeping, sweeps, contact traces and a walking character | Finite iteration budgets. One thread, which is enough for some thousand moving bodies. Walkers do not push crates or each other |
| Characters | Blended clips with layers, root motion, markers and bone sockets, foot placement and aiming, melee and bolts, sight and hearing, and navigation around gates that move | Two worked-out opponents. Cloth is baked into the clips. No jumps or drops in navigation |
| Graphics | Metal on macOS, SDL3 GPU with Vulkan on Windows and Linux, from one set of passes and shaders. Material maps, many lamps, shadow cascades and lamp shadows, reflections, an adapting eye, smoothing over frames, particles, trails, marks and three quality settings | Checked on a hosted Mac with a virtual GPU, not on one that someone owns since Phase 3. One camera and one sun, no spotlights, no traced reflections |
| Sound and text | One mixer in Blood on every system, with places, walls, buses, ducking, priorities and streaming. Open fonts at any size, with right-to-left scripts | No reverb. No Chinese, Japanese, Korean, Thai or Indic scripts |
| Content | Level files with live reload and saving, a level editor, simpler meshes for far away, memory budgets, binary glTF meshes, skeletons, textures, animation clips and a Blender source asset | The loader implements a glTF subset. Textures that a game makes itself are never released |
| Tools | An inspector in every game, traces and their comparison, a run of the whole game that measures every frame, and the editor with play in the same window | No GPU times on Windows and Linux. Nobody but its makers has used the editor |
| Player experience | Keyboard, mouse and controllers through rebindable actions, a follow camera, mouse capture, input replays, a menu with settings, subtitles and sound captions, saves that survive a crash and a damaged file, a playable race, a traversal course and a whole short game | No physical controller tested. No rumble. Nobody new has played the game yet |
| Distribution | Versioned packages of Vigil for three systems from one command, tried by CI without developer tools, with crash reports that the player decides about, and upgrades in both directions. Games in repositories of their own, and a list of public names with what each promises | Nothing is signed or published. No licence. No physical Windows or Linux computer, and no Mac since Phase 3 |

## Start here — A level that survives an edit

**First milestone** — Open a saved level, play it, move a platform in the level data, and play again without recompiling. A model change must preserve gameplay references.

**Status** — Built, and verified on Linux and on an M4 Mac. The starter and both Relay courses are [level files](docs/levels.md) that reload while you play. The milestone stays open until the same check passes on a physical Windows PC.

Before this, Relay's course, spawn rules, and visuals lived in separate functions, and the starter assembled its geometry and rules in Blood. The traversal station still does. Stable authored levels would let designers iterate without editing systems and give physics, rendering, audio and tooling the same test case.

**First three actions**

1. Define a versioned `Scene` document in `vena/src/scene/`. Give authored objects stable IDs, local transforms, optional parents, mesh or prefab references and collider settings. Keep runtime entity slots out of the file.
2. Build a two-pass loader that validates asset references and hierarchy before spawning. Add deterministic save/load, schema migration and failure tests that leave the running world untouched.
3. Rebuild the starter level from a scene file. Include a moving platform, a ramp, a trigger, a door with a motorized hinge, a spawn point and a checkpoint. Preserve a small code-only example.

**Acceptance** — A contributor can change the level, reload it and finish it on all three desktop targets. Two load/save cycles preserve IDs, poses and links. Bad files report the object and field, and a failed reload leaves the previous level playable.

## Delivery sequence

### 1 · Author and reload a level

**Outcome** — A content pipeline shared by gameplay and tools. It came first because both games embedded level construction in source. It builds on the existing ECS, asset store and physics API.

- [x] Ship the versioned scene loader and the starter level above.
- [x] Resolve asset paths from the game root or package, keep GPU resources shared, and unload assets when a level closes. Verified with Vulkan and Metal.
- [x] Add change detection and staged prefab, texture and scene reload. Preserve live state for unchanged entities. Verified in windows on Linux, on a Mac and under Wine.

**Exit test** — Meet the first milestone and cycle between two levels 100 times. Live GPU buffers, texture counts and resident memory must plateau. Run the same scene fixtures from a clean distribution folder.

**Exit test status** — Passed on Linux x64 with Mesa's software Vulkan, from source and from a clean, offline, read-only package. On an M4 Mac, 100 level loads through Metal hold steady and the packaged apps reload edits. Still to run: Windows and Linux on physical GPUs.

### 2 · Make movement and camera control feel good

**Outcome** — A third-person traversal course with tight input, reliable grounding and a readable camera. This needs the repeatable level fixtures from phase 1. The racer alone cannot test stairs, ceilings, or moving contact surfaces.

- [ ] Add named actions with keyboard, mouse and controller bindings, dead zones, remapping, focus handling and buffered edges. Built, and verified on Linux with keyboard, mouse and a virtual controller, and on a Mac with keyboard and mouse. Waits on a physical one.
- [x] Build a reference character motor with acceleration, braking, jump buffering, coyote time, moving-platform support, slope transitions and configurable step clearance.
- [x] Add collision-aware follow cameras, camera-relative movement, lock-on, adjustable FOV, aim sensitivity and reduced camera shake.
- [x] Harden collision handling for steep ramps, seams, fast movers, constrained stacks and crowded scenes. Record inputs and contact traces for failures. Known limits are in the [physics guide](docs/physics.md).

**Exit test** — Replay a recorded route at 30, 60 and 144 render fps with a fixed simulation tick. The player reaches the same checkpoints, stays out of walls, clears valid stairs and cannot step through a low ceiling. Repeat with a controller on physical hardware.

**Exit test status** — The replay part passes on Linux x64 and on an M4 Mac. Trail's [recorded run](examples/trail/src/route_tests.blood) gives the same poses and checkpoints at 30, 60 and 144 fps and at uneven frame times, and the same bits on both systems. On the Mac, Trail also plays from start to finish in its Metal window at 144 Hz. Still to run: a physical controller and a physical Windows PC. Nobody has judged the feel by hand yet.

### 3 · Build an expressive playable character

**Outcome** — A small combat or exploration encounter that rewards movement and timing. It depends on phase 2 for predictable controls and on phase 1 for reusable encounters.

- [x] Add animation states, transition curves, additive layers, root motion, events, bone attachments and two-foot IK. Test with a rig more complex than Beacon.
- [x] Support authored hitboxes, hurtboxes, invulnerability windows, damage events, cooldowns and reusable interaction prompts.
- [x] Add a navigation mesh import path, path requests, local avoidance, perception queries and a minimal example opponent.
- [x] Keep gameplay authority in fixed ticks. Expose visual interpolation and event markers separately.

**Exit test** — Walk, run, stop, jump, aim and interact in one scene. An opponent routes around a changing obstacle. Animation transitions do not duplicate damage events, and resuming a checkpoint restores the encounter.

**Exit test status** — Passed on Linux x64, in [Vigil](examples/vigil/src). The guard walks round to the other gate when one closes in a chase. No swing or bolt hurts twice while its clips are cut off, restarted and blended at random. Checkpoints taken in the middle of a swing, with a bolt in the air and with a gate moving each play on the same twice. The [recorded run](examples/vigil/src/route_tests.blood) gives the same bones in every tick at 30, 60 and 144 fps and at uneven frame times. Still to run: a Mac, a physical Windows PC and a physical controller. No person has judged the feel, and nobody has heard the sounds.

### 4 · Give artists control over the final frame and sound

**Outcome** — One indoor and one outdoor area with a consistent look and clear feedback. The encounter in phase 3 supplies real camera movement, effects and audio loads for comparison.

Games on macOS can already [bring their own renderer](docs/rendering.md#bring-your-own-renderer), with shaped text and a low-latency mixer. The items below are for the built-in renderer on all three systems. Each is built and verified on Linux with software Vulkan, and stays open until it has run on a Mac.

- [ ] Add tangent-space normal maps, metallic and roughness textures, emissive maps, decals, transparent sorting, particles and trails. Built. See [rendering](docs/rendering.md#maps) and [effects](docs/effects.md).
- [ ] Introduce light culling, image-based lighting, cascaded directional shadows, local shadows and exposure controls. Add temporal anti-aliasing only with motion-vector and ghosting tests. Built, with `vena --check-lights` and `vena --check-picture` to measure them on any GPU.
- [ ] Add spatial sources, listener transforms, audio buses, voice priority, streaming, ducking, occlusion and independent volume settings. Built, but never heard through a real sound device. See [sound](docs/sound.md).
- [ ] Expand the HUD to scalable glyphs, Unicode shaping, safe areas, input prompts, navigation and subtitles. Test legibility at small resolutions. Built and measured from 640 x 360 up. See [text](docs/text.md) and [interface](docs/interface.md).

**Exit test** — Review the same camera path on Metal and Vulkan with image-difference tolerances. Bright effects preserve silhouettes, dialogue stays audible, and a player can finish with audio disabled. Record p50, p95 and p99 CPU and GPU timings at declared quality settings.

**Exit test status** — The Linux half passes, in [Vigil](examples/vigil/PLAN.md), with software Vulkan. Its camera path has 21 stored frames for each quality setting, and both fighters keep their outlines in all 18 checks at each. The guard's lines are 12 to 16 dB louder than the fight in the final mix. A script finished the game in a window with the sound off, warned only by the subtitles it read from the screen. The processor needs 2.6, 3.0 and 3.4 ms a frame at the median for low, medium and high, on one cloud machine. Still to run on a Mac: the same path on Metal with `make review`, GPU times, and the sound. SDL 3.4 has no GPU timestamps, so Vulkan has no GPU times. No person has played it or heard it yet.

### 5 · Make a complete, replayable game

**Outcome** — A short original game with an introduction, a goal, a changing challenge, a final encounter and a satisfying ending. This is the first integrated test of the preceding systems.

- [x] Build a title screen, pause menu, settings, checkpoints, persistent progress, failure recovery and end credits. Add an atomic save format with migration and backup recovery.
- [x] Add a second level, asynchronous loading and a transition that preserves the player and inventory. Keep loading work off the frame-critical path.
- [ ] Run external playtests. Track first-session completion, missed cues, difficulty spikes and time to retry. Fix recurring confusion before adding more content. The [kit](docs/playtest.md) is ready, the players are not.

**Exit test** — A new player can start, understand the controls, finish, quit and resume without a developer present. Interrupted saves and corrupt asset references recover gracefully. An automated replay covers both success and failure.

**Status** — Vigil is built from the title to the credits, and everything but the first sentence of the test passes on software Vulkan. That one needs new players.

### 6 · Build the tools and performance budget around real bottlenecks

**Outcome** — A small team can iterate on a real game without hand-editing every file. Profile the phase 5 game before choosing scheduler, streaming and editor work.

- [x] Build an in-game [inspector](docs/performance.md#look-inside-a-running-game) around the existing physics overlay and picking rays. Add component editing, profiling spans and an asset dependency view. Components are edited in the editor, and the inspector only reads.
- [x] Add scene manipulation, snapping, undo/redo and play-in-editor using the phase 1 file format. Keep a working command-line workflow. See the [editor](docs/editor.md).
- [x] Declare system read/write access before introducing parallel scheduling. Parallelize independent animation jobs, visibility batches and physics islands behind deterministic replay tests. Loading, decoding and navigation meshes run beside the game. Islands were tried on four threads and did not pay, and animation takes 0.01 ms. [Numbers](docs/performance.md#what-runs-on-other-threads).
- [x] Add LOD, instance grouping, texture residency and streaming budgets. Track frame time, transient allocations, active contacts, asset memory and expensive systems per scene.

**Exit test** — On agreed baseline devices, target p95 frame time below 16.67 ms at 1080p for the shipped game and p99 below 33.3 ms after warmup. These are proposed budgets. Test 30 minutes of play and level changes for leaks and stalls. Require a trace for each performance regression.

**Status** — Everything but the first sentence passes on Linux x64. For half an hour the autopilot went round and round the game, and buffers, textures, entities and memory stayed flat. The frame budget waits for a real graphics card: [one script](docs/budget.md) measures it.

### 7 · Ship a desktop release and maintain it

**Outcome** — A versioned engine and game that another developer can build and players can install. This depends on the integrated game and tools, but desktop build checks run from phase 1.

- [ ] Add native CI runners and repeatable packaging, including signing and notarization for macOS, signing for Windows, Linux dependency checks and third-party notices. All but the signing is done. Its [steps](docs/release.md#signing) wait for certificates.
- [ ] Publish a compatibility matrix for OS, GPU, Vulkan driver and input devices. Test integrated and discrete GPUs, high DPI, resizing, display changes, sleep, audio device loss and clean uninstall. The [table](docs/compatibility.md) is there. Real GPUs, controllers, high DPI and real sleep are untested.
- [x] Define [public API stability](docs/api.md), content migration, [crash reports](docs/release.md#crash-reports) with player consent and a [rollback process](docs/release.md#take-a-release-back). Verify upgrades from the previous release.
- [x] Document how an [independent game](docs/start.md) consumes Vena without copying the repository's examples.

**Exit test** — Build from a clean checkout, install on each physical target without developer tools, verify offline play and save upgrades, then release a patch that preserves the original save.

**Status** — Vigil's packages build from a clean checkout and run without developer tools and network on hosted machines. A save from the version before opens in the new one, and the other way round. A game made outside this repository builds, passes its tests and starts from its package on all three systems. The exit test stays open: nobody has installed it on a physical computer of each kind, and nothing has been released. What is missing needs a person: the [certificates](docs/release.md#what-to-get), a [licence](docs/release.md#the-licence), and real machines.

## Priorities outside the phases

| Priority | Candidate | Reason |
|---|---|---|
| Now | Physical Windows and Linux test runs, deterministic physics fixtures, shader layout checks | A compatibility layer and a software GPU cannot establish hardware performance |
| Next | Convex decomposition, per-part sensor filtering, faster world queries, animation retargeting | Prioritize the first feature that blocks an authored level or character |
| Later | Multiplayer prediction and rollback, large-world streaming, vehicles and ragdolls | Each needs a specific game and workload before its cost is justified |
| Later | Browser, iOS and Android hosts | Native desktop is the chosen first target. Reuse Blood gameplay and add platform-specific controls, packaging and rendering budgets when desktop play is stable |

## Engineering decisions and risks

- Keep physics in pure Blood. Restrict platform calls to the desktop host and renderer. A headless replay must run without a window or audio device.
- Pin Blood in `workspace.blood`. Run the migration and replay suites before a compiler update. Do not promise bitwise determinism across architectures without a replay comparison.
- Maintain reference scenes for depth, skinning, masks, shadows, HDR and the HUD. Distinguish frame presentation, CPU simulation and asynchronous GPU timing.
- Keep stable asset and save IDs independent of ECS generations. Validate data before replacing a live scene.
- Decide the minimum supported Windows and Linux GPUs and choose a second controller test device before committing quality tiers. Decide whether networking is a launch requirement before freezing save and replay protocols.

## Evidence reviewed

- `workspace.blood`, `package.lock`, `Makefile` and `scripts/` define the build, examples and validation entry points.
- `vena/src/app.blood`, `vena/src/ecs.blood`, `vena/src/commands.blood` and `vena/src/world.blood` establish scheduling, resource lifetime and hierarchy.
- `vena/src/physics.blood`, `vena/src/physics/` and `vena/src/ray.blood` contain the solver, collision queries, controller and their tests.
- `vena/src/desktop.blood`, `vena/src/renderer.blood`, `vena/src/vulkan/`, `vena/src/render_plan.blood` and `vena/src/uniforms.blood` show the platform split, draw paths and light limits.
- `vena/src/glb.blood`, `vena/src/animation.blood`, `vena/src/audio.blood` and `vena/src/hud.blood` show current content and presentation features.
- `vena/src/scene/` holds the level format, reload, file watching and their tests.
- `games/starter/src/`, `examples/relay/src/level_tests.blood`, `examples/relay/src/race_tests.blood`, `examples/trail/src/route_tests.blood`, `examples/vigil/src/vigil_tests.blood` and `src/gallery_tests.blood` provide gameplay and asset regression cases.

- `examples/lab/src`, `docs/physics.md` and `docs/desktop.md` show the verified physics stations and the native test environments.
- `make test` and `blood test --asan --release --offline` pass 699 tests on Linux x64, and the tests pass on hosted macOS and Windows machines as well. On software Vulkan the autopilot played Vigil from the title to the credits through real loads and saves, and came back after quitting at every lantern. On an M4 Mac the 551 tests of Phase 4 passed, and no game has been started there since Phase 3. `Lab --verify` and the recorded runs of Trail and Vigil pass in the Windows binary under Wine and in the Linux binary inside Debian. The windowed checks of Phase 1, custom rendering and Phase 2 pass on an M4 Mac. Hardware-specific validation remains open.
