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

An `area` object is a box with its own air: `undercroft.ambient`, `.fog`, `.exposure`, `.bloom`, `.shadows` (how far the sun's shadow map reaches), `.wind` and `.room`. `dark` lies inside the undercroft, from z 63.5 to 55. The dark there is on purpose: only the caps, the light of the staff and the grille ahead.

Today the renderer takes four lights and one air. `air.blood` picks the three lights that matter most around the player and fades each one out before it loses its place. The fourth goes with the staff. The way out:

- More lights: raise `SHOWN`, or hand all of `burning()` to the world.
- Shadows for lamps: `Light.shadow` in `course.blood`.
- Air per place, or exposure that adapts: replace `breathe()`.

## Materials

`art/textures.py` makes five sets: stone, wet, metal, wood and cloth. Run it with `uv run examples/vigil/art/textures.py`. 15 PNG files, 2.3 MB in all, 512 pixels for stone, wet and wood and 256 for metal and cloth.

| File | Holds |
|---|---|
| `NAME_color.png` | sRGB color |
| `NAME_normal.png` | Tangent-space normal, green up |
| `NAME_surface.png` | Linear: red is occlusion, green roughness, blue metal, like glTF |

`surfaces.blood` reads them from beside the level and binds all three. The level's color still decides the tone. The renderer shows only the color map today. Texture coordinates are in metres, u to the right and v down, never mirrored. The meshes have no tangents.

When the renderer multiplies the maps with `roughness` and `metallic`, set both to 1 in `load_claddings`. They hold averages now, because the maps are ignored.

## Sound

Sources are objects with the role `sound-flame`, `sound-drip`, `sound-hum` or `sound-draught`, and settings for volume and reach. The undercroft has a low room tone, drips over its puddles and flames. The court has wind. `placed()` in `sound.blood` works out volume and side, until the mixer does it.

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

Subtitles and captions go through the calls of `vena.Subtitles`. `captions.blood` stands in for them until the shared ones are merged. The game does not play a voice after `Subtitles.wait()`: the guard says nothing new until the last line has been read, and a warning clears what is there.

One gap: before it hunts, a guard outside the picture shows nowhere. It is on patrol then and does no harm.

## Pictures

`assets/views/vigil.views` holds 21 views in the order of the recorded run: eight indoors, thirteen outdoors. Six of them put something bright in front of a fighter. Each line has the fields of `ViewKey`.

```sh
vigil --replay examples/vigil/assets/replays/ruin.replay --views examples/vigil/assets/views/vigil.views --shots DIR
```

After a change to the level, record the run again, pin its fingerprint in `route_tests.blood` and check the times of the last seven views, which follow the fight.
