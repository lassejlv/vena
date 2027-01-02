# Playtest Vigil

For one person who has never seen the game, and one who watches. Plan 30 minutes. Most of it is play.

## Before

1. Take the package for the player's computer, unpack all of it, and start **Vigil** once yourself. The builds are not signed, so a Mac refuses the first time. Then open System Settings, Privacy & Security, and choose Open Anyway. Windows asks too: More info, Run anyway.
   If the game closes by itself, the next start offers a [report](release.md#crash-reports). Ask the player whether you may have it.
2. Start fresh. Quit Vigil and rename its folder if there is one:

| System | Folder |
|---|---|
| macOS | `~/Library/Application Support/Vena/vigil` |
| Windows | `%LOCALAPPDATA%\Vena\vigil` |
| Linux | `~/.local/share/Vena/vigil` |

3. Sound on, headphones if you have them. Note whether they play with a mouse or a controller.

## Say this, and nothing else

> This is a short game. Play it as you would at home, and say out loud what you think. I can't help you, but you can stop whenever you like.

Don't explain the controls. Don't point. If they are stuck for three minutes and want to stop, give one hint and write down where.

## Watch for

| Place | Did they get it without help? |
|---|---|
| Title | Started a new game, and chose text size and subtitles or skipped them |
| The dark hall | Found out how to look and run. Lit the lamp to open the grille |
| The ruin, the lever | Saw that one gate goes up and the other comes down |
| The ruin, the guard | Waited for a blow before striking. Told "Get back!" from "Step aside!" |
| The brazier | Saw that the wall behind it opened |
| Cistern, from above | Noticed the shut door and the two dead fires |
| Cistern, the dark | Understood that light gives them away and that running in water is heard |
| Cistern, the lever and the ember | Let the water out. Knew what the ember is for |
| Cistern, the two fires | Lit them from afar, and got past whoever came to look |
| Crown, the ring | Jumped over it, or broke it off |
| Crown, the dark | Walked instead of ran. Threw a noise |
| Crown, the wind | Went behind stone. Used a burning bowl |
| The end | Took the fire, lit the beacon, and knew that it was over |

Also write down every time they lose the character or the guard from the picture, and every time they say "what?".

Somewhere in the Cistern, ask them to save and quit, and to come back in. Do they end up where they expected?

## Form

One for each player.

```text
Player no.            Date             Computer
Plays games:  never / sometimes / a lot        Mouse / controller

COMPLETION
Finished?  yes / no        Stopped at:
Minutes, start to end:
Quit and came back:  worked / confused / broken

MISSED CUES    (place, what they thought instead)
1.
2.
3.

DIFFICULTY SPIKES    (place, falls there, what they said)
1.
2.
3.

TIME TO RETRY    (after a fall)
Went on at once / hesitated / wanted to stop
Longest wait, in seconds:

ASK AFTERWARDS
What was the game about?
What was the best moment?
Where did it feel unfair?
Would you play on, if there were more?

HINTS I GAVE    (place, what)
```

## Numbers the game keeps

The game counts along and writes them to `saves/facts.save` in the folder above. It is a text file on the player's computer. Nothing is sent anywhere, and there is no name in it. Look at it together, or copy it if they say yes. Deleting it does no harm.

| Name in the file | Meaning |
|---|---|
| `cistern/lantern-gallery seconds` | Play time from that lantern to the next one. `start` is the beginning of a chapter |
| `cistern/lantern-gallery falls` | Defeats on that stretch |
| `cistern/lantern-gallery seconds until moving again` | From the falls to the first step after them, added up. Divide it by the falls for the time to retry. About three seconds of each are the fall itself |
| `times opened`, `finished` | How often the game was started, and that the end was reached |

They add up over every game played in that folder, so start fresh for each player.

## After three players

The same place on two forms is worth fixing. One player alone may be chance. Fix the cue before you make the place easier.
