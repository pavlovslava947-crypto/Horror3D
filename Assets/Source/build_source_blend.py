"""Assemble the optional Blender source file from the six final FBX files."""
from __future__ import annotations

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def new_collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "Vostok6_PS1_Kit"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.eevee.taa_render_samples = 24
    report = json.loads((HERE / "build_report.json").read_text(encoding="utf-8"))
    placements = {
        "station": ((0.0, 6.0, 0.0), 0.0),
        "table": ((-5.05, -9.5, 0.0), 0.0),
        "chair": ((-2.80, -9.5, 0.0), math.radians(150)),
        "bed": ((0.35, -9.45, 0.0), 0.0),
        "nightstand": ((3.65, -9.5, 0.0), 0.0),
        "phone": ((3.65, -9.5, 0.623), math.radians(-10)),
        # съёмная дверь уже установлена в проём станции и приоткрыта на 66°
        "door": ((3.175, -4.151, 2.22), math.radians(-66)),
    }
    for entry in report:
        key = entry["key"]
        col = new_collection(f"{entry['object']}  [FBX]")
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=str(ROOT / entry["file"]))
        new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
        ob = new[0]
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        col.objects.link(ob)
        ob.name = entry["object"]
        (loc, rz) = placements[key]
        ob.location = Vector(loc)
        ob.rotation_euler.z = rz
        ob["asset"] = entry["title"]
    # pack all images so that the .blend is fully standalone
    for im in bpy.data.images:
        if im.source in {"FILE", "GENERATED"} and not im.packed_file and im.has_data:
            try:
                im.pack()
            except Exception:
                pass
    # optional preview stage (not part of the FBX assets)
    stage = new_collection("STAGE — превью (не входит в FBX)")
    floor_mesh = bpy.data.meshes.new("StageFloor_mesh")
    floor_mesh.from_pydata([(-60, -60, -0.25), (60, -60, -0.25), (60, 60, -0.25), (-60, 60, -0.25)],
                           [], [(0, 1, 2, 3)])
    fm = bpy.data.materials.new("Stage_Snow")
    fm.use_nodes = True
    bs = fm.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (0.045, 0.07, 0.095, 1)
    bs.inputs["Roughness"].default_value = 0.95
    floor_mesh.materials.append(fm)
    floor = bpy.data.objects.new("Stage_Snowfield", floor_mesh)
    stage.objects.link(floor)
    cam_data = bpy.data.cameras.new("StageCamera")
    cam_data.lens = 39.0
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new("StageCamera", cam_data)
    stage.objects.link(cam)
    cam.location = Vector((-20.5, -30.0, 15.2))
    look_at(cam, (0.0, -2.0, 5.3))
    scene.camera = cam
    # lights
    def sun(name, direction, color, energy):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(16)
        o = bpy.data.objects.new(name, ld)
        stage.objects.link(o)
        o.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
        return o
    sun("Stage_MoonKey", (0.48, 0.54, -0.72), (0.64, 0.79, 1.0), 3.2)
    sun("Stage_IceFill", (-0.55, 0.45, -0.45), (0.36, 0.56, 0.74), 0.8)
    ld = bpy.data.lights.new("Stage_PorchWarm", "POINT")
    ld.energy = 320.0
    ld.color = (1.0, 0.52, 0.23)
    lp = bpy.data.objects.new("Stage_PorchWarm", ld)
    stage.objects.link(lp)
    lp.location = Vector((3.8, -6.35, 4.24))
    world = bpy.data.worlds.new("StageWorld")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.02, 0.035, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.5
    scene.world = world
    # notes text datablock
    notes = bpy.data.texts.new("README — прочитайте первым")
    notes.write(
        "АНТАРКТИЧЕСКИЙ КОМПЛЕКТ «ВОСТОК-6» / PS1-STYLE\n"
        "================================================\n"
        "Семь независимых low-poly моделей лежат в коллекциях [FBX].\n"
        "Дверь (SM_Door_Vostok6_Station) установлена в проём станции и открыта на 66°.\n"
        "Origin двери — ось петель у нижней кромки. Вращайте объект вокруг локальной Z:\n"
        "0° — закрыто, -65…-66° — открыто наружу. В Blender: R, Z, Z.\n"
        "Коллекция STAGE — только для удобства просмотра; в FBX она не входит.\n"
        "Текстуры упакованы в .blend (File > External Data > Unpack Resources при необходимости).\n"
        "Масштаб: 1 unit = 1 metre. Front = -Y в Blender. Z-up.\n"
        "FBX экспортированы в Y-up, front -Z, 1 unit = 1m (FBX_SCALE_UNITS).\n"
        "Подробности — в README_RU.md рядом с папкой Source.\n"
    )
    out = HERE / "Antarctic_PS1_Kit.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print(f"[blend] saved {out} ({out.stat().st_size/1024:.0f} KiB)")
    print("[blend] objects:", [(c.name, len(c.objects)) for c in bpy.data.collections])


if __name__ == "__main__":
    main()
