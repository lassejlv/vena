# The public names and what they promise

Everything that Vena makes public is in [`vena/api.txt`](../vena/api.txt), one line each, with its shape and a promise. The list comes with the package, so you have the one that belongs to your version:

```sh
grep " World.spawn" "$(blood pkg info vena | sed -n 's/^ *cached: //p')/api.txt"
```

| Promise | What it means | Use it in a game |
|---|---|---|
| `stable` | The name stays and does the same. It changes only as [below](#when-a-stable-name-changes), with a note on this page | Yes |
| `experimental` | It works and is tested, but the shape may still move. A new version can change or drop it. The list shows the difference, and a note here is not promised | Yes, if you read the difference before you update |
| `internal` | Public by accident, because another part of Vena or one of its tools needs it | No |

Most of the engine that a game touches is stable: the world, entities and components, systems and ticks, assets and glTF, levels, physics with casts and joints, walkers, the follow camera, input and actions, sound, the HUD, menus, settings, saves, recordings, math, and on macOS `Gpu`, `Canvas`, `Studio` and the typefaces. Experimental are animators, limbs, combat, navigation, senses, effects, the final picture, budgets, level of detail, the inspector, the editor and everything that measures.

Names of one game at a time: `scripts/api.py --uses FOLDER` in a checkout of Vena lists what a game uses, by promise. It sees names after `vena.`, not methods called on a value.

Three things to know:

- **A stable thing can hold an experimental one.** `World.effects` stays, and what `Effects` can do may change.
- **`vena.Platform` is a name to provide and to ask for, and nothing else.** Every function inside it is internal.
- **`...` at the end of a type** means that it has private parts. Only Vena makes one: `vena.Menu.new(..)`, not `vena.Menu { .. }`.

Pictures, sounds and times are not part of the promise. A recording is: in one version it plays back the same on every frame rate. A new version may move a body differently, and then says so here.

## Version numbers

The version is in [`vena/package.blood`](../vena/package.blood). Until 1.0 it is `0.MINOR.PATCH`:

| Step | What it may hold |
|---|---|
| `PATCH`, 0.2.0 to 0.2.1 | Repairs. Every stable name stays as it is, and every file still opens |
| `MINOR`, 0.2.1 to 0.3.0 | New names. Experimental names may change. A stable one may be retired, and one that was retired a version earlier may go |
| 1.0 and after | Stable names go or change only with a new first number |

Blood has no registry. A game names a commit of Vena, and later a tag such as `v0.3.0`, so nothing changes under it until you change that line. Each version of Vena is made for the one version of Blood in `workspace.blood`.

## When a stable name changes

**These are no change**, because every game that compiles goes on compiling: a new field with a default in a type without private parts, a new parameter with a default at the end, and a type that can do more.

**These are changes:** a name that goes, another type or default, a field without a default, a first private field in a type that had none, and another variant in an enum, because a `match` without `_` has to name them all.

To retire a name:

1. Add the new one, and let the old one call it.
2. Write `Retired in 0.3.0: use World.spawn.` as the last line of the old one's comment, and name both in the [notes](#notes). It stays `stable` in the list and goes on working for the whole of that minor version.
3. Take it out in the next minor version at the earliest, with a second note.

A change that cannot wait, such as a name that can lose a player's data, may skip a step. Its note says why.

## The check

`make check`, and so every push, runs [`scripts/api.py`](../scripts/api.py). It reads the source and fails when

- a stable name is gone or has changed,
- a public name is not on the list, or the list shows an old shape.

`scripts/api.py --update` writes the list again. New names come in as `experimental`, and you change the first word of the line when one is ready. For a stable name that is gone or has changed it first wants the name, in backquotes, in the [notes](#notes) under the version in `vena/package.blood`.

## Files

Files live longer than a version, so each says which format it has.

| File | First line or field | Reads | A newer one |
|---|---|---|---|
| Level, `.level.json` | `"version": 2` | 1 and 2 | Refused, with both numbers |
| Parts, `.prefab.json` | `"version": 1` | 1 | Refused, with both numbers |
| Recording, `.replay` | `vena-replay 1` | 1 | Refused, with both numbers |
| Controls | `vena-bindings 1` | 1 | Refused, with both numbers. The game keeps its defaults |
| Settings | `vena-settings 1` | 1 | The same |
| Save and facts, `.save` | `vena-save 1`, and the game's own version inside | 1 | Left alone, and the player is told. An earlier save of the game's own version is used if there is one |

- **Vena opens what an earlier version wrote**, from e45ddba on. [`tools/formats/files`](../tools/formats/files) holds files that e45ddba and ee25e4d wrote, and the tests open every one of them, play the recordings and compare how they end. Add the files of each release there.
- **A format gets a new number** when an older Vena would read a file wrongly. A new field in a level does not need one: an older Vena refuses a field that it does not know, and names it.
- **Don't write over a file that you could not read.** A player who goes back to the newer version wants it. Saves take care of that themselves. For controls and settings it is up to the game.
- A recording also depends on the level and the rules of its game. It is refused when the level is not the one it was made in.

How to move a save up to a new version of your game is in [saving](saving.md#a-new-version-of-the-game).

## Notes

What changed in stable names, newest version first.

### 0.2.0

The first version with a list. Since ee25e4d:

- New: `Settings.apply`, `MenuTicks`, `capsule`.
- `Benchmark` has a field `memory`. `cycle_levels`, `time_loads` and `measure_game` report how much memory the program holds only if you pass `memory: .Some(std.perf.rss_bytes)`. A package from another repository may not ask for that itself.
- `level_path` takes the player's copy of a level, as in every package, when a packaged game is started from its own folder.
- A game in another repository can use Vena. Before, its package said `caps: []`, and Blood refused 114 of its functions.
