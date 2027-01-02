# Navigation

`NavMesh` is the floor that agents can walk on, with the obstacles on it right now. `NavAgent` follows a route across it and gives a direction for `WalkIntent`. Both are plain data, so a copy of them is a checkpoint, and neither needs a window or a clock.

## Use it

```blood
let nav = vena.NavMesh.from_colliders(w)?          // once the level has loaded
let guard = vena.NavAgent.new(stop: 1.4)
```

```blood
// .AfterPhysics, once per fixed tick
let _ = g.nav.track(w,[g.gate])
g.guard.go(player)                                 // as often as you like
let way = g.guard.steer(g.nav,here,[player],f.time.delta)
let _ = w.walk(g.body,mut g.walker,vena.WalkIntent { direction: way },f.time.delta)
```

`here` can be the middle of the body or its feet. The last list holds the places of everyone to keep clear of, the player included.

## Where the mesh comes from

**From the level.** `NavMesh.from_colliders(world)` takes the tops of static boxes, ramps, stairs, compounds, planes and mesh colliders, and leaves out floor that is covered or too low to stand under. Spheres and capsules only block. Moving bodies and sensors are not part of it. Edges are exact, so a gap is as wide as it is in the level. Every flat top is floor, also that of a wall. Nothing leads there, so it does no harm.

**On the way with a level.** Building the mesh is the longest part of opening a level, 3 to 9 ms in Vigil. `begin_load` can do it on the thread that loads:

```blood
w.begin_load(path, .Some(vena.NavAhead { build: cfg, radii: [0.8] }))   // radii beside cfg.radius
let nav = w.take_nav(cfg) ?? vena.NavMesh.from_colliders(w, cfg)?        // once it is open
```

The mesh is the same. It knows the level's own bodies, so a game that adds static ones to those layers builds it afterwards.

**From a file.** `load_navmesh("levels/ruin.glb", "Nav")` reads the meshes on a node and below it. Without a name it reads the whole scene. `NavMesh.from_glb` does the same with bytes. Draw the floor up to the walls: agents keep their radius from its outer edges. Faces must point up. Vertices do not have to be shared, and edges may meet halfway. A bad face is refused with its number, its place and what to do:

```text
Navigation: triangle 12 of 'Nav' at (3.00, 0.00, -1.50) faces down. Flip its normal
```

| `NavBuild` | Default | |
|---|---:|---|
| `radius` | 0.4 | Kept from every wall. A little more than the body's 0.35, for turning at speed |
| `height` | 1.8 | Room needed above the floor |
| `step_height`, `max_slope` | 0.32, 0.80 | The same as in `WalkSettings` |
| `reach` | 0.5 | A point may be this much further than the radius from the mesh and still count |
| `mask` | all | Collider layers to build from |

Call `nav.prepare(0.6)` for agents of another size.

## Ask for a path

`nav.path(from, to, radius)` gives the corners from start to goal, or `None` when there is no way or an end is off the mesh. It is the shortest way on the plan, and every point of it is a radius from the walls, give or take 6 mm. Round corners are cut as octagons, up to 9% wider than the radius. The last point is the place nearest to `to`, so compare the two when it matters. `nav.nearest(point, radius)` gives that place alone.

## Obstacles

Pass everything that can stand in the way to `track` once per tick. It returns true when something changed. A gate that lifts higher than `height`, or that sinks below a step, no longer blocks. An obstacle only blocks: its top is not floor, so a lift does not carry a route.

An agent drops its route in the tick an obstacle lands on it. If the rest of its route is free, it keeps it, and only turns to another that is 15% and half a metre shorter (`keep`). When there is no way left it stands still, says `NoWay`, and sets off again as soon as one opens.

## Read the state

| `state` | |
|---|---|
| `Idle` | No goal |
| `Searching` | Standing until the first search is done |
| `Moving` | On the way |
| `Waiting` | Someone is in the way, or is let through a narrow place |
| `Arrived` | Within `stop` of the goal, or next to someone who stands on it |
| `NoWay` | The goal cannot be reached right now |
| `OffMesh` | The agent or its goal is not on the mesh, or its radius was not prepared |

`route()` lists the corners ahead. `halt()` forgets the goal.

## Several agents

In the open, agents pass each other on the right and slow down if they have to. Where two do not fit side by side, whoever is inside goes first, then whoever is closer, and the other stands beside the opening. Nothing is shared between agents. Each works it out from where the others are, so the order of the calls matters only for replays: keep it the same.

Someone who stands still in a doorway is waited for. An agent that has arrived does not move aside, so don't park one in a door.

## Budget

`steps` caps the search per agent and tick, 512 by default. Steps are counted and never timed, so the route is the same on every run and at any cap. An agent with a route keeps walking while it looks for the next.

On a cloud x64 machine, with a mesh of 2,070 triangles full of pillars:

| | |
|---|---:|
| Load the file and prepare one radius | 14 ms |
| 20 agents crossing the level, per tick | 0.23 ms, 1.4 ms at p99, 2.3 ms at most |
| 20 agents chasing one that never stops, per tick | 0.71 ms, 1.4 ms at p99, 2.4 ms at most |
| One whole `path`, average and worst of 200 | 0.47 ms, 12 ms |
| `track` when a gate moved, at most, and when nothing did | 0.34 ms, 0.0002 ms |

## See it

`world.debug_nav(aspect, nav, agents)` after `hud.clear()` draws the mesh in gray and blue, the room for an agent's middle in green, and the way ahead in yellow. An agent that makes room shows the way there in pink.

## Limits

- Lengths are measured on the plan. A route over a steep ramp counts as if it were level.
- No jumps, ladders or drops. Floor that can only be reached that way is an island.
- Everyone else is taken to be as wide as the agent itself.
- An agent sees every change to the mesh at once, wherever it is.
- Build cost grows with walls close together. Use a simple collision mesh or an authored file for a dense level.
