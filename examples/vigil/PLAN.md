# Vigil: light, sound and pictures

The two areas are where the engine's look and sound are judged. This is what belongs where, and which file says so.

| Area | Where | What it is for |
|---|---|---|
| Undercroft | z 79 to 47, floor at -5.4 | A hall with lamps and a wet floor, a dark passage with glowing caps, a lamp to light, a grille, stairs up |
| Court | z 47 to -27 | The fight. Its walls, gates, patrol and numbers are as they were |

## Light

Lights are objects in `ruin.level.json` with a role. Each kind shares its settings, such as `lamp.power`. Colors are linear, ranges in metres.

| Role | Kind | How many | Shadow | Notes |
|---|---|---:|---|---|
| `light-key` | A lamp that carries a room | 2 | Yes | In the middle of the hall, and the lamp that the player lights |
| `light-lamp` | Any other flame | 6 | No | Two in the hall, four in the court |
| `light-glow` | Glowing caps | 8 | No | Five under the court, three in shaded corners above |
| `light-day` | Daylight in the stairwell | 1 | Yes | Stands in for light from the sky |
| `sun` | The sun | 1 | Yes | Its position is its direction |

The two lanterns, the brazier and the staff light up during play. `look.blood` adds them. The brazier casts shadows as well. All lights burn at once, and the renderer draws each where it reaches. When more ask for a shadow than the quality allows, the lamp that the player lights comes first, then the brazier. Bowls and brackets under a flame cast no shadow, because a flame a hand above them would throw one as wide as the room.

- **The sun** casts shadows up to `sun.shadows` metres from the camera.
- **Light from all sides** comes from the sky, `sky.ambient` strong. The undercroft has its own, in the `areas` of the level: the whole of it, the dark passage, and a narrow one at the stairs that fades over 3.4 m, so that the way out turns bright step by step. Its puddles and wet stones reflect `undercroft_around.png`, a painted picture of the hall and not the hall itself.
- **The eye** gets used to the light between 0.7 and 1.7 times. That is less than the engine allows, so the undercroft stays dark and the court stays bright.
- **Smoothing** over frames is off. Measured in the fight, with a pane of glass in front, 10 to 14 percent of the old picture was still there a few frames after a bolt and a hit, and `vena --check-picture` allows 6. Lunges, block sparks and blows on the player stayed under 4.

An object with the role `area` is a box with its own air: `undercroft.fog`, `.bloom`, `.wind`, `.room`, `.staff` (how bright the staff burns by itself, so the player stands out in the dark) and `.motes` (specks of dust for each second). `dark` lies inside the undercroft, from z 63.5 to 55. The dark there is on purpose: only the caps, the staff and the grille ahead. The air changes over a second as the camera moves from one to the next.

## Effects

`effects.blood` has all of them. Flames, embers, smoke and dust are particles, the weapons and bolts draw trails, and blows leave marks: cracks where the maul meets the floor or a weapon meets stone, a scorch where a bolt lands. They stay for a minute. Both fighters are a `Figure`, so nothing bright covers them. The pause menu stops the effects, and a new game starts without any.

## Materials

`art/textures.py` makes five sets: stone, wet, metal, wood and cloth. Run it with `uv run examples/vigil/art/textures.py`. 15 PNG files, 2.3 MB in all, 512 pixels for stone, wet and wood and 256 for metal and cloth. It also paints `undercroft_around.png`.

| File | Holds |
|---|---|
| `NAME_color.png` | sRGB color |
| `NAME_normal.png` | Tangent-space normal, green up |
| `NAME_surface.png` | Linear: green is roughness and blue is metal, like glTF. Red is occlusion, which the renderer ignores today |

The level names them. Its `color` is a tint over the color map: what a material should look like, divided by the average of the map. `surfaces.blood` gives every object coordinates in metres, u to the right and v down and never mirrored, so all maps tile at one size. It also builds the stones of walls, floors and vaults, the cloth and the moss.

## Sound

Sources are objects with the role `sound-flame`, `sound-drip`, `sound-hum` or `sound-draught`, and settings for volume and reach. The undercroft has a low room tone, drips over its puddles and flames. The court has wind. Every request goes to the shared mixer with a place, `near`, `reach`, a bus and a priority. `hearing.blood` says how much of the level stands in between.

### What the guard says

The voice is made in `voice.blood`. The vowels are swapped, so it keeps the rhythm of the line and no words. The subtitle is the line. A warning cuts off anything less important.

| Line | When | What it tells the player |
|---|---|---|
| Who walks there? | It notices something | Stop or hide |
| You. Not one step more. | It has seen the player | The fight begins |
| Get back! | It raises the maul for a sweep | Step back |
| Step aside! | It raises the maul for a lunge | Step to the side |
| My front is iron. | It blocks | Wait for an opening |
| Up, heavy thing. Up. | A blow has missed | This is the opening |
| You found the gap. | It is hit | That worked |
| Where did you go? | It lost the player | It is searching |
| Shut it, then. I walk round. | A gate moves while it hunts | It comes the other way |
| Only the wind. | It gives up | It is back on patrol |
| The watch is yours. | It falls | Light the brazier |
| Lie still. It is over. | The player falls | Back to the last lantern |

### With the sound off

Every sound that says something also shows:

| Sound | On screen |
|---|---|
| The guard's lines | Subtitle |
| Its steps | Its light and body. Out of the picture while it hunts: the caption "Heavy steps" and where they come from |
| Its wind-up | The weapon goes up and its light flares red. Out of the picture: the caption "A maul goes up" and where |
| The two notes when it notices | Its light turns from green to amber to red, its health appears, subtitle |
| Weapon through the air | A bright trail behind the weapon |
| A hit on the guard | It flashes, sparks, its health drops |
| A hit on the player | Red edges, the health drops, the camera shakes |
| A block | White sparks, a ring, "It guards its front. Swing after its blow" |
| A miss on the floor | Dust, subtitle |
| A cast, and one too soon | A bolt, or grey smoke. The light of the staff is out until it is ready |
| Stone hit by a weapon or a bolt | Sparks and dust |
| The lever | The bar goes down and the pointer turns to the gate that opens |
| A gate or the grille moves | The caption "A gate goes up" and where. The lever's pointer keeps showing which one |
| The lamp catches | A flame, sparks, the room lights up, the grille rises |
| A checkpoint | The lantern is lit, sparks, full health |
| The brazier refuses | "The guard still stands" |
| Defeat, the guard's fall, the fire | The body falls and the picture goes black, dust, flames |

Jumps, landings and the player's own steps repeat what the picture shows. Drips, flames, hum, draught, wind and room tone say nothing.

Subtitles and captions are `vena.Subtitles`. The guard says nothing new until the last line has been read. A warning cuts that line short and leaves the captions.

One gap: before it hunts, a guard outside the picture shows nowhere. It is on patrol then and does no harm.

## Pictures

`review/ruin.path` is the camera path for `vena-review`: 21 frames in the order of the run, eight indoors and thirteen outdoors. Six of them have something bright in front of a fighter, and sixteen check the outline of the player, the guard or both.

```sh
./build/vigil --demo --review examples/vigil/review/ruin.path --review-out build/frames
./build/vena-review outline examples/vigil/review/ruin.path build/frames
```

The stored references are in `review/ruin`, `ruin-medium` and `ruin-low`, one folder for each quality. After a wanted change, `scripts/review.sh update` draws them again.

After a change to the level, record the run again, pin its fingerprint in `route_tests.blood`, and look at the times of the last seven frames, which follow the fight. `gallery.replay` was played in a window by a script. If only the look of the level changed, its input still fits and only the hash in its third line has to follow.
