"""Keeper: the last one at the beacon. Tall, thin and bent, the fires in the cage of its chest, a bell on a long pole."""

import math
import random

from mathutils import Matrix, Vector

from motion import Arc, Cloth, Gait, Rig, keyed, play, rot, wave
from shapes import Body, basis, ellipse, smooth

COAT, LINING, IRON, BRASS, BONE, SOOT, FIRE = "#39414c", "#20242b", "#4b5056", "#a8803f", "#d9cfba", "#17191c", "#ff9a3c"

TIP, BUTT = 1.75, -1.12
MOVING = {"hips", "weapon"}
# Clips that only this character has. Its swing is the bell that comes straight down.
EXTRA = ["toll", "ring", "gale", "listen", "pinned", "change", "give"]
WALK, RUN = 1.5, 2.9

ARM = Vector((0.28, 0.02, -0.96)).normalized()
SHOULDER = Vector((0.30, 0.0, 2.04))
ELBOW = SHOULDER + ARM * 0.46
WRIST = ELBOW + Vector((0.14, 0.10, -0.98)).normalized() * 0.46
HAND = Vector((0.12, 0.06, -0.99)).normalized()
THUMB = (Vector((0, 1, 0)) - HAND * HAND.y).normalized()
BACK = HAND.cross(THUMB).normalized()
HINGE = {"L": (-0.285, -0.045), "R": (0.285, -0.045)}
COATS = {"front": 24, "side": 78, "rear": 126, "back": 164}


def side(v, s):
    return Vector((v.x if s == "R" else -v.x, v.y, v.z))


def on_hand(s, back, along, thumb):
    return side(WRIST + BACK * back + HAND * along + THUMB * thumb, s)


GRIPS = {s: tuple(on_hand(s, -0.040, 0.105, 0.0)) for s in "LR"}


def around(angle, wide, deep, z):
    """A point on an ellipse. Angle 0 is ahead and grows to the right."""
    a = math.radians(angle)
    return Vector((math.sin(a) * wide, math.cos(a) * deep, z))


def rig():
    x = (1, 0, 0)
    b = {
        "hips": ((0, 0, 1.22), (0, 0, 1.34), None, x),
        "spine": ((0, 0, 1.34), (0, 0, 1.56), "hips", x),
        "chest": ((0, 0, 1.56), (0, 0, 2.10), "spine", x),
        "neck": ((0, 0.05, 2.10), (0, 0.09, 2.20), "chest", x),
        "head": ((0, 0.09, 2.20), (0, 0.09, 2.50), "neck", x),
    }
    for s in "LR":
        k = 1 if s == "R" else -1
        knee, ankle, ball = (k * 0.140, 0.025, 0.66), (k * 0.145, -0.03, 0.12), (k * 0.150, 0.13, 0.04)
        b[f"upper_leg.{s}"] = ((k * 0.125, 0, 1.18), knee, "hips", x)
        b[f"lower_leg.{s}"] = (knee, ankle, f"upper_leg.{s}", x)
        b[f"foot.{s}"] = (ankle, ball, f"lower_leg.{s}", x)
        b[f"toe.{s}"] = (ball, (k * 0.153, 0.25, 0.04), f"foot.{s}", x)
    for s in "LR":
        p = [side(v, s) for v in (Vector((0.10, 0, 2.02)), SHOULDER, ELBOW, WRIST)]
        b[f"shoulder.{s}"] = (tuple(p[0]), tuple(p[1]), "chest", (0, 0, 1) if s == "L" else (0, 0, -1))
        b[f"upper_arm.{s}"] = (tuple(p[1]), tuple(p[2]), f"shoulder.{s}", x)
        b[f"lower_arm.{s}"] = (tuple(p[2]), tuple(p[3]), f"upper_arm.{s}", x)
        b[f"hand.{s}"] = (tuple(p[3]), tuple(on_hand(s, 0, 0.12, 0)), f"lower_arm.{s}", x)
        b[f"fingers.{s}"] = (tuple(on_hand(s, 0, 0.12, 0)), tuple(on_hand(s, 0, 0.185, 0)), f"hand.{s}", x)
        b[f"tips.{s}"] = (tuple(on_hand(s, 0, 0.185, 0)), tuple(on_hand(s, 0, 0.25, 0)), f"fingers.{s}", x)
        b[f"thumb.{s}"] = (tuple(on_hand(s, -0.01, 0.045, 0.055)), tuple(on_hand(s, -0.040, 0.125, 0.090)), f"hand.{s}", x)
    g = Vector(GRIPS["R"])
    b["weapon"] = (tuple(g), tuple(g + Vector((0, TIP, 0))), "hand.R", x)
    b["weapon_tip"] = (tuple(g + Vector((0, TIP, -0.16))), tuple(g + Vector((0, TIP + 0.09, -0.16))), "weapon", x)
    # Shut at rest. The game turns them about their own length.
    for s in "LR":
        b[f"shutter.{s}"] = ((*HINGE[s], 1.50), (*HINGE[s], 2.06), "chest", x)
    for s in "LR":
        k = 1 if s == "R" else -1
        for name, angle in COATS.items():
            p = [around(k * angle, *size) for size in ((0.190, 0.165, 1.27), (0.265, 0.235, 0.80), (0.345, 0.310, 0.34))]
            hinge = (math.cos(math.radians(k * angle)), -math.sin(math.radians(k * angle)), 0)
            b[f"coat_{name}.{s}"] = (tuple(p[0]), tuple(p[1]), "hips", hinge)
            b[f"tail_{name}.{s}"] = (tuple(p[1]), tuple(p[2]), f"coat_{name}.{s}", hinge)
    return Rig(b)


# Mesh

def body(armature):
    b = Body()
    cloth = b.material("Coat", roughness=0.92)
    iron = b.material("Iron", metallic=0.80, roughness=0.42)
    bone = b.material("Bone", roughness=0.62)
    core = b.material("Core", roughness=0.5, emission=FIRE, strength=1.0)
    seeds = random.Random(23)

    # Hips and the thin waist under the cage
    b.tube([(0, 0, 1.14), (0, 0, 1.24), (0, 0, 1.32)], [(0.150, 0.125), (0.178, 0.150), (0.165, 0.140)], LINING, "hips", cloth, sides=20)
    b.tube([(0, 0, 1.30), (0, 0, 1.38), (0, 0, 1.47), (0, 0, 1.53)], [(0.150, 0.128), (0.098, 0.090), (0.092, 0.086), (0.150, 0.130)], COAT, waist, cloth, sides=18)
    for z, r in ((1.285, 0.182), (1.400, 0.108), (1.450, 0.102)):
        b.cord(ellipse((0, 0, z), Matrix.Identity(3), (r, r * 0.88), 26), 0.014, BRASS, waist, iron, 8)

    cage(b, iron, core)
    shutters(b, iron)
    mantle(b, cloth, iron, seeds)
    head(b, cloth, iron, bone, core)
    for s in "LR":
        arm(b, s, cloth, iron, bone)
        leg(b, s, cloth, iron)
    coat(b, cloth, iron, seeds)
    lamps(b, iron, seeds)
    bell(b, iron, cloth)
    return b.finish("Keeper.Mesh", armature, seed=7, grain=0.05, mottle=(cloth,), shade=0.62, reach=0.40, angle=32)


def waist(p):
    a, c = smooth(1.28, 1.40, p.z), smooth(1.44, 1.56, p.z)
    return {"hips": 1 - a, "spine": a * (1 - c), "chest": a * c}


def bulge(z):
    """How wide and deep the cage is at a height."""
    t = (z - 1.52) / 0.54
    k = math.sin(math.pi * (0.16 + 0.72 * t))
    return 0.105 + 0.190 * k, 0.095 + 0.165 * k


def cage(b, iron, core):
    for z, r in ((1.525, 0.021), (2.055, 0.021), (1.80, 0.010)):
        w, d = bulge(z)
        b.cord(ellipse((0, 0, z), Matrix.Identity(3), (w, d), 32), r, BRASS, "chest", iron, 8)
    b.tube([(0, 0, 1.50), (0, 0, 1.53)], [bulge(1.52), bulge(1.52)], IRON, "chest", iron, sides=24)
    for i in range(12):
        a = 360 * (i + 0.5) / 12
        path = [around(a, *bulge(z), z) for z in (1.525, 1.60, 1.69, 1.79, 1.89, 1.98, 2.055)]
        b.tube(path, [0.0085] * len(path), IRON, "chest", iron, sides=6)
    # The fires it took in: one large one and smaller ones around it.
    for x, y, z, r, h in ((0, 0, 1.72, 0.088, 0.190), (0.085, 0.035, 1.66, 0.046, 0.110), (-0.080, 0.045, 1.67, 0.050, 0.120), (0.03, -0.085, 1.66, 0.045, 0.110), (-0.045, -0.060, 1.69, 0.040, 0.120)):
        b.tube([(x, y, z - h * 0.55), (x, y, z - h * 0.35), (x * 0.9, y * 0.9, z), (x * 0.7, y * 0.7, z + h * 0.55), (x * 0.5, y * 0.5, z + h)],
               [r * 0.45, r * 0.92, r, r * 0.52, r * 0.06], FIRE, "chest", core, sides=12)


def shutters(b, iron):
    """Two curved doors that meet in front, each on its hinge at the side."""
    for s in "LR":
        k = 1 if s == "R" else -1
        grid = []
        for z in (1.505, 1.60, 1.70, 1.80, 1.90, 1.99, 2.065):
            w, d = bulge(z)
            row = [around(k * a, w + 0.030, d + 0.030, z) for a in (1.0, 14, 28, 42, 56, 70, 84, 98)]
            grid.append(row if s == "L" else row[::-1])
        b.shell(grid, 0.011, IRON, SOOT, f"shutter.{s}", iron)
        for z in (1.56, 1.80, 2.02):
            w, d = bulge(z)
            b.tube([around(k * a, w + 0.034, d + 0.034, z) for a in (4, 24, 44, 64, 84, 98)], [0.010] * 6, BRASS, f"shutter.{s}", iron, sides=6)
        x, y = HINGE[s]
        b.tube([(x, y, 1.49), (x, y, 2.08)], [0.016, 0.016], BRASS, f"shutter.{s}", iron, sides=8)


def mantle(b, cloth, iron, seeds):
    """Shingles of stiff cloth over the shoulders, like a roof over the cage."""
    b.tube([(0, 0, 2.045), (0, 0.005, 2.10), (0, 0.025, 2.17)], [(0.235, 0.195), (0.205, 0.170), (0.115, 0.110)], COAT, "chest", cloth, sides=24)
    for s in "LR":
        k = 1 if s == "R" else -1
        bone = f"shoulder.{s}"
        for i, (out, z, size, tilt) in enumerate(((0.235, 2.125, 0.30, 12), (0.325, 2.075, 0.27, 27), (0.400, 1.995, 0.22, 47))):
            for y in (-0.10, 0.0, 0.10):
                b.block((k * out, y * 1.15, z - abs(y) * 0.22 + seeds.uniform(-0.008, 0.008)), (0.20 - 0.02 * i, size * 0.44, 0.026), COAT if i % 2 else LINING, bone, cloth,
                        turn=rot(y * 120, k * tilt, seeds.uniform(-5, 5)), bevel=0.006, jitter=0.006, seed=seeds.randrange(1 << 30), taper=(0.96, 0.96))
        # Spent candles stand on its shoulders.
        for x, y, h in ((0.215, 0.03, 0.10), (0.275, -0.05, 0.075), (0.325, 0.045, 0.055)):
            z = 2.20 - (x - 0.215) * 0.45
            b.tube([(k * x, y, z - 0.07), (k * x, y, z + h - 0.03), (k * x, y, z + h)], [0.026, 0.023, 0.018], BONE, bone, cloth, sides=10)
            b.tube([(k * x, y, z + h - 0.004), (k * x, y, z + h + 0.016)], [0.0035, 0.0030], SOOT, bone, cloth, sides=5)


def head(b, cloth, iron, bone, core):
    b.tube([(0, 0.03, 2.10), (0, 0.06, 2.17), (0, 0.085, 2.25)], [0.066, 0.056, 0.060], LINING, "neck", cloth, sides=14)
    # A hood that runs up to a point, bent backwards
    path = [(0, 0.070, 2.185), (0, 0.075, 2.27), (0, 0.078, 2.37), (0, 0.060, 2.47), (0, 0.015, 2.57), (0, -0.060, 2.655), (0, -0.140, 2.695)]
    b.tube(path, [(0.135, 0.135), (0.142, 0.150), (0.130, 0.140), (0.100, 0.105), (0.066, 0.068), (0.034, 0.034), (0.008, 0.008)], COAT, "head", cloth, sides=20)
    # A long plain face with two slits
    rows = []
    for z, w, d in ((2.145, 0.018, 0.168), (2.18, 0.050, 0.190), (2.235, 0.080, 0.215), (2.30, 0.094, 0.232), (2.365, 0.092, 0.232), (2.42, 0.070, 0.212), (2.445, 0.040, 0.192)):
        rows.append([Vector((math.sin(a) * w, d + (math.cos(a) - 1) * 0.055, z)) for a in (math.radians(v) for v in (-90, -62, -34, -11, 11, 34, 62, 90))])
    b.shell(rows[::-1], 0.014, BONE, SOOT, "head", bone)
    for s in (-1, 1):
        b.ball((s * 0.042, 0.226, 2.325), (0.022, 0.008, 0.0065), FIRE, "head", core, sides=10, rows=5, turn=rot(0, s * 10, 0))
        b.block((s * 0.042, 0.229, 2.341), (0.052, 0.012, 0.007), BONE, "head", bone, turn=rot(0, s * 10, 0), bevel=0.002)
    b.tube([(0, 0.236, 2.33), (0, 0.243, 2.26), (0, 0.226, 2.235)], [0.007, 0.011, 0.007], BONE, "head", bone, sides=8)
    # The ring of the beacon behind its head, with eight rays
    face = basis((0, 1, 0.10))
    centre = Vector((0, -0.045, 2.43))
    b.cord(ellipse(centre, face, (0.315, 0.315), 44), 0.0125, BRASS, "head", iron, 8)
    b.cord(ellipse(centre, face, (0.262, 0.262), 40), 0.0065, BRASS, "head", iron, 6)
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        ray = face @ Vector((math.cos(a), math.sin(a), 0))
        far = 0.425 if i % 2 == 0 else 0.365
        b.tube([centre + ray * 0.262, centre + ray * 0.325, centre + ray * far], [0.007, 0.0095, 0.0018], BRASS, "head", iron, sides=6)
    b.tube([(0, -0.02, 2.24), (0, -0.075, 2.19), (0, -0.070, 2.13)], [0.010, 0.012, 0.012], IRON, "head", iron, sides=6)


def arm(b, s, cloth, iron, bone):
    a, e, w = (side(v, s) for v in (SHOULDER, ELBOW, WRIST))
    up, low = e - a, w - e
    b.ball(a, 0.070, LINING, f"upper_arm.{s}", cloth, sides=14, rows=8)
    b.tube([a, a + up * 0.3, a + up * 0.7, e], [0.070, 0.062, 0.050, 0.046], COAT, f"upper_arm.{s}", cloth, sides=14)
    b.ball(e, 0.052, IRON, f"lower_arm.{s}", iron, sides=14, rows=8)
    b.cord(ellipse(a + up * 0.82, basis(up), (0.056, 0.056), 18), 0.010, BRASS, f"upper_arm.{s}", iron, 6)
    # A wide sleeve that ends short of the wrist, and a thin forearm in it
    b.tube([e, w + low.normalized() * 0.02], [0.034, 0.028], LINING, f"lower_arm.{s}", cloth, sides=10)
    ring = lambda t, r: ellipse(e + low * t, basis(low), (r, r), 16)
    b.loft([ring(0.02, 0.050), ring(0.30, 0.060), ring(0.58, 0.080), ring(0.74, 0.098), ring(0.72, 0.086), ring(0.50, 0.060)], COAT, f"lower_arm.{s}", cloth, caps=(False, False))
    b.cord(ellipse(e + low * 0.95, basis(low), (0.036, 0.036), 14), 0.008, BRASS, f"lower_arm.{s}", iron, 6)
    k = 1 if s == "R" else -1
    turn = Matrix((side(BACK, s) * k, side(HAND, s), side(THUMB, s))).transposed()
    b.block(on_hand(s, 0.002, 0.065, 0), (0.044, 0.125, 0.092), BONE, f"hand.{s}", bone, turn=turn, bevel=0.014)
    for i in range(4):
        z = 0.038 - i * 0.025
        b.tube([on_hand(s, 0, 0.115, z), on_hand(s, 0, 0.188, z)], [0.0125, 0.0115], BONE, f"fingers.{s}", bone, sides=8)
        b.ball(on_hand(s, 0, 0.187, z), 0.0135, BONE, f"tips.{s}", bone, sides=8, rows=5)
        b.tube([on_hand(s, 0, 0.185, z), on_hand(s, 0, 0.262 - 0.012 * abs(i - 1), z)], [0.0115, 0.0055], BONE, f"tips.{s}", bone, sides=8)
    b.tube([on_hand(s, -0.010, 0.040, 0.045), on_hand(s, -0.026, 0.085, 0.073), on_hand(s, -0.042, 0.130, 0.090)], [0.016, 0.013, 0.007], BONE, f"thumb.{s}", bone, sides=8)


def leg(b, s, cloth, iron):
    k = 1 if s == "R" else -1
    h, n, a = Vector((k * 0.125, 0, 1.18)), Vector((k * 0.140, 0.025, 0.66)), Vector((k * 0.145, -0.03, 0.12))
    up, low = n - h, a - n
    b.tube([h, h + up * 0.5, n], [0.078, 0.064, 0.050], LINING, f"upper_leg.{s}", cloth, sides=14)
    b.ball(n, 0.053, IRON, f"lower_leg.{s}", iron, sides=14, rows=8)
    b.tube([n, n + low * 0.4, a], [0.044, 0.046, 0.032], LINING, f"lower_leg.{s}", cloth, sides=12)
    for t in (0.34, 0.52, 0.70):
        b.cord(ellipse(n + low * t, basis(low), (0.052 - 0.014 * t, 0.052 - 0.014 * t), 16), 0.008, IRON, f"lower_leg.{s}", iron, 6)
    b.ball(a, 0.040, IRON, f"foot.{s}", iron, sides=12, rows=7)
    b.block((k * 0.148, 0.025, 0.046), (0.090, 0.235, 0.088), SOOT, f"foot.{s}", cloth, taper=(0.76, 0.72), bevel=0.014)
    b.tube([(k * 0.150, 0.125, 0.036), (k * 0.152, 0.20, 0.032), (k * 0.153, 0.275, 0.026)], [(0.044, 0.034), (0.036, 0.028), (0.010, 0.012)], SOOT, f"toe.{s}", cloth, sides=12)


def coat(b, cloth, iron, seeds):
    """Eight stiff tails hang from the belt and spread like the bell it carries."""
    for s in "LR":
        k = 1 if s == "R" else -1
        for name, angle in COATS.items():
            upper, lower = f"coat_{name}.{s}", f"tail_{name}.{s}"
            half = {"front": 21, "side": 27, "rear": 25, "back": 18}[name]
            ragged = [seeds.uniform(-0.035, 0.045) for _ in range(6)]
            rows = []
            for j, (wide, deep, z) in enumerate(((0.196, 0.170, 1.285), (0.225, 0.198, 1.06), (0.262, 0.232, 0.82), (0.300, 0.268, 0.58), (0.352, 0.316, 0.32))):
                line = []
                for i in range(6):
                    a = angle - half + 2 * half * i / 5
                    bow = 1 - 0.05 * (abs(i - 2.5) / 2.5) ** 2
                    line.append(around(k * a, wide * bow + 0.006 * (i % 2), deep * bow + 0.006 * (i % 2), z + (ragged[i] if j == 4 else 0)))
                rows.append(line if k < 0 else line[::-1])

            def weight(p, upper=upper, lower=lower):
                t = 1 - smooth(0.70, 0.90, p.z)
                root = smooth(1.20, 1.285, p.z)
                return {"hips": root, upper: (1 - root) * (1 - t), lower: (1 - root) * t}
            b.shell(rows[::-1], 0.012, COAT if name in ("front", "rear") else "#323a45", LINING, weight, cloth)
            p = around(k * angle, 0.212, 0.186, 1.235)
            b.ball(p, 0.016, BRASS, "hips", iron, sides=10, rows=6)


def lamps(b, iron, seeds):
    """Small dead lanterns on the belt: the places it has been to."""
    for k, angle, drop in ((1, 100, 0.17), (1, 52, 0.21), (-1, 96, 0.20), (-1, 140, 0.16)):
        s = "R" if k > 0 else "L"
        bone = f"coat_{'side' if angle < 110 else 'rear'}.{s}" if angle > 60 else f"coat_front.{s}"
        top, low = around(k * angle, 0.222, 0.195, 1.25), around(k * angle, 0.285, 0.258, 1.25 - drop)
        b.tube([top, low], [0.005, 0.005], IRON, bone, iron, sides=5)
        z = low.z
        b.tube([(low.x, low.y, z + 0.005), (low.x, low.y, z - 0.020)], [0.010, 0.040], BRASS, bone, iron, sides=8)
        b.tube([(low.x, low.y, z - 0.020), (low.x, low.y, z - 0.095)], [0.030, 0.030], SOOT, bone, iron, sides=8)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            x, y = low.x + 0.034 * math.cos(a), low.y + 0.034 * math.sin(a)
            b.tube([(x, y, z - 0.018), (x, y, z - 0.100)], [0.005, 0.005], BRASS, bone, iron, sides=5)
        b.tube([(low.x, low.y, z - 0.095), (low.x, low.y, z - 0.112)], [0.042, 0.038], BRASS, bone, iron, sides=8)


def bell(b, iron, cloth):
    """The snuffer. Its mouth faces down when the pole points ahead."""
    g = Vector(GRIPS["R"])
    w = "weapon"

    def at(t, x=0.0, z=0.0):
        return g + Vector((x, t, z))
    b.tube([at(BUTT), at(0.0), at(TIP - 0.02)], [0.0175, 0.0190, 0.0170], LINING, w, cloth, sides=12, loose=True)
    b.tube([at(BUTT - 0.05), at(BUTT - 0.03), at(BUTT + 0.02), at(BUTT + 0.04)], [0.010, 0.028, 0.028, 0.020], BRASS, w, iron, sides=12, loose=True)
    for t in (-0.55, -0.20, 0.35, 0.95, 1.40):
        b.tube([at(t - 0.014), at(t + 0.014)], [0.0235, 0.0235], BRASS, w, iron, sides=12, loose=True)
    b.ball(at(TIP), 0.040, BRASS, w, iron, sides=14, rows=8, loose=True)
    profile = ((0.020, 0.030), (0.000, 0.085), (-0.050, 0.120), (-0.130, 0.148), (-0.220, 0.180), (-0.285, 0.222), (-0.320, 0.265), (-0.322, 0.245), (-0.280, 0.200), (-0.200, 0.160), (-0.080, 0.125), (-0.030, 0.06))
    turn = Matrix.Rotation(math.pi, 3, "X")
    b.loft([ellipse(at(TIP, 0, z), turn, (r, r), 30) for z, r in profile], lambda c: SOOT if (c - at(TIP)).xy.length < 0.15 and c.z < g.z - 0.05 else IRON, w, iron, loose=True)
    for z, r in ((-0.050, 0.124), (-0.215, 0.183), (-0.318, 0.266)):
        b.cord(ellipse(at(TIP, 0, z), Matrix.Identity(3), (r, r), 34), 0.0085, BRASS, w, iron, 6, loose=True)
    b.tube([at(TIP, 0, -0.03), at(TIP, 0, -0.26)], [0.008, 0.008], IRON, w, iron, sides=6, loose=True)
    b.ball(at(TIP, 0, -0.28), 0.036, IRON, w, iron, sides=12, rows=7, loose=True)


# Motion

ANKLE = 0.12
FOOT = (0.090, 0.160, 0.280, 0.040, ANKLE)
TOUCH = [(BUTT - 0.05, 0.0, 0.01), (TIP + 0.26, 0.322, 0.004), (TIP - 0.26, 0.322, 0.004)]
LAID = (0.0, 0.50, 0.10, 0.035, 0.45, 0.89, 0.0)
IDLE = {
    "hips": (0.010, -0.030, -0.050), "hips_turn": (4, 0, 3), "spine": (9, 0, 1), "chest": (12, 0, 2), "look": (3, 0, 0),
    "shrug.L": (0, 0, 0), "shrug.R": (0, 0, 0), "laid": LAID,
    "foot.L": (-0.165, 0.060, ANKLE), "foot_turn.L": (0, 10, 0), "foot_roll.L": 0.0, "knee.L": -0.15,
    "foot.R": (0.170, -0.090, ANKLE), "foot_turn.R": (0, -16, 0), "foot_roll.R": 0.0, "knee.R": 0.15,
    "hand.L": (-0.475, 0.110, 1.190), "hand_space.L": 1.0, "hold.L": 0.0, "elbow.L": (-0.5, -0.9, -0.1), "wrist.L": (8, 0, 0), "curl.L": 34.0,
    "hand.R": (0.520, 0.310, 1.255), "hand_space.R": 0.0, "hold.R": 1.0, "elbow.R": (0.8, -0.7, -0.2), "wrist.R": (0, 0, 0), "curl.R": 74.0,
    "staff": (0.03, 0.10, 1.0), "slide": 0.0, "reach": -0.45,
}
BOTH = {"hold.L": 1.0, "reach": -0.50, "curl.L": 74.0, "elbow.R": (1.0, -0.2, -0.3), "elbow.L": (-1.0, -0.2, -0.3)}
UP = [(0, 17, 84)]


def idle(t, T=5.0):
    """It leans on its pole and breathes with its whole back."""
    p = dict(IDLE)
    heave, sway = wave(t, T, 1, 0.3), wave(t, T, 1, 0.05)
    p["hips"] = (0.010 + 0.014 * sway, -0.030, -0.050 - 0.008 * heave)
    p["hips_turn"] = (4, 0.8 * sway, 3 + 1.5 * sway)
    p["spine"] = (9 - 1.6 * heave, -0.5 * sway, 1)
    p["chest"] = (12 - 2.8 * heave, -0.8 * sway, 2 + 1.5 * wave(t, T, 1, 0.45))
    p["look"] = (3 + 1.5 * heave, 3.0 * wave(t, T, 1, 0.3), 9 * wave(t, T, 1, 0.50))
    p["shrug.L"], p["shrug.R"] = (0, 2.4 * heave, 0), (0, -2.4 * heave, 0)
    p["curl.L"] = 34 + 10 * wave(t, T, 1, 0.62)
    return p


def step(p, s, gait, phase, width, yaw):
    k = 1 if s == "R" else -1
    y, z, pitch, bend, _down = gait.at(phase)
    p[f"foot.{s}"] = (k * width, y, z)
    p[f"foot_turn.{s}"] = (pitch, -k * yaw, bend)


WALKING = dict(speed=WALK, period=72 / 60, duty=44 / 72, foot=FOOT, lift=0.060, strike=14, push=36, flat=0.16, rise=0.56, centre=0.0, tuck=8)
RUNNING = dict(speed=RUN, period=50 / 60, duty=21 / 50, foot=FOOT, lift=0.120, strike=10, push=42, flat=0.20, rise=0.50, centre=-0.04, tuck=18)


def walk(t):
    """Long slow steps. The pole comes down with every second one."""
    g = Gait(**WALKING)
    u = t / g.T
    p = dict(IDLE)
    c = lambda n, at: math.cos(math.tau * (n * u - at))
    step(p, "L", g, u, 0.110, 6)
    step(p, "R", g, u + 0.5, 0.110, 6)
    p["hips"] = (-0.030 * c(1, 0.33), 0.010 * c(2, 0.05), -0.095 - 0.022 * c(2, 0.13))
    p["hips_turn"] = (6, -3.0 * c(1, 0.22), -7.0 * c(1, 0.0))
    p["spine"] = (10.0, 1.5 * c(1, 0.24), 4.0 * c(1, 0.03))
    p["chest"] = (14.0 + 2.4 * c(2, 0.26), 2.0 * c(1, 0.27), 8.0 * c(1, 0.06))
    p["look"] = (4 + 1.6 * c(2, 0.30), 1.0 * c(1, 0.3), 0)
    p["hand.L"] = (-0.480, 0.100 - 0.190 * c(1, 0.05), 1.200 - 0.02 * c(1, 0.05))
    p["hand.R"] = (0.490, 0.360 + 0.100 * c(1, 0.10), 1.255 + 0.030 * c(1, 0.32))
    p["staff"] = (0.05, 0.10 - 0.14 * c(1, 0.10), 1.0)
    return p


def run(t):
    """A lope: bent low, the pole carried level at its side."""
    g = Gait(**RUNNING)
    u = t / g.T
    p = dict(IDLE)
    c = lambda n, at: math.cos(math.tau * (n * u - at))
    step(p, "L", g, u, 0.105, 4)
    step(p, "R", g, u + 0.5, 0.105, 4)
    p["hips"] = (-0.024 * c(1, 0.20), 0.016 * c(2, 0.45), -0.150 - 0.036 * c(2, 0.26))
    p["hips_turn"] = (14.0, 3.0 * c(1, 0.17), -10.0 * c(1, 0.97))
    p["spine"] = (13.0, -2.0 * c(1, 0.17), 6.0 * c(1, 0.0))
    p["chest"] = (18.0 + 3.0 * c(2, 0.40), -2.5 * c(1, 0.20), 11.0 * c(1, 0.02))
    p["look"] = (8 + 2.0 * c(2, 0.45), 0, 0)
    p["hand.L"] = (-0.500, 0.180 - 0.300 * c(1, 0.02), 1.200 - 0.10 * c(1, 0.03))
    p["curl.L"] = 46.0
    p["hand.R"] = (0.500, 0.220 + 0.080 * c(1, 0.04), 1.200 + 0.03 * c(2, 0.30))
    p["staff"] = (0.16, 0.90, 0.42 + 0.05 * c(2, 0.35))
    return p


def swing():
    """Snuff. Straight up over its head and far behind it, a beat, and straight down. 60, 7 and 96 ticks."""
    T = 163 / 60
    staff = Arc([(0, 17, 84), (0.22, 10, 70), (0.50, 2, 112), (0.72, 0, 136), (0.94, 0, 142), (1.00, 0, 120), (1.05, 0, 55), (1.10, 0, -6), (1.117, 0, -15), (1.16, 0, -12), (1.24, 0, -15),
                 (1.98, 0, -15), (2.22, 4, 20), (T, 17, 84)])
    keys = [
        (0.22, {"hand.R": (0.400, 0.420, 1.300), "look": (0, 0, 0), "hips": (0.01, 0.0, -0.090)}),
        (0.34, {**BOTH, "slide": 0.10}),
        (0.50, {"hips": (0.0, -0.060, -0.030), "hips_turn": (-3, 0, 0), "spine": (-3, 0, 0), "chest": (-6, 0, 0), "look": (-2, 0, 0), "hand.R": (0.120, 0.300, 2.300), "foot.L": (-0.150, 0.130, ANKLE + 0.03)}),
        # As tall as it gets, the bell behind it, and a beat to read it.
        (0.72, {"hips": (0.0, -0.110, -0.010), "hips_turn": (-8, 0, 0), "spine": (-8, 0, 0), "chest": (-13, 0, 0), "look": (4, 0, 0), "hand.R": (0.090, 0.120, 2.560), "foot.L": (-0.150, 0.200, ANKLE)}),
        (0.94, {"hips": (0.0, -0.130, -0.020), "hips_turn": (-10, 0, 0), "spine": (-9, 0, 0), "chest": (-15, 0, 0), "look": (8, 0, 0), "hand.R": (0.085, 0.070, 2.555), "foot.L": (-0.150, 0.210, ANKLE)}),
        (1.02, {"hips": (0.0, 0.020, -0.100), "hips_turn": (8, 0, 0), "spine": (8, 0, 0), "chest": (6, 0, 0), "hand.R": (0.080, 0.500, 2.350), "foot.L": (-0.150, 0.380, ANKLE)}),
        (1.117, {"hips": (0.0, 0.160, -0.330), "hips_turn": (26, 0, 0), "spine": (22, 0, 0), "chest": (24, 0, 0), "look": (22, 0, 0), "hand.R": (0.070, 0.900, 0.940), "foot.L": (-0.150, 0.420, ANKLE), "foot.R": (0.170, -0.120, ANKLE + 0.06), "foot_turn.R": (-26, -12, 24)}),
        (1.16, {"hand.R": (0.070, 0.930, 0.960), "chest": (20, 0, 0)}),
        (1.24, {"hips": (0.0, 0.150, -0.345), "hips_turn": (27, 0, 0), "chest": (26, 0, 0), "hand.R": (0.070, 0.940, 0.890)}),
        # Stuck. It pulls, twice.
        (1.50, {"hips": (0.0, 0.090, -0.330), "chest": (19, 0, 2), "look": (18, 0, 3), "hand.R": (0.070, 0.910, 0.900)}),
        (1.62, {"hips": (0.0, 0.140, -0.340), "chest": (25, 0, 0), "hand.R": (0.070, 0.935, 0.890)}),
        (1.82, {"hips": (0.0, 0.050, -0.320), "chest": (16, 0, -3), "look": (18, 0, -3), "hand.R": (0.070, 0.895, 0.905)}),
        (1.98, {"hips": (0.0, 0.110, -0.330), "hips_turn": (25, 0, 0), "spine": (20, 0, 0), "chest": (23, 0, 0), "look": (20, 0, 0), "hand.R": (0.070, 0.930, 0.890), "foot.L": (-0.150, 0.420, ANKLE), "foot.R": (0.170, -0.120, ANKLE + 0.06),
                "foot_turn.R": (-26, -12, 24), "slide": 0.10, **BOTH}),
        (2.22, {"hips": (0.010, 0.0, -0.140), "hips_turn": (10, 0, 2), "spine": (10, 0, 0), "chest": (12, 0, 0), "look": (6, 0, 0), "hand.R": (0.330, 0.560, 1.220), "foot.R": (0.170, -0.090, ANKLE), "foot_turn.R": (0, -16, 0), "hold.L": 0.5, "hand.L": (-0.40, 0.30, 1.16)}),
        (2.42, {"hold.L": 0.0, "slide": 0.03, "foot.L": (-0.160, 0.200, ANKLE + 0.05), "hand.L": (-0.470, 0.160, 1.130)}),
        (2.58, {"foot.L": (-0.165, 0.060, ANKLE), "hips": (0.010, -0.028, -0.060)}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def toll():
    """Flat and very wide, right to left. The bell goes far out to its right first. 60, 12 and 66 ticks."""
    T = 138 / 60
    staff = Arc([(0, 17, 84), (0.20, 45, 48), (0.45, 108, 10), (0.70, 134, 12), (0.95, 140, 12), (1.00, 128, 7), (1.05, 78, -3), (1.10, 18, -7), (1.15, -42, -8), (1.20, -92, -9), (1.27, -116, -12),
                 (1.42, -122, -14), (1.78, -118, -14), (2.02, -50, 30), (T, 17, 84)])
    keys = [
        (0.20, {"hand.R": (0.560, 0.300, 1.240), "look": (0, 0, 0), "hips": (0.02, 0.0, -0.10)}),
        (0.38, {**BOTH, "slide": 0.10, "elbow.R": (0.9, -0.6, 0.1), "elbow.L": (-0.7, 0.2, -0.6)}),
        (0.45, {"hips": (0.040, -0.040, -0.150), "hips_turn": (4, 0, -26), "spine": (8, 0, -14), "chest": (8, 0, -20), "look": (2, 0, 0), "hand.R": (0.500, 0.100, 1.300), "foot.L": (-0.180, 0.200, ANKLE)}),
        # Coiled as far as it goes, the cage turned away, only the face still on you.
        (0.70, {"hips": (0.070, -0.070, -0.200), "hips_turn": (4, 0, -38), "spine": (9, 0, -20), "chest": (9, 0, -28), "look": (2, 0, -6), "hand.R": (0.500, -0.040, 1.330), "foot.L": (-0.190, 0.260, ANKLE), "foot_turn.R": (0, -36, 0)}),
        (0.95, {"hips": (0.074, -0.080, -0.210), "hips_turn": (4, 0, -41), "chest": (9, 0, -30), "hand.R": (0.490, -0.060, 1.330), "look": (2, 0, -6)}),
        (1.02, {"hips": (0.040, 0.0, -0.220), "hips_turn": (9, 0, -18), "spine": (11, 0, -6), "chest": (13, 0, -10), "hand.R": (0.520, 0.330, 1.240), "foot.L": (-0.190, 0.330, ANKLE)}),
        (1.10, {"hips": (0.0, 0.070, -0.240), "hips_turn": (13, 0, 14), "spine": (12, 0, 10), "chest": (15, 0, 12), "look": (8, 0, 4), "hand.R": (0.200, 0.640, 1.130), "foot_turn.R": (-16, -22, 16), "foot.R": (0.170, -0.080, ANKLE + 0.03)}),
        (1.18, {"hips": (-0.040, 0.070, -0.250), "hips_turn": (14, 0, 34), "spine": (12, 0, 18), "chest": (15, 0, 24), "look": (9, 0, 10), "hand.R": (-0.170, 0.560, 1.080), "hold.L": 0.9}),
        # The weight pulls it round, and it hangs there with its side open.
        (1.30, {"hips": (-0.060, 0.050, -0.270), "hips_turn": (17, 0, 42), "spine": (15, 0, 20), "chest": (20, 0, 28), "look": (20, 0, 16), "hand.R": (-0.260, 0.440, 1.000), "hold.L": 0.3, "hand.L": (-0.520, 0.060, 1.120), "hand_space.L": 0.4}),
        (1.50, {"hips": (-0.060, 0.045, -0.290), "chest": (24, 0, 27), "look": (24, 0, 15), "hold.L": 0.0, "hand.L": (-0.540, 0.040, 1.080)}),
        (1.78, {"hips": (-0.054, 0.035, -0.270), "hips_turn": (16, 0, 38), "spine": (14, 0, 18), "chest": (20, 0, 24), "look": (16, 0, 10), "hand.R": (-0.240, 0.440, 1.010), "foot.L": (-0.190, 0.330, ANKLE), "foot.R": (0.170, -0.080, ANKLE + 0.03), "foot_turn.R": (-16, -22, 16), "slide": 0.10}),
        (2.02, {"hips": (0.0, 0.0, -0.130), "hips_turn": (8, 0, 14), "spine": (10, 0, 5), "chest": (13, 0, 7), "look": (5, 0, 0), "hand.R": (0.300, 0.480, 1.180), "foot.R": (0.170, -0.090, ANKLE), "foot_turn.R": (0, -16, 0), "foot.L": (-0.170, 0.180, ANKLE + 0.05), "hand_space.L": 0.9}),
        (2.18, {"foot.L": (-0.165, 0.060, ANKLE), "hips": (0.010, -0.028, -0.060)}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def ring():
    """The pole turned over, the bell hanging under both hands, high, and then into the floor. 78, 5 and 42 ticks."""
    T = 125 / 60
    staff = Arc([(0, 17, 84), (0.22, 20, 40), (0.46, 8, -40), (0.66, 0, -82), (0.90, 0, -86), (1.24, 0, -86), (1.383, 0, -86), (1.62, 2, -84), (1.82, 14, -10), (T, 17, 84)])
    keys = [
        (0.22, {"hand.R": (0.440, 0.520, 1.350), "look": (2, 0, 0)}),
        (0.46, {"hand.R": (0.260, 0.620, 1.850), "hips": (0.0, -0.020, -0.060), "hips_turn": (2, 0, 0), "elbow.R": (1.0, -0.3, 0.2)}),
        (0.56, {"hold.L": 1.0, "reach": -0.34, "curl.L": 74.0, "elbow.L": (-1.0, -0.3, 0.2)}),
        # On its toes, arms up, the cage wide open in front of everybody.
        (0.78, {"hips": (0.0, -0.040, 0.020), "hips_turn": (-5, 0, 0), "spine": (-6, 0, 0), "chest": (-10, 0, 0), "look": (14, 0, 0), "hand.R": (0.060, 0.450, 2.420), "foot.L": (-0.150, 0.060, ANKLE + 0.03), "foot_turn.L": (-18, 8, 18), "foot.R": (0.160, -0.070, ANKLE + 0.03), "foot_turn.R": (-18, -10, 18)}),
        (1.16, {"hips": (0.0, -0.050, 0.035), "hips_turn": (-7, 0, 0), "spine": (-8, 0, 0), "chest": (-13, 0, 0), "look": (16, 0, 0), "hand.R": (0.060, 0.420, 2.500), "foot.L": (-0.150, 0.060, ANKLE + 0.05), "foot_turn.L": (-26, 8, 26), "foot.R": (0.160, -0.070, ANKLE + 0.05), "foot_turn.R": (-26, -10, 26)}),
        (1.27, {"hand.R": (0.060, 0.430, 2.500)}),
        (1.33, {"hips": (0.0, 0.0, -0.180), "hips_turn": (10, 0, 0), "spine": (8, 0, 0), "chest": (10, 0, 0), "look": (18, 0, 0), "hand.R": (0.055, 0.570, 2.100), "foot.L": (-0.150, 0.060, ANKLE), "foot_turn.L": (0, 8, 0), "foot.R": (0.160, -0.070, ANKLE), "foot_turn.R": (0, -10, 0)}),
        (1.383, {"hips": (0.0, 0.010, -0.270), "hips_turn": (16, 0, 0), "spine": (14, 0, 0), "chest": (17, 0, 0), "hand.R": (0.055, 0.590, 1.900)}),
        (1.50, {"hips": (0.0, 0.010, -0.250), "chest": (18, 0, 0), "look": (20, 0, 0), "hand.R": (0.055, 0.590, 1.930)}),
        (1.62, {"hips": (0.0, 0.0, -0.200), "hips_turn": (12, 0, 0), "spine": (12, 0, 0), "chest": (15, 0, 0), "look": (12, 0, 0), "hand.R": (0.070, 0.590, 1.960), "hold.L": 1.0, "reach": -0.34, "elbow.L": (-1.0, -0.3, 0.2), "elbow.R": (1.0, -0.3, 0.2)}),
        (1.82, {"hips": (0.008, -0.020, -0.090), "hand.R": (0.400, 0.480, 1.400), "hold.L": 0.0, "hand.L": (-0.470, 0.200, 1.160), "look": (5, 0, 0)}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def gale():
    """It draws in all the air there is, arms wide, leaning back, and lets go. 174, 54 and 150 ticks."""
    T = 378 / 60
    staff = Arc([(0, 17, 84), (0.50, 50, 60), (1.10, 82, 20), (2.10, 88, 12), (2.80, 90, 16), (2.96, 70, 10), (3.10, 40, 2), (3.80, 36, 4), (4.20, 22, 60), (4.60, 12, 82), (5.60, 12, 82), (T, 17, 84)])
    keys = [
        (0.50, {"hips": (0.0, -0.030, -0.110), "chest": (18, 0, 0), "look": (14, 0, 0), "hand.L": (-0.420, 0.360, 1.300), "hand.R": (0.560, 0.380, 1.300), "hand_space.L": 0.4, "curl.L": 20.0}),
        (1.10, {"hips": (0.0, -0.070, -0.070), "hips_turn": (-6, 0, 0), "spine": (-4, 0, 0), "chest": (-8, 0, 0), "look": (-10, 0, 0), "hand.L": (-0.880, 0.100, 1.850), "hand.R": (0.860, 0.100, 1.880), "hand_space.L": 0.0, "elbow.L": (-0.2, -0.5, -0.9), "elbow.R": (0.2, -0.5, -0.9), "curl.L": 8.0, "slide": 0.72,
                "foot.L": (-0.220, 0.160, ANKLE), "foot.R": (0.220, -0.130, ANKLE)}),
        # Further and further back while the fire in it grows.
        (2.10, {"hips": (0.0, -0.110, -0.100), "hips_turn": (-11, 0, 0), "spine": (-11, 0, 0), "chest": (-17, 0, 0), "look": (-24, 0, 0), "hand.L": (-0.930, -0.060, 2.060), "hand.R": (0.900, -0.060, 2.080)}),
        (2.80, {"hips": (0.0, -0.130, -0.130), "hips_turn": (-14, 0, 0), "spine": (-13, 0, 0), "chest": (-20, 0, 0), "look": (-30, 0, 0), "hand.L": (-0.930, -0.110, 2.140), "hand.R": (0.900, -0.110, 2.150)}),
        (2.96, {"slide": 0.72, "hips": (0.0, 0.060, -0.180), "hips_turn": (10, 0, 0), "spine": (8, 0, 0), "chest": (6, 0, 0), "look": (8, 0, 0), "hand.L": (-0.800, 0.460, 1.800), "hand.R": (0.800, 0.460, 1.800), "foot.L": (-0.220, 0.320, ANKLE)}),
        (3.10, {"hips": (0.0, 0.110, -0.220), "hips_turn": (16, 0, 0), "spine": (10, 0, 0), "chest": (8, 0, 0), "look": (4, 0, 0), "hand.L": (-0.720, 0.560, 1.560), "hand.R": (0.720, 0.560, 1.580)}),
        (3.80, {"hips": (0.0, 0.100, -0.240), "hips_turn": (18, 0, 0), "spine": (13, 0, 0), "chest": (14, 0, 0), "look": (10, 0, 0), "hand.L": (-0.640, 0.540, 1.440), "hand.R": (0.680, 0.540, 1.460), "foot.L": (-0.220, 0.320, ANKLE)}),
        # Empty: it hangs on its pole.
        (4.20, {"slide": 0.0, "hips": (0.010, 0.060, -0.360), "hips_turn": (24, 0, 0), "spine": (22, 0, 0), "chest": (26, 0, 0), "look": (40, 0, 0), "hand.R": (0.260, 0.640, 1.400), "hand.L": (-0.300, 0.440, 0.900), "elbow.R": (0.9, -0.4, 0.0), "elbow.L": (-0.8, -0.6, 0.0), "curl.L": 30.0}),
        (4.60, {"hips": (0.010, 0.050, -0.420), "hips_turn": (26, 0, 0), "spine": (25, 0, 0), "chest": (31, 0, 0), "look": (50, 0, 3), "hand.R": (0.240, 0.640, 1.330), "hand.L": (-0.280, 0.420, 0.800)}),
        (5.10, {"hips": (0.010, 0.050, -0.400), "chest": (26, 0, 0), "look": (44, 0, -3)}),
        (5.60, {"hips": (0.010, 0.050, -0.410), "hips_turn": (25, 0, 0), "spine": (24, 0, 0), "chest": (29, 0, 0), "look": (44, 0, 0), "hand.R": (0.240, 0.640, 1.330), "hand.L": (-0.290, 0.400, 0.840), "foot.L": (-0.220, 0.320, ANKLE), "foot.R": (0.220, -0.130, ANKLE), "hand_space.L": 0.0, "elbow.L": (-0.8, -0.6, 0.0)}),
        (6.00, {"hips": (0.010, 0.0, -0.170), "hips_turn": (10, 0, 2), "spine": (12, 0, 0), "chest": (15, 0, 1), "look": (10, 0, 0), "foot.L": (-0.180, 0.180, ANKLE + 0.05), "foot.R": (0.190, -0.110, ANKLE), "hand_space.L": 0.8}),
        (6.18, {"foot.L": (-0.165, 0.060, ANKLE), "foot.R": (0.170, -0.090, ANKLE)}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def listen(t, T=4.0):
    """Its cage is shut. Head aslant, one hand at its ear, the bell held out low in front like a blind man's stick."""
    p = dict(IDLE)
    a, b = wave(t, T, 1, 0.1), wave(t, T, 2, 0.3)
    p.update({"hips": (0.0, 0.0, -0.170 - 0.006 * b), "hips_turn": (12, 0, 0), "spine": (16, 0, 2 * a), "chest": (20 - 1.5 * b, 0, 4 * a), "look": (10, 24 + 4 * a, 16 * a), "foot.L": (-0.165, 0.160, ANKLE),
              "hand.L": (-0.235, 0.200 + 0.01 * b, 2.300), "hand_space.L": 1.0, "elbow.L": (-0.9, 0.1, -0.5), "wrist.L": (-25, 0, -40), "curl.L": 16.0,
              "hand.R": (0.400, 0.520, 1.120), "staff": (-0.20 - 0.30 * a, 0.95, -0.20 + 0.03 * b), "elbow.R": (0.9, -0.6, -0.2)})
    return p


def pinned(t, T=1.6):
    """A gate on its back. Its arms are caught, and the cage has sprung open."""
    p = dict(IDLE)
    a, b = wave(t, T, 1, 0.0), wave(t, T, 2, 0.2)
    p.update({"hips": (0.02 * a, 0.060, -0.400 + 0.018 * b), "hips_turn": (20, 2 * a, 0), "spine": (17, 0, 3 * a), "chest": (14 - 3 * b, 0, 6 * a), "look": (-8 + 3 * b, 8 * a, 14 * a),
              "foot.L": (-0.240, 0.280, ANKLE), "foot.R": (0.240, -0.160, ANKLE + 0.02), "foot_turn.R": (-10, -20, 10),
              "hand.L": (-0.620, 0.240 + 0.03 * a, 1.900 + 0.02 * b), "hand_space.L": 0.0, "elbow.L": (-0.6, -0.5, -0.7), "curl.L": 6.0,
              "hand.R": (0.640, 0.320, 1.500 + 0.02 * b), "staff": (0.45, 0.60, -0.50), "elbow.R": (0.8, -0.5, 0.0)})
    return p


def change():
    """It folds over the cage with both arms, and then stands up to its full height."""
    T = 2.6
    keys = [
        (0.20, {"hips": (0.0, -0.080, -0.080), "chest": (2, 0, 8), "look": (-6, 0, 10), "hand.L": (-0.560, 0.200, 1.300), "curl.L": 12.0}),
        (0.75, {"hips": (0.0, -0.010, -0.420), "hips_turn": (26, 0, 0), "spine": (26, 0, 0), "chest": (32, 0, 0), "look": (46, 0, 0), "hand.L": (0.060, 0.330, 1.800), "hand_space.L": 1.0, "elbow.L": (-0.9, -0.1, -0.4), "hand.R": (0.380, 0.480, 1.180), "staff": (-0.20, 0.35, 0.95), "foot.L": (-0.165, 0.160, ANKLE)}),
        (1.35, {"hips": (0.0, -0.005, -0.440), "hips_turn": (27, 0, 0), "chest": (35, 0, 0), "look": (50, 0, 0), "hand.L": (0.060, 0.330, 1.790)}),
        (1.85, {"hips": (0.0, -0.060, 0.020), "hips_turn": (-6, 0, 0), "spine": (-5, 0, 0), "chest": (-9, 0, 0), "look": (-6, 0, 0), "hand.L": (-0.760, 0.060, 1.640), "curl.L": 10.0, "hand.R": (0.620, 0.220, 1.500), "staff": (0.10, 0.05, 1.0), "hand_space.L": 0.5, "elbow.L": (-0.4, -0.7, -0.6)}),
        (2.10, {"hips": (0.0, -0.060, 0.010), "chest": (-8, 0, 0), "look": (0, 0, 0), "foot.L": (-0.165, 0.160, ANKLE)}),
        (2.36, {"foot.L": (-0.165, 0.060, ANKLE), "hips": (0.008, -0.035, -0.045)}),
    ]
    return keyed(idle(0), T, keys), T


def level(t, T=4.0):
    return dict(IDLE, **{"hips": (0.0, -0.030, -0.130), "hips_turn": (4, 0, -14), "spine": (8, 0, -4), "chest": (10, 0, -6), "look": (4, 0, 0), "foot.L": (-0.160, 0.220, ANKLE), "foot.R": (0.180, -0.200, ANKLE), "foot_turn.R": (0, -36, 0),
                         "hand.R": (0.240, 0.260 + 0.004 * wave(t, T, 1, 0.1), 1.480 + 0.008 * wave(t, T, 1, 0.3)), "staff": (-0.06, 1.0, 0.02), "elbow.R": (1.0, -0.2, 0.2), "hold.L": 1.0, "reach": 0.42, "elbow.L": (-0.8, 0.0, -0.6), "curl.L": 74.0})


def cast():
    T = 1.30
    keys = [
        (0.40, {"hips": (0.0, -0.110, -0.150), "chest": (2, 0, -14), "hand.R": (0.300, 0.060, 1.480), "staff": (-0.08, 1.0, 0.10)}),
        (0.56, {"hips": (0.0, -0.115, -0.152), "hand.R": (0.302, 0.050, 1.480), "staff": (-0.08, 1.0, 0.10)}),
        (0.66, {"hips": (0.0, 0.050, -0.160), "hips_turn": (10, 0, -6), "chest": (16, 0, 2), "hand.R": (0.180, 0.480, 1.460), "staff": (-0.04, 1.0, 0.0)}),
        (0.90, {"hips": (0.0, 0.0, -0.140), "chest": (11, 0, -5), "hand.R": (0.230, 0.300, 1.490), "staff": (-0.06, 0.98, 0.12)}),
    ]
    return keyed(level(0), T, keys), T


def interact():
    T = 1.80
    keys = [
        (0.45, {"hand_space.L": 0.0, "curl.L": 10.0, "hips": (0.0, 0.050, -0.110), "hips_turn": (8, 0, -12), "chest": (14, 0, -10), "look": (12, 0, 4), "hand.L": (-0.180, 0.700, 1.250)}),
        (0.70, {"hand.L": (-0.180, 0.720, 1.230), "curl.L": 66.0}),
        (1.10, {"hand.L": (-0.190, 0.600, 0.950), "hips": (0.0, 0.0, -0.200), "chest": (20, 0, -2), "curl.L": 66.0, "look": (16, 0, 4), "hips_turn": (12, 0, -6)}),
        (1.25, {"curl.L": 16.0, "hand.L": (-0.260, 0.520, 1.000)}),
        (1.55, {"hand.L": (-0.470, 0.180, 1.120), "hand_space.L": 0.8, "hips": (0.010, -0.025, -0.060)}),
    ]
    return keyed(idle(0), T, keys), T


def air(t, T=0.8):
    a, b = wave(t, T, 1), wave(t, T, 1, 0.25)
    return dict(IDLE, **{"hips": (0, 0, -0.04 + 0.005 * a), "hips_turn": (10 + 1.4 * a, 1.2 * b, 0), "look": (14, 0, 0), "foot.L": (-0.155, 0.140 + 0.015 * a, 0.280), "foot_turn.L": (-22 + 3 * a, 6, 0),
                         "foot.R": (0.160, -0.150 - 0.015 * b, 0.300), "foot_turn.R": (-32 - 3 * b, -8, 5), "hand.L": (-0.780, 0.120 + 0.015 * b, 1.560 + 0.03 * a), "curl.L": 20.0, "hand_space.L": 0.6,
                         "hand.R": (0.700, 0.220, 1.420 + 0.025 * b), "staff": (0.25 + 0.03 * b, 0.20, 1.0)})


def jump():
    T = 0.40
    end = air(0)
    keys = [
        (0.0, {"hips": (0, 0.0, -0.260), "hips_turn": (20, 0, 0), "spine": (14, 0, 0), "chest": (16, 0, 0), "hand.L": (-0.500, -0.060, 1.050), "foot.L": (-0.155, 0.040, ANKLE), "foot.R": (0.160, -0.085, ANKLE), "foot_turn.L": (0, 7, 0), "foot_turn.R": (0, -9, 0)}),
        (0.14, {"hips": (0, 0.025, 0.000), "hips_turn": (4, 0, 0), "chest": (4, 0, 0), "hand.L": (-0.640, 0.200, 1.400), "foot.L": (-0.155, -0.020, 0.200), "foot_turn.L": (-34, 7, 14), "foot.R": (0.160, -0.125, 0.220), "foot_turn.R": (-38, -9, 10)}),
        (T, {k: end[k] for k in ("hips", "hips_turn", "spine", "chest", "hand.L", "foot.L", "foot.R", "foot_turn.L", "foot_turn.R")}),
    ]
    return keyed(end, T, keys, back=False), T


def land():
    T = 0.80
    start = {k: v for k, v in air(0).items() if k in ("hand.L", "hand.R", "staff", "look")}
    keys = [
        (0.0, {**start, "hips": (0, 0.0, -0.100), "foot.L": (-0.165, 0.080, ANKLE), "foot.R": (0.170, -0.090, ANKLE)}),
        (0.14, {"hips": (0, -0.030, -0.400), "hips_turn": (24, 0, 0), "spine": (20, 0, 0), "chest": (24, 0, 0), "look": (18, 0, 0), "hand.L": (-0.560, 0.220, 1.060), "hand.R": (0.540, 0.380, 1.180), "staff": (0.05, 0.12, 1.0)}),
        (0.56, {"hips": (0.010, -0.030, -0.070), "hips_turn": (5, 0, 3), "spine": (9, 0, 1), "chest": (12, 0, 2), "look": (3, 0, 0), "foot.L": (-0.165, 0.080, ANKLE)}),
    ]
    return keyed(idle(0), T, keys), T


def stop():
    T = 0.80
    keys = [
        (0.0, {"hips": (0, -0.060, -0.160), "hips_turn": (2, 0, -6), "chest": (8, 0, 4), "foot.L": (-0.140, 0.320, ANKLE), "foot_turn.L": (6, 5, 0), "foot.R": (0.150, -0.220, ANKLE + 0.04), "foot_turn.R": (-22, -10, 22), "hand.L": (-0.500, -0.060, 1.140)}),
        (0.18, {"hips": (0, 0.030, -0.190), "hips_turn": (12, 0, -4), "chest": (20, 0, 0), "foot_turn.L": (0, 5, 0), "hand.L": (-0.520, 0.260, 1.150)}),
        (0.44, {"hips": (0.006, 0.0, -0.090), "foot.R": (0.170, -0.090, ANKLE), "foot_turn.R": (0, -16, 0), "foot.L": (-0.150, 0.300, ANKLE), "hips_turn": (4, 0, 2), "chest": (12, 0, 2)}),
        (0.58, {"foot.L": (-0.160, 0.180, ANKLE + 0.05)}),
        (0.70, {"foot.L": (-0.165, 0.060, ANKLE)}),
    ]
    return keyed(idle(0), T, keys), T


def hurt():
    """A blow to the cage. It reels for as long as its breath is gone."""
    T = 1.60
    keys = [
        (0.08, {"hips": (0.020, -0.110, -0.080), "hips_turn": (-12, 2, 12), "spine": (-8, 0, 8), "chest": (-14, 3, 20), "look": (-16, 8, 24), "hand.L": (-0.700, 0.260, 1.400), "curl.L": 12.0, "staff": (0.18, -0.10, 1.0)}),
        (0.30, {"hips": (0.030, -0.140, -0.220), "hips_turn": (8, 2, 12), "spine": (18, 0, 5), "chest": (24, 2, 10), "look": (28, 6, 12), "hand.L": (-0.060, 0.330, 1.760), "elbow.L": (-0.9, -0.1, -0.4), "curl.L": 30.0, "hand.R": (0.500, 0.300, 1.160), "staff": (0.10, 0.20, 1.0), "foot.R": (0.190, -0.260, ANKLE), "foot_turn.R": (0, -22, 0)}),
        (0.95, {"hips": (0.020, -0.100, -0.240), "hips_turn": (12, 0, 8), "chest": (26, 0, 6), "look": (30, 3, 4), "hand.L": (-0.060, 0.330, 1.750), "foot.R": (0.190, -0.260, ANKLE)}),
        (1.20, {"foot.R": (0.180, -0.170, ANKLE + 0.04), "hips": (0.012, -0.060, -0.130)}),
        (1.36, {"foot.R": (0.170, -0.090, ANKLE), "foot_turn.R": (0, -16, 0), "hand.L": (-0.440, 0.160, 1.180), "elbow.L": (-0.5, -0.9, -0.1)}),
    ]
    return keyed(idle(0), T, keys), T


KNEEL = {"hips": (0.0, -0.040, -0.560), "hips_turn": (2, 0, 0), "spine": (8, 0, 0), "chest": (10, 0, 0), "look": (22, 0, 0), "foot.L": (-0.150, -0.470, 0.230), "foot_turn.L": (-62, 6, 50), "foot.R": (0.150, -0.470, 0.230), "foot_turn.R": (-62, -6, 50),
         "knee.L": -0.1, "knee.R": 0.1, "hand.L": (-0.085, 0.620, 1.180), "hand_space.L": 0.0, "elbow.L": (-0.8, -0.3, -0.7), "wrist.L": (18, 0, 78), "curl.L": 20.0, "hold.R": 0.0, "hand.R": (0.085, 0.620, 1.180), "elbow.R": (0.8, -0.3, -0.7), "wrist.R": (18, 0, -78), "curl.R": 20.0,
         "laid": (1.0, *LAID[1:])}


def give(t, T=4.0):
    """On its knees, the pole beside it, both hands out with the fire in them."""
    p = dict(IDLE)
    p.update(KNEEL)
    b = wave(t, T, 1, 0.3)
    p["chest"] = (10 - 2.0 * b, 0, 0)
    p["look"] = (22 + 1.5 * b, 0, 0)
    for s, k in (("L", -1), ("R", 1)):
        p[f"hand.{s}"] = (k * 0.085, 0.620, 1.180 + 0.010 * b)
    return p


def defeat():
    """It does not fall. It puts the pole down, kneels, and takes the fire out of its chest."""
    T = 2.8
    end = give(0)
    keys = [
        (0.12, {"hips": (0.020, -0.100, -0.070), "hips_turn": (-10, 2, 8), "chest": (-10, 3, 12), "look": (-12, 6, 14), "hand.L": (-0.660, 0.220, 1.360), "curl.L": 12.0, "hold.R": 1.0, "curl.R": 74.0}),
        (0.55, {"hips": (0.010, -0.040, -0.220), "hips_turn": (12, 0, 2), "spine": (18, 0, 0), "chest": (22, 0, 2), "look": (34, 0, 0), "hand.L": (-0.300, 0.340, 1.500), "hand.R": (0.560, 0.380, 0.980), "foot.L": (-0.165, 0.060, ANKLE), "foot_turn.L": (0, 10, 0),
                "foot.R": (0.165, -0.260, ANKLE + 0.03), "foot_turn.R": (-20, -10, 20), "staff": (0.25, 0.60, 0.75)}),
        (0.95, {"hips": (0.0, -0.030, -0.480), "hips_turn": (14, 0, 0), "spine": (20, 0, 0), "chest": (26, 0, 0), "look": (44, 0, 0), "foot.R": (0.150, -0.460, 0.220), "foot_turn.R": (-60, -6, 48), "foot.L": (-0.155, -0.200, 0.160), "foot_turn.L": (-30, 8, 28),
                "hand.R": (0.560, 0.360, 0.420), "staff": (0.45, 0.88, 0.05), "hold.R": 1.0, "curl.R": 74.0, "laid": (0.0, *LAID[1:])}),
        (1.15, {"hips": (0.0, -0.040, -0.560), "foot.L": (-0.150, -0.470, 0.230), "foot_turn.L": (-62, 6, 50), "hand.R": (0.540, 0.340, 0.300), "curl.R": 50.0, "laid": (0.9, *LAID[1:])}),
        (1.30, {"hips": (0.0, -0.040, -0.560), "hips_turn": (12, 0, 0), "laid": (1.0, *LAID[1:]), "curl.R": 16.0, "hold.R": 0.0, "look": (46, 0, 0)}),
        # Into the cage with both hands, and out again.
        (1.90, {"hips_turn": (6, 0, 0), "spine": (16, 0, 0), "chest": (22, 0, 0), "look": (44, 0, 0), "hand.L": (-0.090, 0.330, 1.150), "hand.R": (0.090, 0.330, 1.150)}),
        (2.10, {"hand.L": (-0.085, 0.340, 1.150), "hand.R": (0.085, 0.340, 1.150)}),
        (T, {k: end[k] for k in KNEEL}),
    ]
    return keyed(idle(0), T, keys, back=False), T


def timeline():
    """{clip: (pose at a time, seconds, loops, speed the feet are made for)}"""
    return {
        "idle": (idle, 5.0, True, 0), "walk": (walk, WALKING["period"], True, WALK), "run": (run, RUNNING["period"], True, RUN),
        "stop": (*stop(), False, 0), "jump": (*jump(), False, 0), "fall": (air, 0.8, True, 0), "land": (*land(), False, 0),
        "swing": (*swing(), False, 0), "aim": (level, 4.0, True, 0), "cast": (*cast(), False, 0), "interact": (*interact(), False, 0),
        "hurt": (*hurt(), False, 0), "defeat": (*defeat(), False, 0), "toll": (*toll(), False, 0), "ring": (*ring(), False, 0), "gale": (*gale(), False, 0),
        "listen": (listen, 4.0, True, 0), "pinned": (pinned, 1.6, True, 0), "change": (*change(), False, 0), "give": (give, 4.0, True, 0),
    }


def clips(rig):
    legs = [(f"upper_leg.{s}", 0.52, 0.095, 0.075) for s in "LR"] + [(f"lower_leg.{s}", 0.54, 0.075, 0.065) for s in "LR"]
    tails = Cloth(rig, [[f"coat_{n}.{s}", f"tail_{n}.{s}"] for s in "LR" for n in COATS], spring=70, damping=6.0, wind=0.8, limbs=legs, floor=0.03, bend=0.35)
    return play(rig, timeline(), [tails])
