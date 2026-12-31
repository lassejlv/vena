"""Builds one character: blender -b --factory-startup --python build.py -- warden OUT_DIR"""

import importlib
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True

import motion  # noqa: E402
import trim  # noqa: E402

CLIPS = ["idle", "walk", "run", "stop", "jump", "fall", "land", "swing", "aim", "cast", "interact", "hurt", "defeat"]


def armature(name, rig):
    data = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, (head, tail, parent, _hinge) in rig.bones.items():
        b = data.edit_bones.new(bone)
        b.head, b.tail = head, tail
        b.align_roll(rig.rest[bone].col[2])
        if parent:
            b.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.bones:
        rig.rest[bone] = data.bones[bone].matrix_local.to_3x3()
        obj.pose.bones[bone].rotation_mode = "QUATERNION"
    return obj


def action(obj, name, rig, frames, moving, loop):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    obj.animation_data_create().action = act
    if act.slots:
        obj.animation_data.action_slot = act.slots[0]
    act.use_cyclic = loop
    for bone, (qs, offs) in motion.quats(rig, frames, moving).items():
        for path, rows in (("rotation_quaternion", qs), ("location", offs if bone in moving else None)):
            if rows is None:
                continue
            for k in range(len(rows[0])):
                curve = act.fcurves.new(f'pose.bones["{bone}"].{path}', index=k, action_group=bone)
                curve.keyframe_points.add(len(rows))
                curve.keyframe_points.foreach_set("co", [c for i, r in enumerate(rows) for c in (i, r[k])])
                curve.keyframe_points.foreach_set("interpolation", [1] * len(rows))
                curve.update()
    if obj.animation_data.action_slot is None:
        obj.animation_data.action_slot = act.slots[0]
    return act


def main():
    name, out = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = motion.FPS
    character = importlib.import_module(name)
    title = name.capitalize()
    rig = character.rig()
    obj = armature(title, rig)
    rig.prepare(character.GRIPS, character.FOOT, character.TOUCH)
    mesh = character.body(obj)
    facts = {}
    clips = character.clips(rig)
    names = CLIPS + getattr(character, "EXTRA", [])
    assert list(clips) == names, list(clips)
    for clip, (frames, loop) in clips.items():
        action(obj, clip, rig, frames, character.MOVING, loop)
        facts[clip] = round((len(frames) - 1) / motion.FPS, 4)
    obj.animation_data.action = bpy.data.actions["idle"]
    scene.frame_end = round(facts["idle"] * motion.FPS)
    os.makedirs(out, exist_ok=True)
    raw = os.path.join(out, f"{name}.raw.glb")
    for o in (obj, mesh):
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=raw, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=False, export_normals=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False,
        export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_step=1,
        export_optimize_animation_size=False, export_skins=True, export_influence_nb=4, export_morph=False,
        export_rest_position_armature=True, export_extras=False, export_cameras=False, export_lights=False)
    size = trim.trim(raw, os.path.join(out, f"{name}.glb"), names, character.MOVING)
    os.remove(raw)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, f"{title}.blend"), compress=True)
    tris = sum(len(p.vertices) - 2 for p in mesh.data.polygons)
    print("BUILT", json.dumps({"name": title, "bytes": size, "bones": len(rig.bones), "triangles": tris,
                               "seconds": facts}))


main()
