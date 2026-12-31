# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy==2.2.6"]
# ///
"""Make Vigil's tiling textures. Nothing is downloaded or traced: it is all noise and arithmetic.

    uv run examples/vigil/art/textures.py

Writes three PNG files per material to assets/levels/vigil/textures:
    NAME_color.png    sRGB color
    NAME_normal.png   tangent-space normal, green up
    NAME_surface.png  linear: red is occlusion, green is roughness, blue is metal
and undercroft_around.png, which the undercroft's puddles reflect.
The same version of numpy writes the same pixels every time.
"""
import pathlib
import struct
import zlib

import numpy as np

OUT = pathlib.Path(__file__).parent.parent / "assets/levels/vigil/textures"


def noise(size, scale, seed, stretch=(1.0, 1.0), slope=1.0):
    """Tiling noise from random waves. Features are about 1/scale of the tile."""
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.rfftfreq(size) * size, indexing="ij")
    f = np.hypot(fx * stretch[0], fy * stretch[1])
    power = 1.0 / (1.0 + (f / scale) ** 2) ** slope
    power[0, 0] = 0.0
    wave = np.fft.irfft2(power * np.exp(2j * np.pi * rng.random(f.shape)), s=(size, size))
    return (wave - wave.mean()) / wave.std()


def cells(size, count, seed):
    """Distance to the nearest of some random points, and which one it is, across the edges too."""
    rng = np.random.default_rng(seed)
    points = rng.random((count, 2)) * size
    y, x = np.mgrid[0:size, 0:size].astype(float)
    best = np.full((size, size), 1e9)
    which = np.zeros((size, size), int)
    for i, (px, py) in enumerate(points):
        dx, dy = np.abs(x - px), np.abs(y - py)
        d = np.hypot(np.minimum(dx, size - dx), np.minimum(dy, size - dy))
        which = np.where(d < best, i, which)
        best = np.minimum(best, d)
    return best, which


def step(low, high, x):
    t = np.clip((x - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a, b, t):
    return np.asarray(a, float) * (1.0 - t[..., None]) + np.asarray(b, float) * t[..., None]


def normal(height, strength):
    """Rows run down the picture and green points up, so the slope along y changes sign."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(dx)], -1)
    return (n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5) * 255.0


def occlusion(height, reach):
    """Lower than its surroundings means less light."""
    size = height.shape[0]
    fy, fx = np.meshgrid(np.fft.fftfreq(size), np.fft.rfftfreq(size), indexing="ij")
    around = np.fft.irfft2(np.fft.rfft2(height) * np.exp(-2.0 * (np.pi * reach) ** 2 * (fx**2 + fy**2)), s=height.shape)
    return np.clip(1.0 - 0.45 * np.clip(around - height, 0.0, None), 0.35, 1.0)


def png(path, pixels, coarse):
    """8-bit RGB. Coarser steps in the noise make a much smaller file."""
    data = np.clip(np.round(pixels / coarse) * coarse, 0, 255).astype(np.uint8)
    height, width, depth = data.shape
    rows = data.reshape(height, -1).astype(int)
    left = np.hstack([np.zeros((height, depth), int), rows[:, :-depth]])
    up = np.vstack([np.zeros((1, rows.shape[1]), int), rows[:-1]])
    corner = np.vstack([np.zeros((1, rows.shape[1]), int), left[:-1]])
    guess = left + up - corner
    a, b, c = abs(guess - left), abs(guess - up), abs(guess - corner)
    paeth = np.where((a <= b) & (a <= c), left, np.where(b <= c, up, corner))
    kinds = [(rows - x) % 256 for x in (0, left, up, (left + up) // 2, paeth)]
    cost = np.stack([np.where(k > 127, 256 - k, k).sum(1) for k in kinds])
    pick = cost.argmin(0)
    raw = b"".join(bytes([p]) + kinds[p][y].astype(np.uint8).tobytes() for y, p in enumerate(pick))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    head = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def save(name, color, height, bump, rough, metal, reach=6.0):
    OUT.mkdir(parents=True, exist_ok=True)
    surface = np.stack([occlusion(height, reach), rough, np.broadcast_to(metal, rough.shape)], -1)
    png(OUT / f"{name}_color.png", color, 4)
    png(OUT / f"{name}_normal.png", normal(height, bump), 4)
    png(OUT / f"{name}_surface.png", np.clip(surface, 0.0, 1.0) * 255.0, 8)


def rock(size):
    """One dressed face of limestone: soft swells, strokes of a chisel, pits and a few cracks."""
    swell = noise(size, 3, 11, slope=2.2)
    grain = noise(size, 60, 12, slope=1.1)
    strokes = noise(size, 40, 13, stretch=(1.0, 0.16), slope=1.6)
    pits = step(1.5, 2.6, noise(size, 26, 14, slope=1.8))
    cracks = step(0.05, 0.0, np.abs(noise(size, 4, 15, slope=1.7))) * step(0.3, 1.2, noise(size, 3, 16, slope=2.0))
    height = 0.55 * swell + 0.16 * grain + 0.34 * strokes - 1.3 * pits - 1.1 * cracks
    return height, swell, grain, pits, cracks


def stone(size=512):
    height, swell, grain, pits, cracks = rock(size)
    warm = step(-1.4, 1.6, noise(size, 4, 17, slope=1.8))
    color = mix((163, 154, 136), (184, 175, 155), warm)
    color *= (1.0 + 0.035 * swell + 0.035 * grain - 0.24 * pits - 0.30 * cracks)[..., None]
    lichen = step(1.35, 1.9, noise(size, 9, 18, slope=1.5))
    color = color * (1 - 0.2 * lichen[..., None]) + np.array((148, 150, 118)) * 0.2 * lichen[..., None]
    save("stone", color, height, 1.0, 0.88 + 0.05 * grain * 0.5 + 0.08 * pits, 0.0)


def wet(size=512):
    """The same stone with water in its hollows."""
    height, swell, grain, pits, cracks = rock(size)
    level = -0.25
    water = step(level + 0.35, level - 0.05, height)
    flooded = np.maximum(height, level + 0.10 * height)
    color = mix((104, 100, 91), (128, 123, 111), step(-1.4, 1.6, noise(size, 4, 17, slope=1.8)))
    color *= (1.0 + 0.04 * grain - 0.25 * cracks - 0.22 * water)[..., None]
    save("wet", color, flooded, 0.8, 0.36 + 0.04 * grain - 0.29 * water, 0.0)


def metal(size=256):
    """Hammered iron with rust in the dents."""
    near, which = cells(size, 90, 21)
    dents = np.clip(near / (size / 9.0), 0.0, 1.0) ** 2
    grain = noise(size, 50, 22, slope=1.0)
    rust = step(1.2, 2.4, noise(size, 7, 23, slope=1.4) + 0.5 * dents)
    tone = np.random.default_rng(24).random(90)[which]
    color = mix((66, 64, 61), (86, 83, 78), tone * 0.6 + 0.2) * (1.0 + 0.05 * grain)[..., None]
    color = color * (1 - rust[..., None]) + np.array((92, 64, 46)) * (1.0 + 0.1 * grain)[..., None] * rust[..., None]
    save("metal", color, 1.6 * dents + 0.10 * grain + 0.35 * rust, 0.9, 0.44 + 0.05 * grain + 0.38 * rust, 1.0 - 0.9 * rust, 4.0)


def wood(size=512):
    """Four upright planks to a tile, each cut from another place in the grain."""
    y, x = np.mgrid[0:size, 0:size] / size
    plank = (x * 4).astype(int) % 4
    across = x * 4 % 1.0
    offset = np.array([0.0, 0.37, 0.71, 0.18])[plank]
    bend = noise(size, 3, 31, stretch=(1.0, 2.5), slope=2.0) * 0.05
    rings = np.sin(2 * np.pi * (7 * (across + bend) + 5 * offset))
    fibre = noise(size, 90, 32, stretch=(1.0, 14.0), slope=1.0)
    checks = step(1.5, 2.3, noise(size, 60, 33, stretch=(1.0, 12.0), slope=1.3))
    gap = step(0.035, 0.0, np.minimum(across, 1.0 - across))
    height = 0.18 * rings + 0.22 * fibre - 1.2 * checks - 2.6 * gap
    tone = np.array([1.0, 0.88, 1.08, 0.94])[plank]
    color = mix((94, 66, 43), (126, 90, 60), 0.5 + 0.28 * rings + 0.1 * fibre)
    color *= (tone * (1.0 - 0.45 * checks) * (1.0 - 0.72 * gap))[..., None]
    save("wood", color, height, 0.9, 0.74 + 0.05 * fibre + 0.12 * checks + 0.1 * gap, 0.0)


def cloth(size=256):
    """Coarse undyed linen."""
    y, x = np.mgrid[0:size, 0:size] / size
    threads = 64
    over = ((x * threads).astype(int) + (y * threads).astype(int)) % 2
    round_x, round_y = np.abs(np.sin(np.pi * x * threads)), np.abs(np.sin(np.pi * y * threads))
    height = np.where(over == 0, 0.5 + 0.5 * round_y, 0.5 * round_x)
    slub = noise(size, 20, 41, stretch=(1.0, 5.0), slope=1.2) + noise(size, 20, 42, stretch=(5.0, 1.0), slope=1.2)
    stain = step(0.4, 2.0, noise(size, 3, 43, slope=1.6))
    color = mix((150, 134, 106), (176, 160, 130), step(-2.0, 2.0, slub)) * (0.80 + 0.20 * height)[..., None]
    color *= (1.0 - 0.28 * stain)[..., None]
    save("cloth", color, height + 0.08 * slub, 0.8, 0.90 + 0.03 * slub, 0.0, 3.0)


def around(width=256):
    """What the undercroft looks like from its middle: north in the middle, twice as wide as high.
    Puddles and metal reflect it. The vault has ribs, and warm lamps hang on both long walls."""
    height = width // 2
    y, x = np.mgrid[0:height, 0:width]
    turn = (x + 0.5) / width * 2 * np.pi
    up = 0.5 * np.pi - (y + 0.5) / height * np.pi
    wall = np.exp(-((up - 0.15) / 0.45) ** 2)[..., None]
    color = np.where(up[..., None] > 0, mix((40, 31, 24), (104, 78, 52), wall[..., 0]), mix((52, 41, 29), (104, 78, 52), wall[..., 0]))
    # Ribs run over the vault from wall to wall, across the way north.
    along = np.cos(turn) / np.maximum(np.tan(np.maximum(up, 0.05)), 0.05)
    color *= np.where(up > 0.35, 1.0 - 0.45 * (np.cos(along * 4.2) > 0.8), 1.0)[..., None]
    for at, far in ((0.70, 1.0), (0.80, 0.8), (0.27, 1.0), (0.19, 0.7), (0.58, 0.5)):
        d = np.hypot(np.angle(np.exp(1j * (turn - at * 2 * np.pi))) * np.cos(up), up - 0.22) / far
        color += np.array((255, 176, 92)) * (1.3 * np.exp(-(d / 0.10) ** 2) + 0.42 * np.exp(-d / 0.28))[..., None]
    png(OUT / "undercroft_around.png", color, 1)


if __name__ == "__main__":
    for make in (stone, wet, metal, wood, cloth, around):
        make()
    files = sorted(OUT.glob("*.png"))
    for file in files:
        print(f"{file.stat().st_size / 1024:7.0f} KB  {file.name}")
    print(f"{sum(f.stat().st_size for f in files) / 1024 / 1024:7.2f} MB  in all")
