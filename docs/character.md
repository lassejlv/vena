# Characters

`Walker` turns a direction and a jump button into movement: acceleration, braking, jumps, slopes, stairs and moving platforms. It is built on `World.move_character` and runs without a window.

## Use it

Give the entity a kinematic capsule and no velocity of its own. Keep the `Walker` in the game beside the entity, and call `walk` once per fixed tick.

```blood
let hero = w.spawn(vena.at(0.0, 0.902, 0.0))
assert w.add_body(hero, shape: .Capsule {radius: 0.35, half_length: 0.55}, motion: .Kinematic)
let walker = vena.Walker.new(speed: 6.0, jump_height: 1.5)
```

```blood
priv fn walk(mut w: vena.World, mut g: Game, f: vena.Frame) {
    let intent = vena.WalkIntent { direction, jump_pressed: pressed, jump_held: held }
    let moved = w.walk(g.hero, mut g.walker, intent, f.time.delta)
}
```

`direction` is a world-space heading. Its length, from 0 to 1, scales the speed. Its height is ignored.

Add the system to `.AfterPhysics`. Platforms have reached their place for the tick by then, so the feet and the platform stay together exactly. `.FixedUpdate` works too, but the walker is then one tick behind anything that carries it. Input edges arrive in both stages. Contacts and sensors in `world.physics` come from the step before the walk, so a trigger reports the walker one tick later.

After a respawn, start over with `Walker.new(walker.settings)`. Otherwise the old speed and platform come along.

## Settings

All tuning is in `WalkSettings`, in metres, seconds and radians.

| Setting | Default | What it does |
|---|---:|---|
| `speed` | 5.5 | Top speed along the ground, the same uphill and downhill |
| `acceleration` | 45 | Full speed after 0.12 s |
| `braking` | 60 | From full speed to a stop in 0.25 m. Also used when reversing |
| `air_acceleration` | 20 | Steering in the air |
| `air_braking` | 6 | Slowing down in the air with no direction held |
| `jump_height` | 1.3 | Height of a jump held to the top |
| `tap_height` | 0.45 | Height of a jump released at once. Holding longer gives anything in between |
| `gravity`, `fall_gravity` | 22, 32 | Pull on the way up and on the way down |
| `fall_speed` | 30 | Fastest fall |
| `jump_buffer` | 0.12 | A press this long before landing still jumps |
| `coyote_time` | 0.10 | A press this long after walking off an edge still jumps |
| `step_height` | 0.32 | Tallest step climbed, or followed down, without a jump |
| `max_slope` | 0.80 | Steepest ground to stand on, 46 degrees |
| `step_smoothing` | 0.05 | How quickly `step_offset` settles after a stair |
| `carry_limit` | 40 | Ground faster than this was teleported and leaves the walker behind |

`world.physics.gravity` does not affect a walker.

## Read the state

| Field | Meaning |
|---|---|
| `velocity` | Speed relative to `carry`. On a platform this is the walking speed alone, which suits animation |
| `world_velocity()` | Speed in the world, moving ground included |
| `carry` | Velocity of the ground, or what it passed on at takeoff |
| `grounded`, `ground`, `ground_normal` | What is underfoot |
| `jumping`, `air_time` | In the air because of a jump, and for how long |
| `sliding` | On ground too steep to stand on |
| `crushed` | Something moved into the body and left it no way out |
| `step_offset` | Add this to the height of the visible model |

The body goes up a stair in one tick. To draw that as a smooth climb, make the visible model a child of the body and move the child:

```blood
let _ = w.transforms.edit(g.model) { t => t.translation.y = g.walker.step_offset }
```

`walk` returns the same `Movement` as `move_character`. Its `translation` includes the ride on a platform.

## How it behaves

- **Slopes.** Motion follows the surface, so a crest or a dip never puts the walker in the air. Standing still changes nothing, down to the last bit. On ground that is too steep it slides, and neither running nor jumping gets it up.
- **Steps.** The body is lifted, moved forward and set down, and each of these is swept against the world. A step is refused when the ceiling leaves no room for it. A round body stands level on an edge until its side has left it, one radius out.
- **Platforms.** Any body can carry a walker: kinematic by velocity or by target, a dynamic crate, or a transform the game moves itself. Position and heading both follow. A jump keeps the platform's speed, and with no direction held it lands on the same spot of a platform that moves steadily. A wall or a ceiling still stops a walker that is being carried.
- **Pushing.** A kinematic wall pushes the walker ahead. If there is no room, `crushed` is set and the walker holds still once the object reaches its core. The game decides what happens next.

## Limits

- Up is +Y. Turn the body about Y only, and lean the visible model instead.
- A walker blocks dynamic bodies and is blocked by them. It does not push crates by walking into them.
- Two walkers block each other, but neither pushes the other away.
- Static triangle meshes hold and stop a walker, but do not push it out if it is placed inside one.
