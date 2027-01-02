# What Vigil has run on

**tested** is a real device. **virtual** is a hosted machine, a software GPU or simulated input, and shows that the calls are right, not how fast it is or how it feels. **untested** means that nobody has tried. Only what a [report or a check](../.github/workflows/README.md) showed is in here.

## Systems

| System | Result | Commit, date | How |
|---|---|---|---|
| macOS 15.8, Apple chip | virtual | cc90648, 2027-01-02 | CI: tests, pictures, the package, and a window |
| macOS 26.7, Apple chip | virtual | e45ddba, 2027-01-01 | Tests and pictures, once |
| macOS 27.2, MacBook Pro M4 | **untested with Vigil** | e45ddba, 2026-12-31 | The 551 tests of that day passed. Trail ran there on 8761434, 2026-12-30 |
| Mac with an Intel processor | not built | | |
| Windows Server 2025, x64 | virtual | cc90648, 2027-01-02 | CI: tests, pictures, the package, and a window |
| Windows 10 and 11 | untested | | |
| Windows on Arm | untested | | |
| Ubuntu 24.04, x86-64 | virtual | cc90648, 2027-01-02 | CI: tests and pictures |
| Debian 12, x86-64 | virtual | cc90648, 2027-01-02 | CI: the package without a window. By script: played, upgraded and removed in a window |
| Older Linux, from glibc 2.31 | untested | | The package asks for nothing newer, but has only been started on Debian 12 |
| Wayland, through XWayland | untested | | |
| Linux on Arm | not built | | |

## GPU and driver

| GPU | Driver | Result | Commit, date |
|---|---|---|---|
| Apple Paravirtual device | Metal on macOS 15.8 | virtual | cc90648, 2027-01-02, CI |
| Apple M4 | Metal on macOS 27.2 | **untested with Vigil**. Trail passed | 8761434, 2026-12-30 |
| Other Apple chips | Metal | untested | |
| llvmpipe, Mesa 25.2 on Ubuntu, 22.3 on Debian | Vulkan on Linux | virtual | cc90648, 2027-01-02, CI |
| llvmpipe, Mesa 26.2 | Vulkan on Windows | virtual | cc90648, 2027-01-02, CI |
| NVIDIA, AMD and Intel, built in or a card of its own | Vulkan on Windows and Linux | untested | |

## Input

| Device | Result | Commit, date | How |
|---|---|---|---|
| Keyboard and mouse, Linux | virtual | cc90648, 2027-01-02 | Keys sent by a script, through every menu. The whole game with key and mouse events on 0133bd0, 2027-01-02 |
| Keyboard and mouse, macOS and Windows | untested with Vigil | | Trail took key and mouse events on the M4, 8761434, 2026-12-30 |
| Any controller that one can hold | untested | | |
| A simulated controller, Linux | virtual | 0133bd0, 2027-01-02 | Every menu and a whole game, unplugged and plugged in again |

## Screen, sound and sleep

| What happens | Result | Commit, date | How |
|---|---|---|---|
| The window gets another size, 360 x 240 to 900 x 260, and 40 sizes in two seconds | virtual | cc90648, 2027-01-02 | Linux, `window-check.sh` |
| The same on a Mac | tested with the engine, not with Vigil | e033164, 2026-12-30 | M4: set by script and dragged once |
| The screen gets smaller than it was, and back | virtual | cc90648, 2027-01-02 | Linux, `window-check.sh` |
| The window goes to another screen | tested with the engine, not with Vigil | e033164, 2026-12-30 | M4, two displays of normal density |
| High density, such as Retina or Windows at 150 percent | untested | | No test reaches it: the hosted machines and X11 have normal density |
| The computer sleeps | virtual | cc90648, 2027-01-02 | The process stopped for 20 seconds and went on. A real sleep also turns off the GPU, and that is untested |
| The sound device goes away, and another comes | virtual | cc90648, 2027-01-02 | Linux with PulseAudio. The sound comes back with the new device. If the sound service itself stops, the game goes on, but stays silent until it is started again |
| The same on macOS and Windows | untested | | |
| A computer without any sound | virtual | cc90648, 2027-01-02 | The hosted machines have none |
| 60 and 144 Hz | tested with the engine, not with Vigil | 8761434, 2026-12-30 | M4, Trail |

## For a person

About ten minutes on each computer. Fill in a row above with its name, GPU, driver and system, and the commit from `Vigil --version`.

1. Unpack the package and start it. Which question does the system ask first?
2. Play until the first lantern, with sound, then quit and continue.
3. Drag the edge of the window, make it full size and small again, and move it to a screen of another density if there is one.
4. Plug in a controller during play, use every button, and unplug it.
5. Play, put the computer to sleep for a minute, and wake it.
6. Play with headphones, unplug them, and plug them in.
7. Delete the game, and look into [the player's folder](release.md#install-upgrade-remove).
