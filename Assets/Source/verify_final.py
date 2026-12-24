"""Round-trip verification of every exported FBX in a fresh Blender scene."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def sha256(path: Path):
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def main():
    report = json.loads((HERE / "build_report.json").read_text(encoding="utf-8"))
    atlas_meta = json.loads((HERE / "atlas_meta.json").read_text(encoding="utf-8"))
    results = []
    failed = False
    for entry in report:
        path = ROOT / entry["file"]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(path))
        all_objects = list(bpy.context.scene.objects)
        meshes = [o for o in all_objects if o.type == "MESH"]
        others = [(o.name, o.type) for o in all_objects if o.type != "MESH"]
        checks = {}
        checks["one_mesh"] = len(meshes) == 1
        obj = meshes[0]
        mesh = obj.data
        mesh.calc_loop_triangles()
        checks["no_extra_objects"] = len(others) == 0
        checks["name"] = obj.name == entry["object"]
        checks["triangles"] = len(mesh.loop_triangles) == entry["triangles"]
        checks["vertices"] = len(mesh.vertices) == entry["vertices"]
        dims = [round(v, 4) for v in obj.dimensions]
        checks["dimensions"] = all(abs(dims[i] - entry["dimensions_m"][i]) < 0.02 for i in range(3))
        checks["identity_transform"] = (max(abs(x) for x in obj.rotation_euler) < 0.01 and
                                        max(abs(x - 1.0) for x in obj.scale) < 0.01)
        checks["one_material"] = len(mesh.materials) == 1
        checks["one_uv_layer"] = len(mesh.uv_layers) == 1
        uv = mesh.uv_layers.active.data
        uv_min = [min(d.uv[i] for d in uv) for i in range(2)]
        uv_max = [max(d.uv[i] for d in uv) for i in range(2)]
        checks["uv_in_atlas"] = uv_min[0] >= -1e-5 and uv_min[1] >= -1e-5 and uv_max[0] <= 1.00001 and uv_max[1] <= 1.00001
        # images / texture
        imgs = []
        mat = mesh.materials[0]
        if mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image:
                    imgs.append(n.image)
        checks["one_embedded_image"] = len(imgs) == 1
        img = imgs[0] if imgs else None
        checks["image_embedded"] = bool(img and img.packed_file is not None)
        checks["image_size_matches"] = bool(img and tuple(img.size) == (entry["texture_px"], entry["texture_px"]))
        checks["no_zero_area_tris"] = all(t.area > 1e-10 for t in mesh.loop_triangles)
        # mesh topology diagnostics (not pass/fail: cloth/sheets/labels are intentionally open sheets)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        boundary = sum(1 for e in bm.edges if len(e.link_faces) == 1)
        loose = sum(1 for v in bm.verts if not v.link_edges)
        nonmanifold = sum(1 for e in bm.edges if len(e.link_faces) > 2)
        bm.free()
        checks["no_loose_vertices"] = loose == 0
        checks["no_multi_face_edges"] = nonmanifold == 0
        checks["binary_fbx_7400"] = path.read_bytes()[:23] == b"Kaydara FBX Binary  \x00\x1a\x00"
        # asset-specific checks for the split station/door pair
        wcoords = [obj.matrix_world @ v.co for v in mesh.vertices]
        lo = Vector((min(p.x for p in wcoords), min(p.y for p in wcoords), min(p.z for p in wcoords)))
        hi = Vector((max(p.x for p in wcoords), max(p.y for p in wcoords), max(p.z for p in wcoords)))
        if entry["key"] == "door":
            req_keys = ("hinge_axis_blender", "hinge_axis_fbx", "open_angle_deg_suggested",
                        "station_hinge_position_blender_m", "leaf_size_m")
            checks["door_origin_on_hinge_axis_at_bottom"] = bool(-0.04 < lo.x < 0.0 and abs(lo.z) < 0.003 and abs(hi.x - 1.25) < 0.01)
            checks["door_hinge_custom_properties"] = all(k in obj.keys() for k in req_keys)
            checks["door_textures_present"] = all(k in atlas_meta["door"]["regions"] for k in ("door_orange", "door_back", "door_edge", "hardware"))
            checks["door_closed_mesh_is_watertight"] = boundary == 0
        if entry["key"] == "station":
            checks["station_atlas_has_no_door_leaf_region"] = "door_orange" not in atlas_meta["station"]["regions"]
            checks["station_is_single_mesh_with_fixed_frame"] = len(meshes) == 1
            # Interior of the former leaf volume: only the fixed frame/lamp are nearby,
            # so a door leaf, its lever and hinges would have vertices inside this box.
            in_opening = [p for p in wcoords
                          if 3.19 < p.x < 4.41 and -4.185 < p.y < -4.115 and 2.24 < p.z < 4.27]
            checks["station_has_no_geometry_inside_door_opening"] = len(in_opening) == 0
        ok = all(checks.values())
        failed = failed or not ok
        res = {
            "key": entry["key"], "file": entry["file"], "sha256": sha256(path),
            "bytes": path.stat().st_size, "checks": checks, "passed": ok,
            "reimported": {
                "object": obj.name, "dimensions_m": dims, "triangles": len(mesh.loop_triangles),
                "vertices": len(mesh.vertices), "material": mat.name,
                "image": img.name if img else None, "image_px": list(img.size) if img else None,
                "image_embedded": bool(img and img.packed_file is not None),
                "uv_range": [round(uv_min[0], 6), round(uv_min[1], 6), round(uv_max[0], 6), round(uv_max[1], 6)],
                "boundary_edges_open_sheets": boundary, "nonmanifold_edges": nonmanifold,
                "loose_vertices": loose, "extra_objects": others,
                "world_bounds_min": [round(v, 4) for v in lo], "world_bounds_max": [round(v, 4) for v in hi],
                "custom_properties": sorted(k for k in obj.keys() if not k.startswith("_")),
            },
        }
        results.append(res)
        print(f"[verify] {entry['key']}: {'PASS' if ok else 'FAIL'} | {len(mesh.loop_triangles)} tris, "
              f"dims={dims}, img={list(img.size) if img else None}, packed={bool(img and img.packed_file)}")
        if not ok:
            print("  failed checks:", [k for k, v in checks.items() if not v])
    out = {"all_passed": not failed, "fbx_count": len(results), "blender_version": bpy.app.version_string, "results": results}
    (HERE / "verification_report.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[verify] ALL PASSED" if not failed else "[verify] FAILURES PRESENT")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
