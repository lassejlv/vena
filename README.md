# Vena

Vena is a code-first 3D game engine in **Blood 0.0.26**. It runs natively on macOS, Windows, and Linux. It includes a typed ECS, a pure Blood rigid-body solver, a walking character with a follow camera, controller support, input replays, two GPU backends, two playable games, and a starter you can turn into your own game.

[Roadmap](ROADMAP.md) · [Desktop setup](docs/desktop.md) · [Game programming](docs/guide.md) · [Levels](docs/levels.md) · [Input](docs/input.md) · [Characters](docs/character.md) · [Cameras](docs/camera.md) · [Physics](docs/physics.md) · [Replays](docs/replay.md) · [Rendering](docs/rendering.md) · [Benchmarks](docs/performance.md)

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

On macOS or Linux, create a workspace package from the working starter.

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
| Look | Drag the mouse, or left and right arrow | Right stick |
| Start again | R | Y or Triangle |
| Change the controls | C | Menu |

Escape quits. Your controls are saved when you close the game. The course is a [level file](examples/trail/assets/levels/trail) that you can edit while you play. No physical controller has been tested yet.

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
| `make build` | Build the viewer, Relay, Trail and the lab |
| `make apps` | Package macOS apps or Linux executables |
| `make smoke` | Capture 16 frames, play Trail's recorded route, verify the game and physics runs and cycle levels 100 times |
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
| [vena/src/vulkan](vena/src/vulkan) | SDL3 GPU host, input, mixer, font and generated shaders |
| [vena/shaders](vena/shaders) | Editable GLSL for Vulkan |
| [src](src) | Model viewer, material demo and instancing benchmark |
| [examples/lab](examples/lab) | Interactive physics stations and headless replays |
| [examples/relay](examples/relay) | Complete arcade hover racer |
| [examples/trail](examples/trail) | Third-person traversal course with a recorded route |
| [games/starter](games/starter) | Small platform level used by the generator |

Vena is early. Systems run serially, levels load on the main thread, and the asset importer covers a glTF subset. The [roadmap](ROADMAP.md) lists what comes next.
