"""Poses, limbs, gait and loose cloth for both rigs, solved here and baked to bone rotations.

Blender axes: x right, y forward, z up, metres and seconds. Angles in degrees:
lean is forward, tilt is towards the right side, turn is towards the left side.
"""

import bisect
import math

from mathutils import Matrix, Quaternion, Vector

FPS = 60
UP = Vector((0, 0, 1))


def rot(lean=0.0, tilt=0.0, turn=0.0):
    r = math.radians
    return Matrix.Rotation(r(turn), 3, "Z") @ Matrix.Rotation(-r(lean), 3, "X") @ Matrix.Rotation(r(tilt), 3, "Y")


def frame(y, x):
    """Rotation whose y runs along the bone and whose x stays near the given hinge."""
    y = y.normalized()
    x = x - y * x.dot(y)
    if x.length < 1e-6:
        x = Vector((1, 0, 0)) - y * y.x
    x.normalize()
    return Matrix((x, y, x.cross(y))).transposed()


def mix(a, b, t):
    return a + (b - a) * t


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Curve:
    """Smooth curve through keys that never overshoots one: overshoot is always a key of its own."""

    def __init__(self, keys):
        self.t = [k[0] for k in keys]
        self.v = [tuple(k[1]) for k in keys]
        n, dims = len(keys), len(self.v[0])
        self.m = [[0.0] * dims for _ in range(n)]
        for i in range(1, n - 1):
            h0, h1 = self.t[i] - self.t[i - 1], self.t[i + 1] - self.t[i]
            for d in range(dims):
                a = (self.v[i][d] - self.v[i - 1][d]) / h0
                b = (self.v[i + 1][d] - self.v[i][d]) / h1
                if a * b > 0:
                    w0, w1 = 2 * h1 + h0, h1 + 2 * h0
                    self.m[i][d] = (w0 + w1) / (w0 / a + w1 / b)

    def at(self, t):
        if t <= self.t[0]:
            return self.v[0]
        if t >= self.t[-1]:
            return self.v[-1]
        i = bisect.bisect_right(self.t, t) - 1
        h = self.t[i + 1] - self.t[i]
        s = (t - self.t[i]) / h
        a, b, c, d = 2 * s ** 3 - 3 * s * s + 1, s ** 3 - 2 * s * s + s, 3 * s * s - 2 * s ** 3, s ** 3 - s * s
        return tuple(a * p + b * h * m + c * q + d * h * n
                     for p, m, q, n in zip(self.v[i], self.m[i], self.v[i + 1], self.m[i + 1]))


class Arc(Curve):
    """Directions from (time, azimuth, elevation) keys, so a swing keeps an even speed. Azimuth 0 is forward and grows to the right."""

    def __init__(self, keys):
        super().__init__([(t, (a, e)) for t, a, e in keys])

    def at(self, t):
        a, e = (math.radians(v) for v in super().at(t))
        return math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)


def keyed(base, length, keys, back=True, **own):
    """keys: [(time, {control: value})]. A control starts at base and returns to it at the end unless back is False.
    own: controls that follow a curve of their own."""
    tracks = {}
    for t, values in keys:
        for name, v in values.items():
            assert name in base, name
            tracks.setdefault(name, []).append((t, v if isinstance(v, (tuple, list)) else (v,)))
    curves = {}
    for name, ks in tracks.items():
        rest = base[name] if isinstance(base[name], (tuple, list)) else (base[name],)
        if ks[0][0] > 0:
            ks.insert(0, (0.0, rest))
        if back and ks[-1][0] < length:
            ks.append((length, rest))
        curves[name] = Curve(ks)
    curves.update(own)

    def pose(t):
        p = dict(base)
        for name, c in curves.items():
            v = c.at(t)
            p[name] = v if isinstance(base[name], (tuple, list)) else v[0]
        return p
    return pose


def sole(foot, pitch, bend):
    """Ankle height that puts the lowest of heel, ball and toe on the ground."""
    heel, ball, toe, knuckle, ankle = foot
    a, b = math.radians(pitch), math.radians(pitch + bend)
    joint = ankle * math.cos(a) - ball * math.sin(a) - knuckle * math.cos(a)
    under = joint + knuckle * math.cos(b)
    return max(heel * math.sin(a) + ankle * math.cos(a), under, under - (toe - ball) * math.sin(b))


class Gait:
    """One foot of a walk or run. The part on the ground moves back at exactly the stated speed."""

    def __init__(self, speed, period, duty, foot, lift, strike, push, flat=0.14, rise=0.55, centre=0.0, tuck=0.0):
        self.v, self.T, self.d = speed, period, duty
        self.foot = foot
        self.heel, self.ball, _toe, self.knuckle, self.ankle = foot
        self.lift, self.strike, self.push = lift, strike, push
        self.flat, self.rise, self.centre, self.tuck = flat, rise, centre, tuck

    def pitch(self, p):
        """Toe up is positive."""
        d = self.d
        if p < self.flat * d:
            return self.strike * (1 - ease(p / (self.flat * d)))
        if p < self.rise * d:
            return 0.0
        s = (p - self.rise * d) / (d - self.rise * d)
        return -self.push * s * s * (1.6 - 0.6 * s)

    def planted(self, p):
        """Ankle (forward, up) and foot pitch while the foot is down. heel and ball are measured from the ankle's plumb line."""
        th = self.pitch(p)
        ground = self.centre + self.v * self.T * (self.d / 2 - p)
        # Up on the heel first, then over the toe joint while the toes stay flat.
        pivot, up = (-self.heel, 0.0) if th > 0 else (self.ball, self.knuckle)
        r = math.radians(th)
        y, z = -pivot, self.ankle - up
        return ground + pivot + y * math.cos(r) - z * math.sin(r), up + y * math.sin(r) + z * math.cos(r), th

    def at(self, phase):
        """(forward, up, pitch, toe bend, planted)"""
        p = phase % 1.0
        d = self.d
        if p <= d:
            y, z, th = self.planted(p)
            return y, z, th, max(0.0, -th), True
        e = 1e-3
        a, a0, b, b1 = self.planted(d), self.planted(d - e), self.planted(0.0), self.planted(e)
        span = 1 - d
        s = (p - d) / span
        h = (2 * s ** 3 - 3 * s * s + 1, s ** 3 - 2 * s * s + s, 3 * s * s - 2 * s ** 3, s ** 3 - s * s)
        out = []
        for k in (0, 1, 2):
            va, vb = (a[k] - a0[k]) / e * span, (b1[k] - b[k]) / e * span
            if k == 0:
                vb *= 0.12
            if k == 2:
                va, vb = va * 0.35, 0.0
            out.append(h[0] * a[k] + h[1] * va + h[2] * b[k] + h[3] * vb)
        out[2] -= self.tuck * math.sin(math.pi * min(1, s * 1.35)) ** 2 if s < 0.74 else 0
        bend = self.push * (1 - ease(s * 2.6))
        # Height is measured from the sole, so the toes always clear the ground.
        clear = self.lift * math.sin(math.pi * s ** 0.85) ** 1.5
        return out[0], sole(self.foot, out[2], bend) + clear, out[2], bend, False


class Rig:
    """Bones as {name: (head, tail, parent, hinge axis)}, plus the solver that turns controls into a pose."""

    def __init__(self, bones):
        self.bones = bones
        self.rest, self.head = {}, {}
        for name, (head, tail, _parent, hinge) in bones.items():
            self.head[name] = Vector(head)
            self.rest[name] = frame(Vector(tail) - Vector(head), Vector(hinge))
        self.length = {n: (Vector(b[1]) - Vector(b[0])).length for n, b in bones.items()}
        self.stretch = {"leg": 0.0, "arm": 0.0}
        self.worst_wrist = 0.0
        self.along = 0.0

    def solve(self, c):
        """Controls to {bone: (armature-space rotation, head position)}."""
        pose, turn = {}, {}

        def place(name, delta=None, world=None, at=None):
            parent = self.bones[name][2]
            if at is None:
                at = pose[parent][1] + turn[parent] @ (self.head[name] - self.head[parent])
            if world is None:
                world = (turn[parent] if parent else Matrix.Identity(3)) @ (delta or Matrix.Identity(3)) @ self.rest[name]
            pose[name] = (world, at)
            turn[name] = world @ self.rest[name].transposed()

        place("hips", world=rot(*c["hips_turn"]) @ self.rest["hips"], at=self.head["hips"] + Vector(c["hips"]))
        place("spine", rot(*c["spine"]))
        place("chest", rot(*c["chest"]))
        look = rot(*c["look"])
        body = turn["chest"]
        place("neck", (body.transposed() @ self.between(body, look, 0.45)))
        place("head", world=look @ self.rest["head"])
        for s in "LR":
            self.leg(c, s, pose, turn, place)
        grip = Vector(c["staff"]).normalized()
        chest = turn["chest"]
        for s in "RL":
            self.arm(c, s, chest, grip, pose, turn, place)
        for name, b in self.bones.items():
            if name not in pose:
                extra = c.get("bend", {}).get(name)
                place(name, rot(*extra) if extra else None)
        return pose

    @staticmethod
    def between(a, b, t):
        return a.to_quaternion().slerp(b.to_quaternion(), t).to_matrix()

    def limb(self, start, goal, a, b, pole, kind="leg"):
        """Two-bone reach. Returns both directions and the elbow or knee."""
        d = goal - start
        far = (a + b) * 0.9995
        self.stretch[kind] = max(self.stretch[kind], d.length / (a + b))
        if d.length > far:
            d = d.normalized() * far
        n = d.length
        along = d / n
        side = pole - along * pole.dot(along)
        side.normalize()
        cos = max(-1.0, min(1.0, (a * a + n * n - b * b) / (2 * a * n)))
        joint = start + along * (a * cos) + side * (a * math.sqrt(1 - cos * cos))
        return joint, start + d

    def leg(self, c, s, pose, turn, place):
        up, low, foot, toe = f"upper_leg.{s}", f"lower_leg.{s}", f"foot.{s}", f"toe.{s}"
        x, y, z = c["foot." + s]
        pitch, yaw, bend = c["foot_turn." + s]
        world = rot(-pitch, c["foot_roll." + s], yaw)
        z = max(z, sole(self.foot, pitch, bend))
        start = pose["hips"][1] + turn["hips"] @ (self.head[up] - self.head["hips"])
        knee = c["knee." + s]
        pole = rot(0, 0, yaw * 0.6 + c["hips_turn"][2] * 0.4) @ Vector((knee, 1, 0))
        joint, end = self.limb(start, Vector((x, y, z)), self.length[up], self.length[low], pole)
        hinge = (joint - start).cross(pole)
        if (end - joint).length and (joint - start).cross(end - joint).length > 1e-5:
            hinge = (end - joint).cross(joint - start)
        place(up, world=frame(joint - start, hinge), at=start)
        place(low, world=frame(end - joint, hinge), at=joint)
        place(foot, world=world @ self.rest[foot], at=end)
        flat = world @ rot(-bend, 0, 0)
        place(toe, world=flat @ self.rest[toe])

    def arm(self, c, s, chest, grip, pose, turn, place):
        side = 1 if s == "R" else -1
        sh, up, low, hand = f"shoulder.{s}", f"upper_arm.{s}", f"lower_arm.{s}", f"hand.{s}"
        goal = Vector(c["hand." + s])
        local = c["hand_space." + s]
        if local:
            anchor = pose["chest"][1] + chest @ (goal - self.head["chest"])
            goal = goal.lerp(anchor, local)
        hold = c["hold." + s]
        if s == "L" and hold > 0:
            w = pose["weapon"]
            goal = goal.lerp(w[1] + (w[0] @ Vector((0, 1, 0))) * c["reach"], ease(hold))
        # The collarbone follows a high or far hand.
        start = pose["chest"][1] + chest @ (self.head[up] - self.head["chest"])
        d = chest.transposed() @ (goal - start)
        d /= self.length[up] + self.length[low]
        lift = 22 * ease((d.z + 0.35) / 1.3)
        fwd = 24 * max(-0.5, min(1, d.y)) * ease(d.length)
        cross = 14 * max(0.0, -side * d.x)
        place(sh, rot(0, -side * lift, side * (fwd + cross)) @ rot(*c["shrug." + s]))
        start = pose[sh][1] + turn[sh] @ (self.head[up] - self.head[sh])
        pole = chest @ Vector(c["elbow." + s])
        # The hand turns about its own grip, so aim the wrist, not the palm.
        palm = self.palm[s]
        if s == "R":
            level = math.sqrt(max(0.0, 1 - grip.z * grip.z))
            under = min(goal.z + grip.z * (t + c["slide"]) - level * across - r for t, across, r in self.reach_down)
            goal = goal - UP * min(0.0, under)
        wrist = goal
        for _ in range(4):
            joint, end = self.limb(start, wrist, self.length[up], self.length[low], pole, "arm")
            fore = (end - joint).normalized()
            world = self.wrist(c, s, fore, joint - start, grip, hold)
            wrist = goal - world @ palm
        hinge = (joint - start).cross(end - joint)
        if hinge.length < 1e-5:
            hinge = pole.cross(joint - start)
        place(up, world=frame(joint - start, hinge), at=start)
        plain = frame(end - joint, hinge)
        # Half of the wrist's roll happens along the forearm.
        x = world.col[0] - fore * world.col[0].dot(fore)
        if x.length > 1e-4:
            a = plain.transposed() @ x.normalized()
            roll = math.atan2(-a.z, a.x)
            plain = plain @ Matrix.Rotation(max(-1.5, min(1.5, roll)) * 0.5, 3, "Y")
        place(low, world=plain, at=joint)
        self.worst_wrist = max(self.worst_wrist, math.degrees(fore.angle(world.col[1])))
        if hold > 0.5:
            self.along = max(self.along, abs(fore.dot(grip)))
        place(hand, world=world, at=end)
        curl = c["curl." + s]
        for name, k in (("fingers", 1.0), ("tips", 2.1), ("thumb", 0.0)):
            f = f"{name}.{s}"
            if f in self.bones:
                r = Matrix.Rotation(math.radians(side * curl * k), 3, self.curl_axis)
                if name == "thumb":
                    r = Matrix.Rotation(math.radians(curl * 0.35), 3, self.thumb_axis)
                place(f, world=turn[hand] @ self.hand_rest[s] @ r @ self.hand_rest[s].transposed() @ self.rest[f])
        if s == "R":
            shaft = frame(grip, world.col[0])
            at = pose[hand][1] + world @ palm + grip * c["slide"]
            # Put down: (how far, where its grip lies, which way it points).
            put, *rest = c.get("laid", (0,))
            if put > 0:
                shaft = self.between(shaft, frame(Vector(rest[3:]), Vector((0, 0, 1))), ease(put))
                at = at.lerp(Vector(rest[:3]), ease(put))
            place("weapon", world=shaft, at=at)

    # Hand axes at rest: y to the knuckles, z to the thumb, x to the character's right.
    curl_axis = "Z"
    thumb_axis = "Y"

    def prepare(self, grips, foot, weapon):
        """grips: hand.L and hand.R points where a shaft passes through the fist, at rest.
        foot: heel, toe joint and toe tip measured along the foot from the ankle, then the heights of the toe joint and the ankle. weapon: (along, across, radius) of the points that may touch the ground."""
        self.foot, self.reach_down = foot, weapon
        self.palm = {s: self.rest[f"hand.{s}"].transposed() @ (Vector(grips[s]) - self.head[f"hand.{s}"]) for s in "LR"}
        self.hand_rest = {s: self.rest[f"hand.{s}"] for s in "LR"}

    def wrist(self, c, s, fore, upper, grip, hold):
        side = 1 if s == "R" else -1
        flex, sway, roll = c["wrist." + s]
        # Free hand: carry on from the forearm, thumb forward or up.
        thumb = Vector((0.0, 0.75, 0.65)) if abs(fore.dot(Vector((0.0, 0.75, 0.65)).normalized())) < 0.93 else Vector((-side, 0, 0.3))
        thumb = thumb - fore * thumb.dot(fore)
        free = Matrix((fore.cross(thumb.normalized()), fore, thumb.normalized())).transposed()
        free = free @ Matrix.Rotation(math.radians(roll), 3, "Y") @ Matrix.Rotation(math.radians(sway), 3, "X") @ Matrix.Rotation(math.radians(side * flex), 3, "Z")
        if hold <= 0:
            return free
        # Fist on a shaft: the shaft may lie up to 38 degrees across the palm before the wrist has to bend.
        z = grip
        off = math.degrees(math.asin(max(-1, min(1, fore.dot(z)))))
        give = max(-38.0, min(38.0, off))
        axis = fore.cross(z)
        if axis.length < 1e-3:
            axis = Vector((1, 0, 0))
        axis.normalize()
        y = z.cross(axis)
        y.normalize()
        if y.dot(fore) < 0:
            y = -y
        held = Matrix((y.cross(z), y, z)).transposed()
        held = Matrix.Rotation(math.radians(give), 3, axis) @ held
        return held if hold >= 1 else self.between(free, held, ease(hold))


def same(a, b):
    return all((a[k][1] - b[k][1]).length < 1e-3 for k in ("hips", "head", "foot.L", "foot.R"))


class Cloth:
    """Weighted points on two-part chains that hang from a bone and stay outside the legs."""

    def __init__(self, rig, chains, spring=60.0, damping=5.0, wind=0.6, limbs=(), floor=0.03, gravity=9.8, bend=0.3, sheet=False, hung=None):
        self.rig, self.chains, self.limbs = rig, chains, limbs
        self.bend, self.sheet = bend, sheet
        # The bone the chains hang from here, when their parent in the file is another one.
        self.hung = hung
        self.homes = []
        self.spring, self.damping, self.wind, self.floor, self.gravity = spring, damping, wind, floor, gravity

    def push(self, p, pose, out):
        """Moves p outwards, never through, until it clears the legs."""
        for bone, length, r0, r1 in self.limbs:
            w, a = pose[bone]
            axis = w.col[1]
            t = max(0.0, min(1.0, (p - a).dot(axis) / length))
            r = mix(r0, r1, t)
            d = p - a - axis * (length * t)
            n = out - axis * out.dot(axis)
            if n.length < 0.2:
                continue
            n.normalize()
            along = d.dot(n)
            across = (d - n * along).length
            if across < r:
                need = math.sqrt(r * r - across * across)
                if along < need:
                    p = p + n * (need - along)
        return p

    def run(self, poses, loop, speed):
        """Fills in the chain bones for every frame of poses."""
        n = len(poses)
        rig = self.rig
        order = ([0] * 60 + list(range(n))) if not loop else [i % (n - 1) for i in range((n - 1) * max(3, math.ceil(4 / ((n - 1) / FPS))))] + [n - 1]
        points = [(c, j) for c, chain in enumerate(self.chains) for j in range(len(chain))]
        tails = {(c, j): Vector(rig.bones[self.chains[c][j]][1]) for c, j in points}
        links = [((c, j), (c + 1, j), (tails[c, j] - tails[c + 1, j]).length)
                 for c in range(len(self.chains) - 1) for j in range(len(self.chains[c]))] if self.sheet else []
        pos, vel, last = {}, {}, None
        found = {chain[0]: [] for chain in self.chains}
        steps = 4
        dt = 1 / FPS / steps

        def frame_of(pose):
            tops, wants, outs = [], {}, []
            for c, chain in enumerate(self.chains):
                parent = self.hung or rig.bones[chain[0]][2]
                pw, pa = pose[parent]
                turn = pw @ rig.rest[parent].transposed()
                tops.append(pa + turn @ (rig.head[chain[0]] - rig.head[parent]))
                for j in range(len(chain)):
                    wants[c, j] = pa + turn @ (tails[c, j] - rig.head[parent])
                flat = Vector((rig.head[chain[0]].x, rig.head[chain[0]].y, 0))
                outs.append((turn @ flat).normalized())
            return tops, wants, outs

        for step, i in enumerate(order):
            pose = poses[i]
            now = frame_of(pose)
            if last is None:
                last = now
                pos = {k: v.copy() for k, v in now[1].items()}
                vel = {k: Vector() for k in points}
            tops1, wants1, outs = now
            for k in range(steps):
                f = (k + 1) / steps
                tops = [a.lerp(b, f) for a, b in zip(last[0], tops1)]
                old = {q: pos[q].copy() for q in points}
                free = {}
                for q in points:
                    goal = last[1][q].lerp(wants1[q], f)
                    air = Vector((0, -speed, 0)) - vel[q]
                    acc = (goal - pos[q]) * self.spring + air * self.wind - vel[q] * self.damping - UP * (self.gravity * 0.25)
                    free[q] = (vel[q] + acc * dt)
                    pos[q] = pos[q] + free[q] * dt
                for _ in range(3):
                    for one, two, rest in links:
                        d = pos[two] - pos[one]
                        far = d.length
                        if far > rest * 1.12:
                            shift = d * (0.5 * (1 - rest * 1.12 / far))
                            pos[one] += shift
                            pos[two] -= shift
                    for c, j in points:
                        above = tops[c] if j == 0 else pos[c, j - 1]
                        length = rig.length[self.chains[c][j]]
                        p = above + (pos[c, j] - above).normalized() * length
                        if self.limbs:
                            p = self.push(p, pose, outs[c])
                            middle = above.lerp(p, 0.6)
                            p = p + (self.push(middle, pose, outs[c]) - middle)
                        if p.z < self.floor:
                            p.z = self.floor
                        d = (p - above).normalized()
                        # Cloth lifts, but it never stands straight out.
                        rest = (last[1][c, j].lerp(wants1[c, j], f) - (tops[c] if j == 0 else last[1][c, j - 1].lerp(wants1[c, j - 1], f))).normalized()
                        cos = d.dot(rest)
                        if cos < self.bend:
                            side = (d - rest * cos).normalized()
                            d = rest * self.bend + side * math.sqrt(1 - self.bend ** 2)
                        pos[c, j] = above + d * length
                for q in points:
                    v = (pos[q] - old[q]) / dt
                    v = v.lerp(free[q], 0.6) if v.length > free[q].length else v
                    vel[q] = v.normalized() * 6 if v.length > 6 else v
            last = now
            if step >= len(order) - n:
                for c, chain in enumerate(self.chains):
                    found[chain[0]].append([pos[c, j].copy() for j in range(len(chain))])
        # A one-shot hands over to a loop, so its cloth settles into that loop's first frame.
        if loop:
            self.homes.append((poses[0], {k: [p.copy() for p in v[0]] for k, v in found.items()}))
        home = None if loop else next((h for p, h in self.homes if same(p, poses[-1])), None)
        for chain in self.chains:
            track = found[chain[0]]
            for _ in range(2):
                m = n - 1
                at = (lambda i: i % m) if loop else (lambda i: min(max(i, 0), m))
                track = [[(track[at(i - 2)][j] + track[at(i + 2)][j]) * 0.0625 + (track[at(i - 1)][j] + track[at(i + 1)][j]) * 0.25 + track[at(i)][j] * 0.375
                          for j in range(len(chain))] for i in range(n)]
            if loop:
                # Close what little is left between the last frame and the first.
                gap = [track[-1][j] - track[0][j] for j in range(len(chain))]
                for i, pts in enumerate(track):
                    for j in range(len(chain)):
                        pts[j] -= gap[j] * (i / (n - 1))
            if home:
                for i in range(max(0, n - 13), n):
                    k = ease((i - n + 13) / 12)
                    track[i] = [p.lerp(q, k) for p, q in zip(track[i], home[chain[0]])]
            for i, pose in enumerate(poses):
                parent = self.hung or rig.bones[chain[0]][2]
                pw, pa = pose[parent]
                turn = pw @ rig.rest[parent].transposed()
                at = pa + turn @ (rig.head[chain[0]] - rig.head[parent])
                for j, bone in enumerate(chain):
                    y = track[i][j] - at
                    world = frame(y, turn @ rig.rest[bone].col[0])
                    pose[bone] = (world, at)
                    at = at + world.col[1] * rig.length[bone]


def quats(rig, poses, moving):
    """Armature-space poses to per-bone local rotations, and offsets for the moving bones."""
    out = {name: ([], []) for name in rig.bones}
    for pose in poses:
        for name, (_h, _t, parent, _x) in rig.bones.items():
            world, at = pose[name]
            if parent:
                pw, pa = pose[parent]
                base = pw @ rig.rest[parent].transposed() @ rig.rest[name]
                home = pa + pw @ rig.rest[parent].transposed() @ (rig.head[name] - rig.head[parent])
            else:
                base, home = rig.rest[name], rig.head[name]
            q = (base.transposed() @ world).to_quaternion()
            qs, offs = out[name]
            if qs and qs[-1].dot(q) < 0:
                q = Quaternion((-q.w, -q.x, -q.y, -q.z))
            qs.append(q)
            off = base.transposed() @ (at - home)
            if name not in moving:
                assert off.length < 2e-3, (name, off.length)
            offs.append(off)
    return out


def wave(t, length, cycles=1, at=0.0):
    return math.cos(math.tau * (cycles * t / length - at))


def sample(pose, length):
    return [pose(i / FPS) for i in range(round(length * FPS) + 1)]


def play(rig, timeline, cloths):
    """{clip: (pose at a time, seconds, loops, speed the feet are made for)} to {clip: (frames, loops)}."""
    out = {}
    # Loops first: their cloth is where the one-shots end.
    for name, (pose, length, loop, speed) in sorted(timeline.items(), key=lambda kv: not kv[1][2]):
        rig.stretch, rig.worst_wrist, rig.along = {"leg": 0, "arm": 0}, 0, 0
        frames = [rig.solve(c) for c in sample(pose, length)]
        print(f"{name:9} leg {rig.stretch['leg']:.3f}  arm {rig.stretch['arm']:.3f}  wrist {rig.worst_wrist:.0f}  along {rig.along:.2f}", flush=True)
        if loop:
            frames[-1] = {k: (w.copy(), v.copy()) for k, (w, v) in frames[0].items()}
        for cloth in cloths:
            cloth.run(frames, loop, speed)
        out[name] = (frames, loop)
    return {name: out[name] for name in timeline}
