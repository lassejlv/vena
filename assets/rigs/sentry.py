"""Sentry: a guard cut from the ruin's own wall. Broad on top, short legs, a stone maul."""

import math
import random

from mathutils import Matrix, Vector

from motion import Arc, Cloth, Gait, Rig, keyed, play, rot, wave
from shapes import Body, basis, ellipse, smooth

STONE, PALE, DARK, SEAM = "#878d8d", "#a2a7a4", "#676e70", "#33373a"
IRON, COPPER, CORE = "#4a4e52", "#4f8a78", "#58c9ae"

TIP = 0.72
MOVING = {"hips", "weapon"}
# Clips that only this character has.
EXTRA = ["sweep", "lunge", "ward"]
WALK, RUN = 1.1, 3.4

ARM = Vector((0.30, 0.0, -0.954)).normalized()
SHOULDER = Vector((0.37, 0.0, 1.38))
ELBOW = SHOULDER + ARM * 0.30
WRIST = ELBOW + Vector((0.22, 0.10, -0.97)).normalized() * 0.29
HAND = Vector((0.18, 0.06, -0.98)).normalized()
THUMB = (Vector((0, 1, 0)) - HAND * HAND.y).normalized()
BACK = HAND.cross(THUMB).normalized()


def side(v, s):
    return Vector((v.x if s == "R" else -v.x, v.y, v.z))


def on_hand(s, back, along, thumb):
    return side(WRIST + BACK * back + HAND * along + THUMB * thumb, s)


GRIPS = {s: tuple(on_hand(s, -0.045, 0.105, 0.0)) for s in "LR"}


def rig():
    x = (1, 0, 0)
    b = {
        "hips": ((0, 0, 0.86), (0, 0, 0.96), None, x),
        "spine": ((0, 0, 0.96), (0, 0, 1.08), "hips", x),
        "chest": ((0, 0, 1.08), (0, 0, 1.46), "spine", x),
        "neck": ((0, 0.03, 1.46), (0, 0.04, 1.52), "chest", x),
        "head": ((0, 0.04, 1.52), (0, 0.04, 1.76), "neck", x),
    }
    for s in "LR":
        k = 1 if s == "R" else -1
        knee, ankle, ball = (k * 0.172, 0.018, 0.46), (k * 0.180, -0.02, 0.11), (k * 0.188, 0.13, 0.035)
        b[f"upper_leg.{s}"] = ((k * 0.155, 0, 0.82), knee, "hips", x)
        b[f"lower_leg.{s}"] = (knee, ankle, f"upper_leg.{s}", x)
        b[f"foot.{s}"] = (ankle, ball, f"lower_leg.{s}", x)
        b[f"toe.{s}"] = (ball, (k * 0.192, 0.23, 0.035), f"foot.{s}", x)
    for s in "LR":
        p = [side(v, s) for v in (Vector((0.12, 0, 1.37)), SHOULDER, ELBOW, WRIST)]
        b[f"shoulder.{s}"] = (tuple(p[0]), tuple(p[1]), "chest", (0, 0, 1) if s == "L" else (0, 0, -1))
        b[f"upper_arm.{s}"] = (tuple(p[1]), tuple(p[2]), f"shoulder.{s}", x)
        b[f"lower_arm.{s}"] = (tuple(p[2]), tuple(p[3]), f"upper_arm.{s}", x)
        b[f"hand.{s}"] = (tuple(p[3]), tuple(on_hand(s, 0, 0.12, 0)), f"lower_arm.{s}", x)
        b[f"fingers.{s}"] = (tuple(on_hand(s, 0, 0.12, 0)), tuple(on_hand(s, 0, 0.175, 0)), f"hand.{s}", x)
        b[f"tips.{s}"] = (tuple(on_hand(s, 0, 0.175, 0)), tuple(on_hand(s, 0, 0.225, 0)), f"fingers.{s}", x)
        b[f"thumb.{s}"] = (tuple(on_hand(s, -0.01, 0.045, 0.065)), tuple(on_hand(s, -0.045, 0.12, 0.100)), f"hand.{s}", x)
    g = Vector(GRIPS["R"])
    b["weapon"] = (tuple(g), tuple(g + Vector((0, TIP, 0))), "hand.R", x)
    b["weapon_tip"] = (tuple(g + Vector((0, TIP, 0))), tuple(g + Vector((0, TIP + 0.09, 0))), "weapon", x)
    for name, k in (("front", 1), ("back", -1)):
        b[f"plate_{name}"] = ((0, k * 0.165, 0.875), (0, k * 0.190, 0.56), "hips", x)
    return Rig(b)


# Mesh

def turned(direction, hint=(1, 0, 0)):
    return basis(direction, hint)


def body(armature):
    b = Body()
    stone = b.material("Stone", roughness=0.88)
    iron = b.material("Iron", metallic=0.75, roughness=0.46)
    copper = b.material("Verdigris", metallic=0.35, roughness=0.55)
    core = b.material("Core", roughness=0.35, emission=CORE, strength=0.45)
    seeds = random.Random(11)

    def rock(centre, size, weight, tone=STONE, turn=None, chips=3, taper=(1, 1), bevel=0.016, loose=False):
        b.block(centre, size, tone, weight, stone, turn=turn, bevel=bevel, chips=chips, taper=taper, jitter=min(size) * 0.022, rough=0.006 if min(size) > 0.07 else 0.0,
                seed=seeds.randrange(1 << 30), loose=loose)

    # Hips and waist
    rock((0, 0, 0.855), (0.36, 0.27, 0.135), "hips", DARK, taper=(1.08, 1.05))
    b.tube([(0, 0, 0.90), (0, 0, 0.96), (0, 0, 1.03), (0, 0, 1.12)], [(0.150, 0.120), (0.135, 0.108), (0.142, 0.112), (0.165, 0.125)], SEAM, waist, iron, sides=20)
    for z, w in ((0.945, "hips"), (0.990, "spine"), (1.035, "spine")):
        b.cord(ellipse((0, 0, z), Matrix.Identity(3), (0.158, 0.126), 24), 0.0155, IRON, w, iron, 8)
    b.cord(ellipse((0, 0, 0.905), Matrix.Identity(3), (0.193, 0.152), 28, 3.2), 0.017, COPPER, "hips", copper, 8)

    # Chest: a big trapezoid, a slab on the back, a round stone set in the front
    rock((0, 0.0, 1.265), (0.47, 0.335, 0.365), "chest", STONE, chips=4, taper=(1.24, 1.10), bevel=0.022)
    rock((0, 0.135, 1.120), (0.30, 0.10, 0.10), "chest", DARK, chips=2)
    rock((-0.155, 0.172, 1.355), (0.215, 0.065, 0.135), "chest", PALE, chips=2, turn=rot(-5, 4, 0))
    rock((0.155, 0.172, 1.355), (0.215, 0.065, 0.135), "chest", PALE, chips=2, turn=rot(-5, -4, 0))
    rock((0, -0.205, 1.385), (0.36, 0.105, 0.50), "chest", DARK, chips=4, taper=(0.80, 0.9), turn=rot(-4), bevel=0.018)
    face = basis((0, 1, 0.06))
    b.tube([(0, 0.150, 1.225), (0, 0.196, 1.228)], [0.078, 0.074], SEAM, "chest", iron, sides=24)
    b.cord(ellipse((0, 0.192, 1.228), face, (0.073, 0.073), 26), 0.0125, COPPER, "chest", copper, 8)
    b.ball((0, 0.188, 1.228), (0.046, 0.022, 0.046), CORE, "chest", core, sides=18, rows=7)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        b.block((0.073 * math.cos(a), 0.199, 1.228 + 0.073 * math.sin(a)), (0.030, 0.022, 0.030), COPPER, "chest", copper, turn=rot(0, 45, 0), bevel=0.004)

    # Head: a small block sunk between the shoulders, one slot for a face
    b.tube([(0, 0.03, 1.42), (0, 0.035, 1.55)], [0.075, 0.070], SEAM, "neck", iron, sides=16)
    rock((0, 0.035, 1.635), (0.205, 0.215, 0.205), "head", PALE, chips=3, taper=(0.72, 0.76), bevel=0.018)
    rock((0, 0.128, 1.692), (0.222, 0.062, 0.050), "head", STONE, chips=1, turn=rot(8), bevel=0.010)
    b.block((0, 0.138, 1.640), (0.140, 0.020, 0.040), SEAM, "head", iron, bevel=0.005)
    b.ball((0, 0.147, 1.640), (0.0165, 0.008, 0.0165), CORE, "head", core, sides=14, rows=6)
    rock((0, 0.132, 1.578), (0.150, 0.045, 0.060), "head", STONE, chips=1, bevel=0.010)

    for s in "LR":
        arm(b, s, rock, iron, copper)
        leg(b, s, rock, iron, copper)
    plates(b, copper, iron)
    maul(b, rock, iron, copper, core)
    return b.finish("Sentry.Mesh", armature, seed=5, grain=0.05, mottle=(stone,), shade=0.66, reach=0.40, angle=24)


def waist(p):
    a, c = smooth(0.92, 1.00, p.z), smooth(1.02, 1.10, p.z)
    return {"hips": 1 - a, "spine": a * (1 - c), "chest": a * c}


def arm(b, s, rock, iron, copper):
    k = 1 if s == "R" else -1
    a, e, w = (side(v, s) for v in (SHOULDER, ELBOW, WRIST))
    up, low = e - a, w - e
    # Shoulder slab, tilted like a roof tile
    rock(a + Vector((k * 0.045, 0, 0.085)), (0.285, 0.345, 0.150), f"shoulder.{s}", STONE, turn=rot(0, k * 17, 0), chips=4, taper=(0.84, 0.88), bevel=0.020)
    rock(a + Vector((k * 0.095, 0, -0.020)), (0.175, 0.285, 0.090), f"shoulder.{s}", DARK, turn=rot(0, k * 24, 0), chips=2)
    b.ball(a, 0.082, SEAM, f"upper_arm.{s}", iron, sides=16, rows=9)
    b.tube([a, e], [0.050, 0.050], SEAM, f"upper_arm.{s}", iron, sides=12)
    rock(a + up * 0.55, (0.160, 0.175, 0.165), f"upper_arm.{s}", STONE, turn=turned(-up), chips=3)
    b.ball(e, 0.066, IRON, f"lower_arm.{s}", iron, sides=16, rows=9)
    b.tube([e, w + low.normalized() * 0.02], [0.046, 0.052], SEAM, f"lower_arm.{s}", iron, sides=12)
    rock(e + low * 0.54, (0.175, 0.190, 0.215), f"lower_arm.{s}", PALE, turn=turned(low), chips=3, taper=(1.16, 1.14), bevel=0.018)
    b.cord(ellipse(e + low * 0.93, turned(low), (0.098, 0.106), 20, 4), 0.014, COPPER, f"lower_arm.{s}", copper, 8)
    # Fist: a palm block, three thick fingers, a thumb
    turn = Matrix((side(BACK, s) * k, side(HAND, s), side(THUMB, s))).transposed()
    rock(on_hand(s, 0.004, 0.065, 0), (0.090, 0.130, 0.150), f"hand.{s}", STONE, turn=turn, chips=1, bevel=0.014)
    for i in range(3):
        z = 0.050 - i * 0.050
        rock(on_hand(s, 0.0, 0.148, z), (0.050, 0.056, 0.046), f"fingers.{s}", DARK, turn=turn, chips=0, bevel=0.010)
        rock(on_hand(s, 0.0, 0.200, z), (0.044, 0.050, 0.043), f"tips.{s}", DARK, turn=turn, chips=0, bevel=0.010)
    p, q = on_hand(s, -0.022, 0.050, 0.075), on_hand(s, -0.050, 0.120, 0.095)
    rock((p + q) / 2, (0.046, 0.046, 0.090), f"thumb.{s}", DARK, turn=turned(q - p), chips=0, bevel=0.010)


def leg(b, s, rock, iron, copper):
    k = 1 if s == "R" else -1
    h, n, a = Vector((k * 0.155, 0, 0.82)), Vector((k * 0.172, 0.018, 0.46)), Vector((k * 0.180, -0.02, 0.11))
    up, low = n - h, a - n
    b.ball(h, 0.078, SEAM, f"upper_leg.{s}", iron, sides=16, rows=9)
    b.tube([h, n], [0.052, 0.050], SEAM, f"upper_leg.{s}", iron, sides=12)
    rock(h + up * 0.52, (0.175, 0.200, 0.215), f"upper_leg.{s}", STONE, turn=turned(-up), chips=3, taper=(1.08, 1.05))
    b.ball(n, 0.066, IRON, f"lower_leg.{s}", iron, sides=16, rows=9)
    rock(n + Vector((0, 0.058, 0.004)), (0.120, 0.060, 0.125), f"lower_leg.{s}", PALE, chips=2, bevel=0.014)
    b.tube([n, a], [0.048, 0.048], SEAM, f"lower_leg.{s}", iron, sides=12)
    rock(n + low * 0.56, (0.180, 0.195, 0.215), f"lower_leg.{s}", STONE, turn=turned(low), chips=3, taper=(1.14, 1.12), bevel=0.018)
    b.cord(ellipse(n + low * 0.90, turned(low), (0.106, 0.112), 20, 4), 0.013, COPPER, f"lower_leg.{s}", copper, 8)
    b.ball(a, 0.060, SEAM, f"foot.{s}", iron, sides=14, rows=7)
    rock((k * 0.184, 0.010, 0.050), (0.200, 0.235, 0.098), f"foot.{s}", DARK, chips=2, taper=(0.84, 0.86), bevel=0.014)
    rock((k * 0.190, 0.178, 0.037), (0.190, 0.092, 0.072), f"toe.{s}", DARK, chips=1, taper=(0.90, 0.80), bevel=0.012)


def plates(b, copper, iron):
    """Three linked plates hang front and back."""
    for name, k in (("front", 1), ("back", -1)):
        bone = f"plate_{name}"
        for i, (z, w, h) in enumerate(((0.815, 0.150, 0.105), (0.705, 0.132, 0.100), (0.600, 0.108, 0.098))):
            y = k * (0.168 + (0.875 - z) * 0.08)
            b.block((0, y, z), (w, 0.018, h), COPPER, bone, copper, turn=rot(-k * 4.5), bevel=0.006, taper=(1.12, 1))
            if i:
                b.tube([(-0.05, y, z + 0.054), (0.05, y, z + 0.054)], [0.008, 0.008], IRON, bone, iron, sides=8)


def maul(b, rock, iron, copper, core):
    g = Vector(GRIPS["R"])

    def at(t, x=0.0, z=0.0):
        return g + Vector((x, t, z))
    w = "weapon"
    b.tube([at(-0.42), at(0.0), at(0.62)], [0.0195, 0.0205, 0.0215], IRON, w, iron, sides=12, loose=True)
    b.tube([at(-0.46), at(-0.45), at(-0.415), at(-0.405)], [0.020, 0.031, 0.031, 0.022], COPPER, w, copper, sides=12, loose=True)
    for t in (-0.10, 0.10):
        b.tube([at(t - 0.010), at(t + 0.010)], [0.027, 0.027], COPPER, w, copper, sides=12, loose=True)
    # The long side of the head follows the knuckles, so it leads a downward blow.
    rock(at(TIP - 0.055), (0.165, 0.185, 0.345), w, STONE, chips=4, bevel=0.018, loose=True)
    for z in (-0.095, 0.095):
        b.block(at(TIP - 0.055, 0, z), (0.182, 0.202, 0.030), COPPER, w, copper, bevel=0.006, loose=True)
    b.tube([at(TIP + 0.025), at(TIP + 0.052)], [0.044, 0.040], SEAM, w, iron, sides=18, loose=True)
    b.ball(at(TIP + 0.050), (0.027, 0.014, 0.027), CORE, w, core, sides=14, rows=6, loose=True)


# Motion

ANKLE = 0.11
FOOT = (0.090, 0.150, 0.245, 0.035, ANKLE)
TOUCH = [(-0.46, 0.0, 0.03), (TIP + 0.045, 0.155, 0.004), (TIP - 0.150, 0.155, 0.004)]
IDLE = {
    "hips": (0.012, -0.010, -0.030), "hips_turn": (1, 0, 4), "spine": (3, 0, 2), "chest": (5, 0, 3), "look": (4, 0, 0),
    "shrug.L": (0, 0, 0), "shrug.R": (0, 0, 0),
    "foot.L": (-0.205, 0.045, ANKLE), "foot_turn.L": (0, 12, 0), "foot_roll.L": 0.0, "knee.L": -0.2,
    "foot.R": (0.210, -0.060, ANKLE), "foot_turn.R": (0, -16, 0), "foot_roll.R": 0.0, "knee.R": 0.2,
    "hand.L": (-0.480, 0.110, 0.830), "hand_space.L": 1.0, "hold.L": 0.0, "elbow.L": (-0.55, -0.8, -0.1), "wrist.L": (10, 0, 0), "curl.L": 48.0,
    "hand.R": (0.455, 0.165, 0.845), "hand_space.R": 1.0, "hold.R": 1.0, "elbow.R": (0.6, -0.8, -0.1), "wrist.R": (0, 0, 0), "curl.R": 74.0,
    "staff": (-0.10, 0.84, -0.44), "slide": 0.0, "reach": 0.25,
}
GUARD = {
    "hips": (0.0, -0.030, -0.075), "hips_turn": (3, 0, -26), "spine": (4, 0, -6), "chest": (6, 0, -8), "look": (4, 0, 0),
    "foot.L": (-0.180, 0.210, ANKLE), "foot_turn.L": (0, -2, 0), "foot.R": (0.215, -0.200, ANKLE), "foot_turn.R": (0, -46, 0),
    "hand.R": (0.200, 0.110, 1.090), "hand_space.R": 0.0, "staff": (-0.10, 1.0, 0.05), "elbow.R": (1.0, -0.10, 0.45),
    "hold.L": 1.0, "reach": 0.24, "elbow.L": (-0.8, 0.0, -0.7), "curl.L": 74.0,
}


def idle(t, T=5.0):
    """A slow settling of weight, and a look along the wall and back."""
    p = dict(IDLE)
    heave, sway = wave(t, T, 1, 0.3), wave(t, T, 1, 0.05)
    p["hips"] = (0.012 + 0.009 * sway, -0.010, -0.030 - 0.005 * heave)
    p["hips_turn"] = (1, 0.8 * sway, 4 + 1.0 * sway)
    p["spine"] = (3 - 1.0 * heave, -0.4 * sway, 2)
    p["chest"] = (5 - 1.8 * heave, -0.6 * sway, 3 + 1.2 * wave(t, T, 1, 0.45))
    p["look"] = (4 + 1.0 * heave, 0, 11 * wave(t, T, 1, 0.50) + 3.0 * wave(t, T, 2, 0.5))
    p["shrug.L"], p["shrug.R"] = (0, 1.8 * heave, 0), (0, -1.8 * heave, 0)
    p["curl.L"] = 48 + 9 * wave(t, T, 1, 0.62)
    p["staff"] = (-0.10, 0.84, -0.44 + 0.012 * wave(t, T, 1, 0.42))
    return p


def step(p, s, gait, phase, width, yaw):
    k = 1 if s == "R" else -1
    y, z, pitch, bend, _down = gait.at(phase)
    p[f"foot.{s}"] = (k * width, y, z)
    p[f"foot_turn.{s}"] = (pitch, -k * yaw, bend)


WALKING = dict(speed=WALK, period=66 / 60, duty=41 / 66, foot=FOOT, lift=0.050, strike=13, push=34, flat=0.16, rise=0.56, centre=0.0, tuck=6)
RUNNING = dict(speed=RUN, period=38 / 60, duty=12 / 38, foot=FOOT, lift=0.150, strike=5, push=44, flat=0.20, rise=0.46, centre=-0.062, tuck=26)


def walk(t):
    g = Gait(**WALKING)
    u = t / g.T
    p = dict(IDLE)
    c = lambda n, at: math.cos(math.tau * (n * u - at))
    step(p, "L", g, u, 0.165, 7)
    step(p, "R", g, u + 0.5, 0.165, 7)
    p["knee.L"], p["knee.R"] = -0.12, 0.12
    # Each step lands hard: the hips drop just after contact and climb slowly.
    p["hips"] = (-0.042 * c(1, 0.33), 0.010 * c(2, 0.05), -0.066 - 0.022 * c(2, 0.17) - 0.005 * c(4, 0.40))
    p["hips_turn"] = (3.5, -4.2 * c(1, 0.22), -8.0 * c(1, 0.0))
    p["spine"] = (4.0, 2.0 * c(1, 0.24), 4.5 * c(1, 0.03))
    p["chest"] = (6.0 + 1.8 * c(2, 0.26), 3.0 * c(1, 0.27), 9.0 * c(1, 0.06))
    p["look"] = (5 + 1.4 * c(2, 0.30), 0.6 * c(1, 0.3), 1.5 * c(1, 0.05))
    p["hand.L"] = (-0.505, 0.085 - 0.170 * c(1, 0.06), 0.835 - 0.020 * c(1, 0.06) + 0.014 * c(2, 0.1))
    p["hand_space.L"] = 0.5
    p["hand.R"] = (0.490, 0.120 + 0.095 * c(1, 0.08), 0.840 + 0.012 * c(1, 0.08))
    p["hand_space.R"] = 0.6
    p["staff"] = (-0.10 - 0.05 * c(1, 0.12), 0.84, -0.40 + 0.07 * c(1, 0.16) + 0.035 * c(2, 0.36))
    return p


def run(t):
    g = Gait(**RUNNING)
    u = t / g.T
    p = dict(IDLE)
    c = lambda n, at: math.cos(math.tau * (n * u - at))
    step(p, "L", g, u, 0.150, 5)
    step(p, "R", g, u + 0.5, 0.150, 5)
    p["knee.L"], p["knee.R"] = -0.10, 0.10
    p["hips"] = (-0.026 * c(1, 0.17), 0.014 * c(2, 0.45), -0.082 - 0.034 * c(2, 0.36))
    p["hips_turn"] = (13.0 + 2 * c(2, 0.6), 4.5 * c(1, 0.17), -12.0 * c(1, 0.97))
    p["spine"] = (6.0, -2.5 * c(1, 0.17), 7.0 * c(1, 0.0))
    p["chest"] = (8.0 + 2.6 * c(2, 0.44), -3.0 * c(1, 0.20), 15.0 * c(1, 0.02))
    p["look"] = (7 + 2.2 * c(2, 0.47), 0, 2.0 * c(1, 0.0))
    p["hand.L"] = (-0.470, 0.120 - 0.250 * c(1, 0.02), 0.900 - 0.10 * c(1, 0.03))
    p["hand_space.L"] = 0.7
    p["curl.L"] = 66.0
    p["hand.R"] = (0.480, 0.110 + 0.150 * c(1, 0.04), 0.850 + 0.04 * c(1, 0.05))
    p["hand_space.R"] = 0.7
    p["staff"] = (-0.12 - 0.06 * c(1, 0.10), 0.90, -0.10 + 0.10 * c(1, 0.12) + 0.06 * c(2, 0.55))
    return p


def swing():
    """Overhead, two hands. The long raise is the warning."""
    T = 1.90
    staff = Arc([(0, -6.8, -27.5), (0.12, -12, -12), (0.42, -7, 65), (0.62, 2, 128), (0.80, 2, 141), (0.865, 0, 100), (0.915, 0, 30), (0.95, 0, -37), (0.99, 0, -34), (1.06, 0, -37),
                 (1.24, 0, -37), (1.46, -8, -20), (T, -6.8, -27.5)])
    keys = [
        (0.12, {"hips": (0.0, 0.010, -0.075), "hips_turn": (7, 0, 2), "chest": (11, 0, 2), "look": (6, 0, 0), "hand.R": (0.400, 0.270, 0.820), "hand_space.R": 0.0, "hold.L": 0.0}),
        (0.30, {"hold.L": 1.0, "reach": -0.26, "slide": 0.10, "curl.L": 74.0}),
        (0.42, {"hips": (0.02, -0.050, -0.050), "hips_turn": (-2, 1, -8), "spine": (-2, 0, -3), "chest": (-4, 0, -6), "look": (4, 0, 0), "hand.R": (0.200, 0.330, 1.420),
                "foot.L": (-0.195, 0.100, ANKLE + 0.055), "foot_turn.L": (8, 6, 0), "elbow.R": (1.0, 0.0, -0.35), "elbow.L": (-1.0, 0.0, -0.35), "hold.L": 1.0}),
        # Weight on the back foot, maul past the head, and a beat to read it.
        (0.62, {"hips": (0.025, -0.105, -0.055), "hips_turn": (-9, 1, -10), "spine": (-7, 0, -4), "chest": (-11, 0, -7), "look": (2, 0, 0), "hand.R": (0.120, 0.115, 1.700),
                "foot.L": (-0.190, 0.160, ANKLE + 0.075), "foot_turn.L": (10, 4, 0), "foot_turn.R": (0, -30, 0)}),
        (0.78, {"hips": (0.025, -0.118, -0.068), "hips_turn": (-11, 1, -11), "chest": (-13, 0, -8), "hand.R": (0.115, 0.075, 1.705), "foot.L": (-0.190, 0.190, ANKLE + 0.080)}),
        (0.865, {"foot.L": (-0.190, 0.330, ANKLE), "foot_turn.L": (0, 4, 0), "hips": (0.010, 0.020, -0.105), "hips_turn": (6, 0, -4), "spine": (6, 0, 0), "chest": (6, 0, -2), "hand.R": (0.100, 0.330, 1.640)}),
        (0.915, {"hips": (0.0, 0.085, -0.165), "hips_turn": (15, 0, 0), "spine": (12, 0, 0), "chest": (14, 0, 0), "look": (12, 0, 0), "hand.R": (0.080, 0.560, 1.180), "foot_turn.R": (-14, -26, 14),
                "foot.R": (0.210, -0.040, ANKLE + 0.030)}),
        # Head of the maul meets the ground.
        (0.95, {"hips": (0.0, 0.095, -0.215), "hips_turn": (21, 0, 2), "spine": (15, 0, 0), "chest": (18, 0, 0), "look": (18, 0, 0), "hand.R": (0.070, 0.560, 0.640)}),
        (0.995, {"hand.R": (0.070, 0.550, 0.740), "hips": (0.0, 0.090, -0.200), "chest": (15, 0, 0)}),
        (1.06, {"hand.R": (0.070, 0.555, 0.640), "hips": (0.0, 0.090, -0.225), "hips_turn": (22, 0, 2), "chest": (19, 0, 0)}),
        (1.24, {"hand.R": (0.075, 0.545, 0.642), "hips": (0.0, 0.070, -0.205), "hips_turn": (20, 0, 2), "spine": (14, 0, 0), "chest": (17, 0, 0), "look": (12, 0, 0),
                "foot.L": (-0.190, 0.330, ANKLE), "foot.R": (0.210, -0.040, ANKLE + 0.030), "foot_turn.R": (-14, -26, 14), "hold.L": 1.0, "slide": 0.10, "reach": -0.26, "elbow.R": (1.0, 0.0, -0.35), "elbow.L": (-1.0, 0.0, -0.35)}),
        # Drag it back out
        (1.46, {"hips": (0.012, -0.010, -0.110), "hips_turn": (10, 0, 3), "spine": (7, 0, 0), "chest": (9, 0, 0), "look": (6, 0, 0), "hand.R": (0.270, 0.330, 0.790),
                "foot.R": (0.210, -0.060, ANKLE), "foot_turn.R": (0, -16, 0), "foot.L": (-0.195, 0.290, ANKLE + 0.02), "foot_turn.L": (2, 6, 0), "hold.L": 0.6, "hand.L": (-0.40, 0.26, 0.86)}),
        (1.60, {"hold.L": 0.0, "slide": 0.04, "foot.L": (-0.205, 0.140, ANKLE + 0.045), "foot_turn.L": (4, 10, 0), "hand.L": (-0.470, 0.150, 0.840)}),
        (1.70, {"foot.L": (-0.205, 0.045, ANKLE), "foot_turn.L": (0, 12, 0), "hips": (0.012, -0.014, -0.058), "chest": (7, 0, 3), "hand_space.R": 0.7}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def sweep():
    """Flat and wide, right to left, two hands. The maul goes far out to the side first, so it reads from the front."""
    T = 2.25
    staff = Arc([(0, -6.8, -27.5), (0.14, 14, -20), (0.42, 104, 12), (0.60, 128, 20), (0.74, 134, 20), (0.80, 108, 8), (0.855, 40, -6), (0.90, -22, -9), (0.95, -78, -8), (1.02, -104, -14),
                 (1.14, -108, -36), (1.67, -106, -38), (1.89, -58, -30), (T, -6.8, -27.5)])
    keys = [
        (0.14, {"hand.R": (0.440, 0.200, 0.860), "hand_space.R": 0.0, "hold.L": 0.0, "hips_turn": (2, 0, -4), "look": (4, 0, 0)}),
        (0.32, {"hold.L": 1.0, "reach": -0.26, "slide": 0.08, "curl.L": 74.0}),
        (0.42, {"hips": (0.030, -0.040, -0.065), "hips_turn": (2, 0, -20), "spine": (3, 0, -9), "chest": (4, 0, -14), "look": (4, 0, 0), "hand.R": (0.430, 0.130, 1.080),
                "elbow.R": (0.9, -0.6, 0.1), "elbow.L": (-0.7, 0.2, -0.7), "foot.L": (-0.200, 0.120, ANKLE + 0.045), "foot_turn.L": (6, 4, 0), "hold.L": 1.0}),
        # Wound up as far as it goes, low on the back leg, and a beat to read it.
        (0.60, {"hips": (0.050, -0.070, -0.105), "hips_turn": (2, 0, -31), "spine": (4, 0, -13), "chest": (5, 0, -19), "look": (3, 0, 0), "hand.R": (0.445, 0.060, 1.100),
                "foot.L": (-0.200, 0.200, ANKLE), "foot_turn.L": (0, 2, 0), "foot_turn.R": (0, -34, 0)}),
        (0.74, {"hips": (0.054, -0.080, -0.118), "hips_turn": (2, 0, -34), "chest": (5, 0, -21), "hand.R": (0.440, 0.040, 1.100)}),
        (0.80, {"hips": (0.030, -0.010, -0.120), "hips_turn": (6, 0, -20), "spine": (5, 0, -7), "chest": (7, 0, -11), "hand.R": (0.450, 0.220, 1.060), "foot.L": (-0.200, 0.280, ANKLE)}),
        (0.855, {"hips": (0.0, 0.060, -0.130), "hips_turn": (10, 0, 4), "spine": (6, 0, 2), "chest": (9, 0, 4), "look": (6, 0, 0), "hand.R": (0.300, 0.480, 1.010), "foot_turn.R": (-14, -22, 14), "foot.R": (0.210, -0.050, ANKLE + 0.030)}),
        (0.90, {"hips": (-0.015, 0.070, -0.135), "hips_turn": (11, 0, 20), "spine": (6, 0, 8), "chest": (9, 0, 12), "hand.R": (0.070, 0.550, 0.985)}),
        (0.95, {"hips": (-0.030, 0.065, -0.140), "hips_turn": (11, 0, 30), "spine": (7, 0, 11), "chest": (10, 0, 18), "look": (8, 0, 6), "hand.R": (-0.130, 0.470, 0.960), "hold.L": 1.0}),
        # The weight carries it on, and the head drops to the floor beside the guard.
        (1.02, {"hips": (-0.038, 0.050, -0.150), "hips_turn": (13, 0, 34), "spine": (9, 0, 12), "chest": (13, 0, 20), "hand.R": (-0.200, 0.410, 0.880), "hold.L": 0.4, "hand.L": (-0.500, 0.050, 0.880), "hand_space.L": 0.3}),
        (1.14, {"hips": (-0.036, 0.040, -0.185), "hips_turn": (17, 0, 33), "spine": (13, 0, 11), "chest": (18, 0, 17), "look": (16, 0, 8), "hand.R": (-0.190, 0.400, 0.640), "hold.L": 0.0, "hand.L": (-0.520, 0.020, 0.840)}),
        (1.40, {"hips": (-0.036, 0.038, -0.192), "chest": (20, 0, 17)}),
        (1.67, {"hips": (-0.034, 0.034, -0.180), "hips_turn": (16, 0, 32), "chest": (17, 0, 16), "look": (13, 0, 6), "hand.R": (-0.180, 0.395, 0.640), "foot.L": (-0.200, 0.280, ANKLE), "foot.R": (0.210, -0.050, ANKLE + 0.030),
                "foot_turn.R": (-14, -22, 14), "elbow.R": (0.9, -0.6, 0.1), "slide": 0.08}),
        (1.89, {"hips": (0.0, 0.0, -0.095), "hips_turn": (8, 0, 14), "spine": (6, 0, 5), "chest": (9, 0, 8), "look": (6, 0, 0), "hand.R": (0.220, 0.380, 0.760), "foot.R": (0.210, -0.060, ANKLE), "foot_turn.R": (0, -16, 0)}),
        (2.01, {"foot.L": (-0.205, 0.150, ANKLE + 0.045), "foot_turn.L": (4, 10, 0), "hand.L": (-0.480, 0.120, 0.835), "hand_space.L": 0.8}),
        (2.11, {"foot.L": (-0.205, 0.045, ANKLE), "foot_turn.L": (0, 12, 0), "hips": (0.012, -0.012, -0.050), "hand_space.R": 0.8, "hand.R": (0.430, 0.200, 0.845)}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def lunge():
    """The overhead blow with a leap in it. Straight up first, then long and narrow. The game moves the body."""
    T = 146 / 60
    up = {"hold.L": 1.0, "elbow.R": (1.0, 0.0, -0.35), "elbow.L": (-1.0, 0.0, -0.35)}
    staff = Arc([(0, -6.8, -27.5), (0.12, -12, -12), (0.42, -7, 65), (0.60, 2, 108), (0.84, 2, 116), (0.95, 0, 128), (1.06, 0, 112), (1.12, 0, 66), (1.165, 0, 14), (1.205, 0, -37), (1.25, 0, -34), (1.32, 0, -37),
                 (1.70, 0, -37), (1.96, -8, -20), (T, -6.8, -27.5)])
    keys = [
        (0.12, {"hips": (0.0, 0.010, -0.075), "hips_turn": (7, 0, 2), "chest": (11, 0, 2), "look": (6, 0, 0), "hand.R": (0.400, 0.270, 0.820), "hand_space.R": 0.0, "hold.L": 0.0}),
        (0.30, {"hold.L": 1.0, "reach": -0.26, "slide": 0.10, "curl.L": 74.0}),
        (0.42, {"hips": (0.02, -0.050, -0.030), "hips_turn": (-2, 1, -8), "spine": (-2, 0, -3), "chest": (-4, 0, -6), "look": (4, 0, 0), "hand.R": (0.200, 0.330, 1.450), **up}),
        # As tall as it gets, then down on both legs with the maul still up.
        (0.60, {"hips": (0.020, -0.070, -0.010), "hips_turn": (-6, 1, -8), "spine": (-5, 0, -3), "chest": (-8, 0, -5), "hand.R": (0.120, 0.170, 1.740), "foot.L": (-0.200, 0.090, ANKLE), "foot_turn.L": (0, 6, 0)}),
        (0.84, {"hips": (0.020, -0.110, -0.200), "hips_turn": (8, 1, -8), "spine": (-4, 0, -3), "chest": (-9, 0, -5), "look": (0, 0, 0), "hand.R": (0.115, 0.130, 1.560), "foot.R": (0.210, -0.120, ANKLE), "foot_turn.R": (0, -26, 0),
                "foot.L": (-0.200, 0.090, ANKLE), "foot_turn.L": (0, 6, 0)}),
        (0.95, {"hips": (0.010, 0.080, -0.050), "hips_turn": (12, 0, -5), "spine": (-3, 0, 0), "chest": (-6, 0, -2), "hand.R": (0.105, 0.200, 1.690), "foot.R": (0.210, -0.300, ANKLE + 0.080), "foot_turn.R": (-38, -20, 22),
                "foot.L": (-0.190, 0.330, ANKLE + 0.130), "foot_turn.L": (8, 4, 0)}),
        (1.07, {"hips": (0.0, 0.090, 0.010), "hips_turn": (12, 0, -3), "spine": (2, 0, 0), "chest": (2, 0, 0), "look": (6, 0, 0), "hand.R": (0.095, 0.330, 1.700), "foot.L": (-0.190, 0.440, ANKLE + 0.120), "foot_turn.L": (12, 4, 0),
                "foot.R": (0.210, -0.330, ANKLE + 0.150), "foot_turn.R": (-44, -20, 12)}),
        (1.165, {"hips": (0.0, 0.085, -0.150), "hips_turn": (16, 0, 0), "spine": (12, 0, 0), "chest": (14, 0, 0), "look": (12, 0, 0), "hand.R": (0.080, 0.570, 1.080), "foot.L": (-0.190, 0.350, ANKLE), "foot_turn.L": (0, 4, 0),
                 "foot.R": (0.210, -0.120, ANKLE + 0.050), "foot_turn.R": (-24, -24, 22)}),
        (1.205, {"hips": (0.0, 0.095, -0.215), "hips_turn": (21, 0, 2), "spine": (15, 0, 0), "chest": (18, 0, 0), "look": (18, 0, 0), "hand.R": (0.070, 0.560, 0.640), "foot.R": (0.210, -0.040, ANKLE + 0.030), "foot_turn.R": (-14, -26, 14)}),
        (1.25, {"hand.R": (0.070, 0.550, 0.740), "hips": (0.0, 0.090, -0.200), "chest": (15, 0, 0)}),
        (1.32, {"hand.R": (0.070, 0.555, 0.640), "hips": (0.0, 0.090, -0.230), "hips_turn": (23, 0, 2), "chest": (20, 0, 0)}),
        # Stuck for a while: this is the player's turn.
        (1.70, {"hand.R": (0.075, 0.545, 0.642), "hips": (0.0, 0.070, -0.210), "hips_turn": (21, 0, 2), "spine": (14, 0, 0), "chest": (18, 0, 0), "look": (12, 0, 0),
                "foot.L": (-0.190, 0.350, ANKLE), "foot.R": (0.210, -0.040, ANKLE + 0.030), "foot_turn.R": (-14, -26, 14), "slide": 0.10, "reach": -0.26, **up}),
        (1.96, {"hips": (0.012, -0.010, -0.110), "hips_turn": (10, 0, 3), "spine": (7, 0, 0), "chest": (9, 0, 0), "look": (6, 0, 0), "hand.R": (0.270, 0.330, 0.790),
                "foot.R": (0.210, -0.060, ANKLE), "foot_turn.R": (0, -16, 0), "foot.L": (-0.195, 0.300, ANKLE + 0.02), "foot_turn.L": (2, 6, 0), "hold.L": 0.6, "hand.L": (-0.40, 0.26, 0.86)}),
        (2.12, {"hold.L": 0.0, "slide": 0.04, "foot.L": (-0.205, 0.140, ANKLE + 0.045), "foot_turn.L": (4, 10, 0), "hand.L": (-0.470, 0.150, 0.840)}),
        (2.24, {"foot.L": (-0.205, 0.045, ANKLE), "foot_turn.L": (0, 12, 0), "hips": (0.012, -0.014, -0.058), "chest": (7, 0, 3), "hand_space.R": 0.7}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def ward(t, T=2.0):
    """The maul across the chest. For the upper body, over any walk: hits from the front end here."""
    p = dict(IDLE)
    b = wave(t, T, 1, 0.3)
    p.update({"hips": (0.0, -0.010, -0.050), "hips_turn": (3, 0, 0), "spine": (4, 0, 0), "chest": (7 - 0.8 * b, 0, 2), "look": (4, 0, 0), "hand.R": (0.330, 0.440, 0.960 + 0.006 * b), "hand_space.R": 0.0,
              "staff": (-0.70, 0.22, 0.62), "elbow.R": (0.9, -0.6, -0.2), "hold.L": 1.0, "reach": 0.40, "elbow.L": (-0.9, -0.2, -0.6), "curl.L": 74.0})
    return p


def aim(t, T=4.0):
    p = dict(IDLE)
    p.update(GUARD)
    b, s = wave(t, T, 1, 0.3), wave(t, T, 1, 0.05)
    x, y, z = GUARD["hips"]
    p["hips"] = (x + 0.004 * s, y + 0.003 * s, z - 0.004 * b)
    p["chest"] = (6 - 1.2 * b, 0, -8 + 0.6 * s)
    x, y, z = GUARD["hand.R"]
    p["hand.R"] = (x, y + 0.003 * s, z + 0.007 * b)
    p["staff"] = (-0.10 + 0.005 * s, 1.0, 0.05 + 0.008 * wave(t, T, 1, 0.45))
    return p


def cast():
    """Starts and ends in the aim pose. A slow draw, then a shove."""
    T = 1.40
    base = aim(0)
    keys = [
        (0.38, {"hips": (0.010, -0.105, -0.115), "hips_turn": (-1, 1, -34), "spine": (1, 0, -9), "chest": (0, 0, -15), "look": (6, 0, 0), "hand.R": (0.265, -0.040, 1.040), "staff": (-0.14, 1.0, 0.14)}),
        (0.56, {"hips": (0.010, -0.112, -0.122), "hand.R": (0.268, -0.052, 1.035), "staff": (-0.14, 1.0, 0.15), "chest": (-1, 0, -16)}),
        (0.66, {"hips": (0.0, 0.055, -0.110), "hips_turn": (10, 0, -10), "spine": (8, 0, -1), "chest": (10, 0, 2), "look": (4, 0, 0), "hand.R": (0.130, 0.330, 1.130), "staff": (-0.05, 1.0, 0.04),
                "foot_turn.R": (-10, -42, 10), "foot.R": (0.215, -0.180, ANKLE + 0.024)}),
        (0.75, {"hips": (0.0, 0.030, -0.095), "hand.R": (0.150, 0.230, 1.170), "staff": (-0.07, 0.95, 0.32), "chest": (3, 0, -3), "look": (2, 0, 0)}),
        (0.92, {"hips": (0.0, -0.010, -0.085), "hips_turn": (3, 0, -22), "spine": (3, 0, -5), "chest": (4, 0, -8), "hand.R": (0.190, 0.130, 1.120), "staff": (-0.10, 0.98, 0.18),
                "foot_turn.R": (0, -46, 0), "foot.R": (0.215, -0.200, ANKLE)}),
        (1.12, {"hand.R": (0.202, 0.105, 1.080), "staff": (-0.10, 1.0, 0.03), "chest": (7, 0, -8)}),
    ]
    return keyed(base, T, keys), T


def interact():
    """Left fist to a lever, then the whole mass goes down with it."""
    T = 1.90
    keys = [
        (0.20, {"hips": (0.02, -0.030, -0.045), "look": (5, 0, 3), "hand.L": (-0.480, 0.150, 0.90), "hand_space.L": 1.0, "curl.L": 24.0}),
        (0.42, {"hand_space.L": 0.0, "curl.L": 14.0, "foot.L": (-0.200, 0.180, ANKLE + 0.055), "foot_turn.L": (8, 7, 0)}),
        (0.60, {"hips": (0.0, 0.070, -0.095), "hips_turn": (8, 0, -14), "spine": (5, 0, -5), "chest": (8, 0, -12), "look": (10, 0, 4), "hand.L": (-0.180, 0.610, 1.160), "wrist.L": (0, 0, 70), "elbow.L": (-0.8, -0.2, -0.5),
                "foot.L": (-0.200, 0.250, ANKLE), "foot_turn.L": (0, 5, 0), "curl.L": 20.0}),
        (0.72, {"hand.L": (-0.180, 0.612, 1.155), "curl.L": 72.0, "hips": (0.0, 0.074, -0.100), "wrist.L": (0, 0, 70)}),
        (0.84, {"hand.L": (-0.180, 0.605, 1.130), "hips": (0.0, 0.050, -0.110), "chest": (6, 0, -10)}),
        (1.18, {"hand.L": (-0.190, 0.480, 0.830), "hips": (0.0, -0.020, -0.180), "hips_turn": (16, 0, -4), "spine": (10, 0, 0), "chest": (12, 0, 5), "look": (14, 0, 4), "wrist.L": (0, 8, 70)}),
        (1.28, {"hand.L": (-0.190, 0.475, 0.822), "hips": (0.0, -0.022, -0.184), "curl.L": 72.0, "wrist.L": (0, 8, 70), "elbow.L": (-0.8, -0.2, -0.5), "look": (13, 0, 3)}),
        (1.40, {"curl.L": 24.0, "hand.L": (-0.240, 0.420, 0.860), "foot.L": (-0.200, 0.250, ANKLE), "hips_turn": (10, 0, -3), "hand_space.L": 0.0}),
        (1.60, {"hips": (0.010, 0.010, -0.065), "chest": (6, 0, 2), "look": (5, 0, 0), "foot.L": (-0.205, 0.130, ANKLE + 0.040), "foot_turn.L": (4, 9, 0), "hand.L": (-0.470, 0.160, 0.830)}),
        (1.74, {"foot.L": (-0.205, 0.045, ANKLE), "foot_turn.L": (0, 12, 0), "hand_space.L": 1.0}),
    ]
    return keyed(idle(0), T, keys), T


def air(t, T=0.8):
    p = dict(IDLE)
    a, b = wave(t, T, 1), wave(t, T, 1, 0.25)
    p.update({
        "hips": (0, 0, -0.02 + 0.004 * a), "hips_turn": (10 + 1.4 * a, 1.2 * b, -6), "spine": (4, 0, 2), "chest": (6 - 1.4 * a, -1.6 * b, 3), "look": (15, 0, 0),
        "foot.L": (-0.195, 0.120 + 0.015 * a, 0.235 + 0.012 * b), "foot_turn.L": (-18 + 3 * a, 6, 0),
        "foot.R": (0.200, -0.130 - 0.015 * b, 0.250 - 0.012 * a), "foot_turn.R": (-30 - 3 * b, -8, 5),
        "hand.L": (-0.720, 0.110 + 0.015 * b, 1.080 + 0.03 * a), "elbow.L": (-0.3, -0.8, -0.5), "curl.L": 26.0, "hand_space.L": 0.8,
        "hand.R": (0.680, 0.150 + 0.012 * a, 1.020 + 0.025 * b), "hand_space.R": 0.8, "elbow.R": (0.4, -0.8, -0.5), "staff": (0.15 + 0.03 * b, 0.90, 0.15 + 0.03 * a),
    })
    return p


def jump():
    T = 0.40
    end = air(0)
    keys = [
        (0.0, {"hips": (0, 0.0, -0.135), "hips_turn": (17, 0, -4), "spine": (9, 0, 0), "chest": (10, 0, 0), "look": (0, 0, 0), "hand.L": (-0.500, -0.120, 0.800), "hand.R": (0.480, 0.060, 0.800),
               "foot.L": (-0.195, 0.040, ANKLE), "foot.R": (0.200, -0.085, ANKLE + 0.02), "foot_turn.L": (0, 7, 0), "foot_turn.R": (-9, -9, 9), "staff": (-0.10, 0.90, -0.30)}),
        (0.10, {"hips": (0, 0.025, 0.010), "hips_turn": (6, 0, -4), "spine": (0, 0, 0), "chest": (-3, 0, 0), "look": (-5, 0, 0), "hand.L": (-0.560, 0.220, 1.000), "hand.R": (0.530, 0.260, 0.980),
                "foot.L": (-0.195, -0.040, 0.165), "foot_turn.L": (-36, 7, 14), "foot.R": (0.200, -0.125, 0.180), "foot_turn.R": (-40, -9, 10), "staff": (0.0, 0.88, 0.10)}),
        (0.25, {"hips": (0, 0.008, -0.010), "hips_turn": (12, 0, -6), "chest": (6, 0, 3), "look": (6, 0, 0), "hand.L": (-0.660, 0.190, 1.110), "hand.R": (0.620, 0.220, 1.050),
                "foot.L": (-0.195, 0.150, 0.320), "foot_turn.L": (-14, 7, 0), "foot.R": (0.200, -0.150, 0.270), "foot_turn.R": (-34, -9, 4), "staff": (0.12, 0.90, 0.22)}),
        (T, {k: end[k] for k in ("hips", "hips_turn", "spine", "chest", "look", "hand.L", "hand.R", "foot.L", "foot.R", "foot_turn.L", "foot_turn.R", "staff")}),
    ]
    return keyed(end, T, keys, back=False), T


def land():
    """Contact on the first frame, deepest at 0.11 s. Heavier and slower to rise than Warden."""
    T = 0.70
    keys = [
        (0.0, {"hips": (0, -0.005, -0.065), "hips_turn": (9, 0, -3), "spine": (4, 0, 0), "chest": (5, 0, 2), "look": (10, 0, 0), "hand.L": (-0.680, 0.110, 1.000), "hand.R": (0.640, 0.160, 0.960), "staff": (0.10, 0.90, 0.10),
               "foot.L": (-0.215, 0.080, ANKLE), "foot_turn.L": (0, 11, 0), "foot.R": (0.220, -0.075, ANKLE), "foot_turn.R": (0, -15, 0), "curl.L": 28.0}),
        (0.11, {"hips": (0, -0.060, -0.255), "hips_turn": (24, 0, -3), "spine": (14, 0, 0), "chest": (15, 0, 0), "look": (12, 0, 0), "hand.L": (-0.540, 0.190, 0.830), "hand.R": (0.510, 0.190, 0.850), "staff": (-0.05, 0.95, -0.10)}),
        (0.20, {"hips": (0, -0.056, -0.240), "hips_turn": (23, 0, -3), "hand.L": (-0.520, 0.180, 0.810), "hand.R": (0.495, 0.185, 0.835), "chest": (16, 0, 0), "staff": (-0.05, 0.95, -0.20)}),
        (0.46, {"hips": (0.010, -0.018, -0.050), "hips_turn": (3, 0, 3), "spine": (3, 0, 2), "chest": (4, 0, 3), "look": (4, 0, 0), "hand.L": (-0.488, 0.115, 0.832), "hand.R": (0.460, 0.165, 0.845),
                "foot.L": (-0.215, 0.080, ANKLE), "foot.R": (0.220, -0.075, ANKLE)}),
        (0.54, {"foot.L": (-0.210, 0.062, ANKLE + 0.012), "foot.R": (0.220, -0.075, ANKLE)}),
        (0.61, {"foot.L": (-0.205, 0.045, ANKLE), "foot.R": (0.215, -0.068, ANKLE + 0.010)}),
    ]
    return keyed(idle(0), T, keys), T


def stop():
    T = 0.75
    keys = [
        (0.0, {"hips": (0, -0.080, -0.095), "hips_turn": (-3, 0, -12), "spine": (2, 0, 3), "chest": (4, 0, 9), "look": (5, 0, 0), "foot.L": (-0.180, 0.265, ANKLE + 0.004), "foot_turn.L": (7, 5, 0),
               "foot.R": (0.195, -0.170, ANKLE + 0.042), "foot_turn.R": (-22, -12, 22), "hand.L": (-0.510, -0.080, 0.820), "hand.R": (0.490, 0.230, 0.820), "staff": (-0.12, 0.92, -0.10)}),
        (0.08, {"foot.L": (-0.180, 0.260, ANKLE), "foot_turn.L": (0, 5, 0), "hips": (0, -0.025, -0.155)}),
        (0.19, {"hips": (0, 0.040, -0.150), "hips_turn": (13, 0, -8), "spine": (9, 0, 0), "chest": (13, 0, 2), "look": (8, 0, 0), "hand.L": (-0.530, 0.250, 0.830), "hand.R": (0.480, 0.260, 0.780), "staff": (-0.10, 0.80, -0.50)}),
        (0.38, {"hips": (0.005, 0.005, -0.065), "hips_turn": (2, 0, 0), "spine": (2, 0, 1), "chest": (3, 0, 1), "look": (4, 0, 0), "hand.L": (-0.485, 0.100, 0.830), "hand.R": (0.458, 0.155, 0.842), "staff": (-0.10, 0.84, -0.42),
                "foot.L": (-0.180, 0.260, ANKLE), "foot.R": (0.195, -0.170, ANKLE + 0.036), "foot_turn.R": (-20, -14, 20)}),
        (0.50, {"foot.R": (0.210, -0.060, ANKLE), "foot_turn.R": (0, -16, 0), "foot.L": (-0.190, 0.200, ANKLE + 0.034), "foot_turn.L": (3, 8, 0), "hips": (0.008, -0.006, -0.050)}),
        (0.62, {"foot.L": (-0.205, 0.045, ANKLE), "foot_turn.L": (0, 12, 0)}),
    ]
    return keyed(idle(0), T, keys), T


def hurt():
    """Stone barely gives: a jolt through the chest and a slow return."""
    T = 0.60
    keys = [
        (0.06, {"hips": (0.015, -0.060, -0.055), "hips_turn": (-6, 1, 8), "spine": (-5, 0, 5), "chest": (-8, 2, 15), "look": (-8, 5, 18), "hand.L": (-0.590, 0.180, 0.850), "hand.R": (0.500, 0.200, 0.830), "curl.L": 26.0,
                "staff": (-0.05, 0.90, -0.28), "foot_turn.L": (6, 12, 0)}),
        (0.15, {"hips": (0.018, -0.080, -0.085), "hips_turn": (3, 1, 8), "spine": (6, 0, 4), "chest": (11, 2, 9), "look": (10, 4, 10), "hand.L": (-0.520, 0.190, 0.830), "hand.R": (0.470, 0.180, 0.830), "staff": (-0.10, 0.82, -0.52),
                "foot_turn.L": (2, 12, 0)}),
        (0.28, {"hips": (0.014, -0.050, -0.070), "chest": (10, 1, 5), "look": (7, 1, 3), "hand.L": (-0.495, 0.140, 0.830), "foot_turn.L": (0, 12, 0)}),
        (0.47, {"hips": (0.012, -0.012, -0.036), "chest": (5.5, 0, 3), "look": (4, 0, 0)}),
    ]
    return keyed(idle(0), T, keys), T


def defeat():
    """The light goes out from the top: head, arms, then the knees. A kneeling heap by 2.3 s."""
    T = 2.6
    back = 0.165
    keys = [
        (0.10, {"hips": (0.015, -0.045, -0.055), "hips_turn": (-5, 2, 8), "chest": (-7, 3, 12), "look": (-6, 6, 14), "hand.L": (-0.580, 0.170, 0.840), "curl.L": 22.0}),
        (0.34, {"hips": (0.010, -0.030, -0.085), "hips_turn": (2, 1, 5), "spine": (6, 0, 2), "chest": (10, 1, 6), "look": (26, 4, 6), "hand.L": (-0.490, 0.140, 0.830), "hand.R": (0.465, 0.180, 0.840), "staff": (-0.10, 0.76, -0.62)}),
        (0.52, {"hips": (0.010, -0.034, -0.090), "chest": (8, 1, 5), "look": (20, 3, 5), "hand_space.L": 1.0, "hand_space.R": 1.0}),
        (0.86, {"hips": (0.0, -0.010, -0.330), "hips_turn": (10, 0, 2), "spine": (10, 0, 0), "chest": (14, 0, 0), "look": (30, 2, 3), "foot.R": (0.215, -0.215, back), "foot_turn.R": (-52, -8, 46), "foot.L": (-0.205, -0.045, 0.150), "foot_turn.L": (-26, 10, 24),
                "hand.L": (-0.540, 0.260, 0.560), "hand.R": (0.480, 0.260, 0.580), "hand_space.L": 0.0, "hand_space.R": 0.0, "staff": (-0.12, 0.86, -0.50)}),
        # Both knees hit
        (1.00, {"hips": (0.0, -0.010, -0.425), "hips_turn": (17, 0, 0), "spine": (13, 0, 0), "chest": (19, 0, 0), "look": (46, 1, 2), "foot.L": (-0.210, -0.225, back), "foot_turn.L": (-52, 8, 46), "hand.L": (-0.560, 0.300, 0.420), "hand.R": (0.480, 0.330, 0.330),
                "staff": (-0.14, 0.95, -0.24)}),
        (1.10, {"hips": (0.0, -0.012, -0.405), "chest": (15, 0, 0), "look": (38, 1, 2), "hand.R": (0.480, 0.330, 0.300), "staff": (-0.14, 0.97, -0.16)}),
        (1.55, {"hips": (0.0, -0.030, -0.440), "hips_turn": (20, 0, 0), "spine": (16, 0, 0), "chest": (22, 0, 0), "look": (56, 0, 0), "hand.L": (-0.540, 0.360, 0.190), "hand.R": (0.480, 0.370, 0.205), "staff": (-0.14, 0.99, 0.01), "curl.L": 40.0, "elbow.L": (-0.9, -0.4, 0), "elbow.R": (0.9, -0.4, 0)}),
        (1.72, {"hand.L": (-0.540, 0.365, 0.140), "hand.R": (0.480, 0.375, 0.182), "staff": (-0.14, 0.99, -0.005), "hips": (0.0, -0.034, -0.446)}),
        (2.30, {"hips": (0.0, -0.040, -0.455), "hips_turn": (24, 0, 0), "spine": (20, 0, 0), "chest": (27, 0, 0), "look": (76, 0, 0), "hand.L": (-0.540, 0.370, 0.130), "hand.R": (0.480, 0.375, 0.180), "curl.L": 50.0, "curl.R": 58.0}),
        (2.42, {"look": (73, 0, 0), "chest": (26.4, 0, 0)}),
    ]
    return keyed(idle(0), T, keys, back=False), T


def timeline():
    """{clip: (pose at a time, seconds, loops, speed the feet are made for)}"""
    return {
        "idle": (idle, 5.0, True, 0), "walk": (walk, WALKING["period"], True, WALK), "run": (run, RUNNING["period"], True, RUN),
        "stop": (*stop(), False, 0), "jump": (*jump(), False, 0), "fall": (air, 0.8, True, 0), "land": (*land(), False, 0),
        "swing": (*swing(), False, 0), "aim": (aim, 4.0, True, 0), "cast": (*cast(), False, 0), "interact": (*interact(), False, 0),
        "hurt": (*hurt(), False, 0), "defeat": (*defeat(), False, 0),
        "sweep": (*sweep(), False, 0), "lunge": (*lunge(), False, 0), "ward": (ward, 2.0, True, 0),
    }


def clips(rig):
    legs = [(f"upper_leg.{s}", 0.36, 0.125, 0.115) for s in "LR"] + [(f"lower_leg.{s}", 0.35, 0.120, 0.120) for s in "LR"]
    plates = Cloth(rig, [["plate_front"], ["plate_back"]], spring=55, damping=4.0, wind=0.2, limbs=legs, floor=0.03, bend=0.25)
    return play(rig, timeline(), [plates])
