"""Warden: a robed keeper with a staff. Warm cloth, one long line, a flared hem."""

import math

from mathutils import Matrix, Vector

from motion import Arc, Cloth, Gait, Rig, keyed, mix, play, rot, wave
from shapes import Body, basis, ellipse, smooth

ROBE, MANTLE, TRIM = "#c58530", "#7d4423", "#efdfc0"
LINING, LEATHER, BOOT, TROUSER = "#57301c", "#4a3123", "#5b3d29", "#4d443b"
MASK, INK, WOOD, BRASS, EMBER = "#f1e4cb", "#1d1916", "#5f3d25", "#d9a441", "#ff8a2b"

BUTT, TIP = 1.02, 0.72
OVER_LEG = ("front", "hip")
MOVING = {"hips", "weapon"} | {f"{part}_{name}.{s}" for part in ("robe", "hem") for name in OVER_LEG for s in "LR"}
WALK, RUN = 1.5, 5.0

ARM = Vector((0.5, 0.0, -0.866)).normalized()
SHOULDER = Vector((0.165, -0.01, 1.39))
ELBOW = SHOULDER + ARM * 0.27
WRIST = ELBOW + Vector((0.46, 0.09, -0.86)).normalized() * 0.25
HAND = Vector((0.46, 0.05, -0.86)).normalized()
THUMB = (Vector((0, 1, 0)) - HAND * HAND.y).normalized()
BACK = HAND.cross(THUMB).normalized()


def side(v, s):
    return Vector((v.x if s == "R" else -v.x, v.y, v.z))


def on_hand(s, back, along, thumb):
    return side(WRIST + BACK * back + HAND * along + THUMB * thumb, s)


GRIPS = {s: tuple(on_hand(s, -0.032, 0.078, 0.0)) for s in "LR"}
CHAINS = {"front": 24, "hip": 64, "side": 108, "back": 154}


def waist(angle, z=0.97):
    a = math.radians(angle)
    return Vector((math.sin(a) * mix(0.17, 0.265, (0.97 - z) / 0.6), math.cos(a) * mix(0.135, 0.245, (0.97 - z) / 0.6), z))


def rig():
    x = (1, 0, 0)
    b = {
        "hips": ((0, 0, 0.95), (0, 0, 1.04), None, x),
        "spine": ((0, 0, 1.04), (0, 0, 1.18), "hips", x),
        "chest": ((0, 0, 1.18), (0, 0, 1.42), "spine", x),
        "neck": ((0, 0, 1.42), (0, 0.005, 1.50), "chest", x),
        "head": ((0, 0.005, 1.50), (0, 0.005, 1.74), "neck", x),
        "hood": ((0, -0.105, 1.715), (0, -0.205, 1.59), "head", x),
    }
    for s in "LR":
        k = 1 if s == "R" else -1
        ankle, ball = (k * 0.095, -0.02, 0.085), (k * 0.102, 0.105, 0.022)
        b[f"upper_leg.{s}"] = ((k * 0.09, 0, 0.92), (k * 0.093, 0.012, 0.505), "hips", x)
        b[f"lower_leg.{s}"] = (b[f"upper_leg.{s}"][1], ankle, f"upper_leg.{s}", x)
        b[f"foot.{s}"] = (ankle, ball, f"lower_leg.{s}", x)
        b[f"toe.{s}"] = (ball, (k * 0.106, 0.185, 0.02), f"foot.{s}", x)
    for s in "LR":
        p = [side(v, s) for v in (Vector((0.03, 0, 1.385)), SHOULDER, ELBOW, WRIST)]
        b[f"shoulder.{s}"] = (tuple(p[0]), tuple(p[1]), "chest", (0, 0, 1) if s == "L" else (0, 0, -1))
        b[f"upper_arm.{s}"] = (tuple(p[1]), tuple(p[2]), f"shoulder.{s}", x)
        b[f"lower_arm.{s}"] = (tuple(p[2]), tuple(p[3]), f"upper_arm.{s}", x)
        b[f"hand.{s}"] = (tuple(p[3]), tuple(on_hand(s, 0, 0.085, 0)), f"lower_arm.{s}", x)
        b[f"fingers.{s}"] = (tuple(on_hand(s, 0, 0.085, 0)), tuple(on_hand(s, 0, 0.127, 0)), f"hand.{s}", x)
        b[f"tips.{s}"] = (tuple(on_hand(s, 0, 0.127, 0)), tuple(on_hand(s, 0, 0.165, 0)), f"fingers.{s}", x)
        b[f"thumb.{s}"] = (tuple(on_hand(s, -0.01, 0.03, 0.035)), tuple(on_hand(s, -0.03, 0.085, 0.058)), f"hand.{s}", x)
    g = Vector(GRIPS["R"])
    b["weapon"] = (tuple(g), tuple(g + Vector((0, TIP, 0))), "hand.R", x)
    b["weapon_tip"] = (tuple(g + Vector((0, TIP, 0))), tuple(g + Vector((0, TIP + 0.09, 0))), "weapon", x)
    for s in "LR":
        k = 1 if s == "R" else -1
        for name, angle in CHAINS.items():
            p = [waist(k * angle, z) for z in (0.97, 0.66, 0.37)]
            hinge = (math.cos(math.radians(k * angle)), -math.sin(math.radians(k * angle)), 0)
            # The panels over a leg belong to its bones, so they also follow a leg that the game corrects.
            over = name in OVER_LEG
            b[f"robe_{name}.{s}"] = (tuple(p[0]), tuple(p[1]), f"upper_leg.{s}" if over else "hips", hinge)
            b[f"hem_{name}.{s}"] = (tuple(p[1]), tuple(p[2]), f"lower_leg.{s}" if over else f"robe_{name}.{s}", hinge)
    return Rig(b)


# Weights

def torso(p):
    a, b = smooth(0.98, 1.10, p.z), smooth(1.12, 1.26, p.z)
    return {"hips": 1 - a, "spine": a * (1 - b), "chest": a * b}


def along(p, a, b):
    d = b - a
    return (p - a).dot(d) / d.length_squared


def sleeve(s):
    a, b, c = side(SHOULDER, s), side(ELBOW, s), side(WRIST, s)

    def w(p):
        t, u = along(p, a, b), along(p, b, c)
        bend = smooth(-0.22, 0.22, u if u > 0 else (t - 1))
        root = 1 - smooth(-0.15, 0.30, t)
        hand = 0.0
        return {f"shoulder.{s}": root * 0.7, f"upper_arm.{s}": (1 - bend) * (1 - root * 0.7), f"lower_arm.{s}": bend * (1 - hand), f"hand.{s}": hand}
    return w


def leg(s):
    def w(p):
        knee = 1 - smooth(0.44, 0.57, p.z)
        hip = smooth(0.84, 0.95, p.z)
        return {"hips": hip, f"upper_leg.{s}": (1 - knee) * (1 - hip), f"lower_leg.{s}": knee}
    return w


def boot(s):
    def w(p):
        up = smooth(0.07, 0.15, p.z)
        toe = smooth(0.075, 0.13, p.y) * (1 - up)
        return {f"lower_leg.{s}": up, f"foot.{s}": (1 - up) * (1 - toe), f"toe.{s}": toe}
    return w


def skirt(p):
    angle = math.degrees(math.atan2(p.x, p.y))
    s, a = ("R", angle) if angle >= 0 else ("L", -angle)
    names = list(CHAINS.items())
    first, last = names[0][1], names[-1][1]
    parts = []
    if a <= first:
        parts = [(f"front.{s}", 1.0)]
    elif a >= last:
        t = 0.5 * smooth(last, 360 - last, a)
        parts = [(f"back.{s}", 1 - t), (f"back.{'L' if s == 'R' else 'R'}", t)]
    else:
        for (n0, a0), (n1, a1) in zip(names, names[1:]):
            if a0 <= a <= a1:
                t = smooth(a0, a1, a)
                parts = [(f"{n0}.{s}", 1 - t), (f"{n1}.{s}", t)]
    top = smooth(0.84, 0.99, p.z)
    low = 1 - smooth(0.58, 0.74, p.z)
    w = {"hips": top}
    for name, v in parts:
        w[f"robe_{name}"] = v * (1 - top) * (1 - low)
        w[f"hem_{name}"] = v * (1 - top) * low
    return w


def mantle(p):
    s = "R" if p.x > 0 else "L"
    out = smooth(0.12, 0.27, abs(p.x)) * (1 - smooth(1.40, 1.46, p.z))
    up = smooth(1.41, 1.49, p.z)
    return {f"upper_arm.{s}": out * 0.68, f"shoulder.{s}": out * 0.24, "neck": up * 0.6, "chest": 1 - out * 0.92 - up * 0.6}


# Mesh

def body(armature):
    b = Body()
    cloth = b.material("Cloth", roughness=0.86)
    hide = b.material("Leather", roughness=0.58)
    brass = b.material("Brass", metallic=0.85, roughness=0.34)
    ember = b.material("Ember", roughness=0.4, emission=EMBER, strength=2.2)

    # Tunic
    rows = [(0.93, 0.150, 0.118), (0.99, 0.135, 0.105), (1.04, 0.132, 0.102), (1.10, 0.142, 0.108), (1.18, 0.160, 0.118),
            (1.27, 0.172, 0.122), (1.35, 0.165, 0.112), (1.41, 0.115, 0.085), (1.46, 0.062, 0.062)]
    b.loft([ellipse((0, 0, z), Matrix.Identity(3), (x, y), 28, 2.3) for z, x, y in rows], ROBE, torso, cloth)
    # Belt, buckle and pouch
    b.loft([ellipse((0, 0, z), Matrix.Identity(3), (x, y), 32, 2.2) for z, x, y in
            ((0.975, 0.155, 0.124), (0.980, 0.163, 0.132), (1.035, 0.158, 0.127), (1.040, 0.150, 0.119))], LEATHER, "hips", hide)
    b.block((0, 0.135, 1.008), (0.066, 0.018, 0.056), BRASS, "hips", brass, bevel=0.006)
    b.block((0, 0.146, 1.008), (0.030, 0.010, 0.022), LEATHER, "hips", hide, bevel=0.003)
    b.block((-0.150, 0.066, 0.935), (0.050, 0.075, 0.095), LEATHER, "hips", hide, turn=rot(0, 0, 62), bevel=0.014, segments=2)
    b.block((-0.168, 0.078, 0.958), (0.030, 0.082, 0.045), BOOT, "hips", hide, turn=rot(0, 0, 62), bevel=0.008)

    # Skirt, open down the front
    heights = [0.995, 0.96, 0.92, 0.87, 0.81, 0.74, 0.68, 0.62, 0.56, 0.50, 0.44, 0.405, 0.392, 0.352]
    columns = 61
    grid = []
    for z in heights:
        t = (0.995 - z) / (0.995 - 0.352)
        gap = 2 + 15 * t ** 1.4
        row = []
        for i in range(columns):
            a = math.radians(gap + (360 - 2 * gap) * i / (columns - 1))
            fold = 1 + 0.050 * t * math.cos(10 * a) + 0.022 * t * math.cos(17 * a + 1)
            flare = t ** 0.85
            rx, ry = mix(0.150, 0.278, flare), mix(0.118, 0.262, flare)
            drop = 0.018 * t * math.cos(2 * a)
            row.append((math.sin(a) * rx * fold, math.cos(a) * ry * fold, z - drop))
        grid.append(row)

    def robe(c):
        t = (0.995 - c.z) / (0.995 - 0.352)
        a = math.atan2(c.x, c.y)
        z = c.z + 0.018 * t * math.cos(2 * a)
        if z < 0.391:
            return MANTLE
        if z < 0.404:
            return TRIM
        return ROBE
    b.shell(grid, 0.010, robe, LINING, skirt, cloth)

    # Shoulder mantle with a point front and back
    profile = [(1.492, 0.074, 0.078), (1.474, 0.100, 0.096), (1.458, 0.148, 0.118), (1.436, 0.194, 0.136), (1.398, 0.230, 0.150),
               (1.345, 0.252, 0.160), (1.290, 0.264, 0.167), (1.250, 0.270, 0.171), (1.222, 0.274, 0.174)]
    grid = []
    for j, (z, x, y) in enumerate(profile):
        t = j / (len(profile) - 1)
        row = []
        for i in range(44):
            a = -math.tau * i / 44
            c, s = math.cos(a), math.sin(a)
            point = abs(s) ** 5
            row.append((c * x, s * y * (1 + 0.05 * point * t), z - (0.075 * point - 0.012) * t ** 1.5))
        grid.append(row)

    b.shell(grid, 0.010, MANTLE, LINING, mantle, cloth, closed=True)
    # Trim cord along the mantle's rim and a brass clasp
    cord = []
    for i in range(45):
        a = -math.tau * i / 44
        c, s = math.cos(a), math.sin(a)
        point = abs(s) ** 5
        cord.append((c * 0.276, s * 0.176 * (1 + 0.05 * point), 1.222 - (0.075 * point - 0.012)))
    b.cord(cord[:-1], 0.0075, TRIM, mantle, cloth, 6)
    b.ball((0, 0.112, 1.418), (0.026, 0.012, 0.026), BRASS, "chest", brass, sides=14, rows=7)

    hood(b, cloth, hide)
    for s in "LR":
        arm(b, s, cloth, hide, brass)
        lower(b, s, cloth, hide, brass)
    staff(b, hide, brass, ember)
    return b.finish("Warden.Mesh", armature, seed=3, grain=0.035)


def hood(b, cloth, hide):
    centre = Vector((0, -0.004, 1.604))
    grid = []
    rows, columns = 15, 32
    for j in range(rows):
        polar = math.radians(mix(46, 179.5, (j / (rows - 1)) ** 0.95))
        line = []
        for i in range(columns):
            t = math.tau * i / columns
            n = Vector((math.cos(t) * math.sin(polar), math.cos(polar), math.sin(t) * math.sin(polar)))
            p = Vector((n.x * 0.128, n.y * 0.152, n.z * 0.152))
            up = max(0.0, math.sin(t))
            # A peak over the brow, a ridge along the crown and a tuck under the chin.
            p.z += 0.040 * up ** 5 * math.sin(polar)
            p.x *= 1 - 0.16 * up ** 2
            if n.z < 0:
                p.x *= 1 - 0.10 * n.z * n.z
                p.y -= 0.018 * (-n.z)
            p.y += 0.020 * up ** 3 * max(0, math.cos(polar))
            line.append(centre + p)
        grid.append(line)

    def w(p):
        low = 1 - smooth(1.44, 1.53, p.z)
        tail = smooth(-0.10, -0.17, p.y) * smooth(1.62, 1.70, p.z) * 0.5
        return {"neck": low * 0.7, "head": 1 - low * 0.7 - tail, "hood": tail}
    b.shell(grid, 0.013, MANTLE, LINING, w, cloth, closed=True)
    b.cord([p + Vector((0, 0.002, 0)) for p in grid[0]], 0.0085, TRIM, "head", cloth, 7)

    path = [(0, -0.050, 1.715), (0, -0.095, 1.728), (0, -0.135, 1.712), (0, -0.170, 1.678), (0, -0.194, 1.632), (0, -0.204, 1.590)]

    def tail(p):
        t = smooth(-0.09, -0.16, p.y)
        return {"head": 1 - t, "hood": t}
    b.tube(path, [0.066, 0.060, 0.049, 0.036, 0.022, 0.007], MANTLE, tail, cloth, sides=14)
    # Mask with two plain eyes
    b.ball((0, 0.030, 1.588), (0.083, 0.082, 0.108), MASK, "head", hide, sides=28, rows=17)
    b.block((0, 0.112, 1.578), (0.012, 0.018, 0.044), MASK, "head", hide, turn=rot(-14), bevel=0.005)
    for k in (-1, 1):
        x = 0.032 * k
        path = [(x, face(x, z) - 0.001, z) for z in (1.584, 1.592, 1.606, 1.620, 1.628)]
        b.tube(path, [(0.0065, 0.006), (0.0105, 0.007), (0.0115, 0.007), (0.0105, 0.007), (0.0065, 0.006)], INK, "head", hide, sides=12)
    b.ball((0, 0.02, 1.50), (0.060, 0.058, 0.07), LINING, "neck", cloth, sides=16, rows=7)


def face(x, z):
    k = 1 - (x / 0.083) ** 2 - ((z - 1.588) / 0.108) ** 2
    return 0.030 + 0.082 * math.sqrt(max(0, k))


def arm(b, s, cloth, hide, brass):
    a, e, c = (side(v, s) for v in (SHOULDER, ELBOW, WRIST))
    up, low = (e - a), (c - e)
    path = [a + up * 0.10, a + up * 0.20, a + up * 0.34, a + up * 0.56, a + up * 0.76, a + up * 0.90, e, e + low * 0.12, e + low * 0.28, e + low * 0.44, e + low * 0.58]
    rows = [ellipse(p, basis(low if i > 6 else up, (0, 1, 0)), (r, r), 20) for i, (p, r) in enumerate(zip(path, (0.036, 0.043, 0.050, 0.054, 0.055, 0.055, 0.056, 0.058, 0.064, 0.072, 0.082)))]
    weight = sleeve(s)
    b.ball(a + up * 0.10, 0.036, MANTLE, f"upper_arm.{s}", cloth, sides=14, rows=7)
    edge = e + low * 0.52

    def color(p):
        return TRIM if (p - edge).dot(low) > 0 else MANTLE if (p - a).dot(up) < 0.34 * up.length_squared else ROBE
    b.shell(rows, 0.008, color, LINING, weight, cloth, closed=True)
    # Forearm wrap and bracer
    b.tube([e + low * t for t in (0.10, 0.4, 0.7, 0.95, 1.02)], [0.042, 0.040, 0.034, 0.028, 0.027], TRIM, f"lower_arm.{s}", cloth, sides=14)
    for t in (0.66, 0.76, 0.86):
        p = e + low * t
        b.cord(ellipse(p, basis(low, (0, 1, 0)), (mix(0.037, 0.030, (t - 0.66) / 0.2),) * 2, 16), 0.0042, LEATHER, f"lower_arm.{s}", hide, 6)
    hand(b, s, hide)


def hand(b, s, hide):
    turn = Matrix((side(BACK, s) * (1 if s == "R" else -1), side(HAND, s), side(THUMB, s))).transposed()
    glove = LEATHER
    b.block(on_hand(s, 0.0, 0.044, -0.002), (0.034, 0.094, 0.074), glove, f"hand.{s}", hide, turn=turn, bevel=0.012, segments=2)
    b.tube([on_hand(s, 0, -0.022, 0), on_hand(s, 0, 0.012, 0)], [0.031, 0.029], BOOT, f"hand.{s}", hide, sides=14)
    for i in range(4):
        z = 0.0275 - i * 0.0185
        long = (0.94, 1.0, 0.96, 0.82)[i]
        near, mid, end = on_hand(s, 0, 0.082, z), on_hand(s, 0, 0.127, z), on_hand(s, 0, 0.127 + 0.034 * long, z)
        b.tube([near, near.lerp(mid, 0.5), mid], [0.0105, 0.0105, 0.0098], glove, f"fingers.{s}", hide, sides=8, round_ends=0.005)
        b.tube([mid, mid.lerp(end, 0.6), end], [0.0098, 0.0092, 0.0078], glove, f"tips.{s}", hide, sides=8, round_ends=0.005)
    b.tube([on_hand(s, -0.006, 0.026, 0.030), on_hand(s, -0.020, 0.054, 0.049), on_hand(s, -0.032, 0.083, 0.058)], [0.0135, 0.0125, 0.0095],
           glove, f"thumb.{s}", hide, sides=9, round_ends=0.006)


def lower(b, s, cloth, hide, brass):
    k = 1 if s == "R" else -1
    path = [(k * 0.085, 0, 0.93), (k * 0.090, 0.004, 0.84), (k * 0.091, 0.008, 0.72), (k * 0.092, 0.012, 0.60), (k * 0.093, 0.014, 0.545), (k * 0.093, 0.013, 0.505),
            (k * 0.093, 0.010, 0.465), (k * 0.093, 0.004, 0.41), (k * 0.094, -0.006, 0.33)]
    b.tube(path, [0.050, 0.053, 0.051, 0.048, 0.046, 0.046, 0.046, 0.048, 0.050], TROUSER, leg(s), cloth, sides=16, hint=(1, 0, 0))
    # Boot: a shaft, then a foot lofted from heel to toe
    path = [(k * 0.094, -0.004, 0.375), (k * 0.094, -0.006, 0.350), (k * 0.094, -0.010, 0.29), (k * 0.095, -0.015, 0.21), (k * 0.095, -0.018, 0.14), (k * 0.095, -0.016, 0.09), (k * 0.095, -0.010, 0.05)]
    b.tube(path, [0.066, 0.064, 0.060, 0.052, 0.047, 0.047, 0.044], BOOT, boot(s), hide, sides=16)
    b.cord(ellipse((k * 0.094, -0.0045, 0.366), Matrix.Identity(3), (0.066, 0.066), 20), 0.007, LEATHER, boot(s), hide, 6)
    b.cord(ellipse((k * 0.095, -0.019, 0.135), basis((0, 0.3, 1)), (0.050, 0.052), 18), 0.006, LEATHER, boot(s), hide, 6)
    rows = [(-0.084, 0.022, 0.030, 0.034), (-0.076, 0.036, 0.046, 0.046), (-0.050, 0.042, 0.054, 0.056), (-0.010, 0.041, 0.050, 0.058), (0.040, 0.043, 0.042, 0.050),
            (0.085, 0.048, 0.034, 0.042), (0.115, 0.049, 0.030, 0.038), (0.150, 0.045, 0.026, 0.033), (0.176, 0.034, 0.020, 0.027), (0.187, 0.018, 0.012, 0.021)]
    shape = []
    for y, half, tall, mid in rows:
        x = k * (0.095 + 0.045 * max(0, y))
        shape.append(ellipse((x, y, mid + 0.006), basis((0, 1, 0)), (half, tall), 16, 2.6))
    b.loft(shape, BOOT, boot(s), hide)
    sole = []
    for y, half, _tall, _mid in rows:
        x = k * (0.095 + 0.045 * max(0, y))
        sole.append(ellipse((x, y * 1.02, 0.011), basis((0, 1, 0)), (half + 0.004, 0.011), 12, 4))
    b.loft(sole, LEATHER, boot(s), hide)


def staff(b, hide, brass, ember):
    g = Vector(GRIPS["R"])

    def at(t, x=0.0, z=0.0):
        return g + Vector((x, t, z))
    w = "weapon"
    path = [at(-BUTT + 0.05), at(-0.7, 0.003), at(-0.35, -0.003, 0.002), at(0.0), at(0.3, 0.003, -0.002), at(0.52, -0.001), at(0.62)]
    b.tube(path, [0.0145, 0.0150, 0.0160, 0.0160, 0.0165, 0.0170, 0.0165], WOOD, w, hide, sides=12, loose=True)
    b.tube([at(-BUTT), at(-BUTT + 0.012), at(-BUTT + 0.07), at(-BUTT + 0.085)], [0.010, 0.019, 0.020, 0.017], BRASS, w, brass, sides=12, loose=True)
    b.tube([at(-0.115), at(-0.11), at(0.11), at(0.115)], [0.0165, 0.0185, 0.0185, 0.0165], LEATHER, w, hide, sides=12, loose=True)
    b.tube([at(0.575), at(0.585), at(0.610), at(0.622), at(0.640)], [0.018, 0.026, 0.026, 0.020, 0.012], BRASS, w, brass, sides=14, loose=True)
    # A brass crook closed around an ember
    n = 40
    loop = []
    radii = []
    for i in range(n + 1):
        a = math.radians(mix(-90, 238, i / n))
        loop.append(at(TIP + 0.088 * math.sin(a), 0.0, 0.088 * math.cos(a) * 0.86))
        radii.append(mix(0.0135, 0.0075, i / n) + 0.004 * math.sin(math.pi * i / n))
    b.tube(loop, radii, BRASS, w, brass, sides=10, hint=(1, 0, 0), loose=True, round_ends=0.004)
    rings = [ellipse(at(TIP + y), basis((0, 1, 0)), (r, r), 6, start=0.3) for y, r in ((-0.050, 0.004), (-0.012, 0.027), (0.014, 0.027), (0.050, 0.004))]
    b.loft(rings, "#ffb066", w, ember, loose=True)


# Motion

ANKLE = 0.085
FOOT = (0.056, 0.125, 0.205, 0.022, ANKLE)
TOUCH = [(-BUTT, 0.0, 0.004), (TIP + 0.09, 0.0, 0.012)]
IDLE = {
    "hips": (-0.012, -0.012, -0.022), "hips_turn": (0, 1.5, -6), "spine": (1, -1, -2), "chest": (1, -1.5, -4), "look": (2, 0, 0),
    "shrug.L": (0, 0, 0), "shrug.R": (0, 0, 0),
    "foot.L": (-0.115, 0.045, ANKLE), "foot_turn.L": (0, 14, 0), "foot_roll.L": 0.0, "knee.L": -0.15,
    "foot.R": (0.115, -0.065, ANKLE), "foot_turn.R": (0, -20, 0), "foot_roll.R": 0.0, "knee.R": 0.15,
    "hand.L": (-0.255, 0.060, 0.858), "hand_space.L": 1.0, "hold.L": 0.0, "elbow.L": (-0.22, -1.0, -0.1), "wrist.L": (8, 0, 0), "curl.L": 30.0,
    "hand.R": (0.305, 0.225, 1.025), "hand_space.R": 0.0, "hold.R": 1.0, "elbow.R": (0.55, -0.6, -0.5), "wrist.R": (0, 0, 0), "curl.R": 78.0,
    "staff": (0.0, 0.02, 1.0), "slide": 0.0, "reach": 0.3,
}
GUARD = {
    "hips": (0.0, -0.035, -0.070), "hips_turn": (3, 0, -28), "spine": (3, 0, -6), "chest": (4, 0, -8), "look": (3, 0, 0),
    "foot.L": (-0.105, 0.190, ANKLE), "foot_turn.L": (0, -4, 0), "foot.R": (0.125, -0.215, ANKLE), "foot_turn.R": (0, -52, 0),
    "hand.R": (0.175, 0.060, 1.165), "staff": (-0.06, 1.0, 0.035), "slide": 0.10, "elbow.R": (1.0, -0.10, 0.35),
    "hold.L": 1.0, "reach": 0.20, "elbow.L": (-0.55, -0.1, -0.85), "curl.L": 78.0,
}


def idle(t, T=4.0):
    p = dict(IDLE)
    breath, sway, small = wave(t, T, 1, 0.35), wave(t, T, 1, 0.1), wave(t, T, 2, 0.2)
    p["hips"] = (-0.012 + 0.007 * sway, -0.012 + 0.003 * small, -0.022 - 0.0035 * breath)
    p["hips_turn"] = (0.0, 1.5 + 0.7 * sway, -6 + 1.2 * sway)
    p["spine"] = (1 - 0.9 * breath, -1 - 0.4 * sway, -2)
    p["chest"] = (1 - 1.6 * breath, -1.5 - 0.5 * sway, -4 - 1.0 * wave(t, T, 1, 0.2))
    p["look"] = (2 + 0.8 * breath, 0.6 * sway, 3.5 * wave(t, T, 1, 0.55) + 1.2 * small)
    p["shrug.L"] = (0, 1.6 * breath, 0)
    p["shrug.R"] = (0, -1.6 * breath, 0)
    p["curl.L"] = 30 + 4 * wave(t, T, 1, 0.6)
    p["wrist.L"] = (8 + 2.5 * wave(t, T, 1, 0.7), 0, 0)
    return p


def step(p, s, gait, phase, width, yaw):
    k = 1 if s == "R" else -1
    y, z, pitch, bend, _down = gait.at(phase)
    p[f"foot.{s}"] = (k * width, y, z)
    p[f"foot_turn.{s}"] = (pitch, -k * yaw, bend)


WALKING = dict(speed=WALK, period=56 / 60, duty=34 / 56, foot=FOOT, lift=0.035, strike=20, push=46, flat=0.20, rise=0.52, centre=-0.012, tuck=10)
RUNNING = dict(speed=RUN, period=36 / 60, duty=11 / 36, foot=FOOT, lift=0.215, strike=7, push=58, flat=0.22, rise=0.42, centre=-0.105, tuck=42)


def walk(t):
    g = Gait(**WALKING)
    T = g.T
    u = t / T
    p = dict(IDLE)
    c = lambda n, at: math.cos(math.tau * (n * u - at))
    step(p, "L", g, u, 0.075, 5)
    step(p, "R", g, u + 0.5, 0.075, 5)
    p["knee.L"], p["knee.R"] = -0.04, 0.04
    p["hips"] = (-0.022 * c(1, 0.32), 0.008 * c(2, 0.1), -0.068 + 0.015 * c(2, 0.66))
    p["hips_turn"] = (3.0, -2.6 * c(1, 0.17), -7.5 * c(1, 0.0))
    p["spine"] = (2.5, 1.4 * c(1, 0.17), 4.0 * c(1, 0.02))
    p["chest"] = (2.0 + 1.0 * c(2, 0.2), 1.6 * c(1, 0.17), 9.5 * c(1, 0.05))
    p["look"] = (3 + 0.9 * c(2, 0.24), 0.5 * c(1, 0.2), 1.2 * c(1, 0.05))
    p["hand.L"] = (-0.245 + 0.02 * c(1, 0.5), 0.070 - 0.215 * c(1, 0.045), 0.885 + 0.035 * c(2, 0.09) - 0.03 * c(1, 0.045))
    p["hand_space.L"] = 0.35
    p["elbow.L"] = (-0.2, -1.0, -0.1)
    p["wrist.L"] = (10, -8 * c(1, 0.12), 0)
    # The staff walks too: down with the left foot, up and forward with the right.
    q = (u - 0.03) % 1.0
    down = 0.50
    if q <= down:
        butt, lift = 0.50 - WALK * T * q, 0.0
    else:
        s = (q - down) / (1 - down)
        a, b, m = 0.50 - WALK * T * down, 0.50, -WALK * T * (1 - down)
        butt = (2 * s ** 3 - 3 * s * s + 1) * a + (s ** 3 - 2 * s * s + s) * m + (3 * s * s - 2 * s ** 3) * b + (s ** 3 - s * s) * m
        lift = 0.085 * math.sin(math.pi * s) ** 1.5
    x = 0.285
    y = 0.215 + 0.105 * c(1, 0.08)
    dx, dy = 0.02, y - butt
    p["hand.R"] = (x, y, lift + 0.004 + math.sqrt(BUTT ** 2 - dx * dx - dy * dy))
    p["staff"] = (-dx, dy, math.sqrt(BUTT ** 2 - dx * dx - dy * dy))
    return p


def run(t):
    g = Gait(**RUNNING)
    u = t / g.T
    p = dict(IDLE)
    c = lambda n, at: math.cos(math.tau * (n * u - at))
    step(p, "L", g, u, 0.060, 3)
    step(p, "R", g, u + 0.5, 0.060, 3)
    p["knee.L"], p["knee.R"] = -0.03, 0.03
    p["hips"] = (-0.014 * c(1, 0.15), 0.012 * c(2, 0.45), -0.088 - 0.033 * c(2, 0.32))
    p["hips_turn"] = (11.0 + 1.5 * c(2, 0.6), 3.0 * c(1, 0.15), -13.0 * c(1, 0.97))
    p["spine"] = (5.0, -2.0 * c(1, 0.15), 8.0 * c(1, 0.0))
    p["chest"] = (5.0 + 1.6 * c(2, 0.42), -2.0 * c(1, 0.17), 17.0 * c(1, 0.01))
    p["look"] = (6 + 1.6 * c(2, 0.45), 0, 2.0 * c(1, 0.0))
    p["hand.L"] = (-0.225 + 0.075 * max(0, -c(1, 0.0)), 0.075 - 0.225 * c(1, 0.0), 1.075 - 0.105 * c(1, 0.02))
    p["hand_space.L"] = 0.6
    p["elbow.L"] = (-0.45, -0.9, 0.1)
    p["curl.L"] = 58.0
    p["wrist.L"] = (6, 0, 0)
    # Staff held level at the hip, following the arm a little late.
    p["hand.R"] = (0.300 - 0.03 * c(1, 0.0), 0.030 + 0.135 * c(1, 0.02), 0.940 + 0.045 * c(1, 0.04) - 0.012 * c(2, 0.4))
    p["hand_space.R"] = 0.5
    p["elbow.R"] = (0.5, -0.9, 0.0)
    p["staff"] = (-0.10 - 0.05 * c(1, 0.10), 0.93, 0.30 + 0.07 * c(2, 0.55) + 0.05 * c(1, 0.1))
    p["slide"] = 0.05
    return p


def swing():
    """Two hands, right to left at chest height, off a step with the left foot."""
    T = 1.0
    staff = Arc([(0, 0, 88.85), (0.04, 139, 88), (0.24, 141, 27), (0.285, 146, 21), (0.355, 66, 5), (0.41, -20, -3), (0.49, -92, -2), (0.585, -119, 15), (0.67, -116, 38),
                 (0.82, -40, 70), (T, 0, 88.85)])
    keys = [
        (0.06, {"hips": (0.0, 0.0, -0.045), "hold.L": 0.0}),
        (0.12, {"elbow.L": (-1.0, 0.0, -0.5)}),
        (0.21, {"hold.L": 1.0, "reach": -0.66, "slide": 0.36, "curl.L": 78.0}),
        # Coil: weight on the right foot, staff far behind.
        (0.25, {"hips": (0.045, -0.085, -0.085), "hips_turn": (2, 3, -38), "spine": (3, 0, -14), "chest": (3, -3, -30), "look": (3, 0, -4),
                "hand.R": (0.335, -0.110, 1.205), "foot.L": (-0.095, 0.120, ANKLE + 0.055), "foot_turn.L": (14, 6, 0),
                "foot_turn.R": (0, -44, 0), "elbow.R": (0.9, -0.4, -0.1)}),
        (0.285, {"hips": (0.040, -0.075, -0.090), "hips_turn": (3, 2, -34), "chest": (3, -3, -33)}),
        # Step lands, hips lead, staff comes late.
        (0.335, {"foot.L": (-0.110, 0.300, ANKLE), "foot_turn.L": (0, 4, 0), "hips_turn": (7, 0, -8), "spine": (5, 0, -8), "chest": (5, 0, -22), "hand.R": (0.290, 0.150, 1.170)}),
        (0.39, {"hips": (0.0, 0.085, -0.120), "hips_turn": (9, 0, 16), "spine": (6, 0, 6), "chest": (6, 0, 8), "look": (5, 0, 2), "hand.R": (0.110, 0.390, 1.120), "foot_turn.R": (-16, -34, 16)}),
        (0.435, {"hips": (-0.015, 0.105, -0.118), "hips_turn": (8, 0, 28), "spine": (5, 0, 13), "chest": (5, 1, 26), "hand.R": (-0.070, 0.390, 1.080), "foot.R": (0.115, -0.040, ANKLE + 0.045)}),
        (0.49, {"hand.R": (-0.200, 0.255, 1.060), "chest": (4, 2, 38), "spine": (4, 1, 16)}),
        # The staff pulls the shoulders round, then the weight comes back.
        (0.59, {"hips": (-0.030, 0.095, -0.095), "hips_turn": (5, -1, 34), "chest": (3, 3, 44), "look": (4, 0, 5), "hand.R": (-0.245, 0.125, 1.090), "foot_turn.R": (-26, -30, 26),
                "hold.L": 1.0, "slide": 0.36, "reach": -0.66}),
        (0.67, {"hips_turn": (3, 0, 30), "chest": (2, 2, 38), "hand.R": (-0.215, 0.150, 1.110), "foot.L": (-0.110, 0.300, ANKLE), "foot.R": (0.115, -0.040, ANKLE + 0.045), "elbow.R": (0.6, -0.3, -0.6)}),
        (0.73, {"hold.L": 0.9, "elbow.L": (-1.0, 0.0, -0.5)}),
        (0.83, {"hold.L": 0.0, "hand.L": (-0.265, 0.11, 0.89), "slide": 0.10, "hips": (-0.010, 0.030, -0.050), "hips_turn": (2, 1, 8), "chest": (2, 0, 8), "spine": (2, 0, 2),
                "hand.R": (0.190, 0.300, 1.090), "foot.L": (-0.115, 0.150, ANKLE + 0.03), "foot_turn.L": (4, 10, 0), "foot.R": (0.115, -0.065, ANKLE), "foot_turn.R": (0, -20, 0)}),
        (0.92, {"foot.L": (-0.115, 0.045, ANKLE), "foot_turn.L": (0, 14, 0), "hips": (-0.012, -0.018, -0.036), "chest": (3, -1, -6)}),
    ]
    return keyed(idle(0), T, keys, staff=staff), T


def aim(t, T=3.0):
    p = dict(IDLE)
    p.update(GUARD)
    b, s = wave(t, T, 1, 0.3), wave(t, T, 1, 0.05)
    x, y, z = GUARD["hips"]
    p["hips"] = (x + 0.003 * s, y + 0.004 * s, z - 0.003 * b)
    p["chest"] = (4 - 1.0 * b, 0, -8 + 0.5 * s)
    x, y, z = GUARD["hand.R"]
    p["hand.R"] = (x, y + 0.004 * s, z + 0.005 * b)
    p["staff"] = (-0.06 + 0.004 * s, 1.0, 0.035 + 0.006 * wave(t, T, 1, 0.45))
    return p


def cast():
    """Starts and ends in the aim pose."""
    T = 0.80
    base = aim(0)
    keys = [
        (0.17, {"hips": (0.010, -0.105, -0.095), "hips_turn": (-1, 1, -34), "spine": (0, 0, -9), "chest": (-2, 0, -14), "look": (4, 0, 0),
                "hand.R": (0.225, -0.085, 1.130), "staff": (-0.10, 1.0, 0.10), "foot_turn.L": (8, -4, 0)}),
        (0.215, {"hips": (0.010, -0.108, -0.098), "hand.R": (0.226, -0.092, 1.128), "foot_turn.L": (6, -4, 0)}),
        (0.28, {"hips": (0.0, 0.060, -0.085), "hips_turn": (8, 0, -14), "spine": (6, 0, -2), "chest": (7, 0, 0), "look": (3, 0, 0),
                "hand.R": (0.125, 0.300, 1.205), "staff": (-0.04, 1.0, 0.02), "foot_turn.L": (0, -4, 0), "foot_turn.R": (-14, -48, 14), "foot.R": (0.125, -0.190, ANKLE + 0.030)}),
        (0.335, {"hips": (0.0, 0.045, -0.080), "hand.R": (0.135, 0.215, 1.225), "staff": (-0.05, 0.96, 0.27), "chest": (2, 0, -4), "look": (1, 0, 0)}),
        (0.43, {"hips": (0.0, 0.005, -0.075), "hips_turn": (2, 0, -24), "hand.R": (0.160, 0.110, 1.215), "staff": (-0.06, 0.97, 0.22), "chest": (1, 0, -8), "spine": (2, 0, -5),
                "foot_turn.R": (0, -52, 0), "foot.R": (0.125, -0.215, ANKLE)}),
        (0.60, {"hand.R": (0.176, 0.055, 1.160), "staff": (-0.06, 1.0, 0.01), "chest": (4.5, 0, -8)}),
    ]
    return keyed(base, T, keys), T


def interact():
    """Left hand to a lever at chest height, then down and in with the body's weight."""
    T = 1.45
    keys = [
        (0.12, {"hips": (-0.005, -0.025, -0.030), "look": (4, 0, 2), "hand.L": (-0.250, 0.110, 0.99), "hand_space.L": 1.0, "curl.L": 26.0}),
        (0.30, {"hand_space.L": 0.0, "curl.L": 12.0, "foot.L": (-0.115, 0.165, ANKLE + 0.045), "foot_turn.L": (10, 6, 0)}),
        (0.42, {"hips": (0.0, 0.080, -0.055), "hips_turn": (6, 0, -14), "spine": (4, 0, -5), "chest": (5, -1, -12), "look": (8, 0, 3),
                "hand.L": (-0.110, 0.545, 1.170), "wrist.L": (0, 0, 70), "elbow.L": (-0.6, -0.3, -0.7), "foot.L": (-0.115, 0.240, ANKLE), "foot_turn.L": (0, 6, 0), "curl.L": 22.0}),
        (0.50, {"hand.L": (-0.110, 0.548, 1.165), "curl.L": 76.0, "hips": (0.0, 0.085, -0.060), "wrist.L": (0, 0, 70)}),
        (0.60, {"hand.L": (-0.110, 0.540, 1.140), "hips": (0.0, 0.055, -0.075), "chest": (4, -1, -10)}),
        (0.86, {"hand.L": (-0.120, 0.420, 0.840), "hips": (0.005, -0.020, -0.115), "hips_turn": (12, 1, -4), "spine": (8, 0, 0), "chest": (8, 2, 6), "look": (14, 0, 3), "wrist.L": (0, 10, 70)}),
        (0.94, {"hand.L": (-0.120, 0.415, 0.830), "hips": (0.005, -0.022, -0.118), "curl.L": 76.0, "look": (14, 0, 3), "wrist.L": (0, 10, 70), "elbow.L": (-0.6, -0.3, -0.7)}),
        (1.04, {"curl.L": 20.0, "hand.L": (-0.150, 0.370, 0.880), "foot.L": (-0.115, 0.240, ANKLE), "hips_turn": (8, 1, -5), "hand_space.L": 0.0}),
        (1.20, {"hips": (-0.005, 0.010, -0.045), "chest": (2, -1, -4), "look": (3, 0, 0), "foot.L": (-0.115, 0.130, ANKLE + 0.035), "foot_turn.L": (5, 11, 0), "hand.L": (-0.258, 0.110, 0.880)}),
        (1.32, {"foot.L": (-0.115, 0.045, ANKLE), "foot_turn.L": (0, 14, 0), "hand_space.L": 1.0}),
    ]
    return keyed(idle(0), T, keys), T


def air(t, T=0.8):
    """Falling loop: knees soft, arms wide, staff out for balance."""
    p = dict(IDLE)
    a, b = wave(t, T, 1), wave(t, T, 1, 0.25)
    p.update({
        "hips": (0, 0, -0.01 + 0.004 * a), "hips_turn": (7 + 1.2 * a, 1.0 * b, -8), "spine": (3, 0, 2), "chest": (4 - 1.2 * a, -1.5 * b, 4), "look": (14, 0, 0),
        "foot.L": (-0.110, 0.115 + 0.02 * a, 0.215 + 0.012 * b), "foot_turn.L": (-24 + 3 * a, 5, 0), "knee.L": -0.2,
        "foot.R": (0.115, -0.165 - 0.02 * b, 0.240 - 0.012 * a), "foot_turn.R": (-40 - 3 * b, -8, 6), "knee.R": 0.2,
        "hand.L": (-0.500, 0.060 + 0.015 * b, 1.300 + 0.025 * a), "elbow.L": (-0.3, -0.7, -0.6), "wrist.L": (-6, 6 * b, 0), "curl.L": 14.0, "hand_space.L": 0.8,
        "hand.R": (0.455, 0.115 + 0.012 * a, 1.215 + 0.022 * b), "hand_space.R": 0.8, "elbow.R": (0.4, -0.7, -0.6), "staff": (0.24 + 0.02 * b, 0.55, 0.80 + 0.02 * a),
    })
    return p


def jump():
    """The body is already leaving the ground at 0, so there is no crouch to wait for."""
    T = 0.40
    end = air(0)
    keys = [
        (0.0, {"hips": (0, 0.0, -0.10), "hips_turn": (14, 0, -6), "spine": (8, 0, 0), "chest": (8, 0, 0), "look": (0, 0, 0), "hand.L": (-0.290, -0.120, 0.930), "hand.R": (0.320, 0.120, 1.020),
               "foot.L": (-0.105, 0.030, ANKLE), "foot.R": (0.110, -0.110, ANKLE + 0.03), "foot_turn.L": (0, 6, 0), "foot_turn.R": (-14, -8, 14), "staff": (0.05, 0.25, 0.95)}),
        (0.09, {"hips": (0, 0.030, 0.020), "hips_turn": (6, 0, -6), "spine": (0, 0, 0), "chest": (-4, 0, 0), "look": (-6, 0, 0), "hand.L": (-0.330, 0.200, 1.240), "hand.R": (0.360, 0.210, 1.170),
                "foot.L": (-0.105, -0.045, 0.150), "foot_turn.L": (-48, 6, 18), "foot.R": (0.110, -0.150, 0.170), "foot_turn.R": (-52, -8, 12), "staff": (0.10, 0.30, 0.94)}),
        (0.24, {"hips": (0, 0.010, 0.0), "hips_turn": (10, 0, -8), "chest": (4, 0, 4), "look": (4, 0, 0), "hand.L": (-0.440, 0.180, 1.330), "hand.R": (0.420, 0.200, 1.230),
                "foot.L": (-0.105, 0.170, 0.340), "foot_turn.L": (-18, 6, 0), "foot.R": (0.110, -0.190, 0.265), "foot_turn.R": (-46, -8, 4), "staff": (0.20, 0.45, 0.86)}),
        (T, {k: end[k] for k in ("hips", "hips_turn", "spine", "chest", "look", "hand.L", "hand.R", "foot.L", "foot.R", "foot_turn.L", "foot_turn.R", "staff")}),
    ]
    first = dict(end)
    first.update({"hand_space.L": 0.8, "hand_space.R": 0.8})
    return keyed(first, T, keys, back=False), T


def land():
    """Contact on the first frame, deepest at 0.09 s."""
    T = 0.50
    base = idle(0)
    keys = [
        (0.0, {"hips": (0, -0.010, -0.050), "hips_turn": (8, 0, -7), "spine": (3, 0, 0), "chest": (3, 0, 2), "look": (8, 0, 0), "hand.L": (-0.450, 0.080, 1.230), "hand.R": (0.400, 0.170, 1.160), "staff": (0.14, 0.32, 0.93),
               "foot.L": (-0.120, 0.075, ANKLE), "foot_turn.L": (0, 10, 0), "foot.R": (0.125, -0.080, ANKLE), "foot_turn.R": (0, -16, 0), "elbow.L": (-0.4, -0.7, -0.5), "curl.L": 18.0}),
        (0.09, {"hips": (0, -0.055, -0.215), "hips_turn": (20, 0, -7), "spine": (12, 0, 0), "chest": (10, 0, 0), "look": (10, 0, 0), "hand.L": (-0.400, 0.170, 0.950), "hand.R": (0.375, 0.250, 0.985),
                "staff": (0.06, 0.18, 0.98)}),
        (0.14, {"hips": (0, -0.052, -0.205), "hand.L": (-0.380, 0.150, 0.930), "hand.R": (0.360, 0.255, 0.990), "hips_turn": (20, 0, -7), "staff": (0.04, 0.10, 0.99)}),
        (0.32, {"hips": (-0.010, -0.018, -0.035), "hips_turn": (3, 1, -6), "spine": (1, 0, -2), "chest": (0, -1, -3), "look": (2, 0, 0), "hand.L": (-0.265, 0.070, 0.870), "hand.R": (0.315, 0.232, 1.045),
                "foot.L": (-0.120, 0.075, ANKLE), "foot.R": (0.125, -0.080, ANKLE), "staff": (0.0, 0.03, 1.0)}),
        (0.38, {"foot.L": (-0.118, 0.062, ANKLE + 0.010), "foot.R": (0.125, -0.080, ANKLE)}),
        (0.44, {"foot.L": (-0.115, 0.045, ANKLE), "foot.R": (0.120, -0.073, ANKLE + 0.008)}),
    ]
    return keyed(base, T, keys), T


def stop():
    """Out of a run: left foot braces in front, weight rolls over it and back. Feet stay where they are put."""
    T = 0.55
    base = idle(0)
    keys = [
        (0.0, {"hips": (0, -0.090, -0.085), "hips_turn": (-3, 0, -14), "spine": (1, 0, 4), "chest": (4, 0, 10), "look": (4, 0, 0), "foot.L": (-0.100, 0.285, ANKLE + 0.004), "foot_turn.L": (9, 4, 0),
               "foot.R": (0.110, -0.185, ANKLE + 0.050), "foot_turn.R": (-32, -14, 32), "hand.L": (-0.300, -0.070, 1.000), "hand.R": (0.310, 0.250, 1.020), "staff": (-0.02, 0.45, 0.89), "elbow.L": (-0.5, -0.8, 0)}),
        (0.06, {"foot.L": (-0.100, 0.280, ANKLE), "foot_turn.L": (0, 4, 0), "hips": (0, -0.030, -0.130), "hand.L": (-0.330, 0.060, 0.950)}),
        (0.14, {"hips": (0, 0.045, -0.125), "hips_turn": (11, 0, -10), "spine": (7, 0, 0), "chest": (9, 0, 2), "look": (6, 0, 0), "hand.L": (-0.330, 0.250, 1.010), "hand.R": (0.310, 0.330, 1.000), "staff": (0.0, -0.05, 1.0)}),
        (0.28, {"hips": (-0.005, 0.010, -0.050), "hips_turn": (1, 1, -8), "spine": (0, 0, -1), "chest": (-1, -1, -2), "look": (1, 0, 0), "hand.L": (-0.270, 0.080, 0.875), "foot.L": (-0.100, 0.280, ANKLE),
                "foot.R": (0.110, -0.185, ANKLE + 0.045), "foot_turn.R": (-28, -16, 28)}),
        (0.37, {"foot.R": (0.115, -0.065, ANKLE), "foot_turn.R": (0, -20, 0), "foot.L": (-0.105, 0.220, ANKLE + 0.030), "foot_turn.L": (3, 8, 0), "hips": (-0.008, -0.004, -0.036)}),
        (0.46, {"foot.L": (-0.115, 0.045, ANKLE), "foot_turn.L": (0, 14, 0)}),
    ]
    return keyed(base, T, keys), T


def hurt():
    """Knocked back from the front, off the left shoulder. Feet hold."""
    T = 0.55
    keys = [
        (0.06, {"hips": (0.010, -0.085, -0.060), "hips_turn": (-9, 2, 8), "spine": (-7, 1, 6), "chest": (-11, 3, 16), "look": (-10, 4, 16), "hand.L": (-0.390, 0.190, 1.080), "hand.R": (0.330, 0.200, 1.030),
                "curl.L": 8.0, "staff": (0.05, 0.12, 0.99), "foot_turn.L": (9, 14, 0)}),
        (0.14, {"hips": (0.015, -0.110, -0.095), "hips_turn": (2, 2, 6), "spine": (6, 1, 4), "chest": (8, 3, 10), "look": (9, 4, 10), "hand.L": (-0.300, 0.230, 1.120), "foot_turn.L": (4, 14, 0),
                "hand.R": (0.335, 0.190, 1.005), "staff": (0.07, 0.10, 0.99)}),
        (0.24, {"hips": (0.008, -0.075, -0.085), "hips_turn": (5, 2, 0), "spine": (6, 0, 0), "chest": (8, 1, 2), "look": (7, 1, 2), "hand.L": (-0.262, 0.150, 1.000), "foot_turn.L": (0, 14, 0)}),
        (0.42, {"hips": (-0.010, -0.012, -0.030), "chest": (1.5, -1.5, -4), "look": (2, 0, 0)}),
    ]
    return keyed(idle(0), T, keys), T


def defeat():
    """Knees go, the staff props the fall, then lets go of it. Kneeling and still by 2.0 s."""
    T = 2.2
    back = 0.130
    keys = [
        (0.10, {"hips": (0.01, -0.050, -0.060), "hips_turn": (-5, 2, 4), "chest": (-7, 2, 8), "look": (-8, 4, 10), "hand.L": (-0.340, 0.160, 1.050), "curl.L": 10.0, "hand_space.L": 1.0}),
        (0.34, {"hips": (0.005, 0.000, -0.260), "hips_turn": (12, 1, -4), "spine": (8, 0, 0), "chest": (10, 0, 2), "look": (16, 0, 4), "hand.L": (-0.290, 0.250, 0.800), "hand_space.L": 0.0, "hand.R": (0.300, 0.300, 0.985),
                "foot.L": (-0.115, 0.045, ANKLE), "foot_turn.L": (0, 14, 0), "foot.R": (0.120, -0.120, ANKLE + 0.04), "foot_turn.R": (-26, -14, 26), "staff": (0.04, -0.04, 1.0)}),
        # Right knee, then left
        (0.56, {"hips": (0.0, -0.020, -0.445), "hips_turn": (8, 2, -4), "foot.R": (0.120, -0.255, back), "foot_turn.R": (-62, -6, 56), "foot.L": (-0.118, -0.080, 0.150), "foot_turn.L": (-38, 10, 34),
                "hand.R": (0.310, 0.310, 0.900), "slide": 0.12, "staff": (0.06, 0.06, 1.0), "look": (10, 0, 2), "chest": (2, 0, 2)}),
        (0.72, {"hips": (0.0, -0.020, -0.470), "hips_turn": (13, 0, 0), "spine": (9, 0, 0), "chest": (11, 0, 0), "look": (24, 0, 0), "foot.L": (-0.120, -0.265, back), "foot_turn.L": (-62, 6, 56), "hand.R": (0.310, 0.320, 0.830), "slide": 0.19,
                "hand.L": (-0.300, 0.180, 0.560), "staff": (0.09, 0.12, 0.99)}),
        (1.00, {"hips": (0.0, -0.075, -0.500), "hips_turn": (8, 0, 0), "spine": (7, 0, 0), "chest": (6, 0, 0), "look": (16, 0, 0), "hand.R": (0.315, 0.330, 0.720), "slide": 0.27, "hand.L": (-0.270, 0.165, 0.500), "staff": (0.16, 0.24, 0.96)}),
        (1.18, {"hips": (0.0, -0.090, -0.505), "hand.R": (0.320, 0.330, 0.690), "staff": (0.22, 0.32, 0.92), "look": (15, 0, 0)}),
        # Breath goes out, staff tips over
        (1.62, {"hips": (0.0, -0.150, -0.575), "hips_turn": (17, 0, 0), "spine": (15, 0, 0), "chest": (17, 0, 0), "look": (56, 0, -4), "hand.R": (0.315, 0.240, 0.150), "staff": (0.42, 0.90, 0.06), "curl.R": 74.0,
                "hand.L": (-0.250, 0.230, 0.180), "elbow.L": (-0.8, -0.4, 0.0), "elbow.R": (0.8, -0.4, 0.0), "slide": 0.27, "wrist.L": (0, -30, 40), "curl.L": 24.0}),
        (1.72, {"hand.R": (0.310, 0.235, 0.085), "staff": (0.42, 0.90, 0.030), "hand.L": (-0.250, 0.235, 0.120)}),
        (1.80, {"hand.R": (0.310, 0.235, 0.090), "staff": (0.42, 0.90, 0.036), "hips": (0.0, -0.155, -0.590), "hips_turn": (19, 0, 0), "spine": (17, 0, 0), "chest": (20, 0, 0), "look": (63, 0, -5)}),
        (2.0, {"hand.R": (0.308, 0.232, 0.085), "staff": (0.42, 0.90, 0.024), "hand.L": (-0.250, 0.235, 0.115), "hips": (0.0, -0.155, -0.588), "hips_turn": (18, 0, 0), "spine": (16, 0, 0), "chest": (19, 0, 0),
               "look": (60, 0, -5), "curl.R": 48.0, "curl.L": 34.0}),
    ]
    return keyed(idle(0), T, keys, back=False), T


def timeline():
    """{clip: (pose at a time, seconds, loops, speed the feet are made for)}"""
    return {
        "idle": (idle, 4.0, True, 0), "walk": (walk, WALKING["period"], True, WALK), "run": (run, RUNNING["period"], True, RUN),
        "stop": (*stop(), False, 0), "jump": (*jump(), False, 0), "fall": (air, 0.8, True, 0), "land": (*land(), False, 0),
        "swing": (*swing(), False, 0), "aim": (aim, 3.0, True, 0), "cast": (*cast(), False, 0), "interact": (*interact(), False, 0),
        "hurt": (*hurt(), False, 0), "defeat": (*defeat(), False, 0),
    }


def clips(rig):
    skirt_cloth = Cloth(rig, [[f"robe_{n}.{s}", f"hem_{n}.{s}"] for s, names in (("R", list(CHAINS)), ("L", list(CHAINS)[::-1])) for n in names],
                        spring=75, damping=6.5, wind=1.1, sheet=True, bend=0.42, hung="hips",
                        limbs=[(f"upper_leg.{s}", 0.415, 0.106, 0.102) for s in "LR"] + [(f"lower_leg.{s}", 0.40, 0.102, 0.096) for s in "LR"], floor=0.04)
    tail = Cloth(rig, [["hood"]], spring=380, damping=26, wind=3.0, gravity=6, bend=0.8)
    return play(rig, timeline(), [skirt_cloth, tail])
