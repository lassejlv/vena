# From nothing to a game of your own

You need an hour at most, and no copy of Vena's examples. At the end you have a folder of your own with a small game: a level, someone to walk with, sound, a title, settings, a save, and a script that packs it for players.

Vena needs **Blood 0.0.26** exactly, Git, and a graphics card or driver with Metal (macOS) or Vulkan (Windows, Linux).

## Linux

Debian 13, as a user who may use `sudo`. On another system, find the same packages there. Ubuntu 24.04 has no SDL3: see [below](#sdl3-on-ubuntu-2404).

```sh
sudo apt-get update
sudo apt-get install -y git curl clang lld libsdl3-dev libvulkan1 mesa-vulkan-drivers
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.26/tools/install/install.sh | sh -s -- --version 0.0.26
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/lassejlv/vena
./vena/scripts/new-game.sh orbit orbit
cd orbit
blood run orbit.main --release
```

`mesa-vulkan-drivers` is for AMD and Intel, and draws on the processor where there is no graphics card. For NVIDIA install its own driver. The `export` line counts for this terminal only, so add it to `~/.profile`.

### SDL3 on Ubuntu 24.04

Build it once, instead of installing `libsdl3-dev` above:

```sh
sudo apt-get install -y cmake ninja-build pkg-config libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev libxss-dev libxtst-dev libxkbcommon-dev libwayland-dev libdecor-0-dev libpulse-dev libasound2-dev libdbus-1-dev libudev-dev
curl -fsSLO https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/SDL3-3.4.22.tar.gz
tar xzf SDL3-3.4.22.tar.gz
cmake -S SDL3-3.4.22 -B sdl-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr/local
sudo ninja -C sdl-build install
sudo ldconfig
export LIBRARY_PATH=/usr/local/lib
```

The last line tells the linker where SDL is. Add it to `~/.profile` too.

## macOS

macOS 15 or newer on Apple silicon. SDL is not needed.

```sh
xcode-select --install
curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/v0.0.26/tools/install/install.sh | sh -s -- --version 0.0.26
export PATH="$HOME/.blood/bin:$PATH"
git clone https://github.com/lassejlv/vena
./vena/scripts/new-game.sh orbit orbit
cd orbit
blood run orbit.main --release
```

Wait until the window that the first line opens has finished. Add the `export` line to `~/.zprofile`.

## Windows

1. Install [Git](https://git-scm.com/download/win) and the [Build Tools for Visual Studio](https://visualstudio.microsoft.com/downloads/). In its installer choose **Desktop development with C++**, and on the right **C++ Clang tools for Windows**.
2. Open **Developer PowerShell for VS** from the Start menu. Run the rest there.

```powershell
Invoke-WebRequest https://raw.githubusercontent.com/anomalyco/blood/v0.0.26/tools/install/install.ps1 -OutFile install-blood.ps1
powershell -ExecutionPolicy Bypass -File .\install-blood.ps1 -Version 0.0.26
Invoke-WebRequest https://github.com/libsdl-org/SDL/releases/download/release-3.4.22/SDL3-devel-3.4.22-VC.zip -OutFile SDL3.zip
Expand-Archive SDL3.zip C:\SDKs
$env:PATH = "$env:LOCALAPPDATA\Programs\Blood\bin;C:\SDKs\SDL3-3.4.22\lib\x64;$env:PATH"
$env:LIB = "C:\SDKs\SDL3-3.4.22\lib\x64;$env:LIB"
```

3. `blood test` does not pass your `PATH` on to the tests, so they look for SDL in the system's folder. In a PowerShell that you open **as administrator**:

```powershell
Copy-Item C:\SDKs\SDL3-3.4.22\lib\x64\SDL3.dll C:\Windows\System32
```

4. Back in the first window:

```powershell
git clone https://github.com/lassejlv/vena
Set-ExecutionPolicy -Scope Process Bypass
.\vena\scripts\new-game.ps1 -Name orbit -To orbit
cd orbit
blood run orbit.main --release
```

Set the two `$env:` lines again in each new window.

## What you have now

A title opens. Choose Play, walk to the lamps with W A S D and the mouse, jump with Space. Escape pauses.

| File | What to try |
|---|---|
| `assets/levels/orbit/first.level.json` | Change a `position` while the game runs and save. The level follows, and you stay where you are. [Levels](levels.md) |
| `game.blood` | The player, the lamps and the sound. `walk` and `light_lamps` are the rules. [Characters](character.md), [cameras](camera.md), [sound](sound.md) |
| `screens.blood` | The title, the pause, the settings and what is saved. [Interface](interface.md), [saving](saving.md) |
| `game_tests.blood` | The game without a window. `blood test --release` runs them |
| `package.blood` | The version of Vena and what it may do |

`blood map 'vena.World*' --sig --docs` lists what the world can do, and the same works for every other name. [Which names stay](api.md), and [how games are built](guide.md).

The level can also be built by hand in the [editor](editor.md), which is in the clone of Vena:

```sh
cd ../vena
blood build editor.main --release --opt 3 -o build/editor
./build/editor ../orbit/assets/levels/orbit/first.level.json
```

## Use Vena in a game that you have

This is all that connects the two. Put it in the game's `package.blood`, and run `blood pkg lock`.

```blood
Package {
    name: "orbit"
    toolchain: "0.0.26"
    entry: "orbit.main"
    caps: [.Stdio, .Fs, .Env, .Scheduler]
    deps: [Dep {
        name: "vena"
        source: .Git { url: "https://github.com/lassejlv/vena", rev: "THE COMMIT, 40 LETTERS AND DIGITS", path: "vena" }
        caps: [.Fs, .Env, .Scheduler]
        allow_ffi: true
    }]
}
```

- `allow_ffi` lets Vena call the system for the window, the picture and the sound.
- `caps` are files, the folder of the player, and threads for loading and saving.
- `package.lock` holds the exact contents. Commit it.

**A newer Vena:** change `rev`, run `blood pkg lock`, and read the [notes](api.md#notes). Save files and levels of the older one still [open](api.md#files).

## Give it to somebody

```sh
./pack.sh                                    # macOS and Linux
.\pack.ps1 -SdlRoot C:\SDKs\SDL3-3.4.22      # Windows
```

| System | In `build/package` | Good to know |
|---|---|---|
| macOS | `orbit.app` | Signed for your Mac only. Others need a [Developer ID and notarization](https://developer.apple.com/developer-id/), or they have to allow it in the system settings |
| Linux | `orbit/`, started with the file `orbit` | Runs where glibc is as new as yours or newer, so build on the oldest system you want to reach. SDL comes along |
| Windows | `orbit\`, started with `orbit.exe` | SDL comes along. No text window opens beside the game. It has no signature, so Windows warns |

Hand out the whole folder or app. It holds the licence notices that have to go with the game. The name, the identifier and the version are at the top of the script.

## The licence

**Vena has no licence yet.** Until its author chooses one, the law gives nobody else the right to copy it, change it or hand it out, and every game contains Vena. So you can read and try it, and not give away a game made with it. The pack scripts say so each time.

The licence will be `vena/LICENSE`, inside the package, so that every game gets it with Vena. Every pack script then puts it beside the other notices as `VENA-LICENSE.txt` and stops warning. The same text is in `LICENSE` at the root, for GitHub.

## If something is wrong

| You see | It means |
|---|---|
| `114 definition(s) refused`, and `add .Fs to its Dep { caps: [...] }` | The `caps` line of the `Dep` is missing |
| `privacy_violation: priv struct literal is sealed` | The type has private parts. Use its function: `vena.Menu.new(..)`, `vena.Input.new()` |
| `unable to find library -lSDL3`, or `SDL3.lib` | SDL's development files are not installed, or `LIBRARY_PATH` (Linux) or `LIB` (Windows) is not set in this window |
| Tests end with exit 53 on Windows | They don't find `SDL3.dll`, see step 3 |
| `Open Vulkan` or `Initialize SDL` | No Vulkan driver, or no screen. `vulkaninfo --summary` lists the drivers |
| `No level first.level.json in ..` | Start the game from its own folder, or from a package |
| `Blood could not fetch Vena` | The commit is not on GitHub. Push it, or set `VENA_URL=file:///path/to/vena` and `BLOOD_PKG_ALLOW_LOCAL=1` |
| The game is in a folder called Vena | Saves, settings and changed levels of every game made with Vena are in `Vena/<name of the game>` in [the player's folder](levels.md#where-levels-live) |
