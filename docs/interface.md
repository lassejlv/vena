# Interface

Screens, subtitles, prompts, menus and settings on top of `vena.Hud`. It is all plain data, needs no window, and lives in the `ui*.blood` files. [Trail's controls screen](../examples/trail/src/controls.blood) uses it.

## Lay out a screen

A `vena.Screen` is the shape of the window and the player's text size. Everything here takes one.

```blood
let screen = game.settings.screen(frame.input.aspect)   // or vena.Screen { aspect: frame.input.aspect }
screen.begin(mut world.hud)                             // clears the HUD and sets its height
let safe = screen.safe()                                // x, y, width, height
world.hud.text(safe.x, safe.y+30.0, "Trail", size: screen.size(20.0))
```

The canvas is 720 units tall, and taller in a narrow window so that it is never less than 800 wide. The safe area is 5% in from every edge and never wider than 16:9, so on an ultrawide screen it sits in the middle. `hud.safe(aspect)` gives the same for a HUD whose height you set yourself. `screen.size` applies the text size, from 1 to 2.

## Prompts

`actions.label(name, device)` is what to press, after the player's own bindings. Pass `frame.input.device` for the device used last. It takes a slot (`jump`, `move.up`) or a whole stick or axis (`move` gives "W A S D" or "Left stick"). If only the other device has a control for it, it names that one.

```blood
let above = world.hud.prompt(screen, game.actions.label("use", frame.input.device), "Pull the lever")
```

`Hud.prompt` draws it at the bottom in the middle and returns its top. `Control.label` names a single control. Letters and signs go by their place on a US keyboard, and controller buttons by both common names, such as "A / Cross".

## Subtitles and sound captions

Keep a `vena.Subtitles` with what is only for the eyes and ears. It must not decide anything in a fixed tick.

```blood
game.subtitles.say("Guard", "Who goes there?", 1.8)     // seconds the recording lasts, or 0
game.subtitles.hear("Stone grinds", .Some(gate))        // "Stone grinds behind you", with an arrow

game.subtitles.tick(frame.time.delta, world.camera)     // once per frame
game.subtitles.draw(mut world.hud, screen, world.camera, above)
```

- Lines wait for each other. `wait()` is the number of seconds until a line said now would show, so start its voice then.
- A line stays as long as you say, or longer if nobody could read it in that time (17 characters a second). A long one comes in parts of two rows.
- The same sound again renews its caption. The latest three show.
- The arrow and the words follow the camera. Up is ahead. Pass `.None` for a sound without a place.
- Speech and captions keep clear of a prompt. Pass the result of `Hud.prompt` in case it took two rows.
- `speech` and `captions` hide either one. `places` holds "behind you" and the others in the player's language. `hush()` drops the speech and keeps the captions, for a line that has to cut in. `clear()` drops everything.
- `line()` and `sounds()` are what is up now, for a log or a test. Wrapped rows are kept until the text, its size or the width changes.

## Menus

A menu is a list of rows with one focus that the keyboard, the mouse and the controller share.

```blood
let menu = vena.Menu.new("Pause", [
    vena.MenuRow { id: "resume", label: "Resume" },
    vena.MenuRow { id: "look", label: "Mouse look", kind: .Choice { options: ["Drag", "Free"], at: 1 } },
    vena.MenuRow { id: "music", label: "Music", kind: .Slider { percent: 80, step: 5 }, section: "Sound" },
    vena.MenuRow { id: "jump", label: "Jump", kind: .Binding },
])
menu.toggle = "pause"      // the slot that opens it closes it too
menu.reserved = [.Tab]     // keys that cannot be bound
menu.show()
```

Call `tick` once per fixed tick and `draw` once per frame, with the same kind of `Screen`.

```blood
match game.menu.tick(frame.input, mut game.actions, world.hud, screen) {
    .Chosen(id) => if id == "resume" { game.menu.open = false },
    .Changed(id) => if id == "look" { game.free_look = game.menu.value(id) == 1 },
    .Reset => restore_defaults(mut game),               // and set menu.rows again
    .Closed | .None => {},
}

game.menu.draw(mut world.hud, game.actions, screen, frame.input.device)
```

| | Keyboard | Controller | Mouse |
|---|---|---|---|
| Move | Up, Down, W, S | D-pad or left stick | Point, or turn the wheel |
| Change | Left, Right, A, D | D-pad or left stick | Click a choice, drag a slider |
| Choose | Enter, Space | A / Cross | Click |
| Reset | Backspace | X / Square | Click it at the bottom |
| Close | Esc | B / Circle, Menu | Click it at the bottom |

- These controls are fixed, so no binding can lock a player out.
- A pointer that rests does not take the focus back from the keys.
- A binding waits for the next key or button. If another row has it, the two swap. If an action that is not in the menu has it, or it is reserved, the menu says so and keeps waiting. Esc and the controller's Menu button always cancel.
- `changed` stays true until the game has saved and sets it back.
- `menu.body` is a sentence or two under the title, for a question or for something that went wrong. `MenuRow.danger` marks a row that throws something away, in red. `menu.width` makes a short list narrower, and `menu.resets = false` leaves Reset out.
- `menu.place` is `.Middle` on a panel, `.Left` with a large title and no panel, or `.Corner` with the rows alone. The last two stand on the picture, so darken it behind them with `hud.fade`.
- `menu.closes = false` takes away Close, for a title screen that only its rows lead away from.
- Long labels wrap, long lists scroll, and text that would not fit at the chosen size gets a little smaller.
- `menu.words` holds the menu's own words. In the sentences `$` stands for a name. The names of keys are English.
- The layout follows from the tick's own input, so a recording that uses a menu plays back the same. Don't pass `tick` a text size that differs between two runs.

## Settings

`vena.Settings` holds the volumes, subtitles, sound captions, text size, quality and camera shake. `menu()` is a ready screen for them.

```blood
game.menu = game.settings.menu()
game.menu.show()

.Changed(id) => { let _ = game.settings.take(game.menu, id) },
.Reset => {
    game.settings = vena.Settings {}
    game.menu.rows = game.settings.rows()
},
```

`settings.apply(mut world)` passes the volumes and the quality on. The game does the rest, since only it knows its own screens and camera: `settings.subtitles` and `settings.captions` for `Subtitles.speech` and `captions`, and `settings.shake` as a percentage of its own camera shake. Pass `vena.SettingsWords` to `menu` and `rows` for another language, and push rows of your own.

`save` gives text and `load` reads it, like the bindings. Writing the file is up to the game.

```text
vena-settings 1
volume = 85
volume.effects = 100
volume.voice = 100
volume.music = 35
volume.interface = 100
subtitles = on
captions = on
text = 125
quality = high
shake = 50
```

What the text leaves out stays as it is. Names it does not know are skipped and returned. A mistake fails with its line, and nothing changes.

## Screens around a game

A title, a pause or credits are not part of the simulation. `World.hold` stops the fixed ticks and leaves `Update` and `PostUpdate` running, so a menu can be drawn over a living picture. Nothing that is pressed during a hold reaches a tick, and neither does the press that ends it. A recording has no trace of a hold, and plays back the same without one.

`vena.run_game` takes a part of the game's own between the frames. It is called after the input came in and before `App.step`, and may use files and clocks.

```blood
vena.run_game(mut app, rules, title: "Vigil") { a, input => screens(mut a, input, std.perf.now_ns()) }?
```

`Menu.tick` counts in ticks, and the fixed ones stand still. `vena.MenuTicks` makes 60 a second from the frames, and every press reaches one of them:

```blood
g.ticks.add(input,now)                       // once per frame
while g.ticks.next() is .Some(keys) { .. }   // g.menu.tick(keys, ..)
g.ticks.skip()                               // instead, while the game is played
```

Without `level_keys`, `run_game` also keeps the engine's card about a broken level away, because a player cannot mend one.

[Vigil](../examples/vigil/src/flow.blood) has its screens in one place:

| File | What it holds |
|---|---|
| `flow.blood` | The stages and every step between them, as a function from what happened to what to do. No files, no world |
| `evening.blood` | What happens between two frames: menus, files, the trip to another level |
| `title.blood`, `pause.blood`, `credits.blood`, `travel.blood`, `halt.blood` | What each screen says and how it looks |
| `showing.blood` | `--screen NAME --snapshot FILE` draws any of them for a look |

`flow_tests.blood` has the table of every stage and everything that can happen in it. `vigil --pilot` plays by itself and leaves the screens to you.
