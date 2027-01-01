# Saving

The game decides what to save and turns it into text. Vena gets that text to the disk and back, whatever happens in between.

## In a running game

Put a save in `World.saves` from any system. It only copies the text, so it is safe in a fixed tick and no frame waits for the disk.

```blood
priv fn checkpoint(mut w: vena.World, mut g: Game, _f: vena.Frame) {
    if !g.reached { return }
    g.reached = false
    w.saves.put(g.slot,VERSION,std.json.encode(g.progress),"Cistern, 7 minutes")
}
```

Open the game with `run_game` and name the folder. It writes beside the game, on a thread of its own, and finishes the last save after the window closes.

```blood
let .Some(folder) = vena.save_folder("vigil") else { .. }      // no home folder: play without saving
let slot = vena.SaveSlot.at(folder,"one")?
let found = slot.read(VERSION,migrate)
// .. build the app from what was found ..
app.world.saves.folder = folder
vena.run_game(mut app,rules,title: "Vigil") { _a, _input => () }?
```

The game's `main` has `std.sys.Threads` in `needs`, and its `package.blood` has `.Scheduler` in `caps`. The same call [loads levels beside the game](levels.md#load-a-level-while-the-game-runs).

| In `World.saves` | Meaning |
|---|---|
| `put(slot, version, body, note)` | Save soon. Only the newest save of each slot waits |
| `put_facts(folder, facts)` | The same for facts |
| `clear(slot)` | Empty a slot, in order with the saves around it |
| `busy()` | Something is still on its way |
| `problem` | One sentence for the player while the newest save of any slot could not be stored, else empty |
| `stored` | How many saves reached the disk since the start |
| `settle()` | Write everything now and wait for it. For tests and for a game with its own loop |

A save that failed is tried again when the game ends, unless a newer one took its place. Without a folder in `run_game`, or `settle`, nothing is written.

`SaveSlot.write` saves at once and waits for the disk. Use it outside the frame loop.

## Reading

| Result | What it means |
|---|---|
| `Empty` | Nothing is saved here |
| `Loaded(body)` | The newest save |
| `Recovered { body, why }` | An earlier save. Show `why` to the player |
| `Lost { why }` | Nothing this game can continue. Show `why` to the player |

`saved_slots(folder)` lists the slots for a menu: name, version, note, number of saves and the time of the last one. It reads only the start of each file, so damage further in shows up when the slot is read.

## What can go wrong

| What happened | What the game does |
|---|---|
| The file is cut off or damaged | Sets it aside as `slot-one.aside-1.save`, continues from the backup and says so once |
| The newest file is missing | Continues from the backup |
| Both files are damaged | Sets both aside, `Lost` |
| The save is from a newer version | Leaves it alone. Uses an earlier save of its own version, else `Lost`. Saving over it sets it aside first |
| `migrate` has no way up | Leaves it alone, `Lost` |
| The disk is full, write protected or failing | The save before it stays, `problem` says why |
| No permission to read | `Recovered` or `Lost`, and the file stays |
| The folder is gone | Makes it again |
| Two copies of the game are open | The first one saves. The second is told at once and writes nothing |

Files set aside are never deleted or overwritten, not even by `clear`.

The lock belongs to a running game. A plain `SaveSlot.write` takes it only while it writes. If the whole folder is deleted during play, the lock goes with it, and a second copy could then save too. A disk without file locks, such as some network drives, cannot tell two copies apart either.

## A new version of the game

Raise the version when the text changes, and give `read` a function that moves a body up by one version. It is called once for each step.

```blood
priv fn migrate(version: u64, body: str) -> Option<str> {
    match version {
        1 => .Some(with_fires(body)),
        2 => .Some(with_defeats(body)),
        _ => .None,
    }
}
```

Reading changes no file. The first save in the new version puts the original in the backup and also in `slot-one.v1.save`, where it stays. A player who goes back to the old game continues from there.

## Facts

`Facts` keeps small things that outlive one run, in a file of their own. Starting over or clearing a slot does not touch them.

```blood
let (facts,why) = vena.Facts.load(folder)
facts.mark("finished")
if facts.keep_lowest("best_time",seconds) { .. }   // true for a new best
w.saves.put_facts(folder,facts)
```

Load them before the game starts and give replays `vena.Facts.new()`, so a recording never depends on earlier runs.

## Files

| System | Folder |
|---|---|
| macOS | `~/Library/Application Support/Vena/<game>/saves` |
| Windows | `%LOCALAPPDATA%\Vena\<game>\saves` |
| Linux | `$XDG_DATA_HOME/Vena/<game>/saves`, else `~/.local/share/Vena/<game>/saves` |

`slot-one.save` is the newest save and `slot-one.backup.save` the one before it. Each has two lines and then the body. The first line names the format and holds a checksum of the second. The second has the version, the number of saves, the note, and the size and checksum of the body.

A write goes in this order, and each step is on the disk before the next begins:

1. Copy the newest save, if it is whole, to a temporary file and rename that over the backup.
2. Write the new save to a temporary file and rename that over the newest.

So at every moment the newest or the backup is whole. The next write removes a temporary file that a stopped game left behind.

## Power cuts

Ending the process, at any point, costs at most the save being written. A power cut also depends on how far the system pushes the bytes.

| System | Flush of the file | Rename | What a power cut can still cost |
|---|---|---|---|
| Linux | `fsync` | `fsync` of the folder | The save being written. A drive that reports a flush it has not done can lose more |
| macOS | `F_FULLFSYNC`, through the drive's own cache | `F_FULLFSYNC` or `fsync` of the folder | The save being written |
| Windows | `FlushFileBuffers` | Not flushed. NTFS keeps its journal in order | The save being written, and possibly the one that had just finished. Then the one before it loads |

What waits in `World.saves` is only in memory. A power cut or a crash loses it.
