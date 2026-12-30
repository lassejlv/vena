# Replays

A replay is the input that every fixed tick saw, saved as text. Played back, the same ticks get the same input at any frame rate. Use it to test a route through a level, or to repeat a bug.

## Record and play

```blood
// Record. Call it with the level open, before the first tick.
app.record()?
vena.run_live(mut app, rules, title: "Orbit")?
app.stop_recording()?.save("route.replay")?

// Play it in a window. The simulation holds still after the last tick.
app.play(vena.Replay.load("route.replay")?)?
vena.run_live(mut app, rules, title: "Orbit")?

// Or play all of it headless, here at 30 fps.
app.replay(vena.Replay.load("route.replay")?, [1.0/30.0])?
```

`App.step` never opens a file. `Replay.encode` and `Replay.decode` do the same work as `save` and `load` on a string.

| Call | Use |
|---|---|
| `app.playing()` | True until the last recorded tick has run |
| `app.stop_playing()` | Give control back to live input |
| `replay.input(tick)` | What one tick saw |
| `replay.with_input(tick, input)` | A copy where that one tick sees something else |

During playback `.Update` gets the recorded input too, with the aspect of the window that is open now.

## Watch a run

An observer runs after `.AfterPhysics` in every tick. It reads the game and reports to `app.trace`, so the game itself needs no test code.

```blood
fn watch(w: vena.World, g: Game, mut t: vena.RunTrace) {
    t.pose("player", w, g.player)
    if g.opened { t.reach("switch") }
}

test "the route opens the door at any frame rate" {
    provide { std.sys.SystemFs } {
        let route = vena.Replay.load("games/orbit/assets/route.replay")?
        let first = open_game(LEVEL)?
        first.watch(watch)
        first.replay(route, [1.0/60.0])?
        assert first.trace.reached_at("switch") is .Some(tick) && tick < 600
        for frames in [[1.0f64/30.0, 1.0/30.0], [1.0/144.0, 1.0/144.0], [0.041, 0.003]] {
            let app = open_game(LEVEL)?
            app.watch(watch)
            app.replay(route, frames)?
            assert first.trace.difference(app.trace) == .None
            assert app.trace.reached == first.trace.reached
        }
    }
}
```

- `pose` takes a fingerprint of the entity's own transform, bit for bit.
- `reach` marks a checkpoint. The first tick that calls it counts. The first tick of a game is 0.
- `difference` gives the first tick where two runs differ, the entity, and both positions. Entities are compared in the order the observer reports them.
- `digest` is one number for all poses in a run, for comparing runs on two machines.

Frame times repeat in order, so a list of different values is an uneven frame rate. The [Relay](../examples/relay/src/replay_tests.blood) and [starter](../games/starter/src/replay_tests.blood) tests record and replay whole runs.

## What makes a run repeat

- Change the simulation only in `.FixedUpdate` and `.AfterPhysics`. This includes the rotation of any body or sensor. `.Update` runs a different number of times at each frame rate.
- In a fixed tick, use `time.tick`, `time.elapsed` and `time.delta`. `time.frame` counts rendered frames.
- Set up the game the same way each time. A replay holds input, not game state, so it always starts at the first tick.
- A level reloaded or edited between ticks stops a recording or playback with an error. An edit made by a system inside a tick is part of the run.

Replays are checked on Linux x64 and on Apple silicon. On an M4 Mac, Trail's recorded run gives the same bits in every tick when built for arm64 and for x64. The two operating systems have not been compared bit for bit, and other games may use math that differs.

## The file

```text
vena-replay 1
tick 0.016666666666666666
level 2d23ea0f21bfa013 yard
0 y=0.48333332 aspect=1.3333334
109 held=8 pressed=8
110 held=400008 pressed=400000
138 held=8 released=400000
end 603
```

The header has the format version, the seconds per tick, and the hash and ID of the level, or `level none`. The hash covers the level as it was loaded, not how the file was formatted. It does not cover the textures and prefabs the level names.

Then comes a line for each tick whose input changed, with the fields that changed. `held`, `x`, `y`, `aspect` and `focused` stay until the next change. `pressed`, `released`, `dx`, `dy` and `scroll` last for one tick. A controller adds `pad` (connected), `lx`, `ly`, `rx`, `ry`, `lt`, `rt` and `pad_held`, which stay, and `pad_pressed` and `pad_released`, which last for one tick. `device` is 0 for the keyboard, 1 for the mouse and 2 for a controller. Keys and buttons are hexadecimal bits in the order of `vena.Key` and `vena.PadButton`, so new ones have to go at the end. The last line gives the number of ticks.

A file is refused if it is cut off, has another version or holds a field this Vena does not know. Playback is refused if the tick rate, the level or its contents differ.
