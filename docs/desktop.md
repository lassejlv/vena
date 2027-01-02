# Desktop builds

Vena has one Blood game API, `vena.run`. The host is selected in [desktop.blood](../vena/src/desktop.blood) at compile time. The solver never calls Metal, Vulkan, SDL, C or another physics engine.

## Prebuilt packages

| Platform | Graphics | Start |
|---|---|---|
| macOS 15+ on Apple silicon | AppKit and native Metal | Open Vena Lab.app, Vena.app, Relay.app, Trail.app, or Vigil.app |
| Windows x64 | SDL3 GPU and Vulkan | Extract the whole ZIP. Run Lab.exe, Vena.exe, Relay.exe, Trail.exe, Vigil.exe, or Starter.exe |
| Linux x86-64 with glibc | SDL3 GPU and Vulkan | Extract the tarball. Run `./Lab`, `./Vena`, `./Relay`, `./Trail`, `./Vigil`, or `./Starter` from its folder |

The Windows and Linux packages include an SDL 3.4.22 runtime and its license. Keep it beside the executables. Install a working Vulkan driver for the GPU. The packaged Linux SDL build uses X11, including XWayland on Wayland desktops, and dynamically loads PulseAudio or ALSA. It targets glibc 2.31 or newer. The Mac app uses system frameworks only. Mac builds are locally ad-hoc signed. These are developer builds without public distribution signing or notarization. The package of Vigil for players is made and signed [by other scripts](release.md).

What has run on which system, GPU and screen is in the [compatibility table](compatibility.md).

No runtime needs the Blood compiler, a web browser, Blender, Python, Zig, or internet access. Extract the entire package before launching. The viewer expects `assets/beacon.glb` in the bundle or next to its executable. Vigil also needs `assets/warden.glb`, `assets/sentry.glb` and `assets/keeper.glb`. Relay, Trail, Vigil and Starter expect `assets/levels` there. All but Vigil copy it to the player's folder on first start. See [levels](levels.md#where-levels-live).

### License notices

Every game contains parts of Blood's standard library. The package scripts copy these notices next to the executables, or into `Contents/Resources` on macOS, and stop if one is missing. Keep them in anything you hand out.

| File | Covers | Packages |
|---|---|---|
| `BLOOD-LICENSE.txt` | Blood's runtime and standard library | All |
| `BLOOD-THIRD-PARTY-NOTICES.md` | Work the standard library derives from, including FDLIBM math, Zstandard and libdeflate compression, and number formatting | All |
| `UNICODE-LICENSE.txt` | Unicode tables in the standard library | All |
| `FONT-LICENSES.md` | The HUD fonts inside every program: Inter, Geist Mono and Noto, under the SIL Open Font License | All |
| `SDL-LICENSE.txt` | SDL3, which the Windows and Linux programs use and the cross-built packages bring along | All |
| `MINGW-W64-LICENSE.txt`, `ZIG-LICENSE.txt` | The runtime code Zig links into the programs | Cross-built Windows |

The Blood notices come from the installed toolchain that `workspace.blood` pins, so they follow it when the pin changes.

## Build on the target machine

Start from the directory containing `workspace.blood`. The workspace pins Blood 0.0.26. Install the matching compiler and a supported Clang toolchain. The Blood package lock contains no downloaded libraries. The platform linker must still find its native dependencies.

### macOS

Install the Xcode Command Line Tools, then run the following.

```sh
make test
make apps
open "build/Vena Lab.app"
./scripts/new-game.sh orbit
./scripts/bundle.sh game orbit
```

Use `games/orbit/assets/` for bundled data and optionally add `games/orbit/AppIcon.icns`. Metal compiles embedded MSL at runtime.

### Linux

Use a distribution with SDL3 development libraries and a Vulkan driver. For example, on Debian 13 install `clang`, `make`, `libsdl3-dev` and `libvulkan1` plus the appropriate GPU driver.

```sh
make test
./scripts/linux.sh all
./build/linux/Lab --verify
./build/linux/Lab
./scripts/new-game.sh orbit
./scripts/linux.sh game orbit
```

A native Linux build links the distribution's SDL3. The provided x64 archive was cross-linked with a local SDL3 runtime and an executable-relative library search path.

### Windows

Use a Visual Studio Developer PowerShell with the desktop C++ tools, a Windows SDK, Clang and Blood. Download the [SDL3 VC development package](https://github.com/libsdl-org/SDL/releases/tag/release-3.4.22) and extract it. Point `$sdk` at the directory containing `lib\x64\SDL3.lib` and `lib\x64\SDL3.dll`.

```powershell
$sdk = 'C:\SDKs\SDL3-3.4.22'
$env:LIB = "$sdk\lib\x64;$env:LIB"
$env:PATH = "$sdk\lib\x64;$env:PATH"
blood test --release --offline
.\scripts\windows.ps1 -SdlRoot $sdk
.\build\windows-x64\Lab.exe --verify
.\scripts\new-game.ps1 -Name orbit
.\scripts\windows.ps1 -SdlRoot $sdk -Game orbit
```

The native Windows script uses the SDK's import library and copies the runtime and licenses. The games need no global installation of SDL3. The tests do: `blood test` hides your `PATH` from them, so copy `SDL3.dll` into `C:\Windows\System32` first, or the tests of `vena` stop with exit 53.

## Optional distribution build from macOS

The [cross-build script](../scripts/cross-desktop.sh) uses Blood's target-specific LLVM IR, Clang and Zig's sysroots and linkers. It emits native x64 PE and ELF binaries. The local verification used Apple Clang 21 and Zig 0.15.2. The script downloads nothing.

```sh
export ZIG=/absolute/path/to/zig
export SDL3_WINDOWS_SDK=/absolute/path/to/SDL3-3.4.22
export SDL3_LINUX_LIBRARY=/absolute/path/to/libSDL3.so.0
./scripts/cross-desktop.sh
```

Use matching SDL3 releases for both targets and an x86-64 Linux shared object. If you substitute an SDL runtime, include its actual license and dependencies. Build the Linux library against glibc 2.31 or older, for example in an Ubuntu 20.04 container. Linking fails with undefined `GLIBC_` references if it needs a newer one. [ci-setup.sh](../scripts/ci-setup.sh) `package` does that, and puts in [one change of ours](../scripts/sdl-no-sink.patch): SDL 3.4.22 ended the program when PulseAudio had no device left. Output goes into `build/windows-x64` and `build/linux-x64`. Intermediate IR lives in `build/ir`. Cross-builds explicitly select a generic x64 CPU. The normal Mac build does not depend on SDL3 or Zig.

## Platform details

- Both hosts draw HUD text with the fonts inside the program. See [text](text.md). All shaders come from [one set of GLSL files](rendering.md#shaders), which follow [SDL's shader resource layout](https://wiki.libsdl.org/SDL3/SDL_CreateGPUShader). What is generated from them is checked in, so normal builds need no shader compiler.
- Use noninterlaced 8-bit PNG base-color images in GLBs for portability. The Mac file loader additionally supports JPEG via ImageIO. The pure Blood in-memory GLB path expects PNG.
- Use mono or stereo 16-bit PCM WAV on every platform. One [mixer in Blood](sound.md) makes 48 kHz stereo everywhere. SDL3 plays it on Windows and Linux, and an audio queue on the Mac. A missing output device is allowed. On the Mac a frame that hangs for more than about 50 ms leaves a gap in the sound.
- Use `vena.asset_path` for resources copied into a bundle or installed beside a binary. It needs `vena.Platform` and `std.sys.Fs`. A CLI game falls back to relative paths. For generated games run from the directory containing your own `assets` folder, or use the bundle script.
- Vulkan uses 4× MSAA when the adapter supports the requested color and depth textures. Otherwise it falls back to one sample. Vulkan benchmarks report throughput and submission latency. Metal additionally reports measured GPU command time.

## What was verified

The first two rows run on every push, see [what CI checks](../.github/workflows/README.md). The others apply to the version with Vigil's undercroft, except for the MacBook, which ran the version with Trail.

| Target | How | Result |
|---|---|---|
| macOS arm64, hosted | macOS 15, a virtual Apple GPU, Metal with its checks on | Shaders through Apple's compiler, tests, smoke captures, `--check-lights`, `--check-picture`, camera paths against the frames stored from Vulkan, app bundles. Vigil also ran in a window once |
| Windows x64, native build | Windows Server 2025, Clang 20, Mesa lavapipe | Tests, `scripts/windows.ps1`, Lab replays and camera paths against the same frames |
| Linux x64, native build | Ubuntu 24.04, Clang 18, SDL 3.4.22 built from source, Xvfb and Mesa lavapipe | Tests, smoke captures, `--check-lights`, `--check-picture`, camera paths against stored frames, 100 level loads, and Vigil played from start to finish in a window with keyboard and mouse events, with sound and without. It ran at low quality and 640 x 360, at about 9 frames a second |
| Linux x64, cross-built package | Extracted in a Debian 12 container with no network and a read-only file system | Lab replays, a full Relay race, 100 level loads, the recorded runs of Trail and Vigil, and Vigil in a window with old settings read, changed and saved |
| Windows x64, cross-built package | Wine 9 on Linux with the same software Vulkan, no network, read-only | Lab replays, a full Relay race, 20 level loads, the recorded runs of Trail and Vigil, and 20 frames of Vigil in a window |
| macOS arm64 | MacBook Pro with M4, macOS 27.2.1, Metal, a 144 Hz and a 60 Hz display, neither of them Retina | Tests, smoke captures, 100 level loads, Trail played from start to finish with key and mouse events sent to its window, a key changed and saved, and packaged Relay and Starter with live edits |

On the Mac the GameController code starts and polls, but no physical controller has been used on any system. Wine is a compatibility check, and software Vulkan is not a hardware performance test. Physical Windows and Linux GPUs, and real audio output remain untested.
