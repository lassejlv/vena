# Building games with Vena

## Start with the smallest program

The [Spin package](../examples/spin/src/spin.blood) is a complete example. A Blood program owns a typed `vena.App<Game>`, supplies the native service at its entry point, and registers systems. System functions can be tested without opening a window.

```blood
namespace spin

@derive(Copy)
struct Game { cube: Option<vena.Entity> = .None }

fn setup(mut world: vena.World, mut game: Game, _frame: vena.Frame) {
    let mesh = world.assets.add_mesh(vena.cuboid(vena.splat(2.0), 0.08))
    let paint = world.assets.add_material(vena.Material { color: vena.srgb(0x15c9b0), metallic: 0.4 })
    game.cube = .Some(world.spawn_mesh(mesh, paint))
    world.camera.eye = vena.v3(2.6, 2.2, 4.5)
}

fn rotate(mut world: vena.World, mut game: Game, frame: vena.Frame) {
    let .Some(cube) = game.cube else { return }
    let speed: f32 = if frame.input.down(.Space) { 4.0 } else { 1.0 }
    let delta = vena.Quat.y_rotation(frame.time.delta * speed)
    let _ = world.transforms.edit(cube) { pose => pose.rotation = delta.mul(pose.rotation).unit() }
}

pub fn main() -> u8 needs { std.sys.Stdio } {
    let app = vena.App.new(Game {})
    app.add_system(.Startup, setup)
    app.add_system(.Update, rotate)
    provide { vena.Metal } {
        vena.run(mut app, title: "Spin") catch {
            vena.EngineError { message } => {
                std.sys.Stdio.eprintln(message)
                return 1
            },
        }
    }
    0
}
```

The workspace package needs `Dep { name: "vena", allow_ffi: true }`. The generated game already includes it. Only the application entry point supplies `vena.Metal`. Game systems themselves have no host service requirement. Load files before calling `vena.run` if startup code needs filesystem access.

## Schedule

Register systems individually or group them in a plugin, a function taking `mut app: vena.App<Game>`. See `game_plugin` in the [starter](../games/starter/src/main.blood). Within a stage systems run in registration order. Changes in `world.commands` are flushed at each stage boundary.

| Stage | When | Typical work |
|---|---|---|
| `.Startup` | Once, before the first tick | Spawn entities and register assets |
| `.FixedUpdate` | Zero or more times per frame | Read input and set velocities |
| Physics | Once per fixed tick | Integrate, find contacts, resolve solid boxes |
| `.AfterPhysics` | After each physics step | Apply damage, collect pickups, inspect grounded state |
| `.Update` | Once per frame | Animate models and move cameras |
| `.PostUpdate` | Once per frame | Draw HUD and finalize presentation |

The default tick is 1/60 s. Set `app.fixed_dt = 1.0/120.0` for a faster simulation. The scheduler clamps large wall-clock deltas to 250 ms, runs up to `app.max_steps` ticks and counts remaining discarded whole ticks in `dropped_ticks`. Use `frame.time.alpha` to blend previous and current fixed poses on the render path. Relay's [chase camera](../examples/relay/src/view.blood) does this.

For test replays, call `app.step(seconds, input)`. The renderer is independent. A call to `world.propagate()` refreshes world matrices outside the renderer. A system can request a clean exit by setting `world.exit_requested = true`. To reserve F and Tab for gameplay or handle Escape yourself, set `debug_keys: false` or `exit_on_escape: false` in `vena.Window`.

## Components and entities

`world.spawn()` returns a generational entity handle. Each entity starts with a local transform. `spawn_mesh` and `spawn_light` also attach the corresponding component. Use `set_parent` to build a hierarchy. It refuses cycles, stale handles and parented physics bodies. Hiding a parent hides the subtree in both render passes. Despawning a parent detaches its children and preserves their local poses.

Define extra typed stores in your game resource. The wave example has `waves: vena.Components<Wave>`. Initialize a store with `vena.Components.new()` and insert with `game.waves.insert(world.ids(), entity, value)`.

```blood
let dt = frame.time.delta
world.transforms.join(game.velocities) { _e, pose, velocity =>
    pose.translation = pose.translation.add(velocity.mul(dt))
}
```

In this example `velocities` holds `vena.Vec3`. The join visits only matching handles and iterates the shorter dense column. Use `edit` for an individual component. Array indexing in Blood copies a value, so update the supplied mutable component inside the callback.

An iteration must keep its dense rows stable. Defer structural work with a command queue.

```blood
world.transforms.each_with(mut world.commands) { entity, pose, queue =>
    if pose.translation.y < -100.0 { queue.despawn(entity) }
}
```

Direct `world.despawn` removes built-in components immediately. Call `game.velocities.prune(world.ids())` to release stale rows from application-owned stores after bulk removal. Generation checks prevent a recycled slot from matching an old row. Store entity handles, never dense row numbers. Keep handles within their original world.

For typed notifications put `vena.Events<T>` and one `vena.Reader` per consumer in game state. Send with `events.send(value)`, read with `events.read(mut reader) { event => ... }`, and call `events.advance()` at a consistent point once per frame or tick. Each reader sees retained events once. The channel keeps the current and previous generations.

## Input and physics

`frame.input.down`, `just_pressed` and `just_released` support letters, numbers, arrows, Space, Shift, Return, Tab and mouse buttons. The fixed loop carries edges across frames with zero ticks and consumes them once on catch-up. `x` and `y` are normalized with a top-left origin. `dx`, `dy`, `scroll`, `focused` and `aspect` support camera and UI behavior. In tests, construct `vena.Input.new()`, call `set`, then `clear_edges` between frames.

```blood
let player = world.spawn(vena.at(0.0, 2.0, 0.0))
assert world.add_body(player, half: vena.splat(0.4), motion: .Dynamic)
let ray = world.camera.ray(frame.input.x, frame.input.y, frame.input.aspect)
let hit = world.cast(ray, distance: 25.0, ignore: .Some(player))
```

A body uses half-extents in world units. Its collider stays axis-aligned as the visual mesh turns. Static bodies stay put. Kinematic bodies follow velocity and have infinite effective mass. Dynamic bodies use gravity, restitution, and friction. Two masks must accept the opposing layers. Sensors report contacts without impulse response. Contact normals point from B toward A. `contact.other(entity)` recovers the other participant.

The discrete solver uses a one-axis sweep and one response pass. Treat it as a simple game solver. Fast projectiles can tunnel through thin colliders. Cast along the motion segment, setting `query.half` for a swept box, or increase the tick rate. There is no angular dynamics, continuous solver, or triangle-mesh collision. Trigger contacts repeat while overlapping, so disable a collected trigger or track contact state.

## HUD and sound

Clear `world.hud` before rebuilding an overlay. `rect`, `fade`, and `text` use a top-left canvas with a default height of 720 and width `height * frame.input.aspect`. Text positions use a baseline. Core Text rasterizes printable ASCII from three local system fonts into a mipmapped atlas. See [Relay's HUD](../examples/relay/src/hud.blood).

`world.audio.add` accepts encoded audio bytes and an optional voice count. `vena.wav` encodes mono or interleaved stereo PCM in Blood. Play with `audio.play(sound, volume: 0.3, looping: true)`, then use the returned voice handle with `adjust` or `stop`. The player pool reuses voices in order. A stale voice cannot stop its replacement. macOS handles playback in the window loop. Headless simulation and snapshots are silent. See [Relay's sound system](../examples/relay/src/sound.blood) for procedural effects.
