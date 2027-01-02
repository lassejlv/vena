# Vigil: the game, and its light, sound and pictures

## The way through the game

The fires that kept the dark away have gone out. The Warden climbs to light them again: out of the ground, through the flooded hall under the hill, up to the great beacon. Three levels, in the order of `CHAPTERS` in `chapters.blood`.

| Chapter | Level | What it asks for | New player | Autopilot |
|---|---|---|---:|---:|
| The Ruin | `ruin.level.json` | One guard, and a fight that is won in its openings | 5 min | 65 s |
| The Cistern | `cistern.level.json` | Three guards that are not worth fighting: dark, water, height, and fires as bait | 5 min | 35 s |
| The Crown | `crown.level.json` | Everything so far, against the Keeper | 5 min | 85 s |

The times for a new player are what the sections are built for. Nobody new has played it yet.

### What each section teaches

| Section | Teaches | How it says so | Time |
|---|---|---|---:|
| Opening | The goal: the tower with the great beacon, and the brazier on the way there | Four fires go out one after the other | 17 s |
| Undercroft | Look, run, use. A light opens the way | The grille, and light behind it | 1 min |
| Lane and ditch | Jump | The gap | 20 s |
| South court | The lever, and which gate is up | The pointer | 40 s |
| North court | Aim and cast, tell a sweep from a lunge, strike after a blow | The guard's lines and its weapon | 3 min |
| The fire | Fires are the goal, and the way on opens behind them | The wall sinks, the tower stands behind it | 20 s |
| Gallery | Look before walking. The door, the two dead fires and the three guards can all be seen from here | A scene of 8 s, then a parapet to look over | 30 s |
| Stair and bridge, or the stones | Flames give you away, the dark hides you. Two ways: a lit one past a guard, and a dark one with jumps | Lamps against glowing caps, the staff sinks to a glimmer in the dark | 1 min |
| The lever | A noise draws everyone. Pull and be gone | The two guards come across the bridge | 30 s |
| The basin | Water is loud and slow | Splashes, a hint | 40 s |
| The shrine | The ember: a bolt now lights what the hand cannot reach | One dead fire over a grille, with nobody around | 30 s |
| The landing | Fires are bait. Each one that wakes brings the guard to it, and both open the door | The door from the first scene | 1 min |
| The Crown, Watch | Read a blow and answer it, as with the guard. New: a ring over the floor | Each blow has its pose, its line and its time. The first ring does no harm | 1 min |
| The Crown, Dark | Walk without a sound, throw a noise, come from behind, drop a gate on it | It goes dark. A stone cracks, and it strikes there | 1 to 2 min |
| The Crown, Blaze | Stone against the gale, the ember for light to hurt it in | "You strike at the night. Bring light." | 1 to 2 min |
| The gift | It was never about killing | It kneels and holds the fire out. Take it, then light the beacon | 30 s |
| Ending | The great fire, and the others answer | Nine fires on the heights, morning | 21 s |

### Rules that only some levels have

| Rule | Where |
|---|---|
| **Dark.** In a level with the setting `dark.sight` a guard sees that far, 4.2 m. It sees 16 m if the player is close to a flame with a clear line to it, or aims. A guard that hunts sees 8 m | `in_light`, `fit_eyes` |
| **Water.** Shallow: slower, and heard at 3.6 m walking and 13 m running. Deeper than 1.25 m: black for a moment, then back on the last dry floor, without harm. Guards keep out of it while it is deep | `wade`, `footing` |
| **Dead fires.** Role `bowl`. A player who carries the ember lights them with a bolt. Who hears or sees one wake goes there | `kindle_afar`, `wake` |
| **Doors.** Role `door` opens when all bowls that name it burn, or at the end of the chapter if none does. Role `seal` stands open and shuts behind the player. `NAME.lift` is how far it moves | `move_story` |
| **The Keeper.** Role `keeper` instead of a guard, and `keeper-place` for where it walks when it knows of nobody. It may put bowls out, it holds up a gate that comes down on it, and it says how dark the place is | `summit.blood`, `keeper*.blood` |
| **More guards than one.** `Encounter.guard`, `foe`, `way` and `intent` belong to the one that matters most right now, the rest wait in `Encounter.others`. Each of them is brought to the front for its own turn | `trade`, `attend` |

### What carries over

`Progress` is everything that gets saved: the chapter, its last lantern, what the player carries, what burns or stands open, health, time and defeats. `Vigil.kept` holds the one of the last lantern and `Vigil.keeps` counts them. `start_at` starts from one. Every lantern heals, so health is always full there.

At the way out the picture goes black, `Vigil.bound` names the next chapter and the game stands still. The screens around the game have asked for the next level by then, in `watch_play`, as soon as the way out is open. They see the end in `chapter_over`, swap the levels in the dark and call `land`, which starts the chapter with what the player carried. Without those screens, in a demo or with `--chapter`, `cross` asks for the level and no tick runs until it is there. The player, the guards and the Keeper are spawned once and stay through every swap.

The stones of the next level are laid before it opens, sixteen meshes a frame in `prepare_land`, and the swap waits for them in the dark. On a cloud machine the swap costs the main thread 10 to 19 ms, half of it the navigation mesh. Software Vulkan then adds 200 to 380 ms while it lets go of the old textures.

Saves are written at every lantern and at the start of a chapter, by `World.saves` beside the game. They are in the `saves` folder next to the settings, and `SAVE_VERSION` goes up when `Progress` changes. After the last scene `Vigil.ended` is set, and the credits run.

R asks whether to go back to the last lantern. In a demo or with `--chapter` it starts the chapter over as it was entered.

### A quiet hand

Nothing says so, and nothing is counted on screen.

- From the second defeat since the last lantern, places with the role `rest` keep the encounter as a lantern does. There is one at the end of the bridge and one at the foot of the drowned stairs.
- From then on blows do less harm, down to 60 percent after the fourth, and a guard takes longer to be sure of what it sees.
- A lantern sets all of it back.
- At each change of its stage the Keeper gives some of the fire back. That heals, and is a place to come back to, for everybody. A saved game names the stage as `keeper-dark` or `keeper-blaze` in `lit`.

### Scenes

`staging.blood` has them: where the camera stands, for how long, and the few lines. They run in fixed ticks in the level itself. Jump, use or attack ends them. Nobody hunts while one plays. Recordings and tests play without them, `--story` turns them on for the autopilot.

### The camera in small rooms

With room behind the player, `frame_both` in `look.blood` stands the camera back and a little aside, and goes up in a fight. Where a wall leaves no room, that used to end in a look straight down. `nook.blood` then looks for a better place: aside, turned toward the two, with a wider view, and no steeper than 37 degrees unless a corner leaves nothing else. The simulation does not know about it, so recordings stay as they are.

### What the game writes down for a playtest

`notes.blood` keeps how long each stretch between two lanterns took, how often the player fell there, and how long it took to move again after a fall. It goes into `facts.save` beside the saved game, stays on the player's machine and is only numbers. `docs/playtest.md` has the rest.

### Recordings

```sh
./build/vigil --demo --chapter cistern --record examples/vigil/assets/replays/cistern.replay
```

The same for `crown`, and without `--chapter` for the Ruin. Then pin the new fingerprint in `chapters_tests.blood` or `route_tests.blood`. `art/levels.py` laid out the first version of both new levels. The files are edited by hand from here on.

# Light, sound and pictures of the Ruin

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
| A door of the story moves | The caption "Stone grinds open" or "Stone shuts" and where |
| The water goes | It sinks, and the caption "The water goes down" |
| The player's own steps in water | Splashes, and the hint "Water carries every step" |
| A dead fire wakes | A flame and its light |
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
