# Vena 3D physics

The solver is original Blood code under [vena/src/physics](../vena/src/physics/), integrated through [Physics.step](../vena/src/physics.blood). It runs on CPU without a graphics context or an external physics library. The same solver drives Apple silicon, Windows x64, and Linux x64 builds.

## Play with the solver

```sh
blood run lab.main --release
```

| Station | Input | What to watch |
|---|---|---|
| 1 · Impact | Click to aim or Space to fire through the center | A fast sphere hits 48 individual crates. An off-center strike imparts spin |
| 2 · Cradle | Space or click to excite an end ball | Ten distance constraints suspend five balls. Momentum transfers through their contacts |
| 3 · Rotor | Space or click to reverse the motor | A powered hinge sweeps through boxes, capsules and spheres |
| 4 · Traverse | WASD or arrows, Space to jump | The capsule must clear stairs, a jump and a sensor. The green ramp uses triangle collision |

Shift-drag a dynamic object in stations 1–3 to pull it at the picked point. Right-drag to orbit and scroll to zoom. R resets, P pauses, N advances one fixed tick while paused, B toggles the physics overlay, and Tab toggles frame statistics.

![Rotor with wireframes and contact normals](physics-debug.png)

## Put a rigid body in a game

Use metres, kilograms, seconds and radians. Y points up. Gravity defaults to −9.81 m/s². Spawn physics bodies as root entities and attach visual children under them.

```blood
let floor = world.spawn(vena.at(0.0, -0.5, 0.0))
assert world.add_body(floor, half: vena.v3(10.0, 0.5, 10.0))

let mesh = world.assets.add_mesh(vena.sphere(0.35))
let paint = world.assets.add_material(vena.Material { color: vena.srgb(0xff602c) })
let ball = world.spawn_mesh(mesh, paint, vena.at(0.0, 3.0, 0.0))
assert world.add_body(ball, shape: .Sphere(0.35), motion: .Dynamic,
    inverse_mass: 0.5, restitution: 0.62, friction: 0.48, ccd: true)
let _ = world.apply_impulse_at(ball, vena.v3(4.0,0.0,0.0), vena.v3(0.0,3.3,0.0))
```

The example ball has mass 2 kg. The impulse changes velocity immediately and applies torque because the point of application is above its center. For thrust over time, call `apply_force_at` every fixed tick. Accumulated forces and torques clear at tick end. For direct control, call `world.physics.bodies.edit(entity) { body => ... }`. Use `body.wake()` when editing the pose of a sleeping body.

### Motion modes

- **Static** bodies stay fixed. They can support and redirect moving bodies.
- **Kinematic** bodies are driven by velocity or `world.set_kinematic_target(entity, pose)`. A target derives a linear and angular velocity for the next step so it can move other bodies. The target is consumed after one tick.
- **Dynamic** bodies integrate gravity, force, torque, and damping. Their inverse mass must be positive. `lock_rotation` keeps a player upright. A uniform-density primitive can derive its mass with `body.set_density(density)` before insertion.

### Collider choices

| API | Geometry |
|---|---|
| `half: vena.v3(x,y,z)` | An oriented box with the given half-extents |
| `shape: .Sphere(r)` | A solid ball |
| `shape: .Capsule {radius:r, half_length:h}` | A local Y segment with a round cap at either end. Total height is 2 × (h + r) |
| `shape: .Plane` | A static half-space whose outward normal is local +Y |
| `world.add_compound` | Multiple boxes, spheres or capsules on one rigid body |
| `world.add_mesh_collider` | A static, two-sided triangle surface indexed by a bounding-volume hierarchy |

Primitive dimensions are independent of visual scale. `offset` is measured in local coordinates and rotates with the body. For static meshes, the loader bakes the current scale when it builds the tree. Rebuild the collider after changing scale. A triangle surface is hollow. Prefer a low-detail collision mesh for large environments.

```blood
let e = world.spawn(vena.at(0.0, 4.0, 0.0))
let parts = [
    vena.Collider { shape: .Sphere(0.3), offset: vena.v3(-1.0,0.0,0.0) },
    vena.Collider { half: vena.v3(1.0,0.12,0.12) },
    vena.Collider { shape: .Sphere(0.3), offset: vena.v3(1.0,0.0,0.0), density: 2.0 },
]
assert world.add_compound(e, parts, motion: .Dynamic, inverse_mass: 0.25)
```

Relative densities locate the center of mass. Vena rotates each piece's tensor and applies the parallel-axis theorem to include the offset. Overlapping parts contribute mass separately. Collision layers, material coefficients, and sensor state are shared by all pieces.

### Levels built from pieces

Floors, walls and ramps can be split across boxes, compounds and meshes. Where two fixed pieces meet, a mover touches the surface and not the hidden edge, so it does not trip, hop or lose speed. This holds inside one mesh and between separate bodies, at any tilt.

- Line up neighbouring faces to within 2 mm. A larger lip is a real step.
- Overlap pieces or let them touch. A gap wider than a few centimetres is a real gap.
- Faces of a mesh do not have to share vertices. Matching vertices are the fastest case.
- Dynamic bodies are not treated as level pieces. A crate sliding across a row of loose crates can still catch on them.

Vertices are matched once, when `add_mesh_collider` builds the tree. 100,000 triangles took 0.12 s on a cloud x64 machine.

## Joints and motors

Anchors are local offsets from each center of mass. At creation, Vena records the relative orientation. The hinge and slider axes live in A's local frame. Positive motor speed moves B relative to A.

```blood
let pivot = world.spawn(vena.at(0.0, 2.0, 0.0))
assert world.add_body(pivot)
let blade = world.spawn(vena.at(0.0, 2.0, 0.0))
assert world.add_body(blade, motion: .Dynamic, half: vena.v3(2.0,0.1,0.2))
let joint = world.add_joint(pivot, blade, kind: .Hinge,
    axis: vena.v3(0.0,1.0,0.0), motor: vena.Motor {speed: 2.0, max_force: 80.0})
if joint is .Some(id) {
    let _ = world.physics.set_motor(id, speed: -1.0, max_force: 80.0)
}
```

- `.Ball` locks two anchor points together while allowing rotation. `.Fixed` also locks orientation.
- `.Distance(length)` holds a fixed separation. `.Spring {rest,stiffness,damping}` uses a compliant velocity row.
- `.Hinge` permits one angular degree of freedom. `.Slider` permits one linear degree of freedom. Supply `limits: .Some(vena.Limits {min: ..., max: ...})` to constrain the coordinate. Hinge angles wrap at ±π. `max_force` is a torque cap for a hinge.
- `world.physics.joint_coordinate(id)` reads the last coordinate. `remove_joint` explicitly disconnects a pair. Removing a body invalidates its attached joints. Connected bodies ignore each other by default. Set `collide_connected: true` to enable contact.

## Queries, events and character movement

```blood
let ray = world.camera.ray(frame.input.x, frame.input.y, frame.input.aspect)
if world.cast(ray, distance: 25.0) is .Some(hit) {
    let _ = world.apply_impulse_at(hit.entity, ray.direction.mul(3.0), hit.point)
}
```

- `world.cast` tests an exact ray. A nonzero `Query.half` sweeps an axis-aligned box. `world.sweep(body, start, delta)` translates an oriented primitive. `Hit.point` is the witness on the contact surface, while `Hit.position` is the query center at impact.
- `world.overlaps(body, pose, mut results)` fills a reusable vector. All query methods accept an optional `Query` with `mask`, `ignore`, and `sensors`. Query masks test a target's layer. Pair collision requires both bodies' masks to accept the other layer.
- Read `world.physics.contacts` during `.AfterPhysics`. A contact reports a representative point, normal pointing from B to A, penetration, manifold point count and accumulated normal impulse. Multiple contributions to the same body pair share one summary. `contact.other(entity)` recovers the opposite handle.
- Read `world.physics.events` for `.Started` and `.Stopped` edges. A sensor reports contact without an impulse. A trigger crossed inside a continuous collision slice appears for that tick, then stops on the next tick without overlap.
- For a kinematic capsule, pass this tick's **displacement** to `world.move_character`. It performs sweep-and-slide, bounded step-up with clearance, slope checks and a downward grounding probe. Use its returned `Movement` for floor, wall and ceiling status. The game supplies jump speed, gravity and input. `vena.Walker` does all of that for a person on foot, see [characters](character.md). For the bare call, see [Traverse](../examples/lab/src/traverse.blood).

## Stability and profiling

The app calls the solver between FixedUpdate and AfterPhysics. Its default rate is 60 Hz. The lab uses 120 Hz. For headless tests, call `world.physics.step(mut world.transforms, dt)` directly.

1. Gather dense working state. Compute world-space inverse inertia and integrate linear and angular velocities.
2. Run sweep-and-prune on the widest spatial axis. Filter layers and connected bodies. Use closest witnesses for round shapes, separating axes and clipped contact faces for boxes, and a tree traversal for meshes.
3. Group touching dynamic bodies and joints into islands. Warm-start persistent nearby contacts. Solve normal impulses, a two-dimensional friction disk, joint constraints, limits and motors. A separate position solve corrects overlap.
4. Sleep quiet islands and emit one pair summary plus transition events. Preallocate with `physics.reserve(bodies,pairs,points)` when the expected workload is known.

| Setting | Default | Use |
|---|---:|---|
| `substeps` | 1 | Increase for small objects or rapid motion |
| `velocity_iterations` | 10 | Increase for chains or large mass ratios |
| `position_iterations` | 6 | Increase to reduce penetration and joint drift |
| `bounce_threshold` | 0.65 m/s | Suppresses small resting bounces |
| `sleep_after` | 0.55 s | Quiet time before island sleep |
| `max_ccd_steps` | 8 | Caps time-of-impact slices per substep |

A tower of 12 equal crates settles and sleeps at the default settings. Contacts and joints start each tick from the push they needed last tick, and flat contacts keep corners that hover up to 1 cm off the surface so that a pile does not flicker as it rocks. Those corners count in `Contact.points`. Keep mass ratios between stacked bodies modest: a crate resting under one 100 times its mass still topples.

Continuous collision detection is opt-in with `ccd: true`. It uses conservative advancement with bounds on relative translation and angular motion. The solver limits individual searches to 48 iterations and stops the step where an unfinished search got to. A body that already touches something may sink up to 2 cm, or a quarter of its smallest half-size, before the step is cut. This keeps rolling and sliding cheap while a spinning corner still cannot swing through a wall. Mark the fast body or the fast platform, either one is enough. If the slice budget is exhausted it clamps the remaining motion for that substep and increments `stats.ccd_clamps`. Check this counter in dense high-speed scenes. Extreme angular velocities, geometry only millimetres thick and large mass ratios still need application-specific tests.

### Compare two runs

A trace writes every contact and the state of every moving body as text, one block per tick. It is off by default and then adds no work or allocation to a step.

```blood
world.physics.start_trace()
world.physics.trace_note("input right jump")   // optional, one line of your own
// step the world
let text = world.physics.stop_trace()
if vena.compare_traces(good, text) is .Some(split) {
    std.sys.Stdio.eprintln("tick ${split.tick}, line ${split.line}\n  ${split.a}\n  ${split.b}")
}
```

```text
vena physics trace 1
note input right jump
tick 0 dt 0.008333334 dynamic 1 asleep 0 rows 4 clamps 0
fixed 0:1 at 0.0 -0.5 0.0 turn 0.0 0.0 0.0 1.0
body 1:1 at 0.0 0.4 0.0 turn 0.0 0.0 0.0 1.0 v 1.0 0.0 0.0 w 0.0 0.0 0.0 grounded
touch 0:1 1:1 n 0.0 -1.0 0.0 at 0.0 0.0 0.0 depth 0.0007 points 4 impulse 0.08
start 0:1 1:1
```

Bodies are named by entity slot and generation. `fixed` pieces appear on the first tick only, `driven` marks kinematic bodies, `sense` a sensor contact, and `start` and `stop` the events. Numbers are printed so that they read back exactly, so two runs of one build from the same start give the same bytes. `compare_traces(a, b, 0.001)` allows a difference per number, for comparing builds or machines. A moving body takes about 200 bytes a tick. Recording stops with a `full` line after 16 MiB, or at the limit you pass to `start_trace`. The physics has no file access, so save the text yourself.

Enable the overlay by calling `world.debug_physics(frame.input.aspect)` after `hud.clear()`. Teal lines show active colliders, blue sleeping bodies, gray static geometry, yellow sensors and joints, and pink contact normals.

```sh
blood run lab.main --release -- --verify
blood run lab.main --release -- --bench 1000
blood run lab.main --release -- --scene motor --debug --time 2.5 --snapshot rotor.png
```

The implementation is single-threaded and uses 32-bit floats. Dynamic concave meshes require compound approximations. Arbitrary convex hull generation, vehicles, soft bodies, fluid simulation, and bitwise network determinism remain outside the current solver.
