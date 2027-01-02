# Level editor

Build and change [level files](levels.md) by hand. The editor opens the level of any game, and writes the same file you would write in a text editor.

```sh
make build                             # or: blood build editor.main --release --opt 3 -o build/editor
./build/editor examples/vigil/assets/levels/vigil/ruin.level.json --game ./build/vigil
./build/editor new.level.json          # a new level, which has no file until you save
```

Everything is on screen. Rest the pointer on a button to see what it does and its key.

## Find your way

| | |
|---|---|
| Look and fly | Hold the right button and use W A S D, with E and Q for up and down. Shift is faster, and the wheel sets the speed |
| Slide, get closer | Drag with the middle button, turn the wheel |
| Look at something | F. Without anything picked it shows the whole level. Two clicks in the list do the same |
| Pick | Click it, in the view or in the list. Ctrl adds one, and Shift picks a range in the list. Drag in the view to pick all whose middle is in the box |
| Things without a mesh | A diamond marks a place, a dot in its own color a lamp |
| Search | `/` or the field. It looks at names, roles, meshes, materials and prefabs |

## Change things

| | |
|---|---|
| Move, turn, scale | W, E, R. Pull an arrow, a square for two axes, or a ring. X switches between the axes of the world and the object's own |
| Put on something | Pull the middle of the move handles. The object stands on whatever is under the pointer |
| Steps | G, or choose the size next to it. Turns go in 15 degrees and sizes in tenths. Hold Ctrl for no steps |
| Line up | With Objects on, faces and middles catch those of other objects nearby |
| Arrow keys | Move by one step. Shift and up or down for height |
| Add | A. Shapes come with a body around them. A copy of a mesh that is in use gets the same material and body |
| Copy in place, remove | Ctrl D, Delete or Backspace. What hangs on an object goes with it |
| Clipboard | Ctrl C, X and V. Objects take their meshes, materials and prefabs along into another level. A name that is taken there keeps what it has |
| Hide, lock | H, L, or the words in the list. Shift H shows everything. Neither is saved in the level |
| Undo, redo | Ctrl Z, Ctrl Shift Z. A whole drag is one step |
| Save | Ctrl S |
| Size of everything on screen | Ctrl minus, Ctrl plus |

On a Mac, press Command instead of Ctrl. Shortcuts go by their place on a US keyboard. Text is what your own keyboard writes. The level's name and the search take any letter, while ids take `a-z`, `A-Z`, `0-9`, dot, dash and underscore, as the file does. In a field, Ctrl A, C, X and V work on its text.

The right side holds the values of what is picked, or of all that are picked at once. Enter keeps a value, Tab goes on, Esc leaves it. With nothing picked it holds the level's name and its settings. Materials, meshes, prefabs and areas are under Assets.

Nothing invalid gets into the level. The engine checks each change as it checks a file, and one that fails does nothing and says why. Three things happen by themselves:

- A body grows with its object when you scale it, because the engine does not do that.
- A hinge keeps its pivot on the door and finds the place on the post again when either one moves.
- An object keeps its place in the world when you hang it on another one. Objects with a body cannot hang on anything.

## Play

P plays the level as it is now, saved or not. Esc brings you back to exactly where you were. Shift P starts where the camera is.

Without a game you walk around in the level. With `--game PROGRAM`, the game starts in its own window as `PROGRAM --level COPY`, and every change you make shows there as soon as you make it. Shift P is the same as P then. If the game refuses the level, the editor shows its reason.

## Files

- **Small differences.** Saving changes only the values you changed. Order, spacing and the way numbers are written stay as they were, whoever wrote the file.
- **Changes from outside.** If the file changes while nothing is unsaved, the editor takes it in as a step you can undo. Otherwise it asks, and never writes over a change you have not seen. Changed textures and models load by themselves.
- **After a crash.** Unsaved work is kept every two seconds in `Vena/editor/recovery` in [the player's folder](levels.md#where-levels-live), and offered when you open the level again. Answer that question first, since nothing new is kept until then. Closing the window keeps unsaved work the same way.
- **The command line** works as before. The files are the same, and a game that runs beside the editor reloads what you save.

## Vigil

```sh
./build/vigil --edit                      # the Ruin, or with --chapter cistern or crown
./build/vigil --edit --level FILE
```

This is the same editor with Vigil's rules, names for its roles, and the game itself to play. P plays in the same window, and Ctrl P, or Command P, leads back, because the game uses Esc itself. The way out ends the game there. The code is [edit.blood](../examples/vigil/src/edit.blood).

## In your own game

A game can bring its own rules, names for its roles, and itself to play. It then plays in the editor's window.

```blood
let kit: vena.EditKit<Game> = vena.EditKit {
    title: "Orbit",
    roles: [vena.EditRole { role: "goal", label: "Way out", note: "one in each level" }],
    place: .Some(stand_at),      // fn(mut vena.App<Game>, vena.Vec3, f32), for Shift P
    escape: false,               // the game uses Esc itself, so Ctrl P, or Command P, leads back
}
let editor = vena.Editor.open(path, vena.edit_recovery_path(path))?
let said = vena.edit_level(move editor, kit, rules, vena.EditWindow {}, { path => try open_game(path) })?
```

`rules` is the same check as for `run_live`. A level that is half built breaks them all the time, so the editor shows what is missing and lets you go on. It plays once they pass.

To change levels from code, use `vena.EditSession`. `change`, `undo`, `redo` and `encode` need no window and no files.
