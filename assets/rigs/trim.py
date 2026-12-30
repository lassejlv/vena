"""Repacks Blender's GLB: contract clip order, only the channels that carry motion, compact vertex data."""

import json
import struct

SIZES = {5121: 1, 5123: 2, 5125: 4, 5126: 4}
LETTER = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}
LANES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def trim(source, target, order, moving):
    data = open(source, "rb").read()
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    blob = data[28 + length:]

    def read(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        n = LANES[a["type"]]
        step = v.get("byteStride", n * SIZES[a["componentType"]])
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return [struct.unpack_from(f"<{n}{LETTER[a['componentType']]}", blob, at + step * i) for i in range(a["count"])]

    out, views, accessors, seen = bytearray(), [], [], {}

    def write(rows, kind, component, normalized=False, target_kind=None, bounds=False):
        packed = b"".join(struct.pack(f"<{len(r)}{LETTER[component]}", *r) for r in rows)
        key = (packed, kind, component)
        if key in seen:
            return seen[key]
        while len(out) % 4:
            out.append(0)
        view = {"buffer": 0, "byteOffset": len(out), "byteLength": len(packed)}
        if target_kind:
            view["target"] = target_kind
        out.extend(packed)
        views.append(view)
        a = {"bufferView": len(views) - 1, "componentType": component, "count": len(rows), "type": kind}
        if normalized:
            a["normalized"] = True
        if bounds:
            a["min"] = [min(r[i] for r in rows) for i in range(len(rows[0]))]
            a["max"] = [max(r[i] for r in rows) for i in range(len(rows[0]))]
        accessors.append(a)
        seen[key] = len(accessors) - 1
        return seen[key]

    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            attrs = {}
            for name, index in p["attributes"].items():
                rows = read(index)
                kind = doc["accessors"][index]["type"]
                component = doc["accessors"][index]["componentType"]
                if name == "COLOR_0":
                    top = {5126: 1.0, 5123: 65535.0, 5121: 255.0}[component]
                    attrs[name] = write([(*(round(min(1, c / top) * 65535) for c in r[:3]), 65535) for r in rows], "VEC4", 5123, True, 34962)
                elif name == "WEIGHTS_0":
                    attrs[name] = write([even(r, {5126: 1.0, 5123: 65535.0, 5121: 255.0}[component]) for r in rows], "VEC4", 5121, True, 34962)
                elif name in ("POSITION", "NORMAL", "JOINTS_0"):
                    attrs[name] = write(rows, kind, component, False, 34962, name == "POSITION")
            p["attributes"] = attrs
            p["indices"] = write(read(p["indices"]), "SCALAR", doc["accessors"][p["indices"]]["componentType"], False, 34963)
    for skin in doc["skins"]:
        skin["inverseBindMatrices"] = write(read(skin["inverseBindMatrices"]), "MAT4", 5126)
    clips = {a["name"]: a for a in doc["animations"]}
    doc["animations"] = []
    for name in order:
        clip = clips[name]
        samplers, channels = [], []
        for c in clip["channels"]:
            path, node = c["target"]["path"], c["target"]["node"]
            bone = doc["nodes"][node]["name"]
            if path == "scale" or (path == "translation" and bone not in moving):
                continue
            s = clip["samplers"][c["sampler"]]
            times, rows = read(s["input"]), read(s["output"])
            times, rows = thin(times, rows, path)
            samplers.append({"input": write(times, "SCALAR", 5126, bounds=True), "output": write(rows, f"VEC{len(rows[0])}", 5126),
                             "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1, "target": {"node": node, "path": path}})
        doc["animations"].append({"name": name, "samplers": samplers, "channels": channels})
    while len(out) % 4:
        out.append(0)
    doc["accessors"], doc["bufferViews"], doc["buffers"] = accessors, views, [{"byteLength": len(out)}]
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(target, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(out)))
        f.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
        f.write(struct.pack("<II", len(out), 0x004E4942) + bytes(out))
    return 28 + len(text) + len(out)


def even(row, top):
    w = [round(v / top * 255) for v in row]
    w[w.index(max(w))] += 255 - sum(w)
    return tuple(w)


def thin(times, rows, path):
    """Drops keys that a straight blend between the kept ones already gives. Ends always stay."""
    slack = 0.00012 if path == "rotation" else 0.00008
    if all(abs(x - y) < slack for r in rows for x, y in zip(r, rows[0])):
        return times[:1], rows[:1]
    keep, last = [0], 0
    n = len(rows)
    while last < n - 1:
        reach = last + 1
        while reach + 1 < n and reach - last < 24 and fits(times, rows, last, reach + 1, slack):
            reach += 1
        keep.append(reach)
        last = reach
    return [times[i] for i in keep], [rows[i] for i in keep]


def fits(times, rows, a, b, slack):
    for i in range(a + 1, b):
        t = (times[i][0] - times[a][0]) / (times[b][0] - times[a][0])
        v = [p + (q - p) * t for p, q in zip(rows[a], rows[b])]
        if len(v) == 4:
            n = sum(x * x for x in v) ** 0.5
            v = [x / n for x in v]
        if max(abs(x - y) for x, y in zip(v, rows[i])) > slack:
            return False
    return True
