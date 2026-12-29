# Reproducing the measurements

Build with the pinned Blood toolchain in release mode. The scripts use optimization level 3. Run GPU commands from a login session with access to the Mac's Metal device. CPU tests and the wave CPU benchmark do not need a display.

```sh
make build
./build/vena --scene wave --count 10000 --bench-cpu --frames 600
./build/vena --scene wave --count 10000 --bench --frames 600
./build/vena --scene wave --count 100000 --samples 1 --bench --frames 180
./build/relay --bench --frames 600
```

## Local measurements

Observed on an Apple M4 with 24 GB of unified memory. Results vary with display load, thermal state, and resolution. These measurements use the built-in wave scene. The camera sees every cube. Both color and shadow rendering are enabled.

| Scene | Output | Mean GPU time per command buffer | Submission p50 |
|---|---|---:|---:|
| 10,000 animated cubes | 1280 × 720, 4× MSAA | 0.65 ms | 0.43 ms |
| 100,000 animated cubes | 1280 × 720, 1 sample | 3.05 ms | 3.90 ms |

The table reports the median of the first three optimized runs per scene after 30 warmup frames per run. Each scene used one color geometry draw and one shadow draw. Sky, bloom, tone mapping and HUD draws are excluded from that geometry count. The 10,000-cube CPU benchmark measured 0.081 ms of simulation and 0.221 ms of transform propagation and extraction per frame in a separate run, with zero measured Blood heap allocations and zero buffer copies across the timed loop.

In five later 10,000-cube runs, mean GPU times ranged from 3.75 to 4.32 ms and submission p50 ranged from 1.63 to 1.99 ms. The two builds were interleaved again, using the working copy and a clean source extraction. Both saw the slowdown. The cause was not isolated. A repeated CPU test in the clean extraction took 0.126 ms for simulation and 0.337 ms for extraction, still with zero measured allocations and copies. Use the commands above to measure your own workload.

Specializing the rigid opaque pipelines removed joint reads and fragment discard from those draws. In alternating builds the median 10,000-cube GPU time went from 2.49 ms to 0.65 ms. Matching PNGs from the robot, wave and race scenes were byte-identical before and after the change.

## What the timer includes

- `--bench-cpu` runs the application schedule, transform propagation, frustum tests, and draw list construction. Allocation counters come from Blood and exclude graphics-driver allocations.
- `--bench` also uploads any new resources, encodes the render passes, submits work and drains the command queue at the end. Shaders are compiled before warmup. There is no display presentation or audio playback. Each simulation step uses 1/60 s.
- GPU time is the mean of `GPUEndTime - GPUStartTime` from completed Metal command buffers. Work can overlap across the three in-flight slots. Its reciprocal is not the measured frame rate.
- Submission p50 and p95 include queue backpressure. Offscreen throughput divides completed frames by total wall time. Neither number is a promise of displayed fps.
- Tab in a live window shows recent frame rate, mean GPU time, visible instances and color geometry draws. The window uses the display's backing scale and vsync by default.

## Checks

```sh
make test
blood test --release --asan
make smoke
```

The smoke test writes PNGs from real Metal rendering with API validation enabled. It compares two animated poses, checks the winning state of the automated race and confirms that a missing GLB fails. Examine the images in `build/review/` after any visual change.
