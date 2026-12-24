"""Build + export the seven Antarctic PS1 assets. Run with Blender in background:

  blender -b --factory-startup --python Source/build_models.py

Pass `-- --only table,phone` to rebuild a subset.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from mesh_kit import make_material
from assets_props import build_bed, build_chair, build_nightstand, build_phone, build_table
from assets_door import build_door


ASSET_SPECS = [
    dict(key="station", file="01_Station_Vostok6_Exterior.fbx", obj="SM_Station_Vostok6_Exterior", tex="station.png", title="Станция «Восток-6» — наружный комплекс"),
    dict(key="table", file="02_Table_Lab.fbx", obj="SM_Table_Lab", tex="table.png", title="Лабораторный стол «СТОЛ-04»"),
    dict(key="chair", file="03_Chair_Tube.fbx", obj="SM_Chair_Tube", tex="chair.png", title="Стул на трубчатом каркасе «ИК-12»"),
    dict(key="bed", file="04_Bed_Cot.fbx", obj="SM_Bed_Cot", tex="bed.png", title="Койка «К-07»"),
    dict(key="phone", file="05_Telephone_Rotary.fbx", obj="SM_Telephone_Rotary", tex="phone.png", title="Телефон «ТА-68 / В-6»"),
    dict(key="nightstand", file="06_Nightstand_T19.fbx", obj="SM_Nightstand_T19", tex="nightstand.png", title="Тумбочка «Т-19»"),
    dict(key="door", file="07_Door_Vostok6_Station.fbx", obj="SM_Door_Vostok6_Station", tex="door.png",
         title="Дверь станции «Восток-6» — съёмное полотно",
         units_note="metres, Z-up in Blender, front = -Y, origin on hinge axis at bottom edge, leaf extends +X",
         props={
             "hinge_axis_blender": "Z",
             "hinge_axis_fbx": "Y",
             "open_angle_deg_suggested": -65.0,
             "closed_rotation_z_deg": 0.0,
             "station_hinge_position_blender_m": [3.175, -4.151, 2.22],
             "leaf_size_m": [1.25, 0.075, 2.06],
             "note": "Origin = hinge pivot at door bottom. Rotate around local vertical axis; negative rotation opens outward.",
         }),
]


def _reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 1.0
    s.unit_settings.length_unit = "METERS"


def _builder(key):
    if key == "station":
        from assets_station import build_station
        return build_station
    return {"table": build_table, "chair": build_chair, "bed": build_bed,
            "phone": build_phone, "nightstand": build_nightstand, "door": build_door}[key]


def _stats(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    coords = [v.co.copy() for v in mesh.vertices]
    lo = Vector((min(c.x for c in coords), min(c.y for c in coords), min(c.z for c in coords)))
    hi = Vector((max(c.x for c in coords), max(c.y for c in coords), max(c.z for c in coords)))
    dims = hi - lo
    return {
        "vertices": len(mesh.vertices),
        "triangles": len(mesh.loop_triangles),
        "polygons_before_triangulation": len(mesh.polygons),
        "materials": len(mesh.materials),
        "uv_layers": len(mesh.uv_layers),
        "bounds_min": [round(v, 4) for v in lo],
        "bounds_max": [round(v, 4) for v in hi],
        "dimensions_m": [round(v, 4) for v in dims],
    }


def build_one(spec, meta, only=False):
    t0 = time.time()
    _reset()
    b = _builder(spec["key"])(meta)
    tex_path = ROOT / "Textures" / spec["tex"]
    mat = make_material(f"M_{spec['key']}_PS1_Atlas", str(tex_path))
    obj = b.to_object(spec["obj"], mat)
    obj["asset"] = spec["title"]
    obj["style"] = "PS1 / low-poly / 1 atlas / point-filtered"
    obj["units"] = spec.get("units_note", "metres, Z-up in Blender, front = -Y, origin on floor at footprint centre")
    for pk, pv in spec.get("props", {}).items():
        obj[pk] = pv
    # select only this mesh for export
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # validate the created mesh
    if obj.data.validate(verbose=False):
        print(f"[warn] mesh.validate changed {spec['key']}")
    obj.data.update()
    st = _stats(obj)
    out_path = ROOT / "FBX" / spec["file"]
    out_path.parent.mkdir(exist_ok=True)
    common = dict(
        filepath=str(out_path), use_selection=True, object_types={"MESH"},
        global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS",
        axis_forward="-Z", axis_up="Y", bake_space_transform=False,
        use_mesh_modifiers=True, mesh_smooth_type="FACE", use_triangles=True,
        use_tspace=False, add_leaf_bones=False, bake_anim=False,
        path_mode="COPY", embed_textures=True, use_custom_props=True,
    )
    bpy.ops.export_scene.fbx(**common)
    st.update({"key": spec["key"], "title": spec["title"], "file": f"FBX/{spec['file']}",
               "object": spec["obj"], "texture": spec["tex"], "texture_px": meta[spec["key"]]["size"],
               "fbx_bytes": out_path.stat().st_size, "build_seconds": round(time.time() - t0, 2)})
    print(f"[built] {spec['key']}: {st['triangles']} tris, {st['vertices']} verts, "
          f"{st['dimensions_m']} m, fbx {st['fbx_bytes']/1024:.0f} KiB")
    return st, obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args(argv)
    only_keys = {k.strip() for k in args.only.split(",") if k.strip()}
    meta = json.loads((HERE / "atlas_meta.json").read_text(encoding="utf-8"))
    specs = [s for s in ASSET_SPECS if not only_keys or s["key"] in only_keys]
    report_path = HERE / "build_report.json"
    old = {}
    if report_path.exists():
        try:
            old = {x["key"]: x for x in json.loads(report_path.read_text(encoding="utf-8"))}
        except Exception:
            old = {}
    for spec in specs:
        st, _ = build_one(spec, meta)
        old[spec["key"]] = st
    ordered = [old[s["key"]] for s in ASSET_SPECS if s["key"] in old]
    report_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[done] build report:", report_path)


if __name__ == "__main__":
    main()
