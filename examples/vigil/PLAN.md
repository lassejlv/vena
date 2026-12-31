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

The two lanterns, the brazier and the staff light up during play. `look.blood` adds them. The brazier should cast shadows as well.

An `area` object is a box with its own air: `undercroft.ambient`, `.fog`, `.exposure`, `.bloom`, `.shadows` (how far the sun's shadow map reaches), `.wind`, `.room` and `.staff` (how bright the staff burns by itself, so the player stands out in the dark). `dark` lies inside the undercroft, from z 63.5 to 55. The dark there is on purpose: only the caps, the staff and the grille ahead.

The picture has one air, so it changes over a second as the camera moves from one area to the next. `air.blood` burns the 15 lights that matter most around the player, and the staff makes 16, which is what the lowest quality draws. A light fades out before it loses its place.

For the next wave:

- Shadows for lamps: `Light.shadow` in `course.blood`, from the setting `key.shadow` and `day.shadow`.
- Reflections: the wet floor and the puddles (role `pool`) are dark until there is something to reflect.
- Exposure that adapts, or air per place: replace `breathe()`.

## Materials

`art/textures.py` makes five sets: stone, wet, metal, wood and cloth. Run it with `uv run examples/vigil/art/textures.py`. 15 PNG files, 2.3 MB in all, 512 pixels for stone, wet and wood and 256 for metal and cloth.

| File | Holds |
|---|---|
| `NAME_color.png` | sRGB color |
| `NAME_normal.png` | Tangent-space normal, green up |
| `NAME_surface.png` | Linear: green is roughness and blue is metal, like glTF. Red is occlusion, which the renderer ignores today |

The level names them. Its `color` is a tint over the color map: what a material should look like, divided by the average of the map. `surfaces.blood` gives every object coordinates in metres, u to the right and v down and never mirrored, so all maps tile at one size. It also builds the stones of walls, floors and vaults, the cloth and the moss.

## Sound

Sources are objects with the role `sound-flame`, `sound-drip`, `sound-hum` or `sound-draught`, and settings for volume and reach. The undercroft has a low room tone, drips over its puddles and flames. The court has wind. Every request has the fields of the shared mixer: a place, `near`, `reach`, `blocked`, a bus and a priority. `hearing.blood` turns them into a volume and a side until that mixer is merged.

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

Subtitles and captions go through the calls of `vena.Subtitles`. `captions.blood` stands in for them until the shared ones are merged. The guard says nothing new until the last line has been read, and a warning clears what is there.

One gap: before it hunts, a guard outside the picture shows nowhere. It is on patrol then and does no harm.

## Pictures

`review/ruin.path` is the camera path for `vena-review`: 21 frames in the order of the run, eight indoors and thirteen outdoors. Six of them have something bright in front of a fighter, and sixteen check the outline of the player, the guard or both.

```sh
./build/vigil --demo --review examples/vigil/review/ruin.path --review-out build/frames
./build/vena-review outline examples/vigil/review/ruin.path build/frames
```

There are no stored references yet, because the next wave changes every frame. `scripts/review.sh update` makes them.

After a change to the level, record the run again, pin its fingerprint in `route_tests.blood`, and look at the times of the last seven frames, which follow the fight. `gallery.replay` was played in a window by a script. If only the look of the level changed, its input still fits and only the hash in its third line has to follow.
