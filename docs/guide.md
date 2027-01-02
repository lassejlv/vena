# Building games with Vena

New here? [From nothing to a game of your own](start.md) installs everything and makes one in a folder of its own. [The public names](api.md) says which ones stay.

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
    provide { vena.Platform } {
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

See [desktop setup](desktop.md) for the platform libraries and build tools. The workspace package needs `Dep { name: "vena", allow_ffi: true }`. The generated game already includes it. Only the application entry point supplies `vena.Platform`. Game systems themselves have no host service requirement. Load files before calling `vena.run` if startup code needs filesystem access. For a level that reloads while you play, use `vena.run_live` and see [levels](levels.md). For one that loads without a pause, and for saves, use `vena.run_game`.

Build the level itself in the [editor](editor.md), by hand and with the game beside it. To see where a frame's time goes and what an object is made of, press the key left of 1 in the running game. See [performance](performance.md#look-inside-a-running-game).

## Schedule

Register systems individually or group them in a plugin, a function taking `mut app: vena.App<Game>`. The [starter](../games/starter/src/main.blood) registers its systems in `open_game`. Within a stage systems run in registration order. Changes in `world.commands` are flushed at each stage boundary.

| Stage | When | Typical work |
|---|---|---|
| `.Startup` | Once, before the first tick | Spawn entities and register assets |
| `.FixedUpdate` | Zero or more times per frame | Read input and set velocities |
| Level travel | Before `.FixedUpdate` | Aim moving platforms at their next pose |
| Physics | Once per fixed tick | Integrate, find contacts, resolve solid boxes |
| `.AfterPhysics` | After each physics step | Apply damage, collect pickups, inspect grounded state |
| `.Update` | Once per frame | Animate models and move cameras |
| `.PostUpdate` | Once per frame | Draw HUD and finalize presentation |

The default tick is 1/60 s. Set `app.fixed_dt = 1.0/120.0` for a faster simulation. The scheduler clamps large wall-clock deltas to 250 ms, runs up to `app.max_steps` ticks and counts remaining discarded whole ticks in `dropped_ticks`. Between ticks, bodies are drawn where the last tick left them. Set `world.blend_motion = true` to draw every moving body, and what is attached to it, between its last two ticks instead. It only changes the picture: transforms and physics stay on the tick. Pass `frame.time.alpha` to the follow camera at the same time, as [Trail](../examples/trail/src/look.blood) does. Relay blends its ship by hand in its [chase camera](../examples/relay/src/view.blood), so it leaves this off.

A system can say what it touches. `App.side_by_side` then lists which systems could run at the same time, and after `App.check_access` every write that nobody declared is in `App.access_problems`, which a test can look at:

```blood
app.add_system(.Update, sway, "sway", .Some(vena.Touches { reads: [.Places], writes: [.View, .Game] }))
```

Systems still run one after the other. What runs beside them is [loading, saving](levels.md#load-a-level-while-the-game-runs) and the sound. [Why](performance.md#what-runs-on-other-threads).

For tests, call `app.step(seconds, input)`. To record a run and play it back at any frame rate, see [replays](replay.md). The renderer is independent. A call to `world.propagate()` refreshes world matrices outside the renderer. A system can request a clean exit by setting `world.exit_requested = true`. To reserve F and Tab for gameplay or handle Escape yourself, set `debug_keys: false` or `exit_on_escape: false` in `vena.Window`.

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

`frame.input.down`, `just_pressed` and `just_released` support letters, numbers, arrows, punctuation, Space, Shift, Control, Alt, Command, Return, Tab, Backspace, Delete and mouse buttons. `frame.input.pad` is the controller. Name your actions with `vena.Actions` to give each one keys, mouse and controller buttons that a player can rebind. See [input](input.md), also for [text](input.md#text) that a person types. The fixed loop carries edges across frames with zero ticks and consumes them once on catch-up. `x` and `y` are normalized with a top-left origin. `dx`, `dy`, `scroll`, `focused` and `aspect` support camera and UI behavior. In tests, construct `vena.Input.new()`, call `set`, then `clear_edges` between frames.

```blood
let player = world.spawn(vena.at(0.0, 2.0, 0.0))
assert world.add_body(player, half: vena.splat(0.4), motion: .Dynamic)
let ray = world.camera.ray(frame.input.x, frame.input.y, frame.input.aspect)
let hit = world.cast(ray, distance: 25.0, ignore: .Some(player))
```

Physics runs in pure Blood on the fixed clock. Rigid bodies rotate, so give a character or top-down pawn `lock_rotation: true` if it must remain upright. Box dimensions are half-extents. Gravity, inertia, friction and restitution apply to dynamic bodies. Read overlap and collision events in AfterPhysics. See [physics](physics.md) for sensors, joints, casts, swept movement and terrain. For someone who walks, jumps, climbs stairs and rides platforms, use `vena.Walker` as described in [characters](character.md). `vena.Follow` keeps the [camera](camera.md) behind them and out of the walls. The [next section](#a-character-who-fights) adds a body, a weapon and an opponent. The [interactive lab](../examples/lab/src) contains working examples.

## A character who fights

[Vigil](../examples/vigil/src) puts these parts together. Each has a guide of its own and works without the others.

| Part | What it does |
|---|---|
| [`vena.Animator`](animation.md) | Plays and blends the clips of a model, and reports markers |
| [`vena.Limbs`](limbs.md) | Puts feet on the ground and turns the upper body toward a point |
| [`vena.Combat`](combat.md) | Swings, bolts, health, protection and stagger. One swing hurts each victim once |
| [`vena.NavMesh`, `vena.NavAgent`](navigation.md) | Finds a way over the floor of a level, around gates that move |
| `World.sees`, `World.hears`, `vena.Memory` | What an opponent notices, and what it remembers of it |

Run them in one order, once per fixed tick:

1. In `.FixedUpdate`, read the input and let the opponent decide.
2. In `.AfterPhysics`, call `NavMesh.track` with everything that can block the way.
3. For each character: `World.walk`, then the height and the turn of the model, `Animator.tick`, `Limbs.tick`.
4. `Combat.tick`, which finds the weapons where the bones are now. Then the camera.

Give characters a physics layer of their own and leave it out of `limbs.feet.mask`, or feet step onto other characters. Match the ticks of a swing to its clip. In Vigil, `48 + 9 + 78` ticks are the 2.25 seconds of the Sentry's sweep.

All of this is plain data. A checkpoint is a copy of the game's state and of the transforms that it moves, bones included. [Vigil's](../examples/vigil/src/game.blood) is in `remember` and `resume`.

## A whole game

[Vigil](../examples/vigil/src) goes from a title to its credits. What it needed around the ticks:

| Part | Where |
|---|---|
| One call that loads levels and writes saves beside the game, and has a place for the game's screens | [`vena.run_game`](levels.md#load-a-level-while-the-game-runs) |
| Progress that survives a crash, a full disk and a damaged file | [`World.saves`, `vena.SaveSlot`](saving.md) |
| A title, a pause and credits that leave no trace in a recording | [`World.hold`](interface.md), and `flow.blood` for the stages |
| The next level, asked for before the player gets there | `begin_load` in `evening.blood` |
| A pointer that is out of sight when nobody uses it | [`World.hide_pointer`](input.md#hold-the-pointer) |

The player, the guards and the Keeper are spawned once. A level swap leaves them alone, and the game puts them where the new level wants them. `Progress` in `chapters.blood` is all that is saved: names and numbers, never an entity.

## Your own renderer

On macOS a game can replace the built-in renderer, HUD and sound with its own shaders, passes, text and mixing. It then owns the frame loop through `vena.open_canvas` instead of calling `vena.run`. Start with `vena.run` unless you need that, since it also works on Windows and Linux. See [bring your own renderer](rendering.md#bring-your-own-renderer) and the [custom example](../examples/custom/src/main.blood).

## HUD and sound

Clear `world.hud` before rebuilding an overlay. `rect`, `fade` and `text` use a top-left canvas with a default height of 720 and width `height * frame.input.aspect`. Text positions use a baseline. The fonts are part of the program and look the same on every system. `Hud.measure` and `Hud.wrap` work without a window. See [text](text.md) for the scripts that work, and [interface](interface.md) for menus, settings, prompts, subtitles and captions.

`world.audio.add` accepts encoded audio bytes and an optional voice count. `vena.wav` encodes mono or interleaved stereo PCM in Blood. Play with `audio.play(sound, volume: 0.3, looping: true)`, then use the returned voice handle with `adjust`, `place` or `stop`. Give a sound `at` to hear it from a place, and a `bus` so that players can set its volume. A stale voice cannot stop its replacement. One mixer in Blood makes the sound on every system. Use 16-bit PCM WAV for portable sound. Headless simulation and snapshots are silent. See [sound](sound.md), and [Relay's sounds](../examples/relay/src/sound.blood) for procedural effects.

## Light and effects

Nothing here is on until a game asks for it. [Vigil](../examples/vigil/src) uses all of it but see-through meshes and smoothing.

| Want | Set | Guide |
|---|---|---|
| What a frame may cost | `world.quality` | [Quality](rendering.md#quality) |
| Simpler meshes far away, and nothing for the smallest objects | `world.detail` | [Small in the picture](performance.md#save-on-what-is-small-in-the-picture) |
| Sun shadows that follow the camera | `world.sun.shadow_distance` | [Lamps and shadows](rendering.md#lamps-and-shadows) |
| A lamp that casts shadows | `PointLight.shadows`, and `priority` when lamps compete | [Lamps and shadows](rendering.md#lamps-and-shadows) |
| Reflections, and rooms with light of their own | `environment.reflections`, `areas` in the level | [Light from all sides](rendering.md#light-from-all-sides) |
| An eye that gets used to the light, steady edges | `world.picture`, and `world.cut()` after a respawn | [The final picture](rendering.md#the-final-picture) |
| Sparks, smoke, fire, trails, marks, glass | `world.effects`, `world.mark`, `Material.blend` | [Effects](effects.md) |
| Fighters that stay readable behind bright effects | `world.effects.figures` | [Keep a fight readable](effects.md#keep-a-fight-readable) |
