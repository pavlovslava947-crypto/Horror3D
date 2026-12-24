"""Render raw Eevee preview frames from the exported FBX files.

Run inside Blender:
  blender -b --factory-startup --python Source/render_previews.py -- --only station

The raw frames go to _work/renders/.  postprocess_previews.py applies the
analogue/VHS finish and assembles contact sheets in Previews/.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW_DIR = ROOT / "_work" / "renders"
CULLING_ENABLED = True

FBX = {
    "station": ("01_Station_Vostok6_Exterior.fbx", "SM_Station_Vostok6_Exterior"),
    "table": ("02_Table_Lab.fbx", "SM_Table_Lab"),
    "chair": ("03_Chair_Tube.fbx", "SM_Chair_Tube"),
    "bed": ("04_Bed_Cot.fbx", "SM_Bed_Cot"),
    "phone": ("05_Telephone_Rotary.fbx", "SM_Telephone_Rotary"),
    "nightstand": ("06_Nightstand_T19.fbx", "SM_Nightstand_T19"),
    "door": ("07_Door_Vostok6_Station.fbx", "SM_Door_Vostok6_Station"),
}

RES = {
    "station": (1600, 960),
    "station_rear": (1600, 960),
    "table": (1200, 900),
    "chair": (1100, 1000),
    "bed": (1300, 900),
    "phone": (1200, 1000),
    "nightstand": (1100, 1000),
    "door": (1000, 1200),
    "station_door_open": (1600, 1000),
    "group": (1800, 1080),
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "BLENDER_EEVEE"
    s.eevee.taa_render_samples = 24
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.film_transparent = False
    try:
        s.view_settings.view_transform = "Standard"
        s.view_settings.look = "None"
        s.view_settings.exposure = 0.0
        s.view_settings.gamma = 1.0
    except Exception as e:
        print("[color-management]", repr(e))
    # world
    w = bpy.data.worlds.new("PreviewWorld")
    s.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.012, 0.022, 0.034, 1)
    bg.inputs["Strength"].default_value = 0.42
    return s


def import_asset(key, location=(0, 0, 0), rot_z=0.0):
    fname, _ = FBX[key]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(ROOT / "FBX" / fname))
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    obj = new[0]
    obj.location = Vector(location)
    obj.rotation_euler.z = rot_z
    # make imported textures nearest-neighbour and enable culling so wrong
    # normals show up during visual QA.
    for mat in obj.data.materials:
        mat.use_backface_culling = CULLING_ENABLED
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    n.interpolation = "Closest"
                    n.extension = "REPEAT"
            bs = mat.node_tree.nodes.get("Principled BSDF")
            if bs:
                bs.inputs["Roughness"].default_value = 0.9
                if "Specular IOR Level" in bs.inputs:
                    bs.inputs["Specular IOR Level"].default_value = 0.07
    return obj


def world_bounds(obj):
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi, pts


def make_camera(s, target, az_deg, el_deg, lens=50.0, fit_points=None, margin=0.93):
    target = Vector(target)
    az, el = math.radians(az_deg), math.radians(el_deg)
    dirv = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))).normalized()
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.02
    cam_data.clip_end = 2000.0
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    s.collection.objects.link(cam)
    s.camera = cam
    cam.rotation_euler = (target - (target + dirv)).to_track_quat("-Z", "Y").to_euler()
    # reset rotation from actual forward vector: camera looks toward target
    def look_from(dist):
        cam.location = target + dirv * dist
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
    look_from(10.0)
    pts = fit_points or [target + Vector((1, 1, 1))]
    dist = 10.0
    for _ in range(8):
        look_from(dist)
        maxv = 0.0
        for p in pts:
            co = world_to_camera_view(s, cam, Vector(p))
            mx = max(abs(co.x - 0.5) * 2.0, abs(co.y - 0.5) * 2.0)
            maxv = max(maxv, mx)
        dist *= maxv / margin
    look_from(dist)
    return cam, dirv, dist


def add_area(name, location, target, color, energy, size, shape="DISK"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = shape
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(location)
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def add_sun(name, direction, color, energy, angle_deg=15.0):
    ld = bpy.data.lights.new(name, "SUN")
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
    return ob


def add_point(name, location, color, energy, radius=0.25):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = Vector(location)
    return ob


def make_flat_mat(name, color, roughness=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bs.inputs:
        bs.inputs["Specular IOR Level"].default_value = 0.15
    return m


def add_plane(size, z, mat):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    ob = bpy.context.object
    ob.name = "PreviewFloor"
    ob.data.materials.append(mat)
    return ob


def render_to(path, res):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = res
    s.render.resolution_percentage = 100
    s.render.filepath = str(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)


def studio_lights(target, radius, *, warm=1.0, key=1.0, rim=1.0):
    t = Vector(target)
    R = radius
    key_pos = t + Vector((-0.62, -0.80, 0.86)).normalized() * (2.75 * R)
    fill_pos = t + Vector((0.88, -0.52, 0.46)).normalized() * (3.0 * R)
    rim_pos = t + Vector((0.35, 0.80, 0.85)).normalized() * (2.55 * R)
    add_area("Key_Warm", key_pos, t, (1.0, 0.86, 0.68), 150.0 * R * R * key, 1.9 * R, "DISK")
    add_area("Fill_Cold", fill_pos, t, (0.42, 0.64, 0.82), 55.0 * R * R, 2.6 * R, "DISK")
    add_area("Rim_Ice", rim_pos, t, (0.55, 0.78, 0.96), 220.0 * R * R * rim, 1.25 * R, "DISK")


def scene_station(rear=False):
    s = reset()
    key = "station_rear" if rear else "station"
    s.render.resolution_x, s.render.resolution_y = RES[key]
    obj = import_asset("station")
    lo, hi, pts = world_bounds(obj)
    center = (lo + hi) * 0.5
    target = Vector((-0.7, -0.9, 6.35))
    if rear:
        cam, dirv, dist = make_camera(s, target, 152.0, 15.0, lens=43.0, fit_points=pts, margin=0.93)
    else:
        cam, dirv, dist = make_camera(s, target, -31.0, 12.5, lens=43.0, fit_points=pts, margin=0.93)
    # huge dark snowfield under the diorama
    floor = add_plane(1800.0, -0.245, make_flat_mat("Floor_Snowfield", (0.034, 0.052, 0.074), 0.96))
    # icy background ridges: cheap faceted paraboloids in the haze
    rng = np.random.default_rng(431)
    ridge_mat = make_flat_mat("Distant_Ridge", (0.07, 0.105, 0.135), 1.0)
    for k, (cx, cy, w, h) in enumerate([(-55, 42, 40, 10.5), (-23, 48, 32, 8.5), (12, 52, 46, 13.0), (48, 46, 38, 9.0)]):
        verts = []
        n = 9
        for i in range(n + 1):
            t = i / n
            x = cx + (t - 0.5) * w
            z = h * (0.45 + 0.35 * math.sin(t * 5.2 + k * 1.7) + 0.18 * math.sin(t * 11.0 + k))
            if i in (0, n):
                z = 0.0
            verts.append((x, cy, z))
        mesh = bpy.data.meshes.new(f"Ridge{k}")
        faces = [(i, i + 1, i + 1 + n + 1, i + n + 1) for i in range(n)]
        verts2 = verts + [(x, cy + 12.0, 0.0) for x, y, z in verts]
        faces = [(i, i + 1, i + 1 + n + 1, i + n + 1) for i in range(n)]
        mesh.from_pydata(verts2, [], faces)
        mesh.materials.append(ridge_mat)
        ob = bpy.data.objects.new(f"Ridge{k}", mesh)
        s.collection.objects.link(ob)
    # cold moonlight key, cyan fill/rim, warm local lamps
    add_sun("Moon_Key", (0.48, 0.54, -0.72), (0.64, 0.79, 1.0), 3.65, 14.0)
    add_sun("Ice_Fill", (-0.55, 0.45, -0.45), (0.36, 0.56, 0.74), 0.72, 25.0)
    add_sun("Back_Rim", (-0.28, -0.62, -0.48), (0.58, 0.77, 0.96), 2.15, 12.0)
    add_point("Porch_Lamp", (3.8, -6.35, 4.24), (1.0, 0.52, 0.23), 420.0, 0.28)
    add_point("Door_Lamp", (3.8, -4.65, 4.44), (1.0, 0.55, 0.26), 150.0, 0.18)
    # tiny warm pools from a few lit windows
    for (wx, wy, wz, en) in [(-7.70, -4.55, 5.90, 56.0), (2.57, -4.55, 5.90, 48.0),
                              (10.26, -4.55, 5.90, 36.0), (-2.57, -4.55, 3.85, 42.0),
                              (7.70, -4.55, 3.85, 36.0)]:
        add_point(f"WindowSpill_{wx:.1f}", (wx, wy, wz), (1.0, 0.66, 0.36), en, 0.25)
    # background colour for the strip above the far horizon
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.007, 0.014, 0.028, 1)
    bg.inputs["Strength"].default_value = 0.55
    path = RAW_DIR / ("station.png" if not rear else "station_rear.png")
    render_to(path, RES[key])
    print("[render]", key, "camera", [round(v, 2) for v in cam.location], "dist", round(dist, 2), "->", path)


def scene_prop(key):
    s = reset()
    s.render.resolution_x, s.render.resolution_y = RES[key]
    obj = import_asset(key)
    lo, hi, pts = world_bounds(obj)
    size = hi - lo
    center = (lo + hi) * 0.5
    radius = max(size.x, size.y, size.z) * 0.5
    # prop-specific camera choices
    if key == "table":
        target = Vector((0, 0, 0.48)); az, el, lens = -27.0, 24.0, 58.0
    elif key == "chair":
        target = Vector((0, 0.0, 0.47)); az, el, lens = -32.0, 17.0, 60.0
    elif key == "bed":
        target = Vector((0, 0.0, 0.48)); az, el, lens = -34.0, 25.0, 58.0
    elif key == "phone":
        target = Vector((-0.020, -0.015, 0.085)); az, el, lens = -28.0, 32.0, 68.0
    elif key == "nightstand":
        target = Vector((0.0, -0.02, 0.31)); az, el, lens = 27.0, 20.0, 58.0
    elif key == "door":
        target = Vector((0.54, 0.0, 1.03)); az, el, lens = -27.0, 12.0, 56.0
    else:
        target = center; az, el, lens = -30.0, 20.0, 55.0
    cam, dirv, dist = make_camera(s, target, az, el, lens=lens, fit_points=pts, margin=0.86)
    floor_color = (0.050, 0.065, 0.064) if key != "phone" else (0.066, 0.058, 0.048)
    if key == "door":
        floor_color = (0.055, 0.064, 0.062)
    floor = add_plane(80.0, lo.z - 0.002, make_flat_mat("StudioFloor", floor_color, 0.78))
    # subtle fade backdrop plane behind the object (dark seamless studio)
    key_mult = {"table": 0.80, "chair": 1.40, "bed": 0.72, "phone": 0.85, "nightstand": 1.05, "door": 0.72}.get(key, 1.0)
    rim_mult = {"table": 0.25, "chair": 1.20, "bed": 1.0, "phone": 1.0, "nightstand": 1.0, "door": 0.85}.get(key, 1.0)
    studio_lights(Vector((center.x, center.y, (lo.z + hi.z) * 0.5 + size.z * 0.05)), max(radius, 0.2),
                  warm=1.05, key=key_mult, rim=rim_mult)
    # extra warm kicker for the small telephone dial and nightstand interior
    if key == "phone":
        add_point("Dial_Kicker", (-0.12, -0.34, 0.36), (1.0, 0.78, 0.55), 3.2, 0.10)
        bg = s.world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.028, 0.024, 0.020, 1)
        bg.inputs["Strength"].default_value = 0.7
    elif key == "nightstand":
        add_point("Interior_Kicker", (-0.28, -0.44, 0.34), (1.0, 0.72, 0.46), 5.0, 0.12)
        bg = s.world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (0.018, 0.028, 0.031, 1)
        bg.inputs["Strength"].default_value = 0.8
    render_to(RAW_DIR / f"{key}.png", RES[key])
    print("[render]", key, "camera", [round(v, 2) for v in cam.location], "dist", round(dist, 2))


def scene_group():
    """Small furnished corner: table + chair, bed, bedside cabinet + phone."""
    s = reset()
    s.render.resolution_x, s.render.resolution_y = RES["group"]
    table = import_asset("table", location=(-1.05, 0.15, 0), rot_z=math.radians(-9))
    chair = import_asset("chair", location=(-0.62, -0.72, 0), rot_z=math.radians(152))
    bed = import_asset("bed", location=(1.58, 0.32, 0), rot_z=math.radians(-90))
    stand = import_asset("nightstand", location=(0.30, -0.92, 0), rot_z=math.radians(8))
    phone = import_asset("phone", location=(0.30, -0.92, 0.6235), rot_z=math.radians(-14))
    # floor
    add_plane(18.0, -0.005, make_flat_mat("GroupFloor", (0.056, 0.070, 0.066), 0.82))
    # low back wall to catch light and ground the furniture, far behind
    bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0.2, 2.25, 2.2), rotation=(math.radians(90), 0, 0))
    wall = bpy.context.object; wall.name = "Backdrop_Wall"
    wall.data.materials.append(make_flat_mat("GroupWall", (0.046, 0.061, 0.060), 0.92))
    target = Vector((0.35, -0.05, 0.55))
    pts = []
    for ob in (table, chair, bed, stand, phone):
        pts.extend(world_bounds(ob)[2])
    cam, dirv, dist = make_camera(s, target, -25.0, 21.0, lens=52.0, fit_points=pts, margin=0.90)
    # studio lights scaled for a ~4 m scene
    studio_lights(Vector((0.35, -0.05, 0.75)), 2.4, warm=1.1, key=0.85, rim=1.0)
    add_point("WarmBounce", (1.8, -2.6, 1.6), (1.0, 0.64, 0.38), 55.0, 0.25)
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.018, 0.026, 0.030, 1)
    bg.inputs["Strength"].default_value = 0.7
    render_to(RAW_DIR / "group.png", RES["group"])
    print("[render] group camera", [round(v, 2) for v in cam.location], "dist", round(dist, 2))


def scene_station_door_open():
    """Station FBX + separate door FBX placed on its hinge and swung outward."""
    s = reset()
    key = "station_door_open"
    s.render.resolution_x, s.render.resolution_y = RES[key]
    station = import_asset("station")
    door = import_asset("door", location=(3.175, -4.151, 2.22), rot_z=math.radians(-66.0))
    add_plane(1800.0, -0.245, make_flat_mat("Floor_Snowfield", (0.034, 0.052, 0.074), 0.96))
    # frame the entrance: doorway, open leaf, landing and porch canopy
    pts = list(world_bounds(door)[2])
    pts += [Vector(p) for p in [(3.05, -4.28, 2.15), (4.55, -4.28, 4.50),
                                (2.78, -5.88, 4.52), (4.82, -5.88, 4.52),
                                (2.78, -5.88, 2.05), (4.82, -5.88, 4.70)]]
    target = Vector((3.55, -4.85, 3.15))
    cam, dirv, dist = make_camera(s, target, -37.0, 9.5, lens=48.0, fit_points=pts, margin=0.88)
    add_sun("Moon_Key", (0.42, 0.50, -0.76), (0.64, 0.79, 1.0), 3.35, 14.0)
    add_sun("Ice_Fill", (-0.62, 0.42, -0.32), (0.42, 0.62, 0.80), 1.05, 25.0)
    add_sun("Back_Rim", (-0.28, -0.62, -0.48), (0.58, 0.77, 0.96), 1.85, 12.0)
    add_point("Porch_Lamp", (3.8, -6.35, 4.24), (1.0, 0.52, 0.23), 430.0, 0.28)
    add_point("Door_Lamp", (3.8, -4.65, 4.44), (1.0, 0.55, 0.26), 150.0, 0.18)
    # faint cold bounce inside the painted vestibule so it reads as a cavity
    add_point("Vestibule_Bounce", (3.8, -4.32, 3.85), (0.52, 0.76, 0.86), 34.0, 0.12)
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.007, 0.014, 0.028, 1)
    bg.inputs["Strength"].default_value = 0.55
    render_to(RAW_DIR / "station_door_open.png", RES[key])
    print("[render] station_door_open camera", [round(v, 2) for v in cam.location], "dist", round(dist, 2))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="all")
    args = ap.parse_args(argv)
    keys = ["station", "station_rear", "table", "chair", "bed", "phone", "nightstand", "door",
            "station_door_open", "group"]
    if args.only != "all":
        keys = [k.strip() for k in args.only.split(",") if k.strip()]
    for key in keys:
        if key == "station":
            scene_station(False)
        elif key == "station_rear":
            scene_station(True)
        elif key == "group":
            scene_group()
        elif key == "station_door_open":
            scene_station_door_open()
        else:
            scene_prop(key)
    print("[renders done]")


if __name__ == "__main__":
    main()
