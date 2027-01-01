# What CI checks

Every push runs the tests, draws the games and builds the packages on all three systems. `ci.yml` only calls scripts, so each step runs the same by hand.

| Job | Runs | Drawn by |
|---|---|---|
| macos | Apple's compiler on every Metal shader, tests, `make smoke`, `make review`, app bundles, one start from a bundle | Metal on a virtual Apple GPU |
| windows | Tests, `scripts/windows.ps1`, the camera paths at high quality | Mesa's software Vulkan |
| linux | Shader check, tests, tests with address checks | nothing |
| linux-frames | `make smoke`, `make review` | Mesa's software Vulkan |
| linux-package | The package for glibc 2.31, started in a clean Debian 12 container without network | nothing |

Packages and frames are kept for a week under the run. They are unsigned developer builds. Nothing is published, and no job has a secret.

## What a result means

- **The Mac's GPU is virtual.** It calls itself "Apple Paravirtual device" and hands the work to the host's Apple chip. It takes every shader, 4x MSAA and all the formats that Vena uses, and its checks (`MTL_DEBUG_LAYER`) work. A pass proves that the shaders compile, that Metal accepts every call, and that the pictures match Vulkan's.
- **It says nothing about speed** on a Mac that someone owns, nor about other Apple chips, Retina displays, sound or controllers. A failure to draw can come from the virtual machine, so repeat it on a real Mac before you change a shader for it.
- **Software Vulkan is no graphics card.** It shows that the calls and shaders are right, not how a driver from NVIDIA, AMD or Intel behaves. Times from it mean nothing.
- **The machines have no speakers or controllers, and no job opens a window.**

## When a job is red

- "The job was not acquired by Runner": GitHub had no Mac free for 15 minutes. Nothing is wrong, run the job again.
- A camera path: the frames are in the run's `-frames` artifact, and the log names the frame and the place.
- Every download has a hash in `scripts/ci-setup.sh` or `scripts/ci-setup.ps1`. Change version and hash together, also when `workspace.blood` pins another Blood.
