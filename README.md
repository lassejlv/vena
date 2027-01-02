# Vena

Vena is a code-first 3D game engine in **Blood 0.0.26**. It runs natively on macOS, Windows, and Linux. It includes a typed ECS, a pure Blood rigid-body solver, a walking character with a follow camera, blended animation with foot placement, melee and ranged combat, navigation, controller support, input replays, levels that load and saves that are written beside the game, a renderer with shadows, reflections and particles, a sound mixer with places and buses, a settings menu with subtitles, two GPU backends, three playable games, one of them with a beginning and an end, and a starter you can turn into your own game.

[Make a game](docs/start.md) · [Roadmap](ROADMAP.md) · [Desktop setup](docs/desktop.md) · [Release](docs/release.md) · [Compatibility](docs/compatibility.md) · [Game programming](docs/guide.md) · [Public names](docs/api.md) · [Levels](docs/levels.md) · [Saving](docs/saving.md) · [Input](docs/input.md) · [Characters](docs/character.md) · [Cameras](docs/camera.md) · [Animation](docs/animation.md) · [Limbs](docs/limbs.md) · [Combat](docs/combat.md) · [Navigation](docs/navigation.md) · [Physics](docs/physics.md) · [Replays](docs/replay.md) · [Rendering](docs/rendering.md) · [Effects](docs/effects.md) · [Sound](docs/sound.md) · [Text](docs/text.md) · [Interface](docs/interface.md) · [Benchmarks and review](docs/performance.md)

![A fast sphere knocks crates out of a wall in Vena Lab](docs/impact.png)

## Try the physics lab

For a prebuilt package, open **Vena Lab** on the Mac or **Lab** on Windows and Linux. Keep the executable beside the bundled library and assets. For source builds, follow [desktop setup](docs/desktop.md) and run from the workspace root.

```sh
blood run lab.main --release
```

| Key | Station | Interaction |
|---|---|---|
| 1 | Impact | Click to fire into a stack of 48 crates |
| 2 | Cradle | Press Space to start another swing |
| 3 | Rotor | Press Space to reverse the hinge motor |
| 4 | Traverse | Move with WASD, jump with Space, and reach the ring |

Shift-drag a body, right-drag to orbit, and scroll to zoom. **B** shows colliders, contacts and joint anchors. **P** pauses, **N** advances one fixed tick, and **R** resets. Tab toggles timing. Escape quits.

The solver supports rotating boxes, spheres, capsules, half-spaces, compounds and static triangle meshes. It handles contact manifolds, friction, angular impulses, joints, motors, sensors, sleeping islands, continuous sweeps and character movement. [Physics guide and limits](docs/physics.md)

## Make a game

**In a folder of its own**, with Vena as a dependency. [Make a game](docs/start.md) goes from an empty computer to a package for players.

```sh
./scripts/new-game.sh orbit ~/orbit      # .\scripts\new-game.ps1 -Name orbit -To C:\games\orbit
```

**Inside this workspace**, to change the engine along with the game. On macOS or Linux, start from the working starter.

```sh
./scripts/new-game.sh orbit
blood run game_orbit.main --release
```

On Windows, run the following in a configured Developer PowerShell.

```powershell
.\scripts\new-game.ps1 -Name orbit
blood run game_orbit.main --release
```

Open `games/orbit/assets/levels/orbit/yard.level.json` while the game runs and move something. It reloads when you save. The rules are in `games/orbit/src/main.blood`, where `drive` handles the controls and `touch` handles coins, the switch, the checkpoint and the goal. The generator runs the new game's tests. [How levels work](docs/levels.md) The [starter](games/starter/src/main.blood) shows how the pieces fit together. The smaller [Spin example](examples/spin/src/spin.blood) is a useful first read.

## Play Relay

![Relay racing through Solar Pass](docs/relay.png)

```sh
blood run relay.main --release
```

Collect at least 16 of 24 cyan gates, avoid red barriers and reach the finish with your hull intact. Gates refill boost. Three hits end the run.

Space starts and boosts. A and D steer. S brakes. Arrow keys also work. P pauses, R restarts, M mutes and Escape quits.

Both courses are [level files](examples/relay/assets/levels/relay). L switches between them and H shows the level keys. Edit one during a race and the race carries on.

## Play Trail

![The hiker on Trail's ramp, with the lintel ahead](docs/trail.png)

```sh
blood run trail.main --release
```

Follow the white and red marks from the trailhead to the flag, over stairs, gaps, a ferry and a lift. A fall takes you back to the last checkpoint.

| Action | Keyboard and mouse | Controller |
|---|---|---|
| Run | WASD | Left stick |
| Jump, higher if held | Space | A or Cross |
| Look | Move the mouse, or left and right arrow | Right stick |
| Start again | R | Y or Triangle |
| Change the controls | C | Menu |

Escape quits. In the controls screen, Mouse look can be set to dragging with a button held. Your controls are saved when you close the game. The course is a [level file](examples/trail/assets/levels/trail) that you can edit while you play. No physical controller has been tested yet.

## Play Vigil

![The guard swings its maul out to the side and says "Get back!"](docs/vigil.png)

```sh
blood run vigil.main --release
blood run vigil.main --release -- --pilot   # the autopilot plays, you watch
```

A short game with a beginning and an end. The fires that kept the dark away have gone out, and you climb to light them again: out of the **Ruin**, through the flooded **Cistern**, up to the **Crown**, where someone keeps the great beacon dark. It is built for about 15 minutes the first time.

Your place is kept at every lantern, so you can quit and continue later. The title shows the version. If the game ever closes by itself, the next start offers a report, a file on your computer that is never sent.

`./scripts/release.sh` makes the packages for players. [How to release it](docs/release.md), take it back, and fix it without losing a save.

| Action | Keyboard and mouse | Controller |
|---|---|---|
| Run, or walk quietly | WASD, hold Shift to walk | Left stick, half way to walk |
| Look | Move the mouse, or left and right arrow | Right stick |
| Jump | Space | A or Cross |
| Swing the staff | Left click | Right trigger |
| Aim, then cast | Hold right click, then left click | Hold left trigger, then right trigger |
| Use a lamp, a lever or a fire | E | X or Square |
| Pause, settings, controls, save and quit | Escape | Menu |
| Back to the last lantern | R, which asks first | View |

The guards stop hits from the front while they hunt. Wait for the blow and strike after it. When one says "Get back!", step back. When it says "Step aside!", step aside. In the Cistern it is better not to be seen at all. Everything that is said, and every sound that matters, is also on the screen.

Want to see how somebody new gets on? There is a [playtest kit](docs/playtest.md). How the game is built is in its [plan](examples/vigil/PLAN.md). To change its levels, open the [editor](docs/editor.md#vigil) with `-- --edit`. `-- --debug` shows the [inspector](docs/performance.md#look-inside-a-running-game), and where every millisecond goes.

## Explore the renderer

![Beacon, the animated Blender test model running in Vena](docs/beacon.png)

```sh
blood run gallery.main --release
blood run gallery.main --release -- --model assets/beacon.glb --clip 0
blood run gallery.main --release -- --scene wave --count 10000
blood run gallery.main --release -- --scene cube
```

Drag to orbit, right-drag to pan and scroll to zoom. R resets the camera. Space pauses motion, L toggles shadows, F toggles wireframe and Tab toggles statistics.

The [Blender scene](assets/Beacon.blend) and [runtime GLB](assets/beacon.glb) are included. Blender is optional. macOS uses native Metal. Windows and Linux use SDL3 GPU with Vulkan and embedded SPIR-V. PNG textures and PCM WAV sound are shared across desktop targets.

## Build and test

| Command | Result |
|---|---|
| `make test` | Check and lint all supplied packages and run uncached release tests |
| `make build` | Build the viewer, Relay, Trail, Vigil, the lab, the [level editor](docs/editor.md) and the tool that compares [traces](docs/performance.md#traces) |
| `make apps` | Package macOS apps or Linux executables |
| `make smoke` | Capture 28 frames, play the recorded runs of Trail and Vigil, measure lights and motion against known answers, verify the game and physics runs and cycle levels 100 times |
| `make review` | Draw the camera paths of four programs, Vigil's Ruin at each quality, and Vigil's screens, and compare them with the stored frames |
| `make shaders` | Check every shader for Vulkan and Metal. `make test` does it too where the [shader tools](docs/rendering.md#shaders) are installed |
| `./scripts/budget.sh` | Play the whole of Vigil on this machine and say whether it keeps its [frame budget](docs/budget.md) |
| `make bench` | Measure CPU physics, render extraction and offscreen graphics |
| `blood run lab.main --release -- --verify` | Exercise four physics scenes without a GPU or a window |
| `blood run lab.main --release -- --bench 1000` | Profile 1,000 awake dynamic bodies |

On Windows, use [scripts/windows.ps1](scripts/windows.ps1). The [desktop guide](docs/desktop.md) covers native and cross-build commands, driver requirements, packaging, and validation status.

## Project map

| Path | Purpose |
|---|---|
| [vena/src](vena/src) | Engine, ECS, asset loading, renderer and runtime |
| [vena/src/physics](vena/src/physics) | Geometry, collision detection, constraint solver, controller and tests |
| [vena/src/scene](vena/src/scene) | Level files, live reload, saving and the level panel |
| [vena/src/vulkan](vena/src/vulkan) | SDL3 GPU host, input and generated shaders |
| [vena/src/frame](vena/src/frame) | The passes of a frame, written once for Metal and Vulkan |
| [vena/shaders](vena/shaders) | GLSL, the source of the shaders for Vulkan and Metal |
| [tools/review](tools/review) | Compares captured frames and checks outlines |
| [tools/editor](tools/editor) | The level editor as a program of its own |
| [tools/inspect](tools/inspect) | Ranks the systems of a trace and compares two |
| [tools/formats](tools/formats) | Levels, recordings, controls, settings and saves of earlier versions, which every build has to open |
| [src](src) | Model viewer, material demo and instancing benchmark |
| [examples/lab](examples/lab) | Interactive physics stations and headless replays |
| [examples/relay](examples/relay) | Complete arcade hover racer |
| [examples/trail](examples/trail) | Third-person traversal course with a recorded route |
| [examples/vigil](examples/vigil) | A whole short game: title, three chapters, a last encounter and credits, with a recorded run of each chapter |
| [assets/rigs](assets/rigs) | Sources of the three characters |
| [games/starter](games/starter) | Small platform level used by the generator |
| [template](template) | What a game outside this repository starts from |

Vena is early, and has no [licence](docs/release.md#the-licence) yet. Levels load beside the game, but its systems run one after the other, and the asset importer covers a glTF subset. The [roadmap](ROADMAP.md) lists what comes next.
