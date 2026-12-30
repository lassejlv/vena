"""Mesh parts for the rigs. Blender axes: x right, y forward, z up, metres."""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree


def linear(code):
    """'#rrggbb' in sRGB to a linear colour."""
    out = []
    for i in (1, 3, 5):
        c = int(code[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return Vector(out)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def basis(direction, hint=(1, 0, 0)):
    """Rotation whose z runs along direction and whose x stays near hint."""
    z = Vector(direction).normalized()
    x = Vector(hint)
    x = x - z * x.dot(z)
    if x.length < 1e-4:
        x = Vector((0, 1, 0)) - z * z.y
    x.normalize()
    return Matrix((x, z.cross(x), z)).transposed()


class Body:
    """Collects every part of one character into a single skinned mesh."""

    def __init__(self):
        self.points, self.weights, self.loose = [], [], []
        self.faces, self.paint, self.slots = [], [], []
        self.materials = []

    def material(self, name, metallic=0.0, roughness=0.8, emission=None, strength=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        node = m.node_tree.nodes["Principled BSDF"]
        node.inputs["Base Color"].default_value = (1, 1, 1, 1)
        node.inputs["Metallic"].default_value = metallic
        node.inputs["Roughness"].default_value = roughness
        if emission:
            node.inputs["Emission Color"].default_value = (*linear(emission), 1)
            node.inputs["Emission Strength"].default_value = strength
        m.use_backface_culling = True
        self.materials.append(m)
        return len(self.materials) - 1

    def add(self, points, faces, color, weight, slot, loose=False):
        """color: hex or f(face centre) -> hex. weight: bone name or f(point) -> {bone: weight}."""
        base = len(self.points)
        for p in points:
            p = Vector(p)
            self.points.append(p)
            w = {weight: 1.0} if isinstance(weight, str) else weight(p)
            top = sorted(w.items(), key=lambda kv: -kv[1])[:4]
            total = sum(v for _, v in top)
            self.weights.append({k: v / total for k, v in top if v / total > 0.004})
            self.loose.append(loose)
        for f in faces:
            centre = sum((Vector(points[i]) for i in f), Vector()) / len(f)
            self.faces.append([base + i for i in f])
            self.paint.append(linear(color if isinstance(color, str) else color(centre)))
            self.slots.append(slot)

    def loft(self, rings, color, weight, slot, closed=True, caps=(True, True), loose=False):
        """Skin a list of rings with the same number of points, counter-clockwise seen from the far end."""
        n = len(rings[0])
        points = [p for r in rings for p in r]
        faces = []
        for j in range(len(rings) - 1):
            for i in range(n if closed else n - 1):
                k = (i + 1) % n
                faces.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
        if closed:
            for cap, j, flip in ((caps[0], 0, True), (caps[1], len(rings) - 1, False)):
                if not cap:
                    continue
                centre = sum((Vector(p) for p in rings[j]), Vector()) / n
                points.append(centre)
                c = len(points) - 1
                for i in range(n):
                    a, b = j * n + i, j * n + (i + 1) % n
                    faces.append((c, b, a) if flip else (c, a, b))
        self.add(points, faces, color, weight, slot, loose)

    def shell(self, grid, thickness, color, inner, weight, slot, closed=False):
        """A sheet with real thickness. grid[row][column], outside on the left of rows x columns."""
        rows, n = len(grid), len(grid[0])
        grid = [[Vector(p) for p in r] for r in grid]
        normal = []
        for j in range(rows):
            line = []
            for i in range(n):
                a, b = (i + 1) % n if closed else min(i + 1, n - 1), (i - 1) % n if closed else max(i - 1, 0)
                du = grid[j][a] - grid[j][b]
                dv = grid[min(j + 1, rows - 1)][i] - grid[max(j - 1, 0)][i]
                v = du.cross(dv)
                line.append(v.normalized() if v.length > 1e-9 else Vector((0, 0, 1)))
            normal.append(line)
        back = [[grid[j][i] - normal[j][i] * thickness for i in range(n)] for j in range(rows)]
        count = rows * n
        points = [p for r in grid for p in r] + [p for r in back for p in r]
        outer, inside = [], []
        for j in range(rows - 1):
            for i in range(n if closed else n - 1):
                k = (i + 1) % n
                q = (j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i)
                outer.append(q)
                inside.append(tuple(count + a for a in reversed(q)))
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            outer.append((count + i, count + k, k, i))
            e = (rows - 1) * n
            outer.append((e + i, e + k, count + e + k, count + e + i))
        if not closed:
            for j in range(rows - 1):
                a, b = j * n, (j + 1) * n
                outer.append((count + a, a, b, count + b))
                a, b = a + n - 1, b + n - 1
                outer.append((a, count + a, count + b, b))
        lining = set(inside)
        lookup = {}
        faces = outer + inside
        for f in faces:
            lookup[tuple(round(c, 5) for c in sum((points[i] for i in f), Vector()) / 4)] = f in lining
        paint = color if callable(color) else (lambda _c: color)

        def pick(c):
            return inner if lookup.get(tuple(round(x, 5) for x in c)) else paint(c)
        self.add(points, faces, pick, weight, slot)

    def block(self, centre, size, color, weight, slot, turn=None, bevel=0.012, segments=1,
              chips=0, taper=(1, 1), jitter=0.0, seed=0, rough=0.0, loose=False):
        """A bevelled box. chips cuts that many corners, taper scales the top face, rough makes hewn stone of it."""
        rng = random.Random(seed)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1)
        size = Vector(size)
        for v in bm.verts:
            s = v.co.z + 0.5
            v.co.x *= size.x * (1 + (taper[0] - 1) * s)
            v.co.y *= size.y * (1 + (taper[1] - 1) * s)
            v.co.z *= size.z
            v.co += Vector([rng.uniform(-jitter, jitter) for _ in range(3)])
        corners = [v.co.copy() for v in bm.verts]
        rng.shuffle(corners)
        for c in corners[:chips]:
            normal = Vector((math.copysign(1, c.x) * rng.uniform(0.5, 1.2), math.copysign(1, c.y) * rng.uniform(0.5, 1.2),
                             math.copysign(1, c.z) * rng.uniform(0.5, 1.2))).normalized()
            at = c - normal * min(size) * rng.uniform(0.10, 0.2)
            cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=at,
                                         plane_no=normal, clear_outer=True)
            edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
            bmesh.ops.contextual_create(bm, geom=edges)
        if bevel:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=segments, affect="EDGES",
                            profile=0.6, clamp_overlap=True)
        if rough:
            long = [e for e in bm.edges if e.calc_length() > 0.055]
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=2, use_grid_fill=True)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            bm.normal_update()
            shift = Vector((seed % 97, seed % 89, seed % 83))
            for v, n in [(v, v.normal.copy()) for v in bm.verts]:
                v.co += n * noise.noise(v.co * 19 + shift) * rough
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        rot = turn or Matrix.Identity(3)
        bm.verts.index_update()
        # Blender's cuts return their pieces in no fixed order. Sort them so every build gives the same file.
        order = sorted(bm.verts, key=lambda v: tuple(round(c, 5) for c in v.co))
        place = {v.index: i for i, v in enumerate(order)}
        points = [rot @ v.co + Vector(centre) for v in order]
        faces = []
        for f in bm.faces:
            ids = [place[v.index] for v in f.verts]
            k = ids.index(min(ids))
            faces.append(ids[k:] + ids[:k])
        faces.sort()
        bm.free()
        self.add(points, faces, color, weight, slot, loose)

    def tube(self, path, radii, color, weight, slot, sides=12, power=2.0, hint=(1, 0, 0), loose=False,
             caps=(True, True), round_ends=0.0):
        """Sweep an ellipse along path. radii holds a number or an (x, y) pair for each point."""
        path = [Vector(p) for p in path]
        radii = [(r, r) if isinstance(r, (int, float)) else r for r in radii]
        if round_ends:
            a, b = (path[0] - path[1]).normalized(), (path[-1] - path[-2]).normalized()
            first, last = radii[0], radii[-1]
            path = [path[0] + a * round_ends, path[0] + a * round_ends * 0.7] + path + [path[-1] + b * round_ends * 0.7, path[-1] + b * round_ends]
            radii = [tuple(r * 0.35 for r in first), tuple(r * 0.78 for r in first)] + radii \
                + [tuple(r * 0.78 for r in last), tuple(r * 0.35 for r in last)]
        rings = []
        for j, p in enumerate(path):
            along = path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)]
            rings.append(ellipse(p, basis(along, hint), radii[j], sides, power))
        self.loft(rings, color, weight, slot, caps=caps, loose=loose)

    def cord(self, path, radius, color, weight, slot, sides=8, loose=False):
        """A round cord along a closed path."""
        n = len(path)
        path = [Vector(p) for p in path]
        centre = sum(path, Vector()) / n
        rings = []
        for i in range(n + 1):
            p = path[i % n]
            rings.append(ellipse(p, basis(path[(i + 1) % n] - path[(i - 1) % n], p - centre), (radius, radius), sides))
        self.loft(rings, color, weight, slot, caps=(False, False), loose=loose)

    def ball(self, centre, radii, color, weight, slot, sides=16, rows=9, turn=None, loose=False):
        rot = turn or Matrix.Identity(3)
        r = Vector((radii,) * 3) if isinstance(radii, (int, float)) else Vector(radii)
        rings = []
        for j in range(rows):
            a = math.pi * (j + 0.5) / rows - math.pi / 2
            rings.append([Vector(centre) + rot @ Vector((r.x * math.cos(a) * math.cos(t), r.y * math.cos(a) * math.sin(t), r.z * math.sin(a)))
                          for t in (math.tau * i / sides for i in range(sides))])
        self.loft(rings, color, weight, slot, loose=loose)

    def finish(self, name, rig, shade=0.62, reach=0.45, grain=0.05, mottle=(), seed=1, angle=38):
        """Bake contact shading into the vertex colours and make the skinned object."""
        rng = random.Random(seed)
        light = self.contact(reach)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.points, [], self.faces)
        for m in self.materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", self.slots)
        mesh.polygons.foreach_set("use_smooth", [True] * len(self.faces))
        mesh.set_sharp_from_angle(angle=math.radians(angle))
        layer = mesh.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        colors = []
        for p, paint, slot in zip(mesh.polygons, self.paint, self.slots):
            tone = 1 + rng.uniform(-grain, grain)
            for i in p.vertices:
                patch = 1 + (0.20 * noise.noise(self.points[i] * 9) + 0.16 * noise.noise(self.points[i] * 31) if slot in mottle else 0)
                k = patch * tone * (1 - shade * (1 - light[i]))
                colors.extend((min(1, paint.x * k), min(1, paint.y * k), min(1, paint.z * k), 1.0))
        layer.data.foreach_set("color", colors)
        mesh.color_attributes.active_color = layer
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.collection.objects.link(obj)
        groups = {}
        for i, w in enumerate(self.weights):
            for bone, value in sorted(w.items()):
                if bone not in groups:
                    assert bone in rig.data.bones, bone
                    groups[bone] = obj.vertex_groups.new(name=bone)
                groups[bone].add([i], value, "REPLACE")
        obj.parent = rig
        obj.modifiers.new("Armature", "ARMATURE").object = rig
        return obj

    def contact(self, reach):
        """How open each vertex is to the sky around it, 0 to 1. Loose parts neither cast nor receive from the rest."""
        normals = [Vector() for _ in self.points]
        for f in self.faces:
            a, b, c = (self.points[f[i]] for i in (0, 1, 2))
            n = (b - a).cross(c - a)
            for i in f:
                normals[i] += n
        trees = {}
        for kind in (False, True):
            faces = [f for f in self.faces if self.loose[f[0]] == kind]
            trees[kind] = BVHTree.FromPolygons(self.points, faces) if faces else None
        rays = 48
        fan = []
        for i in range(rays):
            z = math.sqrt((i + 0.5) / rays)
            t = i * 2.39996323
            r = math.sqrt(1 - z * z)
            fan.append(Vector((r * math.cos(t), r * math.sin(t), z)))
        out = []
        for i, p in enumerate(self.points):
            n = normals[i].normalized()
            m = basis(n)
            free = 0.0
            for d in fan:
                w = m @ d
                hit = trees[self.loose[i]].ray_cast(p + n * 0.004, w, reach)
                free += 1.0 if hit[0] is None else (hit[3] / reach) ** 0.7 * 0.8
            out.append(free / rays)
        return out


def ellipse(centre, rot, radii, sides, power=2.0, start=0.0):
    ring = []
    for i in range(sides):
        t = math.tau * i / sides + start
        c, s = math.cos(t), math.sin(t)
        x = math.copysign(abs(c) ** (2 / power), c) * radii[0]
        y = math.copysign(abs(s) ** (2 / power), s) * radii[1]
        ring.append(Vector(centre) + rot @ Vector((x, y, 0)))
    return ring
