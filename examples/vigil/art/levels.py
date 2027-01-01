# /// script
# requires-python = ">=3.10"
# ///
"""Lay out the Cistern and the Crown, and the additions to the Ruin that came with them.

    python3 examples/vigil/art/levels.py

This made the first version of both level files. The files are what the game reads and
what gets edited from here on, so running it again drops every later edit to them. It
leaves the Ruin alone once its additions are there.

Save the result once from the game (K in a window) to get the engine's own number format.
"""
import json
import math
import pathlib
import random

OUT = pathlib.Path(__file__).parent.parent / "assets/levels/vigil"


def num(x):
    return str(round(x, 4)).rstrip("0").rstrip(".").replace("-", "m").replace(".", "_")


class Level:
    def __init__(self, id, name, materials):
        self.id, self.name, self.materials = id, name, materials
        self.settings, self.meshes, self.areas, self.objects = [], {}, [], []
        self.rng = random.Random(id)

    def put(self, key, value):
        self.settings.append({"key": key, "value": float(value)})

    def mesh(self, id, **spec):
        self.meshes.setdefault(id, {"id": id, **spec})
        return id

    def add(self, id, at=(0, 0, 0), **more):
        assert all(o["id"] != id for o in self.objects), id
        o = {"id": id}
        for k in ("role", "parent", "target"):
            value = more.pop(k, "")
            if value:
                o[k] = value
        o["position"] = vec(at)
        for k in ("rotation", "scale", "mesh", "material", "body"):
            if more.get(k) is not None:
                o[k] = more.pop(k)
        assert not [k for k in more if more[k] is not None], more
        self.objects.append(o)
        return o

    def boxmesh(self, size, bevel=0.0):
        id = "box-" + "-".join(num(s) for s in size) + (f"-b{num(bevel)}" if bevel else "")
        more = {"bevel": bevel} if bevel else {}
        return self.mesh(id, primitive="box", size=vec(size), **more)

    def box(self, id, x, y, z, material="stone", bevel=0.05, solid=True, yaw=0.0, body=None, **more):
        """A box from its ranges on the three axes."""
        size = [round(b - a, 4) for a, b in (x, y, z)]
        assert min(size) > 0, id
        at = [round((a + b) / 2, 4) for a, b in (x, y, z)]
        if solid:
            body = {**(body or {}), "half": vec([s / 2 for s in size])}
            order = ["shape", "motion", "half", "radius", "half_length", "offset", "sensor", "layer", "mask"]
            body = {k: body[k] for k in order if k in body}
        return self.add(id, at, mesh=self.boxmesh(size, bevel), material=material, body=body, rotation=turn(yaw) if yaw else None, **more)

    def drum(self, id, at, radius, height, material="stone", bevel=0.04, solid=False, **more):
        mesh = self.mesh(f"drum-{num(radius)}-{num(height)}-b{num(bevel)}", primitive="cylinder", bevel=bevel, radius=radius, height=height)
        body = None
        if solid:
            body = {"shape": "capsule", "radius": radius, "half_length": round(height / 2, 4), "offset": vec((0, -radius, 0))}
        return self.add(id, at, mesh=mesh, material=material, body=body, **more)

    def ball(self, id, at, radius, material, scale=None, **more):
        mesh = self.mesh(f"ball-{num(radius)}", primitive="sphere", radius=radius)
        return self.add(id, at, mesh=mesh, material=material, scale=vec(scale) if scale else None, **more)

    def zone(self, id, x, y, z, role, yaw=0.0, **more):
        half = [round((b - a) / 2, 4) for a, b in (x, y, z)]
        at = [round((a + b) / 2, 4) for a, b in (x, y, z)]
        return self.add(id, at, role=role, rotation=turn(yaw) if yaw else None, body={"half": vec(half), "sensor": True}, **more)

    def steps(self, id, x, z, low, high, count, along, base, material="paving"):
        """Steps that rise along an axis, in the direction of its range."""
        rise = (high - low) / count
        a, b = x if along == "x" else z
        for i in range(count):
            p, q = a + (b - a) * i / count, a + (b - a) * (i + 1) / count
            span = (min(p, q), max(p, q))
            self.box(f"{id}-{i + 1}", span if along == "x" else x, (base, low + rise * (i + 1)), z if along == "x" else span,
                     material if i % 2 == 0 else "stone", 0.03)

    def lamp(self, id, at, out, kind="lamp"):
        """A flame in a bowl on a bracket. Out points away from the wall."""
        x, y, z = at
        dx, dz = out
        arm = [0.38 if dx else 0.05, 0.05, 0.38 if dz else 0.05]
        self.add(f"{id}-arm", (x + 0.14 * dx, y - 0.24, z + 0.14 * dz), mesh=self.boxmesh(arm, 0.015), material="iron")
        b = (x + 0.29 * dx, y - 0.16, z + 0.29 * dz)
        self.drum(f"{id}-bowl", b, 0.13, 0.12, "iron", 0.05)
        self.ball(f"{id}-flame", (b[0], y, b[2]), 0.09, "flame", (0.62, 1.5, 0.62), role="flame")
        self.add(f"{id}-light", (x + 0.5 * dx, y + 0.08, z + 0.5 * dz), role=f"light-{kind}")
        self.add(f"{id}-sound", (b[0], y, b[2]), role="sound-flame")

    def lantern(self, id, at, half, post, yaw=0.0):
        """A checkpoint and its lantern. At is the middle of its floor."""
        x, y, z = at
        self.zone(id, (x - half[0], x + half[0]), (y, y + 2), (z - half[1], z + half[1]), "checkpoint", yaw)
        px, pz = post
        self.box(f"{id}-post", (px - 0.09, px + 0.09), (y, y + 1.25), (pz - 0.09, pz + 0.09), "iron", 0.02)
        self.add(f"{id}-cap", (px, y + 1.72, pz), mesh=self.boxmesh((0.4, 0.08, 0.4), 0.03), material="iron")
        self.add(f"{id}-base", (px, y + 1.28, pz), mesh=self.boxmesh((0.36, 0.06, 0.36), 0.02), material="iron")
        self.add(f"{id}-lamp", (px, y + 1.5, pz), role="lamp", target=id, mesh=self.boxmesh((0.24, 0.36, 0.24), 0.06), material="glass")

    def glow(self, id, at, count=4):
        """Glowing caps in a corner."""
        x, y, z = at
        for i in range(count):
            dx, dz, tall = self.rng.uniform(-0.28, 0.28), self.rng.uniform(-0.28, 0.28), self.rng.uniform(0.1, 0.3)
            r = self.rng.choice((0.07, 0.09, 0.11))
            self.drum(f"{id}-stem-{i + 1}", (x + dx, y + tall / 2, z + dz), 0.022, 0.3, "stem", 0.005, scale=vec((1, tall / 0.3, 1)))
            self.ball(f"{id}-cap-{i + 1}", (x + dx, y + tall, z + dz), r, "glow", (1, 0.5, 1))
        self.add(f"{id}-light", (x, y + 0.45, z), role="light-glow")

    def column(self, id, x, z, low, high, radius=0.5, foot=0.72):
        self.drum(id, (x, (low + high) / 2, z), radius, round(high - low, 4), "stone", 0.04, True)
        self.box(f"{id}-foot", (x - foot, x + foot), (low, low + 0.45), (z - foot, z + foot), "stone", 0.06)
        self.add(f"{id}-head", (x, high - 0.2, z), mesh=self.boxmesh((1.35, 0.4, 1.35), 0.08), material="stone")

    def lever(self, at, target, yaw=0.0):
        self.add("lever", at, role="lever", target=target, rotation=turn(yaw) if yaw else None, mesh=self.boxmesh((0.64, 0.8, 0.4), 0.05),
                 material="stone", body={"half": vec((0.32, 0.4, 0.2))})
        self.add("lever-handle", (0, 0.43, 0.1), role="handle", parent="lever")
        self.add("lever-rod", (0, 0, 0.25), parent="lever-handle", mesh=self.boxmesh((0.07, 0.07, 0.5), 0.02), material="iron")
        self.add("lever-bar", (0, 0, 0.53), parent="lever-handle", mesh=self.boxmesh((0.3, 0.06, 0.06), 0.028), material="signal")
        self.add("lever-pointer", (0, 0.4, -0.1), role="arm", parent="lever")
        self.add("lever-needle", (0, 0.3, 0), parent="lever-pointer", mesh=self.boxmesh((0.06, 0.6, 0.06), 0.015), material="iron")
        self.ball("lever-tip", (0, 0.62, 0), 0.09, "signal", parent="lever-pointer")

    def straps(self, id, width, height, deep=0.44):
        """Iron bands and ribs on a gate."""
        for i, y in enumerate((-0.37, 0, 0.37)):
            self.add(f"{id}-band-{i + 1}", (0, y * height, 0), parent=id, mesh=self.boxmesh((width, 0.16, deep), 0.02), material="iron")
        for i, x in enumerate((-0.25, 0.25)):
            self.add(f"{id}-rib-{i + 1}", (x * width, 0, 0), parent=id, mesh=self.boxmesh((0.1, height - 0.1, deep - 0.04), 0.02), material="iron")

    def bowl(self, id, at, target=""):
        """A dead fire: an iron bowl, and the flame that is hidden until it burns."""
        x, y, z = at
        self.drum(f"{id}-dish", (x, y - 0.26, z), 0.36, 0.22, "iron", 0.08)
        self.add(f"{id}-rim", (x, y - 0.16, z), mesh=self.mesh("ring-0_36-0_035", primitive="torus", radius=0.36, minor=0.035), material="iron")
        self.ball(id, at, 0.15, "flame", (0.8, 1.7, 0.8), role="bowl", target=target)

    def tower(self, i, x, y, z, wide, low):
        """A beacon on a height far off: a shaft, four posts under a ring, and its fire."""
        if not any(m["id"] == "blaze" for m in self.materials):
            self.materials.append({"id": "blaze", "color": "#ff6a1e", "emission": 9.0})
        self.box(f"far-tower-{i}", (x - wide, x + wide), (low, y - 1.0 * wide), (z - wide, z + wide), "dark", 0, False)
        for k, (a, b) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            px, pz, r = x + a * wide * 0.85, z + b * wide * 0.85, wide * 0.13
            self.box(f"far-tower-{i}-post-{k + 1}", (px - r, px + r), (y - wide, y + 1.3 * wide), (pz - r, pz + r), "dark", 0, False)
        for k, b in enumerate((-1, 1)):
            r = wide * 0.16
            self.box(f"far-tower-{i}-beam-{k + 1}", (x - wide, x + wide), (y + 1.3 * wide, y + 1.55 * wide), (z + b * wide * 0.85 - r, z + b * wide * 0.85 + r), "dark", 0, False)
        size = 0.62 * wide if wide > 2 else 0.95
        self.ball(f"far-fire-{i}", (x, y, z), round(size, 3), "blaze", (1, 1.6, 1), role="far-fire")

    def backs(self, id, x, z, spring, width, rise, pieces=6):
        """What the camera meets behind a vault."""
        r = (width * width / 4 + rise * rise) / (2 * rise)
        half = math.asin(width / 2 / r)
        for i in range(pieces):
            a, b = -half + 2 * half * i / pieces, -half + 2 * half * (i + 1) / pieces
            p, q = (r * math.sin(a), r * math.cos(a)), (r * math.sin(b), r * math.cos(b))
            mid, way = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2), math.atan2(q[1] - p[1], q[0] - p[0])
            up = (-math.sin(way) * 0.15, math.cos(way) * 0.15)
            self.add(f"{id}-{i + 1}", (x + mid[0] + up[0], spring + rise - r + mid[1] + up[1], (z[0] + z[1]) / 2),
                     rotation={"x": 0.0, "y": 0.0, "z": math.sin(way / 2), "w": math.cos(way / 2)},
                     body={"half": vec((math.dist(p, q) / 2, 0.15, (z[1] - z[0]) / 2)), "layer": 2})

    def write(self, file):
        doc = {"version": 2, "id": self.id, "name": self.name, "settings": self.settings, "meshes": list(self.meshes.values()),
               "materials": self.materials, "prefabs": [], "areas": self.areas, "objects": self.objects}
        (OUT / file).write_text(json.dumps(doc, indent=1) + "\n")


def vec(v):
    return {k: float(round(c, 5)) for k, c in zip("xyz", v)}


def turn(yaw):
    return {"x": 0.0, "y": math.sin(yaw / 2), "z": 0.0, "w": math.cos(yaw / 2)}


def common(level, speed=5.0):
    for key, value in (("speed", speed), ("jump_height", 1.2), ("guard_speed", 3.4), ("player_health", 100)):
        level.put(key, value)


def kinds(level, **powers):
    for kind, color, power, reach, shadow, flicker in (
            ("key", (1.0, 0.54, 0.23), 11, 9.5, 1, 0.1), ("lamp", (1.0, 0.54, 0.23), 7.5, 8, 0, 0.1),
            ("glow", (0.13, 0.72, 0.52), 1.2, 4.6, 0, 0), ("day", (0.86, 0.93, 1.0), 9, 9, 1, 0)):
        power, reach = powers.get(kind, (power, reach))
        for name, value in zip(("red", "green", "blue"), color):
            level.put(f"{kind}.{name}", value)
        for name, value in (("power", power), ("range", reach), ("shadow", shadow), ("flicker", flicker)):
            level.put(f"{kind}.{name}", value)
    for name, volume, reach in (("flame", 0.16, 5), ("drip", 0.34, 14), ("hum", 0.12, 4), ("draught", 0.2, 9)):
        level.put(f"{name}.volume", volume)
        level.put(f"{name}.reach", reach)


def air(level, id, fog, bloom, wind, room, staff, motes):
    for name, value in (("fog", fog), ("bloom", bloom), ("wind", wind), ("room", room), ("staff", staff), ("motes", motes)):
        level.put(f"{id}.{name}", value)


def cistern(materials):
    """A flooded hall under the hill. Dry ways at 0, its floor at -3.6, a gallery at 3.

    North is -z. West: a stair, a way along the wall and a bridge, with lamps and guards.
    East: stones in dark water. Both lead to the lever. With the water gone, drowned stairs
    lead down to the floor and into the shrine under the island, and from there up again to
    the door in the north."""
    l = Level("cistern", "The Cistern", [{**m, "color": "#5a6a64", "metallic": 0.8, "roughness": 0.09, "normal_texture": "textures/wet_normal.png", "normal_scale": 0.22} if m["id"] == "water" else m for m in materials if m["id"] not in ("turf", "blaze")])
    low, spring, rise = -3.6, 6.6, 2.2
    common(l)
    l.put("guard_health", 110)
    l.put("dark.sight", 4.2)
    for name, value in (("sun.red", 0), ("sun.green", 0), ("sun.blue", 0), ("sun.shadows", 20), ("sky.ambient", 0.25), ("sky.exposure", 1.0),
                        ("horizon.red", 0.030), ("horizon.green", 0.034), ("horizon.blue", 0.032), ("zenith.red", 0.012), ("zenith.green", 0.013), ("zenith.blue", 0.013)):
        l.put(name, value)
    kinds(l, key=(15, 11), lamp=(10, 9), glow=(1.5, 5.5))
    air(l, "hall", 0.010, 0.09, 0.03, 0.6, 3.6, 46)
    air(l, "shrine", 0.006, 0.10, 0.02, 0.4, 2.4, 20)
    l.put("water.low", -3.35)
    l.put("great-door.lift", 3.3)
    l.put("grate.lift", -2.1)
    l.put("bowl-shrine.reach", 7)
    l.areas = [
        {"id": "hall", "center": vec((0, 2.6, -24)), "half": vec((12.2, 6.3, 25.2)), "fade": vec((0.3, 0.3, 0.3)),
         "horizon": "#262d2a", "zenith": "#131413", "ground": "#1a1e1c", "light": 2.1},
        {"id": "shrine", "center": vec((0, -1.9, -30.3)), "half": vec((2.2, 1.6, 2.9)), "fade": vec((0.2, 0.2, 0.8)),
         "horizon": "#5a3a22", "zenith": "#241811", "ground": "#3c2a1b", "light": 0.6}]
    l.add("spawn", (0, 3.9, -1.3), role="spawn")

    # The shell. Each wall is in pieces, so that only those in the picture are drawn.
    l.box("basin", (-12, 12), (low - 0.4, low), (-40, -4), "wet", 0)
    for i in range(6):
        z = (1.0 - 7.8 * (i + 1), 1.0 - 7.8 * i)
        l.box(f"west-wall-{i + 1}", (-12.8, -12), (low, 9.0), z, bevel=0)
        l.box(f"east-wall-{i + 1}", (12, 12.8), (low, 9.0), z, bevel=0)
    l.box("south-wall-1", (-12, -1.5), (3, 9.0), (1, 1.8), bevel=0)
    l.box("south-wall-2", (1.5, 12), (3, 9.0), (1, 1.8), bevel=0)
    l.box("south-wall-3", (-1.5, 1.5), (5.6, 9.0), (1, 1.8), bevel=0)
    l.box("north-wall-1", (-12, -6), (low, 9.0), (-45.8, -45), bevel=0)
    l.box("north-wall-2", (-6, -1.5), (low, 9.0), (-45.8, -45), bevel=0)
    l.box("north-wall-3", (1.5, 6), (low, 9.0), (-45.8, -45), bevel=0)
    l.box("north-wall-4", (6, 12), (low, 9.0), (-45.8, -45), bevel=0)
    l.box("north-wall-5", (-1.5, 1.5), (3.4, 9.0), (-45.8, -45), bevel=0)
    for k, x in enumerate((-8, 0, 8)):
        for i in range(4):
            z = (-45 + 11.5 * i, -45 + 11.5 * (i + 1))
            l.add(f"vault-{k + 1}-{i + 1}", (x, spring, sum(z) / 2), role="vault", scale=vec((8, rise, 11.5)))
        for i in range(7):
            l.add(f"rib-{k + 1}-{i + 1}", (x, spring, -2 - 6 * i), role="rib", scale=vec((7.3, rise - 0.3, 0.5)))
        l.backs(f"vault-back-{k + 1}", x, (-45, 1), spring, 8, rise)
    for s, x in (("west", -4), ("east", 4)):
        for i in range(4):
            l.box(f"beam-{s}-{i + 1}", (x - 0.45, x + 0.45), (6.2, 6.8), (-45 + 11.5 * i, -45 + 11.5 * (i + 1)), bevel=0.03, body={"layer": 2})
        l.column(f"pillar-{s}-0", x, -3.5, 3, 6.2, 0.42, 0.52)
        for i in range(6):
            l.column(f"pillar-{s}-{i + 1}", x, -8 - 6 * i, low, 6.2)

    # The gallery, where the player comes in, and the way back up behind a grille.
    l.box("gallery", (-12, 12), (low, 3), (-4, 1), "paving", 0)
    l.box("entry-floor", (-1.5, 1.5), (2.6, 3), (1, 4), "paving", 0)
    l.box("entry-west", (-1.9, -1.5), (2.6, 6), (1.8, 4), bevel=0.03)
    l.box("entry-east", (1.5, 1.9), (2.6, 6), (1.8, 4), bevel=0.03)
    l.box("entry-roof", (-1.9, 1.9), (5.6, 6), (1.8, 4), bevel=0.03)
    l.box("entry-back", (-1.5, 1.5), (3, 5.6), (4, 4.4), "dark", 0.03)
    l.steps("entry-step", (-1.5, 1.5), (2.4, 4), 3, 4.2, 4, "z", 2.6)
    l.box("parapet-1", (-9.3, -4.6), (3, 3.85), (-4, -3.7), bevel=0.04)
    l.box("parapet-2", (-3.4, 3.4), (3, 3.85), (-4, -3.7), bevel=0.04)
    l.box("parapet-3", (4.6, 8.5), (3, 3.85), (-4, -3.7), bevel=0.04)
    l.box("parapet-4", (10.6, 12), (3, 3.85), (-4, -3.7), bevel=0.04)
    l.box("rubble-gallery", (10.7, 11.9), (3, 3.6), (-1.6, -0.4), "dark", 0.12)
    l.lantern("lantern-gallery", (0, 3, -1.6), (1.8, 1.1), (2.3, 0.55))

    # West: lamps, a stair, a way along the wall, and the bridge.
    l.steps("west-stair", (-12, -9.4), (-9, -4), 0, 3, 10, "z", low)
    l.box("west-way-1", (-12, -9.4), (low, 0), (-22, -9), "paving", 0)
    l.box("west-way-2", (-12, -9.4), (low, 0), (-40, -22), "paving", 0)
    l.box("bridge", (-9.4, 9.4), (-0.5, 0), (-18.4, -16), "paving", 0)
    for i, x in enumerate((-6.4, 0, 6.4)):
        l.box(f"bridge-pier-{i + 1}", (x - 0.5, x + 0.5), (low, -0.5), (-18.1, -16.3), bevel=0.04)
    l.box("bridge-kerb-1", (-9.4, -2.2), (0, 0.24), (-18.4, -18.16), bevel=0.03)
    l.box("bridge-kerb-2", (2.0, 9.4), (0, 0.24), (-16.24, -16.0), bevel=0.03)
    l.box("bridge-stall", (-1.1, 0.5), (0, 1.15), (-18.3, -17.9), bevel=0.05)

    # East: stones to jump, in the dark. Then the lever.
    for i, (x, top, z) in enumerate(((9.5, 1.7, -6.4), (9.6, 0.85, -9.3), (8.2, 0.1, -12.0), (10.1, 0.1, -14.6))):
        l.box(f"stone-{i + 1}", (x - 0.85, x + 0.85), (low, top), (z - 0.85, z + 0.85), "paving" if i % 2 else "stone", 0.06)
    l.box("east-way", (9.4, 12), (low, 0), (-30, -16), "paving", 0)
    l.box("east-way-broken", (10.2, 11.7), (low, -0.25), (-31.2, -30), "dark", 0.12)
    l.lantern("lantern-sluice", (10.8, 0, -19.4), (1.1, 1.0), (11.7, -18.5))
    l.lever((11.45, 0.6, -22.4), "water", -math.pi / 2)
    l.box("sluice-frame-1", (11.6, 12), (0, 3.2), (-24.2, -23.7), bevel=0.05)
    l.box("sluice-frame-2", (11.6, 12), (0, 3.2), (-21.1, -20.6), bevel=0.05)
    l.add("sluice-wheel", (11.86, 1.9, -22.4), mesh=l.mesh("ring-0_62-0_06", primitive="torus", radius=0.62, minor=0.06), material="iron",
          rotation={"x": 0.0, "y": 0.0, "z": math.sin(math.pi / 4), "w": math.cos(math.pi / 4)})
    l.box("sluice-spoke-1", (11.8, 11.92), (1.3, 2.5), (-22.44, -22.36), "iron", 0.02, False)
    l.box("sluice-spoke-2", (11.8, 11.92), (1.86, 1.94), (-23.0, -21.8), "iron", 0.02, False)
    # The drowned stairs, which the water covers at first.
    l.steps("drowned", (5.2, 9.4), (-29.9, -27.7), low, 0, 12, "x", low - 0.2)

    # The island and the shrine under it. Its roof is the floor above.
    l.box("island", (-2.6, 2.6), (-0.4, 0), (-33.5, -27), "paving", 0)
    l.box("spur", (-9.4, -2.6), (-0.5, 0), (-30.6, -28.4), "paving", 0)
    l.box("spur-pier", (-6.5, -5.5), (low, -0.5), (-30.3, -28.7), bevel=0.04)
    l.box("shrine-floor", (-2.2, 2.2), (low, -3.3), (-33.5, -27.4), "paving", 0)
    l.box("shrine-west", (-2.6, -2.2), (low, -0.4), (-33.5, -27), bevel=0)
    l.box("shrine-east", (2.2, 2.6), (low, -0.4), (-33.5, -27), bevel=0)
    l.box("shrine-south-1", (-2.2, -1.1), (low, -0.4), (-27.4, -27), bevel=0)
    l.box("shrine-south-2", (1.1, 2.2), (low, -0.4), (-27.4, -27), bevel=0)
    l.box("shrine-south-3", (-1.1, 1.1), (-1.15, -0.4), (-27.4, -27), bevel=0.02)
    l.box("shrine-north-1", (-2.2, -1.2), (low, -0.4), (-33.5, -33.1), bevel=0)
    l.box("shrine-north-2", (1.2, 2.2), (low, -0.4), (-33.5, -33.1), bevel=0)
    l.box("shrine-north-3", (-1.2, 1.2), (-1.2, -0.4), (-33.5, -33.1), bevel=0.02)
    l.box("altar", (-0.35, 0.35), (-3.3, -2.5), (-30.6, -29.9), "dark", 0.05)
    l.ball("ember", (0, -2.3, -30.25), 0.13, "flame", (0.9, 1.3, 0.9), role="ember")
    l.add("grate", (0, -2.25, -33.3), role="door", body={"motion": "kinematic", "half": vec((1.2, 1.05, 0.08)), "layer": 2})
    for i in range(7):
        l.add(f"grate-bar-{i + 1}", (-1.08 + 0.36 * i, 0, 0), parent="grate", mesh=l.boxmesh((0.06, 2.1, 0.06), 0.02), material="iron")
    for i, y in enumerate((-0.85, 0, 0.85)):
        l.add(f"grate-band-{i + 1}", (0, y, 0), parent="grate", mesh=l.boxmesh((2.4, 0.1, 0.1), 0.02), material="iron")
    l.bowl("bowl-shrine", (0, -0.92, -32.75), "grate")
    # The room is small. This keeps the camera out of the fire.
    l.add("bowl-shrine-stop", (0, -0.95, -32.75), body={"half": vec((0.34, 0.3, 0.34)), "layer": 2})
    l.lantern("lantern-shrine", (0, -3.3, -28.5), (1.1, 0.9), (1.75, -28.0))
    l.steps("north-stair", (-1.5, 1.5), (-34.3, -40), -3.3, 0, 11, "z", low)
    l.box("north-stair-foot", (-1.5, 1.5), (low, -3.3), (-34.3, -33.5), "paving", 0)
    l.box("north-stair-west", (-1.9, -1.5), (low, 0.5), (-40, -33.5), bevel=0.03)
    l.box("north-stair-east", (1.5, 1.9), (low, 0.5), (-40, -33.5), bevel=0.03)

    # The north landing and the door with its two fires.
    l.box("landing", (-12, 12), (low, 0), (-45, -40), "paving", 0)
    l.box("landing-wall-1", (-6.6, -3.6), (0, 1.2), (-41.1, -40.6), bevel=0.05)
    l.box("landing-wall-2", (3.6, 6.6), (0, 1.2), (-41.1, -40.6), bevel=0.05)
    l.box("great-door", (-1.5, 1.5), (0, 3.4), (-45.55, -45.25), "timber", 0.02, role="door", body={"motion": "kinematic", "layer": 2})
    l.straps("great-door", 3.0, 3.4)
    l.box("way-floor", (-1.5, 1.5), (-0.4, 0), (-51, -45), "paving", 0)
    l.box("way-west", (-1.9, -1.5), (-0.4, 4.6), (-51, -45.8), bevel=0.03)
    l.box("way-east", (1.5, 1.9), (-0.4, 4.6), (-51, -45.8), bevel=0.03)
    l.box("way-roof", (-1.9, 1.9), (4.2, 4.6), (-51, -45.8), bevel=0.03)
    l.steps("way-step", (-1.5, 1.5), (-48.4, -51), 0, 1.8, 6, "z", -0.4)
    l.box("way-back", (-1.5, 1.5), (1.8, 4.2), (-51.4, -51), "dark", 0.03)
    l.zone("way-up", (-1.5, 1.5), (0, 2.4), (-48.6, -46.6), "exit")
    for s, x in (("west", -8.0), ("east", 8.0)):
        l.bowl(f"bowl-{s}", (x, 3.3, -44.35), "great-door")
        # Just enough to see that there is a bowl, and that it is dead.
        l.add(f"bowl-{s}-gleam", (x * 1.1, 2.5, -44.2), role="light-glow")
        l.box(f"bowl-{s}-corbel", (x - 0.2, x + 0.2), (2.6, 2.93), (-45, -44.1), "stone", 0.05, False)

    # Light: flames on the guarded way, caps on the others.
    l.lamp("lamp-gallery", (-5.6, 5.3, 1.0), (0, -1), "key")
    l.lamp("lamp-stair", (-12, 2.3, -10.4), (1, 0))
    l.lamp("lamp-sluice", (12, 2.6, -20.1), (-1, 0))
    l.lamp("lamp-door-west", (-2.5, 2.9, -45), (0, 1), "key")
    l.lamp("lamp-door-east", (2.5, 2.9, -45), (0, 1))
    l.lamp("lamp-north", (-12, 2.3, -35.5), (1, 0))
    l.box("bridge-post", (-0.38, -0.22), (1.15, 2.1), (-18.18, -18.02), "iron", 0.02)
    l.drum("bridge-post-bowl", (-0.3, 2.18, -18.1), 0.2, 0.14, "iron", 0.05)
    l.ball("bridge-post-flame", (-0.3, 2.36, -18.1), 0.11, "flame", (0.66, 1.6, 0.66), role="flame")
    l.add("bridge-post-light", (-0.3, 2.62, -17.9), role="light-key")
    l.add("bridge-post-sound", (-0.3, 2.36, -18.1), role="sound-flame")
    for i, at in enumerate(((11.5, 3, -2.9), (9.0, 1.7, -7.0), (7.7, 0.1, -12.5), (11.6, 0, -29.4), (-11.6, 0, -24.6), (2.9, low, -24.6), (-5.0, low, -33.0), (8.3, 0, -44.5), (-8.3, 0, -44.5), (-2.1, -0.0, -32.9))):
        l.glow(f"caps-{i + 1}", at)

    # The water, and what guards stand where.
    l.box("water", (-12, 12), (low, -0.35), (-40, -4), "water", 0, role="water", body={"motion": "kinematic", "layer": 8, "mask": 0})
    l.add("guard-bridge", (-10.7, 0.9, -13.0), role="guard", rotation=turn(0))
    for i, at in enumerate(((-10.7, 0, -12.0), (-10.7, 0, -17.2), (6.6, 0, -17.2), (-4.0, 0, -17.2))):
        l.add(f"rounds-bridge-{i + 1}", at, role="patrol", target="guard-bridge")
    l.add("guard-north", (-10.7, 0.9, -30.0), role="guard", rotation=turn(math.pi))
    for i, at in enumerate(((-10.7, 0, -27.5), (0.4, 0, -29.6), (-10.7, 0, -37.5))):
        l.add(f"rounds-north-{i + 1}", at, role="patrol", target="guard-north")
    l.add("guard-door", (7.6, 0.9, -42.6), role="guard", rotation=turn(math.pi / 2))
    for i, at in enumerate(((-7.6, 0, -42.6), (7.6, 0, -42.6))):
        l.add(f"rounds-door-{i + 1}", at, role="patrol", target="guard-door")
    l.zone("rest-bridge", (8.2, 9.8), (0, 2), (-17.9, -16.3), "rest", -math.pi / 2)
    l.zone("rest-basin", (4.8, 7.0), (low, low + 2), (-26.6, -23.4), "rest", math.pi / 2)
    l.zone("hint-dark", (-12, -7.6), (0, 2.4), (-15.4, -4), "hint")
    l.zone("hint-stones", (7.5, 11.6), (2.9, 5), (-4.2, -1.5), "hint")
    l.zone("hint-walk", (-12, 7.4), (2.9, 5), (-4, -2.6), "hint")
    l.zone("hint-walk-2", (-1.5, 1.5), (-3.4, 0), (-38.6, -33.6), "hint")
    l.zone("hint-water", (1.5, 7.5), (low, low + 2), (-30, -22), "hint")
    l.zone("hint-door", (-2.4, 2.4), (-0.4, 2), (-45, -38.8), "hint")
    l.add("sun", (-0.4, 1.0, 0.3), role="sun")
    l.zone("hall", (-13, 13), (-5, 10), (-52, 5), "area")
    l.zone("shrine", (-2.6, 2.6), (-3.8, -0.4), (-33.4, -27.2), "area")
    for i, at in enumerate(((-6.5, -0.3, -12), (2.0, -0.3, -22.5), (7.0, -0.3, -35.0), (-7.0, -0.3, -36.0))):
        l.add(f"drip-{i + 1}", at, role="sound-drip")
    l.add("draught-entry", (0, 4.4, 2), role="sound-draught")
    l.add("hum-ember", (0, -2.3, -30.25), role="sound-hum")
    for i, (kind, at) in enumerate((("way", (2.6, 3, -0.6)), ("way", (5.4, 3, -0.6)), ("way", (9.5, 3, -2.4)), ("leap", (9.5, 3, -4.0)), ("way", (9.5, 1.7, -6.5)), ("leap", (9.55, 1.7, -7.1)),
                                    ("way", (9.6, 0.85, -9.4)), ("leap", (9.35, 0.85, -9.9)), ("way", (8.3, 0.1, -12.1)), ("leap", (8.6, 0.1, -12.6)),
                                    ("way", (10.0, 0.1, -14.5)), ("way", (10.4, 0, -17.0)), ("way", (10.8, 0, -19.4)))):
        l.add(f"route-{i + 1}", at, role=kind)
    l.write("cistern.level.json")


def crown(materials):
    """The top of the tower. Eight sides, a floor at 0, a beacon in the middle that can be
    climbed from the south only, and a wall with two gates on either side of it."""
    l = Level("crown", "The Crown", materials)
    common(l)
    l.put("guard_health", 240)
    for name, value in (("sun.red", 1.25), ("sun.green", 0.48), ("sun.blue", 0.19), ("sun.shadows", 60), ("sky.ambient", 0.60), ("sky.exposure", 1.05), ("sky.dawn", 1),
                        ("horizon.red", 0.25), ("horizon.green", 0.14), ("horizon.blue", 0.10), ("zenith.red", 0.030), ("zenith.green", 0.040), ("zenith.blue", 0.060),
                        ("gates.open", 1)):
        l.put(name, value)
    kinds(l)
    air(l, "stairhead", 0.004, 0.09, 0.15, 0.3, 3.0, 12)
    air(l, "top", 0.0042, 0.08, 0.8, 0.0, 1.2, 0)
    l.put("seal.lift", 3.1)
    for id, fires in (("cover-1", 1), ("cover-2", 1), ("cover-3", 0), ("cover-4", 0)):
        l.put(f"{id}.fires", fires)
    l.areas = [{"id": "stairhead", "center": vec((0, 1.7, 17.8)), "half": vec((2, 1.9, 4)), "fade": vec((0.3, 0.3, 1.2)),
                "horizon": "#4a3626", "zenith": "#1e1814", "ground": "#33281d", "light": 0.5, "panorama": "textures/undercroft_around.png"}]
    l.add("spawn", (0, 0.9, 20.2), role="spawn")

    # The floor: a cross, and two planks that fill in the corners.
    l.box("floor", (-13.8, 13.8), (-1.2, 0), (-7.4, 7.4), "paving", 0)
    l.box("floor-north", (-7.4, 7.4), (-1.2, 0), (-13.8, -7.4), "paving", 0)
    l.box("floor-south", (-7.4, 7.4), (-1.2, 0), (7.4, 13.8), "paving", 0)
    for i, yaw in enumerate((math.pi / 4, -math.pi / 4)):
        l.box(f"floor-corner-{i + 1}", (-4.9, 4.9), (-1.2, -0.008), (-14.6, 14.6), "paving", 0, yaw=yaw)
    tops = iter((3.4, 4.2, 3.0, 3.8, 4.6, 3.2, 3.6, 4.4, 3.1, 4.0, 3.5, 4.3, 3.0, 3.7, 4.1, 3.3))
    for s, x in (("west", -13), ("east", 13)):
        for i in range(3):
            l.box(f"{s}-wall-{i + 1}", (min(x, x + math.copysign(0.8, x)), max(x, x + math.copysign(0.8, x))), (0, next(tops)), (-7.35 + 4.9 * i, -2.45 + 4.9 * i), bevel=0.07)
    for i in range(3):
        l.box(f"north-wall-{i + 1}", (-7.35 + 4.9 * i, -2.45 + 4.9 * i), (0, next(tops)), (-13.8, -13), bevel=0.07)
    l.box("south-wall-1", (-7.35, -1.6), (0, next(tops)), (13, 13.8), bevel=0.07)
    l.box("south-wall-2", (1.6, 7.35), (0, next(tops)), (13, 13.8), bevel=0.07)
    l.box("south-lintel", (-1.9, 1.9), (3.4, 4.4), (12.95, 13.85), bevel=0.06)
    for i, (x, z, yaw) in enumerate(((10.28, 10.28, math.pi / 4), (-10.28, 10.28, -math.pi / 4), (10.28, -10.28, -math.pi / 4), (-10.28, -10.28, math.pi / 4))):
        l.box(f"corner-wall-{i + 1}", (x - 4.3, x + 4.3), (0, next(tops)), (z - 0.4, z + 0.4), bevel=0.07, yaw=yaw)

    # Where the stairs come up, and the gate that shuts behind the player.
    l.box("head-floor", (-2, 2), (-0.5, 0), (13.8, 23), "paving", 0)
    l.box("head-west", (-2.5, -2), (-0.5, 3.8), (13.8, 23), bevel=0.05)
    l.box("head-east", (2, 2.5), (-0.5, 3.8), (13.8, 23), bevel=0.05)
    l.box("head-roof", (-2.5, 2.5), (3.4, 3.8), (13.85, 23), bevel=0.05)
    l.box("head-back", (-2, 2), (0, 3.4), (22.6, 23), "dark", 0.03)
    l.box("seal", (-1.6, 1.6), (0, 3.4), (13.25, 13.55), "timber", 0.02, role="seal", body={"motion": "kinematic", "layer": 2})
    l.straps("seal", 3.2, 3.4, 0.42)
    l.lantern("lantern-top", (0, 0, 17.0), (1.7, 1.2), (1.6, 17.8))
    l.lamp("lamp-head", (-2, 2.5, 20.2), (1, 0))

    # The beacon. Stones on three sides, so there is one way up.
    for i, half in enumerate((3.5, 2.9, 2.3)):
        l.box(f"beacon-step-{i + 1}", (-3.1, 3.1), (0.3 * i if i else 0, 0.3 * (i + 1)), (-3.1, half), "paving" if i % 2 else "stone", 0.03)
    l.box("beacon-west", (-3.6, -3.1), (0, 1.9), (-3.6, 3.0), bevel=0.05)
    l.box("beacon-east", (3.1, 3.6), (0, 1.9), (-3.6, 3.0), bevel=0.05)
    l.box("beacon-north", (-3.1, 3.1), (0, 1.9), (-3.6, -3.1), bevel=0.05)
    for i, (x, z) in enumerate(((-3.35, -3.35), (3.35, -3.35), (-3.35, 3.0), (3.35, 3.0))):
        l.drum(f"beacon-pillar-{i + 1}", (x, 3.9, z), 0.4, 7.8, "stone", 0.04, True)
        l.add(f"beacon-pillar-{i + 1}-head", (x, 7.7, z), mesh=l.boxmesh((1.15, 0.4, 1.15), 0.08), material="stone")
    for id, x, z in (("north", (-3.9, 3.9), (-3.7, -3.0)), ("south", (-3.9, 3.9), (2.65, 3.35)), ("west", (-3.7, -3.0), (-3.0, 2.65)), ("east", (3.0, 3.7), (-3.0, 2.65))):
        l.box(f"beacon-beam-{id}", x, (7.9, 8.5), z, bevel=0.06, solid=False)
    l.add("brazier", (0, 1.25, 0), role="brazier", mesh=l.boxmesh((1.3, 0.7, 1.3), 0.06), material="dark", body={"half": vec((0.65, 0.35, 0.65))})
    l.drum("brazier-bowl", (0, 0.5, 0), 1.15, 0.42, "iron", 0.16, parent="brazier")
    l.add("brazier-rim", (0, 0.72, 0), parent="brazier", mesh=l.mesh("ring-1_13-0_07", primitive="torus", radius=1.13, minor=0.07), material="iron")
    l.drum("brazier-coal", (0, 0.68, 0), 1.0, 0.1, "dark", 0.05, role="fire", parent="brazier")

    # The wall across, with a gate on either side, as in the Ruin.
    for s, sign in (("west", -1), ("east", 1)):
        def span(a, b):
            return (min(a * sign, b * sign), max(a * sign, b * sign))
        l.box(f"cross-{s}-1", span(3.6, 6.9), (0, 3.9), (-0.45, 0.45), bevel=0.07)
        l.box(f"cross-{s}-2", span(9.7, 13), (0, 4.3), (-0.45, 0.45), bevel=0.07)
        l.box(f"cross-{s}-lintel-front", span(6.9, 9.7), (3.3, 4.6), (0.2, 0.45), bevel=0.04)
        l.box(f"cross-{s}-lintel-back", span(6.9, 9.7), (3.3, 4.6), (-0.45, -0.2), bevel=0.04)
        l.box(f"gate-{s}", span(6.9, 9.7), (0, 3.4), (-0.17, 0.17), "timber", 0.02, role="gate", body={"motion": "kinematic", "layer": 2})
        l.straps(f"gate-{s}", 2.8, 3.4, 0.38)
    l.lever((0, 0.6, 4.5), "gate-west")

    # Cover, and three dead fires on posts.
    for i, (x, z) in enumerate(((-5.5, -7.5), (5.5, -7.5), (-6.0, 7.0), (6.0, 7.0))):
        l.box(f"cover-{i + 1}", (x - 1.3, x + 1.3), (0, 1.25), (z - 0.3, z + 0.3), "stone", 0.05, role="cover", body={"motion": "kinematic", "layer": 2})
    for id, x, z in (("north", 0, -12.2), ("west", -12.2, 2.6), ("east", 12.2, 2.6)):
        l.box(f"bowl-{id}-post", (x - 0.24, x + 0.24), (0, 2.93), (z - 0.24, z + 0.24), "stone", 0.05)
        l.bowl(f"bowl-{id}", (x, 3.3, z))

    l.add("keeper", (0, 1.8, 1.55), role="guard", rotation=turn(math.pi))
    l.add("patrol-1", (0, 0.9, 1.55), role="patrol", target="keeper")
    for id, x, z in (("north", 0, -9.5), ("west", -9.5, -4.5), ("east", 9.5, -4.5), ("south", 0, 8.5)):
        l.add(f"place-{id}", (x, 0, z), role="keeper-place")
    l.add("trial", (0, 0, 0), role="trial")
    l.add("sun", (-0.88, 0.16, 0.40), role="sun")
    l.zone("top", (-60, 60), (-30, 60), (-60, 60), "area")
    l.zone("stairhead", (-2.2, 2.2), (-0.5, 3.6), (13.9, 23), "area")
    l.add("draught-head", (0, 2, 14), role="sound-draught")
    for i, (x, z) in enumerate(((-6.5, -9), (8.6, 9.0), (-11.4, -5.6))):
        l.glow(f"caps-{i + 1}", (x, 0, z), 3)
    # Fires on the heights around, for the ending.
    for i, (x, y, z) in enumerate(((-58, -6, -98), (-20, -8, -118), (22, -5, -104), (62, -7, -88), (-96, -4, -40), (98, -3, -34), (6, 2, -168), (-70, -6, 70), (80, -5, 66))):
        l.tower(i + 1, x, y, z, 1.3, -38)
    for i, at in enumerate(((0, 0, 15.0), (0, 0, 10.5))):
        l.add(f"route-{i + 1}", at, role="way")
    l.write("crown.level.json")


def ruin(doc):
    """The way on behind the brazier, and the far fires of the opening."""
    if any(o["id"] == "way-on" for o in doc["objects"]):
        return False
    l = Level(doc["id"], doc["name"], doc["materials"])
    l.meshes, l.objects = {m["id"]: m for m in doc["meshes"]}, doc["objects"]
    sill = next(o for o in l.objects if o["id"] == "north-sill")
    sill["role"] = "door"
    sill["body"] = {"motion": "kinematic", "half": sill["body"]["half"], "layer": 2}
    l.objects[l.objects.index(sill)] = {k: sill[k] for k in ("id", "role", "position", "mesh", "material", "body")}
    doc["settings"].append({"key": "north-sill.lift", "value": -4.84})
    l.zone("way-on", (1.2, 5.8), (-0.2, 2.2), (-26.9, -25.35), "exit")
    # Down into the hill. Nobody gets this far, so none of it is solid.
    for i in range(8):
        l.box(f"way-on-step-{i + 1}", (1.2, 5.8), (-2.6, -0.3 * i - 0.02), (-27.02 - 0.55 * (i + 1), -27.02 - 0.55 * i), "paving" if i % 2 else "stone", 0.03, False)
    l.box("way-on-west", (0.5, 1.2), (-2.6, 1.3), (-32.6, -27), "stone", 0.07, False)
    l.box("way-on-east", (5.8, 6.5), (-2.6, 1.3), (-32.6, -27), "stone", 0.07, False)
    l.box("way-on-lintel", (0.5, 6.5), (0.5, 1.5), (-32.9, -31.6), "stone", 0.07, False)
    l.box("way-on-dark", (1.1, 5.9), (-2.6, 0.6), (-32.7, -32.3), "dark", 0, False)
    for i, (x, top, z, wide) in enumerate(((-64, 15, -128, 1.3), (-18, 12, -152, 1.3), (58, 14, -138, 1.3), (17, 31, -116, 4.6))):
        l.tower(i + 1, x, top, z, wide, -4)
    doc["meshes"] = list(l.meshes.values())
    (OUT / "ruin.level.json").write_text(json.dumps(doc, indent=1) + "\n")
    return True


if __name__ == "__main__":
    first = json.loads((OUT / "ruin.level.json").read_text())
    ruin(first)
    cistern(first["materials"])
    crown(first["materials"])
