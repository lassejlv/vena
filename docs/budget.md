# The frame budget on a real machine

The goal for Vigil: 95 of 100 frames within **16.67 ms** and 99 of 100 within **33.3 ms**, at 1920 x 1080 and high quality, after the first two seconds. Nobody has measured it on a real graphics card yet. Software Vulkan and GitHub's virtual Macs say nothing about it.

```sh
./scripts/budget.sh          # everything into build/budget/result.txt
```

Five runs of about 24,500 frames each: ten minutes at 5 ms a frame, half an hour at 16. `budget.sh quick` makes three. It needs nothing but the checkout and Blood, and on Linux [SDL and a Vulkan driver](desktop.md). The autopilot plays the whole game, title to credits, without a window and as fast as the machine allows. Each frame still counts as a 60th of a second for the game.

## Before you start

1. Mains power, and no low power mode.
2. Close other programs. Let the machine cool down for five minutes.
3. Leave it alone while it runs, and keep it awake.
4. Afterwards, look at `build/budget/result.txt`. It names the machine, the GPU and the commit.

## Read the result

- **`frame`** is what the budget is about: from one frame to the next.
- **`work`** is the processor's part, and **`gpu`** the time the GPU worked, which only Metal tells.
- **On Windows and Linux every frame waits for the one before it**, so `frame` is processor and GPU one after the other. A game in a window does both at once. What passes here passes there.
- **Handing the picture to the screen is not in it.** Play a chapter in a window as well and look for hitches. `vigil --debug` shows every frame.
- **`some` and `all`** compare two ways to draw shadows. Vena draws only those squares again in which something moved, and loads the rest of the image from memory. On Apple's GPUs that load can cost more than it saves. If `gpu` for `some` is higher than for `all`, turn `Graphics.keep_shadows` off there and say so.
- `spans.txt` has the same run with the time of every system, the memory of each chapter and each change of level.

## By hand

```sh
./build/vigil --tour FILE --width 1920 --height 1080 [--games N] [--minutes N] [--spans] [--trace FILE] [--all-shadows]
```

With `--minutes 30` it goes around until half an hour has passed, and lists the GPU's buffers and textures, entities, meshes, materials and memory at every change of level. From the second game on they have to be the same each time around. On Windows, run `Vigil.exe` with the same options from the folder of the package.

`vena.measure_game` does this for your own game.
