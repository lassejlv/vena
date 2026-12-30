# Animation

An `Animator` plays the clips of a model as states, blends them, moves root motion out of the pose and reports markers. It runs in fixed ticks and holds plain data. The game picks the states.

`Clip.apply` still poses a model directly, for a prop or a viewer that needs one clip.

## Set up

Load the model, put markers on its clips, then describe the states and layers. Do this once per model. Every character of that model shares the result.

```blood
let model = vena.load_glb(mut world.assets,"assets/warden.glb")?
model.mark("swing","hit",0.28)?
model.mark("walk","step",0.5)?

let set = world.add_animations(model,vena.AnimSet {
    states: [
        vena.AnimState { name: "idle" },
        vena.AnimState { name: "move", gaits: [
            vena.AnimGait { clip: "walk", pace: 1.4 }, vena.AnimGait { clip: "run", pace: 5.0 },
        ] },
        vena.AnimState { name: "swing", looping: false, fade: 0.08 },
        vena.AnimState { name: "lunge", looping: false, root: .Move },
        vena.AnimState { name: "aim" },
    ],
    layers: [vena.AnimLayer { name: "upper", bones: ["spine"] }],
})?

let body = model.spawn(mut world)
let animator = vena.Animator.new(world,set)
```

`add_animations` fails with a message that names the problem: a missing clip, bone or root, a name used twice, or gaits in the wrong order. A clip name defaults to the state's name.

## Every tick

Call it in `.AfterPhysics` with the nodes of the instance.

```blood
g.animator.speed = walker.velocity.length()
g.animator.play(w,if g.animator.speed > 0.2 { "move" } else { "idle" })
if attack { g.animator.play(w,"swing",layer: "upper",restart: true) }

let tick = g.animator.tick(mut w,g.body.nodes,frame.time.delta)
for name in tick.events { if name == "hit" { g.open_hit_window() } }
```

- Asking for the state that is playing does nothing, so `play` can run every tick. `restart: true` starts it over.
- `fade: .Some(0.05)` replaces the state's own fade for this change. Zero is a cut.
- A state or layer that the set does not have is a mistake in the code and stops the program.
- `animator.rate` scales the playback of every clip. Use 0 to hold a pose for a moment on impact. Fades keep their own time.
- `tick` writes every node of the model, starting from its rest pose. Change bones after it, not before, and nothing adds up from tick to tick.
- `finished()` is true once a one-shot has reached its end. In the base layer it holds the last pose until the next `play`.

## Fades

Each new state fades in over whatever is showing, so a fade can be interrupted at any point without a jump. `AnimState.fade` is in seconds and `curve` is `Linear`, `Smooth` or `EaseOut`. Up to four fades run at once. When a game switches faster than that, the oldest are frozen into one pose.

## Walking and running

A state with `gaits` follows `animator.speed` in metres per second. `pace` is the speed at which the feet of that clip stay put on the ground: the length of one cycle's path divided by its duration. The clips share one phase and the playback speed follows the ground, so planted feet do not slide between the paces or above them.

All clips have to start on the same foot. A sudden change of speed is spread over `settle` seconds.

## Layers

A layer plays over the base layer. `bones` names the tops of the parts it moves and includes everything below them. Without it the layer moves the whole model.

- A one-shot in a layer lets go by itself at its end, over its own fade. A looping state stays until `stop("upper")`. Use `looping: true` for a pose that has to be held.
- `weigh("upper",0.5)` shows half of it.

An `additive` layer adds to the pose below. A clip adds its difference from its first frame, which suits recoil. A clip with one key at time zero adds its difference from the rest pose, which suits a lean. A negative weight adds the opposite, so one pose leans both ways.

```blood
model.clips.push(vena.Clip { name: "lean", duration: 0.0, tracks: [vena.Track {
    node: model.find("spine") ?? 0, channel: .Rotation, interpolation: .Step,
    times: [0.0], values: [vena.v4(0.0,0.0,0.1,0.995)],
}] })
// after add_animations with a state "lean" and an additive layer "lean":
g.animator.play(w,"lean",layer: "lean")
g.animator.weigh("lean",(turn_rate*0.2).clamp(-1.0,1.0))
```

A weight applies at once. Smooth it in the game.

## Root motion

A state with `root: .Move` takes horizontal travel out of the root bone and returns it as `tick.root`, in metres in the model's own space. `.MoveAndTurn` also returns `tick.turn` in radians about the vertical axis. Height stays in the pose. Only the base layer moves the body, and during a fade the movement is mixed like the pose. The root bone is `AnimSet.root`, `hips` by default, and the nodes above it must not be animated.

Nothing moves until the game says so:

```blood
let facing = (w.transforms.get(hero) ?? vena.Transform {}).rotation
let direction = facing.rotate(tick.root).mul(1.0/(dt*walker.settings.speed))
let _ = w.walk(hero,mut walker,vena.WalkIntent { direction },dt)
let _ = w.transforms.edit(hero) { t => t.rotation = t.rotation.mul(vena.Quat.y_rotation(tick.turn)).unit() }
```

The walker still applies its top speed and acceleration. With the default settings a 1.5 m lunge at 3 m/s covers 1.47 m. A move faster than `walker.settings.speed` is cut short, so raise that while such a state plays.

## Markers

A marker is reported in the tick that crosses it, once for each time, through loops, changes of speed and long ticks. A marker at zero is reported on the first tick.

Only the newest state in a layer reports. A clip that is fading out goes quiet at once, so **an interrupted swing never reports the marker that ends it**. Close a hit window when the state changes as well, not only on its marker. In a state with gaits, the first clip's markers count for all of them.

## Attach things to bones

```blood
let tip = w.socket(g.body.nodes[g.tip],translation: vena.v3(0.0,0.0,-0.1))
```

`World.socket` gives the world pose of a node, or of a point fixed to it, from the transforms as they are at that moment. Use it for hit volumes and spawn points. For something that is only looked at, use `set_parent` with the node, which also draws it smoothly between ticks.

## Drawing between ticks

Set `world.blend_motion = true` and animated bones are drawn between their last two ticks, together with moving bodies. Changes made to bones after `tick`, such as foot placement, are included. It changes only the picture. Without it a 60 Hz animation visibly steps on a 144 Hz screen.

## Checkpoints

Copy the `Animator`. Putting the copy back continues every state, fade and marker from there, and the next `tick` poses the model.

## Cost

50 characters with 23 bones and three tracks per bone, on one core of an AMD EPYC cloud machine, release build:

| Playing | Median per tick | 95th percentile |
|---|---|---|
| One clip | 0.09 ms | 0.12 ms |
| Walk and run blended | 0.25 ms | 0.31 ms |
| The same with a masked swing and a lean | 0.45 ms | 0.59 ms |
