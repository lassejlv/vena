# Effects

Particles, trails, marks on surfaces and see-through meshes. They are only for the eyes: physics and fixed ticks never read them, and they take no random numbers from the game. Nothing is loaded, stored or drawn until a game uses one.

```sh
blood run gallery.main --release -- --scene effects   # everything on this page
blood run gallery.main --release -- --scene compare   # small meshes on the left, this system on the right
```

## Particles

An `Emitter` is plain data. Keep it in a function or a constant of the game.

```blood
priv fn sparks() -> vena.Emitter {
    vena.Emitter {
        burst: 40, life: 0.5, vary: 0.4, size: 0.04, size_end: 0.01,
        color: vena.srgb(0xffd9a0).mul(12.0), color_end: vena.srgb(0xff7a20).mul(6.0),
        spread: 4.0, gravity: 7.0, drag: 3.0, stretch: 0.03, glow: 1.0,
    }
}

world.effects.burst(sparks(), vena.Transform { translation: hit.point })

let smoke = world.effects.emit(vena.Emitter { rate: 8.0, life: 3.0, size: 0.3, size_end: 1.1, sprite: .Puff, opacity: 0.5 }, pose)
world.effects.place(smoke, new_pose)   // every frame, if it moves
world.effects.stop(smoke)              // what is in the air lives on
```

| Want | Set |
|---|---|
| Smoke, dust | `glow: 0`. It is lit by the sun with its shadow, the lamps and the sky, and covers what is behind it |
| Sparks, magic | `glow: 1`. It adds light. Colors above one bloom |
| Fire | `glow: 0.85` or so |
| Streaks | `stretch`, in seconds of flight |
| Rain, snow, floating dust | a large `area`, `warm: true`, and `place` at the camera |
| A texture | `texture` with `sprite: .Flat`. `cells: 4` plays a sheet of 4 by 4 pictures over the life |

- **The frame rate does not matter.** Where a particle is follows from its age by formula. A burst for an event of a fixed tick can say how long `ago` it was.
- `seed` picks the pattern. With 0, each emitter gets the next one.
- `world.effects.pace` slows effects down or stops them, for a pause. `shown = false` hides them.
- At most `limit` particles exist, 8192 by default. The oldest make room.
- `App.step` lets time pass for you. With a loop of your own, call `world.effects.advance(seconds)` once a frame.

## Trails

```blood
let trail = world.effects.add_trail(vena.Trail { life: 0.25, color: vena.srgb(0xbfe0ff).mul(3.0) })
world.effects.lead(trail, tip)          // a point: a ribbon that faces the viewer
world.effects.sweep(trail, grip, tip)   // an edge: the surface it sweeps over
world.effects.lift(trail)               // the stroke ends and fades
```

Call `lead` or `sweep` every frame while the weapon draws. The trail is a curve through those points, cut at fixed moments, so 30 frames per second give the same arc as 144.

## Marks

```blood
world.mark(vena.Decal { size: 0.8, life: 30.0 }, hit.point, hit.normal)
world.mark(vena.Decal { size: 0.8 }, at, normal, turn, .Some(ferry))   // on something that moves
```

A mark is cut out of the triangles it lands on, once. It bends round a column, ends at an edge and moves with its owner. It lands on scenery: meshes without a body or with a static one. It never lands on skinned meshes, on children of a moving body, on see-through or cut-out materials, or on a [figure](#keep-a-fight-readable). `false` means there was nothing to mark. At most `mark_limit` exist, 128 by default, and the oldest fade as new ones come.

A mark has the smooth normal of the mesh. The relief of a normal map shows through as far as the mark is not opaque.

## See-through meshes

```blood
vena.Material { color: vena.srgb(0x3f8fd0), roughness: 0.08, opacity: 0.35, blend: .Alpha }
```

`opacity` alone changes nothing. In a level file, a material with `"opacity": 0.35` is see-through. In a GLB, one with `alphaMode` `BLEND`. `.Additive` only adds light.

- Set `double_sided` on closed shapes such as bottles. Their back is drawn first, then what is inside, then their front.
- Particles, trails and see-through meshes are sorted together. For up to 64 of them, with closed two-sided ones counting twice, flat panes are compared by which side of the pane something is on, so a wide window seen at an angle is right as well. Panes that cut through each other, and hollow shapes that cover themselves, are not.
- See-through meshes cast no shadow, and soft particles do not fade at them.

## Keep a fight readable

```blood
world.effects.figures.push(vena.Figure { entity: player, height: 1.8, radius: 0.4 })
```

Whatever would cover the capsule thins out. A large flash keeps `keep` of its strength in front of the figure (6 percent), sparks about a quarter. Behind and beside the figure they stay as they are. A frame looks after four figures. Those in front of the list win.

## What it costs

| Setting | Low | Medium | High |
|---|---|---|---|
| Share of particles drawn | 0.35 | 0.7 | 1 |
| Marks drawn | 32 | 64 | 128 |
| Particles fade at surfaces | no | yes | yes |

- **Draws:** one for all particles and trails together. Every see-through mesh between them, and every change of texture, starts another. Marks take one for each texture in a row.
- **Memory:** 128 bytes for each quad and frame, so 256 KB for 2,000 particles.
- **Texture reads per covered pixel:** one for the color, one more for `.Puff`, one for soft edges, and the reads of the sun's shadow when `glow` is below 1. No loop over lamps: the processor adds them up once for each particle.
- **Soft edges** need the motion pass, which draws the opaque meshes once more and keeps 12 bytes per pixel. It runs only while a particle with `soft` above 0 is in view.
- **See-through meshes and marks** cost as much per pixel as any lit surface, on top of what is behind them.
