# Vena

A small, code-first 3D game engine for Apple silicon Macs. The supplied binaries target macOS 15 or later. The engine, native bindings, and games are written in **Blood 0.0.26**. The GPU runs Metal shaders embedded in the executable.

![Relay racing through Solar Pass](docs/relay.png)

## Play

Run these commands from the workspace root with Blood and the Xcode Command Line Tools installed. The workspace pins the compiler version and has no external package dependencies.

```sh
blood run relay.main --release
```

**Relay** is a hover race through Solar Pass. Collect at least 16 of 24 cyan gates, avoid the red barriers, and reach the finish with your hull intact. Gates refill your boost. Three hits end the run.

| Action | Control |
|---|---|
| Start | Space or Return |
| Steer | A / D or left / right |
| Boost | Hold Space, W, or up |
| Brake | S or down |
| Pause and resume | P |
| Restart | R |
| Mute | M |
| Show performance | Tab |
| Quit | Escape or ⌘Q |

## Make a game

```sh
./scripts/new-game.sh orbit
blood run game_orbit.main --release
```

Open [the starter](games/starter/src/main.blood) to see the template. The generator creates an independent copy in `games/orbit` and runs its test. Edit `games/orbit/src/main.blood`. The workspace discovers the package automatically.

- Change `pickups()` to place targets.
- Change `setup` to spawn meshes, materials, and colliders.
- In `drive`, change movement speed and jump velocity.
- Use `collect` for post-physics events and `draw` for animation and the HUD.

Play the starter with WASD, Space to jump, and R to reset. To turn the new game into a local Mac app, run the following command.

```sh
./scripts/bundle.sh game orbit
```

The result is `build/orbit.app`. Add game assets under `games/orbit/assets/` and an optional `games/orbit/AppIcon.icns`. The bundle script ad-hoc signs local builds. Distribution signing and notarization are separate steps.

## Explore the renderer

![Beacon, the animated Blender test model, running in Vena](docs/beacon.png)

```sh
blood run gallery.main --release
blood run gallery.main --release -- --model assets/beacon.glb --clip 0
blood run gallery.main --release -- --scene wave --count 10000
blood run gallery.main --release -- --scene cube
blood run spin.main --release
```

Drag to orbit, right-drag to pan, scroll to zoom, and press R to reset the camera. Space pauses motion, L toggles shadows, F toggles wireframe, and Tab toggles frame timing. The small [Spin example](examples/spin/src/spin.blood) has its own controls. Hold Space to rotate faster.

The animated model includes its [editable Blender scene](assets/Beacon.blend) and [runtime GLB](assets/beacon.glb). Blender is optional for editing the sample model. Vena compiles its shaders through the system Metal device at startup.

## Develop

| Command | Result |
|---|---|
| `make test` | Check and lint all supplied packages, then run uncached release tests |
| `make build` | Build `build/vena` and `build/relay` |
| `make apps` | Package `build/Vena.app` and `build/Relay.app` |
| `make smoke` | Validate Metal and capture seven frames in `build/review/` |
| `make bench` | Measure CPU simulation, render extraction, and offscreen GPU performance |
| `blood run gallery.main -- --help` | List gallery options |

Read the [game programming guide](docs/guide.md) for the ECS, physics, input, and audio APIs. See [rendering and assets](docs/rendering.md) for model export, shaders, and current limits. The [performance notes](docs/performance.md) explain measurement and reproduction.

## Project map

| Path | Purpose |
|---|---|
| [vena/src](vena/src) | Reusable library and tests |
| [src](src) | Model viewer, material demo, and instancing benchmark |
| [examples/relay](examples/relay) | Complete arcade game built against the public library |
| [examples/spin](examples/spin) | Minimal rotating-cube app |
| [games/starter](games/starter) | Collectible game used by the generator |

Vena is an early macOS engine. Systems run in a deterministic sequence. The physics solver uses axis-aligned boxes, and the 3D asset path supports a subset of binary glTF. There is no editor or cross-platform backend.
