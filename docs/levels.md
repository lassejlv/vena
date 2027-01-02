# Levels

A level is a JSON file that you can edit while the game runs. Vena checks it, loads what it names and applies the difference to the running world. If something is wrong, the last good version keeps playing and the error is shown on screen.

## Try it

```sh
blood run game_starter.main --release
```

Open `games/starter/assets/levels/starter/yard.level.json` in an editor. Change the `position` of `ferry` and save. The platform moves and you keep your place, your coins and your checkpoint. Press H in the game to see the file it is using.

| Key | Action |
|---|---|
| H | Show or hide the level panel |
| J | Reload from the file. Shift J also drops unsaved edits |
| K | Save to the file. Shift K overwrites a file that changed on disk |
| L | Open the next level, when the game lists more than one |

In [Relay](../examples/relay/src), pause with P and press G to move the next gate into your lane. That is an unsaved edit until you press K. The start screen and the starter show the H key.

Both games accept `--level FILE`.

## The file

```json
{
  "version": 2,
  "id": "yard",
  "name": "The Yard",
  "settings": [{"key": "speed", "value": 5.2}],
  "meshes": [{"id": "raft", "primitive": "box", "size": {"x":2.6,"y":0.3,"z":2.6}, "bevel": 0.06}],
  "materials": [{"id": "steel", "color": "#5f7d92", "metallic": 0.3}],
  "prefabs": [{"id": "gate", "path": "gate.prefab.json"}],
  "objects": [
    {"id": "ferry", "position": {"x":0.0,"y":-0.15,"z":-8.5}, "mesh": "raft", "material": "steel",
     "body": {"motion": "kinematic", "half": {"x":1.3,"y":0.15,"z":1.3}},
     "travel": {"delta": {"x":0.0,"y":0.0,"z":2.6}, "period": 7.0}}
  ]
}
```

| Part | What it holds |
|---|---|
| `settings` | Numbers for the game's own rules, read with `doc.setting("speed", 5.2)` |
| `meshes` | `box`, `sphere`, `cylinder` or `torus` with sizes in metres, and `simpler` ones for [far away](#simpler-meshes-for-far-away) |
| `materials` | `#RRGGBB` color, `metallic`, `roughness`, `emission`, `opacity` below 1 for [see-through](effects.md#see-through-meshes) ones, and optional PNGs: `texture`, `normal_texture` with `normal_scale`, `surface_texture` and `emission_texture`. See [maps](rendering.md#maps) |
| `prefabs` | A `.glb` model, or a `.prefab.json` list of mesh parts |
| `areas` | Rooms with light of their own from all sides, so that they don't reflect the sky: a box (`center`, `half`, `turn`, `fade`), three colors (`horizon`, `zenith`, `ground`) or a `panorama` PNG, and `light`. See [areas](rendering.md#light-from-all-sides) |
| `objects` | Everything placed in the level |

An area, for example: `{"id": "vault", "center": {"x":0,"y":1.6,"z":-5}, "half": {"x":4,"y":1.6,"z":5}, "fade": {"x":0.3,"y":0.3,"z":0.3}, "horizon": "#5a4632", "zenith": "#1c1815", "ground": "#4a3a28", "light": 0.6}`.

Every object needs a unique `id`. The rest is optional: `role` and `target` are for the game's own rules, `parent` attaches to another object, and `rotation` is a quaternion. A `lamp` shines from the middle of its object. A `body` has a `shape` (`box`, `sphere`, `capsule`, `plane`), a `motion` (`static`, `kinematic`, `dynamic`) and the usual [physics](physics.md) settings. Objects with a body must be roots.

- `lamp` has a `color`, a `strength`, a `range` in metres, `shadows` (off by default) and a `priority` for when more lamps ask for a shadow than the [quality](rendering.md#lamps-and-shadows) allows: `"lamp": {"color": "#ff9a48", "strength": 6.0, "range": 7.0, "shadows": true}`.
- `travel` moves a kinematic body along `delta` and back, once per `period` seconds, on the fixed simulation clock.
- `hinge` joins a dynamic body to the `anchor` object. `anchor_a` is the pivot measured from the center of the anchor and `anchor_b` from the center of the object itself. In the world the two must meet. `min` and `max` are radians, `speed` and `force` drive the motor.

Asset paths are relative to the level file and cannot leave its folder. Unknown fields are refused, so a typo is reported and not ignored. Version 1 files, which called the object list `nodes`, still load. Saving writes version 2.

## What a reload keeps

Objects are matched by `id`.

| Change in the file | Effect in the game |
|---|---|
| Nothing about this object | Same entity, pose, velocity, visibility and joint |
| Position, rotation, scale or travel | Moved to the new pose, at rest |
| Body settings | New collider and mass. Velocity stays if the motion type and pose did not change |
| Lamp | New light, nothing else. A lamp that the game changed keeps that until its record changes |
| Mesh, material, texture or color | New look, nothing else |
| Prefab contents | Its parts are rebuilt under the same entity |
| Areas | New light at once |
| Hinge, or the pose of either side | New joint. The door keeps its current angle |
| Object added or removed | Spawned or despawned |

If the game despawned an object itself, it stays gone until its record changes.

Files are checked ten times a second between frames, never inside `App.step`. A change is read once two checks in a row agree, so a half-written file is not picked up. Contents are compared as well as timestamps. An edit that names a missing texture loads by itself when the texture appears.

Under `run_live` this happens on the main thread, so a level with large textures can drop a frame. Under [`run_game`](#load-a-level-while-the-game-runs) it happens beside the game.

## Use a level in a game

```blood
priv fn rules(doc: vena.Scene) -> Option<vena.EngineError> {
    if doc.find("spawn") is .None { return .Some(vena.EngineError { message: "spawn · id: required" }) }
    .None
}

// In a function with needs { vena.Platform, std.sys.Fs, std.sys.Env } and fails { vena.EngineError }
let path = vena.level_path("yard.level.json", name: "orbit", source: "games/orbit/assets/levels/orbit")?
app.world.load_scene(path, rules)?
vena.run_live(mut app, rules, title: "Orbit")?
```

`rules` is your own check on each version of the level. Use `vena.any_scene` if you have none. Compare `world.scene_revision()` with the last one you saw to know when to look things up again. The [starter](../games/starter/src/main.blood) and [Relay's level reader](../examples/relay/src/level.blood) show both.

| Call | Use |
|---|---|
| `scene_entity(id)`, `scene_joint(id)` | Handles for an authored object |
| `scene_doc()` | The level as it is now |
| `edit_scene(rules) { doc => ... }` | Change objects or settings from the game. Refused as a whole if the result is invalid |
| `restore_scene()` | Return everything to its authored state for a restart |
| `save_scene()`, `reload_scene(rules)`, `load_scene(path, rules)`, `close_scene()` | The same actions as the keys |
| `poll_scene(rules)` | The check `run_live` makes for you. Call it yourself in a headless test |

`vena.run` does no file checks and opens no levels by itself. Meshes, materials and prefabs change through the file, not through `edit_scene`. Handles from a closed or replaced asset set are stale. `assets.has_mesh` tells you, and drawing one shows nothing.

## Load a level while the game runs

```blood
// main and everything between it and this call: needs { .., std.sys.Threads }
// package.blood: .Scheduler in caps
vena.run_game(mut app,rules,title: "Orbit") { _a, _input => () }?
```

`run_game` is `run_live` with a worker. It reads, decodes and checks levels on threads of their own and copies them to the GPU in portions. The keys and live reload use it too. It also writes [saves](saving.md) on a thread, and the block at the end is the game's own part between two frames, for [screens around the game](interface.md). Without a thread to spare it does the work itself, with the same result.

```blood
priv fn travel(mut w: vena.World, mut g: Game, _f: vena.Frame) {     // a .FixedUpdate system
    if g.leaves { w.begin_load(g.next); g.leaves = false }            // the old level plays on
    if g.arrives && w.finish_load(true) { g.place_player(mut w) }
}
```

| Call | Use |
|---|---|
| `begin_load(path)` | Start. Another path replaces the load, the same path changes nothing |
| `begin_load(path, nav)`, `take_nav(build)` | Build the [navigation mesh](navigation.md#where-the-mesh-comes-from) on the way, and take it once the level is open |
| `loading()` | How much is done, 0 to 1, or `None`. Show it, but don't let a system decide by it, because it depends on the machine |
| `coming_scene()` | The new level once it is ready. Build meshes of your own from it here, a few per frame, before the swap |
| `finish_load()` | Swap now if the level is ready. True when it did |
| `finish_load(true)` | The first call returns false. No tick runs until the level is ready, and the call in the next tick swaps. Frames and `Update` go on, so a loading screen can move |
| `cancel_load()` | Give up |
| `World.hold` | Loading goes on while a title, a pause or a journey holds the ticks. Call `finish_load()` from the block of `run_game` then |
| `poll_load(rules)` | Do the work here and now, for a headless test or a loop of your own. Call it between frames |

**What the swap does.** It happens between two pictures. Every object of the old level goes and its meshes and textures are released. What the game spawned stays as it is, with its body, children and joints to each other. The game puts the player where the new level wants it. Meshes and textures that the game added with `assets.add_mesh` or `add_texture` belong to the game and stay too. `assets.release_mesh(id)` lets go of a mesh that it needs no longer, here and on the GPU.

**If it fails**, `loading()` returns `None`, `scene_problem()` has the same words as `load_scene`, and the running level plays on. A `finish_load` that waits lets the ticks go on. So if `loading()` is `None` after `begin_load` and nothing was opened, turn back.

**Replays.** Call `finish_load` from a fixed system. A recording notes the tick and the content of the level, and its replay opens the same level on the same tick, however fast it loads. Use `App.replay_levels` instead of `App.replay` without a window, or `App.replay_beside` with the threads of `run_game`. Both end the same. A recording stops being valid if a load is refused on the way, because that comes at a different moment each time. With `finish_load(true)` the tick is also the same at every frame rate and on every machine.

**How much per frame.** At most `World.budget.stream`, which is 8 MiB, or a single row of a larger texture, and never more than about 250 buffers and textures. 250 MB take half a second at 60 frames a second. Both levels are in memory until the swap.

**Budgets.** `World.budget` holds what textures and meshes may take on the GPU. Nothing is refused because of it. A level that goes over says so in the [inspector](performance.md#look-inside-a-running-game) and on the level panel (H), with the three largest:

```blood
w.budget = vena.Budget { textures: 32*1048576, meshes: 64*1048576 }   // 0 is no limit
```

`World.budget_use()` gives the numbers and the message, for a test of your levels.

`vena.time_loads` opens levels in turn and returns what every frame cost and how many bytes it sent.

## Simpler meshes for far away

```json
"meshes": [
  {"id": "pillar", "primitive": "cylinder", "radius": 0.4, "height": 5.0, "simpler": [{"mesh": "post", "below": 0.08}]},
  {"id": "post", "primitive": "box", "size": {"x": 0.7, "y": 5.0, "z": 0.7}}
]
```

Where the object is smaller than `below`, as a share of the picture's height, the other mesh stands in, with the same material. Name the most detailed first. A `.glb` brings its own with the glTF extension `MSFT_lod`: a node names the nodes whose meshes stand in for its own, with `MSFT_screencoverage` as the sizes, or 0.25, 0.1, 0.04 and so on without it. Both do nothing until the game sets [`World.detail`](performance.md#save-on-what-is-small-in-the-picture).

## Where levels live

In a source checkout, the game reads and saves the file in the repository. A packaged game copies its levels to the player's folder first, because app resources are signed and install folders can be read-only.

| System | Folder |
|---|---|
| macOS | `~/Library/Application Support/Vena/<game>/levels` |
| Windows | `%LOCALAPPDATA%\Vena\<game>\levels` |
| Linux | `$XDG_DATA_HOME/Vena/<game>/levels`, or `~/.local/share` |

A copy you never edited follows new versions of the game. One you edited is left alone. Delete it to get the shipped level back.

A finished game can also read its levels where they are installed, with `vena.asset_path`, as [Vigil](../examples/vigil/src/evening.blood) does. Then a new version brings its own levels and an old one too. `vena.remove_level_copies("orbit")` takes back the copies that an earlier version made.

For a file of your own, such as saved controls, `vena.player_path("controls.txt", "orbit")` returns a path in `Vena/orbit` in the same place. It creates nothing.

## Check for leaks

```sh
./build/relay --cycle 100
```

This loads Relay's two levels in turn through one renderer. It fails if the number of live GPU buffers, textures or entities ever differs from the first round, and prints resident memory as it goes. `vena.cycle_levels` does the same for your own levels.
