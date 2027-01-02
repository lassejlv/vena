# My game

Made with [Vena](https://github.com/lassejlv/vena). Walk to the lamps and light them.

```sh
blood run mygame.main --release     # play
blood test --release                # test
./pack.sh                           # a package for players, or .\pack.ps1 on Windows
```

| File | What it holds |
|---|---|
| `assets/levels/mygame/first.level.json` | The level. Edit it while the game runs |
| `game.blood` | The player, the lamps, the camera and the sound |
| `screens.blood` | Title, pause, settings, and what is saved |
| `main.blood` | Options, files and the window |
| `package.blood` | The version of Vena. Change `rev`, then run `blood pkg lock` |
