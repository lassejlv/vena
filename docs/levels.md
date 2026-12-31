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
| `meshes` | `box`, `sphere`, `cylinder` or `torus` with sizes in metres |
| `materials` | `#RRGGBB` color, `metallic`, `roughness`, `emission`, `opacity` below 1 for [see-through](effects.md#see-through-meshes) ones, and optional PNGs: `texture`, `normal_texture` with `normal_scale`, `surface_texture` and `emission_texture`. See [maps](rendering.md#maps) |
| `prefabs` | A `.glb` model, or a `.prefab.json` list of mesh parts |
| `areas` | Rooms with light of their own from all sides, so that they don't reflect the sky: a box (`center`, `half`, `turn`, `fade`), three colors (`horizon`, `zenith`, `ground`) or a `panorama` PNG, and `light`. See [areas](rendering.md#light-from-all-sides) |
| `objects` | Everything placed in the level |

An area, for example: `{"id": "vault", "center": {"x":0,"y":1.6,"z":-5}, "half": {"x":4,"y":1.6,"z":5}, "fade": {"x":0.3,"y":0.3,"z":0.3}, "horizon": "#5a4632", "zenith": "#1c1815", "ground": "#4a3a28", "light": 0.6}`.

Every object needs a unique `id`. The rest is optional: `role` and `target` are for the game's own rules, `parent` attaches to another object, and `rotation` is a quaternion. A `lamp` shines from the middle of its object. A `body` has a `shape` (`box`, `sphere`, `capsule`, `plane`), a `motion` (`static`, `kinematic`, `dynamic`) and the usual [physics](physics.md) settings. Objects with a body must be roots.

- `lamp` has a `color`, a `strength`, a `range` in metres, `shadows` (off by default) and a `priority` for when more lamps ask for a shadow than the [quality](rendering.md#lamps-and-shadows) allows: `"lamp": {"color": "#ff9a48", "strength": 6.0, "range": 7.0, "shadows": true}`.
- `travel` moves a kinematic body along `delta` and back, once per `period` seconds, on the fixed simulation clock.
- `hinge` joins a dynamic body to the `anchor` object. `anchor_a` and `anchor_b` are the pivot measured from each body's center and must meet. `min` and `max` are radians, `speed` and `force` drive the motor.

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

Loading happens on the main thread, so a level with large textures can drop a frame.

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

`vena.run` does no file checks. Meshes, materials and prefabs change through the file, not through `edit_scene`. Handles from a closed or replaced asset set are stale. `assets.has_mesh` tells you, and drawing one shows nothing.

## Where levels live

In a source checkout, the game reads and saves the file in the repository. A packaged game copies its levels to the player's folder first, because app resources are signed and install folders can be read-only.

| System | Folder |
|---|---|
| macOS | `~/Library/Application Support/Vena/<game>/levels` |
| Windows | `%LOCALAPPDATA%\Vena\<game>\levels` |
| Linux | `$XDG_DATA_HOME/Vena/<game>/levels`, or `~/.local/share` |

A copy you never edited follows new versions of the game. One you edited is left alone. Delete it to get the shipped level back.

For a file of your own, such as saved controls, `vena.player_path("controls.txt", "orbit")` returns a path in `Vena/orbit` in the same place. It creates nothing.

## Check for leaks

```sh
./build/relay --cycle 100
```

This loads Relay's two levels in turn through one renderer. It fails if the number of live GPU buffers, textures or entities ever differs from the first round, and prints resident memory as it goes. `vena.cycle_levels` does the same for your own levels.
