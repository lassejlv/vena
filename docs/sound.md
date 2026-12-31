# Sound

`world.audio` takes requests: play this, move it, stop it. One mixer written in Blood turns them into 48 kHz stereo on macOS, Windows and Linux, and the system only plays the result. Nothing about playback comes back into the simulation, so a game runs the same with the sound off.

```blood
let growl = w.audio.add(vena.wav(samples),2)          // two may overlap
let _ = w.audio.play(growl,volume: 0.6)               // in both ears, as before
let _ = w.audio.play(growl,at: .Some(guard),priority: 160)
```

A sound is a mono or stereo 16-bit PCM WAV. macOS also accepts AIFF, MP3 and M4A and converts them when the game starts.

## Places

Give a sound `at` and it is heard from there. Say where the listener is once per frame:

```blood
w.audio.listener = w.camera.listener()
w.audio.listener.translation = player                  // the camera's direction, the player's distance
```

- **Distance.** Full volume up to `near` (2 m), then about half per doubling of the distance, and silence at `reach` (30 m). `vena.sound_falloff` is the same curve. Give speech a larger `near`, or it fades as fast as a footstep.
- **Direction.** Straight ahead both ears get the full volume. To the side the closer ear gets up to 3 dB more. Behind sounds like ahead.
- **Movement.** `audio.place(voice,position)` once per frame. The mixer smooths the steps over 20 ms. There is no Doppler shift.
- A stereo file with a place is played as mono. `pan` only counts without a place.

## Walls

`blocked` goes from 0, a clear path, to 1, behind a wall: about 7 dB quieter, and dull above 700 Hz. Changes take 150 ms. `World.blocked` measures it with five rays from the listener:

```blood
let hidden = w.blocked(guard,mask: WALLS)
w.audio.place(voice,guard,hidden)
```

Leave the player and the speaker out of the mask. Rays cost time, so for many sounds ask every few ticks.

## Buses and speech

```blood
let _ = w.audio.play(line,bus: .Voice,at: .Some(guard),near: 5.0)
w.audio.buses.music = 0.5                              // a slider in the settings
```

Each sound is on `Effects`, `Voice`, `Music` or `Interface`. `audio.buses` has a volume for each, and `audio.volume` is the master.

While something can be heard on `Voice`, effects drop by 9 dB and music by 12. They go down within 60 ms, stay down through gaps between words, and come back over about half a second after the line. A voice too far away to hear changes nothing. `audio.ducking` sets how much stays, 1 turns it off.

`audio.seconds(line)` is the length of a sound, so a subtitle can stay up as long.

## Too many sounds

At most `audio.limit` (64) sounds are mixed at once. When more want to be heard, the lowest `priority` (0 to 255, 128 unless you say otherwise) gives way first. At the same priority effects go before the other buses, and quiet before loud. A sound that gives way fades out, keeps its time, and fades back in where it would have been.

Where the whole mix would clip, it is turned down for a moment instead.

## Music and ambience from disk

```blood
let theme = app.world.audio.stream(vena.asset_path("assets/theme.wav"))?
let _ = app.world.audio.play(theme,bus: .Music,looping: true,volume: 0.5)
```

`stream` keeps a third of a second in memory. The window reads the rest between frames, up to 1.4 seconds ahead at 48 kHz. It needs `vena.Platform`, so load streams where the level is loaded; a system can't. A stream has one voice.

## Measuring a mix

`Mixdown` gives the same samples without a sound device:

```blood
let mix = vena.Mixdown.new()
let samples = mix.next(app.world.audio,800)?           // one frame at 60 per second
assert mix.loudness(.Voice)-mix.loudness(.Effects) > 6.0
```

`loudness` is in dB, after ducking. The block size does not change a single bit of the output. `vena.wav(samples,48000,2)` makes a file to listen to.

Mixing 800 samples, which is one frame at 60 per second, took 0.18 ms for 32 voices and 0.69 ms for 128 on a cloud AMD EPYC core, with every voice moving, resampled and half blocked. `blood bench -k bench_mix` measures it again.
