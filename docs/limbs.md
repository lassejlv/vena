# Limbs

`Limbs` corrects an animated pose in the fixed tick: feet meet the ground and stay put, and the upper body turns toward a point. It writes bones and nothing else. The physics body never moves.

## Set up

Find the bones right after spawning, while the model stands in its rest pose with its soles at y = 0. Keep the result in the game beside the walker and the animator.

```blood
let body = model.spawn(mut w)
assert w.set_parent(body.root,hero)
let limbs = vena.Limbs.new(model.limb_rig(w,body)?)
```

The names default to Vena's own (`hips`, `spine`, `chest`, `upper_leg.L`, `lower_leg.L`, `foot.L`, `upper_arm.R`, `hand.R`). For another rig, pass a `LimbMap`. An empty name leaves out the spine, the chest or the arm.

```blood
let rig = model.limb_rig(w,body,hips: "Pelvis",left_leg: ["ThighL","ShinL","FootL"],right_leg: ["ThighR","ShinR","FootR"],forward: vena.v3(0.0,0.0,1.0))?
```

`World.limb_rig` takes nodes and names directly, for a rig built in code. The directions of the bones do not matter. Other bones may sit between the named ones. A missing name, a chain in the wrong order or an uneven scale fails with a message that says which.

## Every tick

In `.AfterPhysics`: walk, place the model, animate, then correct.

```blood
let _ = w.walk(g.hero,mut g.walker,intent,dt)
let step = g.walker.step_offset
let _ = w.transforms.edit(g.body.root) { t => t.translation.y = step-HIP }
let tick = g.animator.tick(mut w,g.body.nodes,dt)
g.limbs.tick(mut w,vena.LimbGoal {
    grounded: g.walker.grounded, speed: g.walker.velocity.length(),
    aim: if aiming { .Some(target) } else { .None },
},dt)
// Sockets and hits from here on see the corrected pose.
```

- **Sockets.** `World.socket` reads the bones as they are at that moment. After `limbs.tick` it returns the corrected pose, before it the plain animation. Read hit volumes and the point a bolt leaves from after it.
- **The model's height** has to be set in the same tick, before `limbs.tick`. The feet are measured against `rig.root`, so a height that is written in `.Update` puts them in the wrong place.
- Call `limbs.snap()` after a respawn. A jump of more than two metres in one tick does it by itself.

## Feet

The part that is planted is the ball of the foot, so the heel can roll up at the end of a step. A foot is planted when the animation holds it low and still against the ground. From then on it keeps one spot and one heading on whatever it stands on, moving platforms included, until the animation lifts it.

- **Hips** sink only as far as the lower foot needs, and never faster than 1.5 m/s.
- **Slopes** tilt the foot. Across the edge of a step it stands flat on the higher part.
- **Turning on the spot** moves one foot at a time with a small step.
- **In the air** the correction fades out within 0.1 s.
- **At speed** feet stop being planted above 3.5 m/s and still follow the height of the ground. Between 5 and 8 m/s that fades out too.

Settings are in `limbs.feet`, in metres, seconds and radians.

| Setting | Default | What it does |
|---|---:|---|
| `mask` | all layers | What feet can stand on. **Put characters on a layer of their own and leave it out**, or feet step onto other characters |
| `reach_up`, `reach_down` | 0.6, 0.36 | Where to look for ground, from the model's origin |
| `max_drop` | 0.36 | Farthest the hips sink |
| `max_tilt` | 0.7 | Farthest a foot tilts |
| `ball` | 0.14 | From below the ankle to the ball of the foot. Set it for the rig |
| `plant_height`, `plant_speed` | 0.025, 0.9 | How low and how still a foot must be to count as planted |
| `max_slip`, `max_twist` | 0.22, 0.6 | How far the body moves or turns before a planted foot takes a step |
| `plant_below` | 3.5 | No planting above this speed |
| `full_speed`, `zero_speed` | 5, 8 | Where the rest fades out |
| `fade`, `hip_smoothing` | 0.1, 0.08 | Times for landing, and for the hips |

## Aim

While `LimbGoal.aim` holds a point, the spine takes 30 % of the turn, the chest 40 %, and the arm turns until the line from its shoulder to `tip` meets the point. Play a clip that holds the arm out in front. From an arm that hangs down, `max_arm` stops it short.

Limits are in `limbs.aim`: `max_yaw` 1.3, `max_pitch` 1.0 and `max_arm` 1.2 radians. `spine` and `chest` set the shares. A target behind the back holds the side it was on. Turn the body to follow it. `smoothing` (0.05 s) is the lag behind a moving target, and `fade` (0.18 s) raises and lowers the aim.

## Reach

`World.reach` bends any two bones so their end meets a point, for a hand on a lever.

```blood
w.reach(vena.Limb { upper, lower, end: hand },lever,vena.v3(0.0,-1.0,0.0),weight)
```

`bend` is the direction the elbow or knee points in. Out of reach, the limb points at the target and stops just short of straight. Too close, it folds and stops. The hand keeps its rotation. Call it after `limbs.tick`, on bones the animation writes in every tick. `two_bone` is the same solution on plain points.

## Clips that fade from the world

`Animator.tick` writes every bone from the rest pose, so corrections never add up. If something else animates the model, `limbs.tick` first takes back its own changes on every bone that nothing has written since. Before `Clip.apply` with a weight below 1, call `limbs.restore(mut w)` so the clip fades from the animation and not from the corrected pose.

## Checkpoints

`Limbs` is plain data. Copy it with the rest of the game. If the bones are not part of the checkpoint, call `restore` before putting an older copy back.

## Limits

- Up is +Y. Lean the bones, not the model's root.
- Swinging feet look 0.08 s ahead for the next stair. On 17 cm steps at 3 m/s a toe can still clip the edge by up to 7 cm. The animation alone sinks 15 cm.
- Settings are in metres and do not scale with the rig.
- Feet do not avoid walls or each other.

## Cost

20 characters that walk, plant and aim, on one core of an AMD EPYC cloud machine, release build:

| Other bodies in the world | Median per tick | 95th percentile |
|---:|---:|---:|
| 1 | 0.07 ms | 0.09 ms |
| 100 | 0.17 ms | 0.18 ms |
| 400 | 0.45 ms | 0.48 ms |
