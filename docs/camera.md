# Cameras

`world.camera` holds the eye, target, up vector and lens. You can write to it directly, as [Relay](../examples/relay/src/view.blood) does. `vena.Orbit` circles a point for viewers and tools. `vena.Follow` stays behind a character and out of the walls.

## Follow a character

Keep a `vena.Follow` in your game resource and call it from three stages.

```blood
priv fn steer(mut w: vena.World, mut g: Game, frame: vena.Frame) {
    g.follow.look(-frame.input.dx*0.003,frame.input.dy*0.003)
    let direction = g.follow.heading(stick_x,stick_y)
    // Move the character along direction.
}
priv fn track(mut w: vena.World, mut g: Game, frame: vena.Frame) {
    g.follow.tick(w,g.player,frame.time.delta)
}
priv fn view(mut w: vena.World, mut g: Game, frame: vena.Frame) {
    let player = g.player
    g.follow.update(mut w,player,frame.time.delta)
}

app.add_system(.FixedUpdate,steer)
app.add_system(.AfterPhysics,track)
app.add_system(.Update,view)
```

| Call | Stage | Does |
|---|---|---|
| `look(yaw, pitch)` | `.FixedUpdate` | Adds radians, after sensitivity and inversion. Positive yaw turns left. Positive pitch looks down |
| `heading(x, y)` | `.FixedUpdate` | Turns stick input, x right and y forward, into a horizontal world direction no longer than 1 |
| `tick(world, player, dt)` | `.AfterPhysics` | Advances smoothing, collision, lock-on and shake |
| `update(mut world, player, dt, alpha)` | `.Update` | Places `world.camera` for this frame. `alpha` is optional |

Yaw and pitch change only in `look` and `tick`, so camera-relative movement replays the same at any frame rate. With `tick` in place, 30, 60 and 144 fps show the same view at the same moment. Without it, `update` advances the camera by itself. That is close but not identical, and lock-on does not steer.

Call `snap()` after a respawn or a cut. A jump of a few metres in one tick snaps by itself.

## Settings

Set these when creating the camera, as in `vena.Follow { distance: 6.0, invert_y: true }`, or change them while playing.

| Field | Default | Use |
|---|---:|---|
| `distance` | 4.5 | Metres behind the pivot. Changes are eased |
| `height` | 1.1 | Pivot height above the center of the body. Keep it just above the head |
| `sensitivity`, `invert_x`, `invert_y` | 1, off, off | Applied in `look` |
| `min_pitch`, `max_pitch` | -0.60, 1.20 | Pitch limits in radians |
| `fov` | 0.96 | Vertical field of view in radians. Changes are eased |
| `follow_rate`, `climb_rate` | 14, 9 | How closely the pivot follows sideways and up or down |
| `return_rate` | 3.5 | How fast the camera backs out after a wall |
| `radius` | 0.2 | Collision probe. Keep it at least 5 cm below the radius of the character |
| `mask` | all layers | Physics layers that block the camera |
| `shake_strength` | 1 | Scales every shake. 0 is off |
| `lock_range`, `lock_rate`, `lock_pitch` | 16, 9, 0.24 | Lock-on reach, turn speed and resting pitch |

## Tight spaces

The camera sweeps a sphere from the character to the pivot above its head, then back to the eye. Any solid body stops it. The followed entity and sensors do not. Give small props or thrown objects their own layer and leave it out of `mask`.

- A wall that gets in the way pulls the camera in at once. It eases back out afterward.
- The camera looks a third of a second ahead along the character's path and starts to move before a wall or a low ceiling arrives.
- Under a low ceiling the view flattens and keeps its distance. The chosen pitch returns outside.
- With its back to a wall, the camera ends up just above the character's head. `gap()` returns the current distance, so a game can hide the character when it gets short.

The path is checked again in every rendered frame, against the level as it is then. If the character itself is squeezed closer than `radius` to a wall, the camera falls back to the center of its body.

## Lock on

`lock(entity)` turns the view toward an entity and keeps it there. `look` has no effect until the lock ends. `release()` ends it, and so does a target that is despawned, hidden or beyond `lock_range`. The view stays where it was. `locked()` returns the target, if any. Choosing a target is up to the game.

## Shake

`shake(amount)` adds 0 to 1. Hits add up to 1 and fade within a second. Only the view angle moves, never the eye, so a shake cannot reach into a wall. Offer `shake_strength` as a setting.

## Field of view

Set `follow.fov`, or `world.camera.fov_y` without a follow camera. The renderers, culling and `camera.ray` all read `camera.fov()`, which holds the value between 0.05 and 2.8 radians.

## High refresh rates

Bodies move in fixed ticks, 60 a second by default. On a 144 Hz display a tick lasts two or three frames. By default `update` shows the last tick, so the character stays steady in view while the world behind it moves at 60 steps a second.

For smooth motion, set `world.blend_motion = true` and pass `frame.time.alpha` to `update`. The first draws moving bodies between ticks and the second does the same for the camera. Use both or neither. With only one, the character shakes against the background.
