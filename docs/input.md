# Input and actions

A system can read the devices directly through `frame.input`, or by action name through `vena.Actions`. Use actions for anything a player might want to rebind.

## Define actions

```blood
pub fn default_actions() -> vena.Actions {
    let a = vena.Actions.new()
    a.button("jump", [.Key(.Space), .Pad(.South)], group: "play")
    a.stick("move",
        left: [.Key(.A), .Pad(.LeftStickLeft)], right: [.Key(.D), .Pad(.LeftStickRight)],
        down: [.Key(.S), .Pad(.LeftStickDown)], up: [.Key(.W), .Pad(.LeftStickUp)], group: "play")
    a.stick("look",
        left: [.Motion(.MouseMoveLeft), .Pad(.RightStickLeft)], right: [.Motion(.MouseMoveRight), .Pad(.RightStickRight)],
        down: [.Motion(.MouseMoveDown), .Pad(.RightStickDown)], up: [.Motion(.MouseMoveUp), .Pad(.RightStickUp)], group: "play")
    a.axis("zoom", negative: [.Motion(.WheelDown)], positive: [.Motion(.WheelUp)], group: "play")
    a.button("accept", [.Key(.Return), .Pad(.South)], group: "menu")
    a.button("pause", [.Key(.P), .Pad(.Start)])
    a
}
```

An action is made of **slots**, and each slot takes any number of controls.

| Kind | Slots |
|---|---|
| `button` | `jump` |
| `axis` | `zoom.negative`, `zoom.positive` |
| `stick` | `move.left`, `move.right`, `move.down`, `move.up` |

Names use `a-z`, `0-9` and `_`. Defining a name twice, or reading one that does not exist, traps.

Actions in the same group must not share a control, so `jump` and `accept` can both use the South button. An action without a group is always active and clashes with every group. Groups only affect conflict checks. The game decides which actions to read in a menu.

## Read actions

Keep the `Actions` in your game resource and pass it the frame's input.

```blood
let input = frame.input
let dt = frame.time.delta
let walk = game.actions.stick_value(input, "move")          // x right, y forward, length 0..1
let jump = game.actions.pressed(input, "jump")
let turn = game.actions.stick_value(input, "look")          // held stick: a speed
let drag = game.actions.stick_motion(input, "look")         // mouse: a distance
let yaw = turn.x*3.0*dt + drag.x*0.003
let pitch = turn.y*2.0*dt + drag.y*0.003
```

- `pressed`, `released` and `down` take a slot name, so `pressed(input, "move.up")` works for menus.
- `axis_value` and `stick_value` give a held position. Multiply by `dt`.
- `axis_motion` and `stick_motion` give mouse and wheel movement since the last tick. Do not multiply by `dt`.
- Within a slot the strongest control counts. Opposite slots cancel.
- If one control already holds a slot, pressing a second one is not a new press. The release comes when the last one lets go.
- `Actions` keeps no state between ticks. The same `Input` always gives the same answers.

## Ticks and edges

Read edges in `.FixedUpdate`. `App.step` collects them across render frames, so a press reaches exactly one tick at any frame rate. A press and release between two ticks arrive together in one tick, and `Actions.down` is true for that tick. `Input.down` is false there. Two taps of the same button between two ticks count as one. If the window cannot draw for a while, its edges wait for the next step.

## Controllers

`frame.input.pad` is the controller used last. Pressing a button or pushing a stick past half on another controller switches to it. Its sticks run from -1 to 1 with right and up positive, and its triggers from 0 to 1. These values are raw. `frame.input.pad.down(.South)`, `just_pressed` and `just_released` read its buttons.

Buttons are named by position, so South is A on an Xbox pad and Cross on a PlayStation pad. Triggers and stick directions also count as buttons. They press at 0.5 and release below 0.4. A slot that reads them as an axis still gets the full analog range.

Controllers can come and go while the game runs. Unplugging one releases what it held.

The dead zones are on the action map, one for each stick and one for both triggers.

```blood
actions.left_stick = vena.DeadZone { inner: 0.2, outer: 0.95 }
```

Travel below `inner` reads as zero, travel beyond `outer` as full, and the rest is rescaled between them. A stick uses its distance from the center, so diagonals keep their direction.

## Focus

When the window loses focus, every key, button, stick and trigger is released, with release edges. Controllers are ignored until focus returns. A controller button that is still held then reads as down without a new press.

## Hold the pointer

For mouse look, set `world.capture_pointer`. The window hides the pointer and holds it, and movement keeps arriving as `input.dx` and `input.dy`, also past the edge of the screen. `input.x` and `input.y` stay where the pointer was taken, and it comes back there.

```blood
world.capture_pointer = !game.menu_open
```

Set it from a system on any tick. It works in `vena.run` and `vena.run_live` and is off by default. A game can also hold the pointer only while a button is down.

- The host lets go when the window loses focus, when the game sets it to `false`, and when the window closes or the run fails. The game does not have to watch the focus.
- When focus returns, the host takes the pointer again once every mouse button is up. The click that brought the window back never reaches the game, so it cannot fire a shot, and a title bar can still be dragged.
- While the game asks but the window does not have the pointer, movement reads as zero, so the view does not jump.
- A playback of a recording never takes the pointer. A recording holds input only, so set `capture_pointer` from game state in a fixed tick.
- While the pointer is held, `dx` and `dy` are the mouse's own counts on Windows and Linux, without the system's acceleration. On macOS they are accelerated like the pointer. Offer a sensitivity setting.

`world.hide_pointer` only hides it, for credits or a menu in which nobody has moved the mouse for a while. It still points and clicks. Set it back to `false` when the mouse moves.

A game with its own renderer uses `Canvas.capture` on macOS and lets go itself when `input.focused` turns false. See [Trail](../examples/trail/src/game.blood) for free look with a setting that goes back to dragging.

## Text

A `Key` is a place on the keyboard, the same on every layout, and that is what a game is played with. Names and other words need the letters that the person's own keyboard writes, with æ, ø and å and the accents that take two keys. Ask for them while a field is open:

```blood
world.typing.wanted = game.naming
if game.naming {
    game.name.push(world.typing.text)                  // since the last frame, without line breaks
    let command = input.down(vena.shortcut_key())      // Command on a Mac, Control elsewhere
    if command && input.just_pressed(.C) { world.copy_text(game.name) }
    if command && input.just_pressed(.V) { world.paste_text() }
    if world.typing.pasted is .Some(text) { game.name.push(text) }   // one frame after paste_text
}
```

- Do this in `.Update` or between two frames, not in a fixed tick. Text is not part of `Input`, so a recording does not hold it.
- Keys arrive as well. A game leaves its controls alone while a field is open, and reads Return, Backspace, Delete and the arrows from `Input`. The inspector's keys, F, Tab and the level keys wait by themselves.
- On a Mac, keys pressed with Command reach the game only while it asks for text, or always with `command_keys: true` in `vena.Window`. Command Q and W close the window.
- The list of words that some languages write with stands in a corner of the window, because the window does not know where the field is.

`vena --check-typing` tries all of it in a small window. Only `vena.run` and the other `run` functions have text, not `vena.open_canvas`.

## Rebind

Wait for the next control with `input.capture()`, then bind it. The capture reports keys, mouse buttons and controller buttons, never mouse movement.

```blood
if frame.input.capture() is .Some(control) {
    let taken = game.actions.rebind("jump", control)
    // Anything in taken already uses the control, and nothing changed.
    if !taken.is_empty() { show_conflict(mut world, taken) }
}
```

`rebind` replaces what the slot had on the same side, where one side is keyboard and mouse and the other is the controller. The last argument decides what happens on a conflict.

| Clash | Result |
|---|---|
| `.Refuse` (default) | Nothing changes |
| `.Swap` | The other slot gets this slot's old control |
| `.Take` | The other slot loses the control |
| `.Share` | Both slots use it |

`rebind` returns the slots that already used the control. `clashes` asks without changing anything. Use `slots()`, `controls(slot)` and `Control.name` to draw a settings screen, and `set_controls(slot, [...])` to replace a whole slot or empty it. To restore the defaults, build the actions again.

## Save and load

`save` returns text and `load` takes it. Reading and writing the file is up to the game.

```text
vena-bindings 1
deadzone left_stick = 0.200 0.950
deadzone right_stick = 0.200 0.950
deadzone triggers = 0.100 0.950
jump = Space, PadSouth
move.left = A, PadLeftStickLeft
```

Load into actions the game has already defined. Slots the text does not mention keep their controls, so an old file works after an update adds actions. `load` skips slots the game no longer has and returns their names. Any mistake fails with an `EngineError` that names the line, and nothing changes. An empty list unbinds a slot. Lines that start with `#` are comments.

## On-screen prompts

`frame.input.device` is `.Keyboard`, `.Mouse` or `.Gamepad`, whichever the player used last. Stick drift and tiny mouse movements do not change it.

## Hosts

| Platform | Controllers |
|---|---|
| Windows, Linux | SDL3 gamepads. Every press and release is an event |
| macOS | Apple's GameController framework, read once per frame. A press shorter than one frame can be missed |

If the gamepad service cannot start, keyboard and mouse still work. Rumble, the guide button, paddles, gyro and touchpads are not supported.
