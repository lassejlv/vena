# Combat

`Combat` holds the rules of a fight: swings, bolts, health, protection, stagger and cooldowns. `Interactions` picks what a character can use and handles the button. Neither depends on an animation, and both run without a window.

## Use it

Keep a `Combat` in the game. Add each fighter with its hurtboxes, start moves in `.FixedUpdate`, and call `tick` once in `.AfterPhysics`, after the walkers, the animation and the limbs.

```blood
let hurtboxes: Vec<vena.HitVolume> = []
for (from,to,radius) in [(hips,head,0.18f32),(upper_leg,foot,0.1)] {
    if w.hit_volume(from,to,radius) is .Some(v) { hurtboxes.push(v) }
}
assert g.combat.add(w,g.hero,hurtboxes,team: 1,grace: 30)
```

```blood
priv fn orders(mut _w: vena.World, mut g: Game, f: vena.Frame) {
    if g.actions.pressed(f.input,"swing") {
        if g.combat.swing(g.hero,volumes: [g.staff],windup: 14,active: 8,recovery: 16) is .Some(_) { g.play_swing() }
    }
}

priv fn fight(mut w: vena.World, mut g: Game, f: vena.Frame) {
    for hit in g.combat.tick(w,f.time.delta) { g.shove(hit.victim,hit.direction.mul(hit.push)) }
}
```

The entity you add is the one with the physics body. A `HitVolume` follows any node, so hurtboxes and weapons can sit on bones. `World.hit_volume(from, to, radius)` builds a capsule between two bones, for example from `weapon` to `weapon_tip`. Sizes and offsets are in metres, whatever the scale of the model.

## Time

All times are whole fixed ticks, 60 a second by default. A call made between two ticks takes effect in the next one.

| Swing setting | Default | What it does |
|---|---:|---|
| `windup` | 14 | Ticks before the weapon hits. Cancelling here causes no hit |
| `active` | 8 | Ticks in which it hits |
| `recovery` | 16 | Ticks before the fighter can act again |
| `cooldown` | 0 | Ticks from the start until a move with this `name` can start again. A cancelled move still cools down |
| `damage`, `push`, `stagger` | 25, 4 m/s, 18 ticks | What a hit does |
| `walls` | all layers | Physics layers that shield a victim. 0 strikes through them |

The swing alone decides when it hits. The animation only moves the weapon, so it can restart, blend or be cut off without changing the hits. To line them up, set the times to match the clip, or place the clip at `age / total` from `state(entity).swing`.

## Hits

- One swing hits each victim at most once, and can hit several.
- The weapon and the hurtboxes are swept from the last tick to this one along the arc they turned through. A fast tip does not skip a thin target. A fighter that moves more than 2 m in one tick was teleported and is not swept.
- All blows of a tick are found before any damage is taken. Two fighters can hit each other in the same tick, whatever their order.
- Fighters on the same team cannot hurt each other. Team 0 stands alone and can be hurt by everyone.
- A solid body between the attacker and the point of contact blocks the hit. The bodies of fighters do not.
- `direction` is level for a swing, from the attacker to the victim, and along the flight for a bolt. Combat never moves anyone. Add `direction.mul(push)` to the walker's velocity yourself.

## Bolts

`shoot(owner, origin, direction)` sends a bolt from a point, usually the weapon tip. It flies straight at `speed` (22 m/s), hits the first foe or wall and stops, or fades after `life` (150 ticks). It ignores its owner and teammates, passes through a protected target, and keeps flying if its owner falls. The first tick also checks the way from the owner's body to the origin, so a staff that pokes through a wall cannot shoot past it.

Draw the entries of `combat.bolts`. Between ticks, subtract `velocity * delta * (1 - alpha)` from `position`, where `delta` is the length of a fixed tick.

## Protection, stagger and defeat

- `protect(entity, ticks, after)` starts a window without damage. For a dodge that is safe from its 3rd to its 12th tick, call `protect(hero, 10, 2)`. A weapon still touching the fighter when the window ends does hit.
- `Fighter.grace` opens such a window after every hit. Hits in the same tick all count.
- Stagger breaks off the victim's swing and refuses new moves until it is over.
- At zero health a fighter is defeated. It cannot act or be hit until `add` starts it over.

`state(entity)` returns health, stagger, protection, defeat and the current swing. `cooldown(entity, name)` returns the ticks left. `can_act(entity)` says whether a move could start now, apart from its cooldown.

## Events

`combat.events` holds what happened in the last tick and through calls since the one before: `Swung`, `Opened`, `Finished`, `Fired`, `Stopped`, `Hit`, `Evaded`, `Protected`, `Staggered`, `Ready` and `Defeated`. Use them in `.AfterPhysics`, after `tick`, for sounds, effects and reactions. In `.Update` they can appear twice or not at all.

## Prompts

```blood
assert g.uses.add(w,g.lever,text: "Pull the lever",offset: vena.v3(0.0,1.1,0.3))
```

```blood
let intent = vena.UseIntent { user: g.hero,eye,forward,pressed: g.actions.pressed(f.input,"use"),held: g.actions.down(f.input,"use") }
if g.uses.tick(w,intent) is .Some(e) && e == g.lever { g.open_gate() }
```

`tick` picks the best thing within `reach` and within `angle` of where the character faces, and returns the entity on the tick it is used. Nearer and straighter ahead is better, and the current choice keeps a small lead so that two close things do not flicker.

`prompt` holds the text, the world position, whether the button must be held, and the progress from 0 to 1. `Camera.project` turns the position into a place on the screen.

- `hold` is the number of ticks to hold the button. A hold starts with a press on the thing itself and starts over when the button is released or the thing slips away.
- Nothing solid may stand between `eye` and the point. The thing itself and its parents do not count, so put `offset` on the side it is used from.
- Set `enabled` through `uses.items.edit(...)` when a thing is used up, or change its `text`.

## Save and resume

`Combat` and `Interactions` are plain data. Clone them together with the rest of the game and the world's transforms, in the middle of a swing too, and put the copies back to resume. They store entities, so those entities must still exist.

## Limits

- Up is +Y.
- A path between two ticks is the shortest turn. A weapon that turns more than half a circle in one tick is swept the wrong way round.
- Bolts do not curve or fall, and hit one target.
- A wall that moves is checked where it is in this tick.
