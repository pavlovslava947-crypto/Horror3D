"""Geometry builders for the five hand-placed props (runs inside Blender)."""
from __future__ import annotations

import math
import random

from mathutils import Euler, Matrix, Vector

from mesh_kit import MeshBuilder


def _cyl(b: MeshBuilder, p0, p1, r, region, sides=6, *, r1=None, cap_start=None, cap_end=None,
         smooth=True, angle_offset=0.0):
    b.cylinder(p0, p1, r, r if r1 is None else r1, sides, region,
               cap_start=cap_start if cap_start is not None else region,
               cap_end=cap_end if cap_end is not None else region,
               smooth=smooth, angle_offset=angle_offset)


def _pipe(b: MeshBuilder, pts, r, region, sides=6, *, caps=True, smooth=True):
    b.tube(pts, r, sides, region, caps=caps, smooth=smooth)


# ==========================================================================
# TABLE
# ==========================================================================
def build_table(meta):
    b = MeshBuilder("table", meta)
    # --- top slab ---------------------------------------------------------
    b.beveled_box((0, 0, 0.740), (1.34, 0.70, 0.045), 0.011, "edge_lam",
                  top_region="top_lam", side_region="edge_lam", bottom_region="under_wood")
    # --- steel apron / frame under the top --------------------------------
    fy = 0.300
    b.box((-0.185, -fy, 0.688), (0.765, 0.035, 0.055), "frame_steel")
    b.box((0.010, fy, 0.688), (1.18, 0.035, 0.055), "frame_steel")
    b.box((-0.590, 0.0, 0.688), (0.035, 0.60, 0.055), "frame_steel")
    b.box((0.610, -0.015, 0.688), (0.035, 0.57, 0.055), "frame_steel")
    b.beam((-0.58, -0.28, 0.688), (0.22, -0.28, 0.688), 0.03, 0.03, "frame_steel", up_ref=(0, 0, 1))
    # --- drawer pedestal --------------------------------------------------
    b.box((0.43, 0.0, 0.478), (0.40, 0.56, 0.44), "drawer_body")
    # a small recessed kick strip under the pedestal
    b.box((0.43, -0.271, 0.267), (0.34, 0.035, 0.036), "frame_steel")
    for i, zc in enumerate((0.631, 0.496, 0.361)):
        b.box((0.43, -0.292, zc), (0.365, 0.026, 0.119), "drawer_body",
              faces={"front": f"drawer_face_{i+1}", "top": "drawer_body", "bottom": "drawer_body",
                     "left": "drawer_body", "right": "drawer_body", "back": "drawer_body"})
        # bent steel pull: bar + two stand-offs
        hx0, hx1 = 0.43 - 0.055, 0.43 + 0.055
        hz0 = zc + (0.006 if i == 2 else 0.0)
        hz1 = zc
        _cyl(b, (hx0, -0.326, hz0), (hx1, -0.326, hz1), 0.0085, "hardware", 6, smooth=True)
        _cyl(b, (0.43 - 0.045, -0.304, zc), (0.43 - 0.045, -0.326, hz0 if False else zc), 0.007, "hardware", 5)
        _cyl(b, (0.43 + 0.045, -0.304, zc), (0.43 + 0.045, -0.326, hz1), 0.007, "hardware", 5)
    # --- legs and stretchers ---------------------------------------------
    legs = [(-0.585, -0.300, 0.025, 0.715), (-0.585, 0.300, 0.025, 0.715),
            (0.605, 0.300, 0.025, 0.715), (0.605, -0.285, 0.025, 0.263)]
    for lx, ly, z0, z1 in legs:
        b.beam((lx, ly, z0), (lx, ly, z1), 0.046, 0.046, "frame_steel", up_ref=(0, 1, 0))
        b.box((lx, ly, 0.013), (0.068, 0.068, 0.026), "rubber")
        # little collar/ferrule above the foot
        b.box((lx, ly, 0.032), (0.054, 0.054, 0.016), "hardware")
    # side stretchers, front and back stretchers at footrest height
    b.beam((-0.585, -0.300, 0.160), (-0.585, 0.300, 0.160), 0.035, 0.032, "frame_steel", up_ref=(0, 0, 1))
    b.beam((0.605, 0.300, 0.160), (0.605, -0.285, 0.160), 0.035, 0.032, "frame_steel", up_ref=(0, 0, 1))
    b.beam((-0.585, -0.300, 0.175), (0.605, -0.285, 0.175), 0.035, 0.032, "frame_steel", up_ref=(0, 0, 1))
    b.beam((-0.585, 0.300, 0.160), (0.605, 0.300, 0.160), 0.035, 0.030, "frame_steel", up_ref=(0, 0, 1))
    # diagonal brace on the left end for an industrial silhouette
    b.beam((-0.585, -0.300, 0.18), (-0.585, 0.300, 0.56), 0.025, 0.022, "frame_steel", up_ref=(1, 0, 0))
    # footrest rubber corrugation: two short sleeves
    for x in (-0.25, 0.10):
        _cyl(b, (x - 0.045, -0.300, 0.175), (x + 0.045, -0.300, 0.175), 0.029, "hardware", 8)
    # --- modesty panel at the rear of the knee well -----------------------
    b.box((-0.18, 0.303, 0.485), (0.76, 0.022, 0.30), "panel_back",
          faces={"front": "panel_back", "back": "panel_back", "top": "frame_steel",
                 "bottom": "frame_steel", "left": "frame_steel", "right": "frame_steel"})
    # --- paper inventory label on the front apron -------------------------
    lx, lz = -0.475, 0.686
    b.quad([(lx, -0.3205, lz - 0.025), (lx + 0.21, -0.3205, lz - 0.025),
            (lx + 0.21, -0.3205, lz + 0.025), (lx, -0.3205, lz + 0.025)],
           "label_desk", normal=(0, -1, 0))
    return b


# ==========================================================================
# CHAIR
# ==========================================================================
def build_chair(meta):
    b = MeshBuilder("chair", meta)
    # --- padded seat ------------------------------------------------------
    b.beveled_box((0, -0.010, 0.455), (0.430, 0.420, 0.078), 0.035, "vinyl_side",
                  top_region="vinyl_seat", side_region="vinyl_side", bottom_region="vinyl_side")
    # pressed steel seat pan
    b.box((0, -0.010, 0.405), (0.395, 0.390, 0.022), "frame_steel")
    # two pressed ribs on the pan's front edge
    b.box((0, -0.205, 0.402), (0.34, 0.025, 0.014), "frame_steel")

    # --- tubular frame ----------------------------------------------------
    FR = "frame_steel"
    # front legs
    for sx in (-1, 1):
        _pipe(b, [(sx * 0.185, -0.170, 0.417), (sx * 0.205, -0.215, 0.030)], 0.0185, FR, 6)
        _cyl(b, (sx * 0.205, -0.215, 0.000), (sx * 0.205, -0.215, 0.033), 0.0275, "rubber", 8, r1=0.0225, smooth=False)
    # rear legs continuing up into the backrest frame
    for sx in (-1, 1):
        pts = [(sx * 0.205, 0.205, 0.028), (sx * 0.188, 0.174, 0.420),
               (sx * 0.176, 0.254, 0.690), (sx * 0.156, 0.286, 0.873)]
        b.tube(pts, 0.0185, 6, FR, caps=True, smooth=True)
        _cyl(b, (sx * 0.205, 0.205, 0.000), (sx * 0.205, 0.205, 0.033), 0.0275, "rubber", 8, r1=0.0225, smooth=False)
    # stretchers: front, rear, two sides
    _pipe(b, [(-0.196, -0.199, 0.190), (0.196, -0.199, 0.190)], 0.0165, FR, 6)
    _pipe(b, [(-0.202, 0.195, 0.180), (0.202, 0.195, 0.180)], 0.0160, FR, 6)
    for sx in (-1, 1):
        _pipe(b, [(sx * 0.201, -0.196, 0.155), (sx * 0.201, 0.192, 0.155)], 0.0155, FR, 6)
        # seat side rails
        _pipe(b, [(sx * 0.185, -0.170, 0.416), (sx * 0.183, 0.171, 0.414)], 0.0160, FR, 6)
    # backrest cross tubes behind the cushion
    _pipe(b, [(-0.173, 0.256, 0.700), (0.173, 0.256, 0.700)], 0.0160, FR, 6)
    _pipe(b, [(-0.155, 0.286, 0.872), (0.155, 0.286, 0.872)], 0.0160, FR, 6)

    # --- backrest cushion -------------------------------------------------
    b.beveled_box((0.0, 0.225, 0.785), (0.400, 0.060, 0.242), 0.032, "vinyl_side",
                  top_region=None, side_region="vinyl_side", bottom_region=None, rot=(-0.16, 0, 0))
    # The large front panel of the cushion gets its own slightly proud decal
    # quad so the worn vinyl/stencil texture stays readable and unmistakable.
    rx = -0.16
    bc = Vector((0.0, 0.225, 0.785))
    def bpoint(lx, ly, lz):
        yy = ly * math.cos(rx) - lz * math.sin(rx)
        zz = ly * math.sin(rx) + lz * math.cos(rx)
        return Vector((lx, bc.y + yy, bc.z + zz))
    front_n = Vector((0.0, -math.cos(rx), -math.sin(rx)))
    b.quad([bpoint(-0.186, -0.0315, -0.105), bpoint(0.186, -0.0315, -0.105),
            bpoint(0.186, -0.0315, 0.105), bpoint(-0.186, -0.0315, 0.105)],
           "vinyl_back", normal=front_n)
    # round bolt heads at the seat-pan pivots and backrest attachments
    for sx in (-1, 1):
        _cyl(b, (sx * 0.188, 0.170, 0.412), (sx * 0.199, 0.170, 0.412), 0.012, "hardware", 6)
        _cyl(b, (sx * 0.178, 0.247, 0.692), (sx * 0.190, 0.247, 0.692), 0.011, "hardware", 6)
        _cyl(b, (sx * 0.157, 0.270, 0.870), (sx * 0.168, 0.270, 0.870), 0.011, "hardware", 6)
    # folded/torn corner of vinyl on the right-front of the seat
    # (matches the painted hole in vinyl_seat, maps x=+0.09, y=-0.11)
    b.tri([(0.128, -0.133, 0.4955), (0.112, -0.078, 0.4965), (0.079, -0.104, 0.5110)],
          "foam", normal=(0.15, -0.1, 1.0))
    b.tri([(0.128, -0.133, 0.4957), (0.079, -0.104, 0.5112), (0.133, -0.122, 0.4970)],
          "vinyl_side", normal=(0.0, 0.0, 1.0))
    return b


# ==========================================================================
# BED
# ==========================================================================
def build_bed(meta):
    b = MeshBuilder("bed", meta)
    FR, RU, HW, RB = "frame_paint", "rust_bed", "hardware", "rubber"
    post_x, post_y = 0.452, 0.952
    head_top, foot_top = 0.975, 0.745
    # --- iron bedstead ----------------------------------------------------
    for sx in (-1, 1):
        # head post with finial
        _cyl(b, (sx * post_x, post_y, 0.030), (sx * post_x, post_y, head_top), 0.026, FR, 8, r1=0.024, smooth=True)
        b.superellipsoid((sx * post_x, post_y, head_top + 0.027), (0.070, 0.070, 0.072), FR, FR,
                         seg_u=8, seg_v=3, exponent=1.0, smooth=True)
        # foot post with finial
        _cyl(b, (sx * post_x, -post_y, 0.030), (sx * post_x, -post_y, foot_top), 0.026, FR, 8, r1=0.024, smooth=True)
        b.superellipsoid((sx * post_x, -post_y, foot_top + 0.024), (0.064, 0.064, 0.066), FR, FR,
                         seg_u=8, seg_v=3, exponent=1.0, smooth=True)
        # caster feet
        for yy in (post_y, -post_y):
            _cyl(b, (sx * post_x, yy, 0.000), (sx * post_x, yy, 0.045), 0.038, RB, 8, r1=0.032, smooth=False)
        # side rails (upper and lower)
        _pipe(b, [(sx * post_x, -post_y, 0.425), (sx * post_x, post_y, 0.425)], 0.025, FR, 8)
        _pipe(b, [(sx * post_x, -post_y, 0.265), (sx * post_x, post_y, 0.265)], 0.019, FR, 6)
        # middle stile
        _pipe(b, [(sx * post_x, -0.01, 0.265), (sx * post_x, -0.01, 0.420)], 0.013, FR, 6)
    # headboard: double top rail + vertical bars
    _pipe(b, [(-post_x, post_y, 0.944), (post_x, post_y, 0.944)], 0.024, FR, 8)
    _pipe(b, [(-post_x, post_y, 0.668), (post_x, post_y, 0.668)], 0.017, FR, 6)
    _pipe(b, [(-post_x, post_y, 0.340), (post_x, post_y, 0.340)], 0.016, FR, 6)
    for bx in (-0.318, -0.160, 0.0, 0.160, 0.318):
        _pipe(b, [(bx, post_y, 0.668), (bx, post_y, 0.944)], 0.0105, FR, 5)
    # small decorative arches / rings at head top corners (bolted collars)
    for sx in (-1, 1):
        _cyl(b, (sx * post_x, post_y - 0.028, 0.944), (sx * post_x, post_y + 0.028, 0.944), 0.032, HW, 8)
        _cyl(b, (sx * post_x, post_y - 0.028, 0.668), (sx * post_x, post_y + 0.028, 0.668), 0.024, HW, 6)
    # footboard: top rail, mid rail, vertical bars
    _pipe(b, [(-post_x, -post_y, 0.714), (post_x, -post_y, 0.714)], 0.024, FR, 8)
    _pipe(b, [(-post_x, -post_y, 0.505), (post_x, -post_y, 0.505)], 0.017, FR, 6)
    for bx in (-0.318, -0.160, 0.0, 0.160, 0.318):
        _pipe(b, [(bx, -post_y, 0.505), (bx, -post_y, 0.714)], 0.0105, FR, 5)
    for sx in (-1, 1):
        _cyl(b, (sx * post_x, -post_y - 0.028, 0.714), (sx * post_x, -post_y + 0.028, 0.714), 0.032, HW, 8)
        _cyl(b, (sx * post_x, -post_y - 0.028, 0.505), (sx * post_x, -post_y + 0.028, 0.505), 0.024, HW, 6)
    # --- bed base: wooden/metal slats + two support rails ----------------
    for sy in (-0.75, -0.38, 0.0, 0.38, 0.75):
        b.box((0.0, sy, 0.382), (0.84, 0.052, 0.030), FR)
    for sx in (-0.27, 0.27):
        b.box((sx, 0.0, 0.363), (0.035, 1.83, 0.035), FR)
    # --- mattress ---------------------------------------------------------
    b.beveled_box((0.0, -0.005, 0.4975), (0.880, 1.880, 0.185), 0.045, "mattress_side",
                  top_region="mattress_top", side_region="mattress_side", bottom_region="mattress_side")
    # --- rumpled sheet on the top half, with draped sides ----------------
    x0, x1 = -0.432, 0.432
    ys = [0.30 + (0.935 - 0.30) * (j / 7) for j in range(8)]
    xs = [x0 + (x1 - x0) * (i / 6) for i in range(7)]
    def sheet_z(x, y):
        z = 0.594 + 0.0065 * math.sin(x * 17.0 + y * 5.0) + 0.0045 * math.cos(y * 24.0 - x * 3.0)
        z += 0.004 * math.sin(y * 9.0 + 0.7)
        z -= 0.035 * (abs(x) / 0.432) ** 8
        z -= 0.018 * max(0.0, (y - 0.86) / 0.08) ** 2
        return z
    rows = [[(x, y, sheet_z(x, y)) for x in xs] for y in ys]
    b.grid(rows, "sheet_top", smooth=True)
    # hanging sheet sides (top edge -> ruffled bottom edge)
    for sx, flip in ((-1, False), (1, True)):
        top = [(sx * 0.432, y, sheet_z(sx * 0.432, y)) for y in ys]
        mid = [(sx * 0.438, y, 0.545 + 0.008 * math.sin(y * 28 + sx)) for y in ys]
        bot = [(sx * 0.428 + 0.007 * math.sin(y * 35 + sx), y, 0.445 + 0.018 * math.sin(y * 24 + sx * 0.8 + 0.4)) for y in ys]
        side_rows = [top, mid, bot]
        nr, nc = 3, len(ys)
        uvs = []
        for j in range(nr):
            row_uv = []
            for i in range(nc):
                u = i / (nc - 1)
                v = 1.0 - j / (nr - 1)
                row_uv.append(b.uv("sheet_ruffle", u, v))
            uvs.append(row_uv)
        b.grid(side_rows, "sheet_ruffle", smooth=True, uvs=uvs, flip=flip)
    # rolled sheet hem across the head of the bed
    _pipe(b, [(-0.43, 0.927, 0.595), (-0.22, 0.938, 0.602), (0.02, 0.933, 0.600), (0.24, 0.939, 0.603), (0.43, 0.928, 0.596)],
          0.019, "sheet_ruffle", 6, smooth=True)
    # --- pillow -----------------------------------------------------------
    b.beveled_box((0.0, 0.712, 0.649), (0.640, 0.355, 0.120), 0.050, "pillow_side",
                  top_region="pillow_top", side_region="pillow_side", bottom_region="pillow_side",
                  rot=(0.035, 0.0, 0.055))
    # --- wool blanket: top + folded band + draped sides/foot -------------
    by0, by1 = -0.972, 0.396
    bx0, bx1 = -0.473, 0.473
    bn = 14
    bxs = [bx0 + (bx1 - bx0) * (i / 6) for i in range(7)]
    bys = [by0 + (by1 - by0) * (j / bn) for j in range(bn + 1)]
    def bl_z(x, y):
        return 0.607 + 0.0045 * math.sin(x * 22.0 + y * 2.5) + 0.004 * math.sin(y * 11.0 + 0.4) + 0.003 * math.cos(y * 27.0 - x * 5.0)
    top_rows = [[(x, y, bl_z(x, y)) for x in bxs] for y in bys]
    b.grid(top_rows, "blanket_top", smooth=True)
    # side drapes (3 rings each: top, bulge, hem)
    for sx, flip in ((-1, False), (1, True)):
        rows_s = []
        r0 = [(sx * 0.476, y, bl_z(sx * 0.473, y)) for y in bys]
        r1 = [(sx * 0.493, y, 0.475 + 0.012 * math.sin(y * 19.0 + sx * 1.2)) for y in bys]
        r2 = [(sx * 0.483 + 0.008 * math.sin(y * 29 + sx), y, 0.335 + 0.020 * math.sin(y * 22 + 0.7 + sx * 0.5) + 0.008 * math.sin(y * 41)) for y in bys]
        rows_s = [r0, r1, r2]
        uvs = []
        for j in range(3):
            uvs.append([b.uv("blanket_side", i / (len(bys) - 1), 1.0 - j / 2.0) for i in range(len(bys))])
        b.grid(rows_s, "blanket_side", smooth=True, uvs=uvs, flip=flip)
    # foot drape (columns across x, rows top->hem), facing -Y so flip
    fr0 = [(x, by0, bl_z(x, by0)) for x in bxs]
    fr1 = [(x, by0 - 0.018, 0.475 + 0.010 * math.sin(x * 24)) for x in bxs]
    fr2 = [(x, by0 - 0.008 + 0.007 * math.sin(x * 31 + 0.5), 0.336 + 0.018 * math.sin(x * 25 + 0.2) + 0.006 * math.cos(x * 43)) for x in bxs]
    uvs_f = []
    for j in range(3):
        uvs_f.append([b.uv("blanket_side", i / (len(bxs) - 1), 1.0 - j / 2.0) for i in range(len(bxs))])
    b.grid([fr0, fr1, fr2], "blanket_side", smooth=True, uvs=uvs_f, flip=True)
    # folded top band of the blanket (four rows for a rounded roll)
    fx = [-0.466 + 0.932 * (i / 6) for i in range(7)]
    f_rows = []
    for y, bulge in ((0.232, 0.0), (0.276, 0.022), (0.350, 0.024), (0.396, 0.008), (0.416, -0.002)):
        row = []
        for x in fx:
            z = 0.611 + bulge + 0.006 * math.sin(x * 27 + y * 8) + 0.004 * math.sin(y * 34)
            # rounded ends of the fold
            z -= 0.008 * (abs(x) / 0.45) ** 8
            row.append((x, y, z))
        f_rows.append(row)
    b.grid(f_rows, "blanket_fold", smooth=True)
    # little wool label sewn near the right-hand foot corner of the blanket
    lx0, lx1, lz0, lz1, ly = 0.150, 0.244, 0.408, 0.442, -0.997
    b.quad([(lx0, ly, lz0), (lx1, ly, lz0), (lx1, ly, lz1), (lx0, ly, lz1)],
           "blanket_label", normal=(0, -1, 0))
    # --- inventory plate on the top footboard rail ------------------------
    tx0, tx1, tz0, tz1, ty = -0.255, -0.155, 0.700, 0.731, -0.982
    b.box(((tx0 + tx1) / 2, ty, (tz0 + tz1) / 2), (tx1 - tx0, 0.008, tz1 - tz0), "tag_bed",
          faces={"front": "tag_bed", "back": "hardware", "top": "hardware", "bottom": "hardware",
                 "left": "hardware", "right": "hardware"})
    return b


# ==========================================================================
# BEDSIDE CABINET
# ==========================================================================
def build_nightstand(meta):
    b = MeshBuilder("nightstand", meta)
    E = "edge_wood"
    # --- top slab with rounded edges --------------------------------------
    b.beveled_box((0, 0, 0.604), (0.540, 0.456, 0.038), 0.012, E,
                  top_region="top_lam", side_region=E, bottom_region=E)
    # --- carcass panels ---------------------------------------------------
    # left side
    b.box((-0.235, 0.0, 0.333), (0.030, 0.420, 0.500), E,
          faces={"left": "side_lam", "right": "interior_back", "front": E, "back": "back_panel",
                 "top": E, "bottom": E})
    # right side
    b.box((0.235, 0.0, 0.333), (0.030, 0.420, 0.500), E,
          faces={"right": "side_lam", "left": "interior_back", "front": E, "back": "back_panel",
                 "top": E, "bottom": E})
    # back panel
    b.box((0.0, 0.1975, 0.333), (0.464, 0.025, 0.500), "back_panel",
          faces={"back": "back_panel", "front": "interior_back", "top": E, "bottom": E,
                 "left": E, "right": E})
    # bottom board and base apron
    b.box((0.0, 0.0, 0.090), (0.440, 0.390, 0.025), "shelf_wood",
          faces={"top": "interior_back", "bottom": E, "front": E, "back": "interior_back",
                 "left": E, "right": E})
    # drawer / cupboard divider
    b.box((0.0, -0.004, 0.447), (0.440, 0.388, 0.028), "shelf_wood",
          faces={"front": E, "back": "interior_back", "top": "shelf_wood", "bottom": "shelf_wood",
                 "left": "interior_back", "right": "interior_back"})
    # inner shelf
    b.box((0.0, -0.004, 0.285), (0.438, 0.380, 0.022), "shelf_wood",
          faces={"front": E, "back": "interior_back", "top": "shelf_wood", "bottom": "interior_back",
                 "left": "interior_back", "right": "interior_back"})
    # plinth aprons under the bottom board
    b.box((0.0, -0.196, 0.083), (0.44, 0.030, 0.036), E)
    b.box((-0.236, 0.0, 0.083), (0.028, 0.392, 0.036), E)
    b.box((0.236, 0.0, 0.083), (0.028, 0.392, 0.036), E)
    b.box((0.0, 0.200, 0.083), (0.44, 0.024, 0.036), E)
    # --- legs -------------------------------------------------------------
    for lx, ly in ((-0.207, -0.168), (0.207, -0.168), (-0.207, 0.172), (0.207, 0.172)):
        b.box((lx, ly, 0.042), (0.056, 0.056, 0.084), "leg_lam")
        b.box((lx, ly, 0.010), (0.066, 0.066, 0.020), "hardware")
    # --- drawer face and pull --------------------------------------------
    b.box((0.0, -0.216, 0.512), (0.432, 0.028, 0.136), E,
          faces={"front": "drawer_face", "back": "interior_back", "top": E, "bottom": E,
                 "left": E, "right": E})
    _cyl(b, (-0.060, -0.250, 0.512), (0.060, -0.250, 0.512), 0.0075, "hardware", 6)
    for sx in (-1, 1):
        _cyl(b, (sx * 0.044, -0.230, 0.512), (sx * 0.044, -0.250, 0.512), 0.0070, "hardware", 5)
    # --- cupboard door, ajar by 12.6 degrees ------------------------------
    hx, hy, hz = -0.218, -0.224, 0.2678
    theta = -0.220
    dpx, dpy = 0.216, 0.0
    dcx = hx + dpx * math.cos(theta) - dpy * math.sin(theta)
    dcy = hy + dpx * math.sin(theta) + dpy * math.cos(theta)
    b.box((dcx, dcy, hz), (0.432, 0.026, 0.298), E,
          faces={"front": "door_face", "back": "interior_back", "top": E, "bottom": E,
                 "left": E, "right": E}, rot=(0, 0, theta))
    def door_point(lx, ly, lz=0.0):
        return (hx + lx * math.cos(theta) - ly * math.sin(theta),
                hy + lx * math.sin(theta) + ly * math.cos(theta), hz + lz)
    # bent latch handle near the free edge
    p0 = door_point(0.166, -0.013, 0.0)
    p1 = door_point(0.166, -0.040, 0.0)
    p2 = door_point(0.130, -0.040, 0.0)
    _cyl(b, p0, p1, 0.010, "hardware", 8)
    _cyl(b, p1, p2, 0.008, "hardware", 6)
    # latch backplate
    pc = door_point(0.166, -0.012, 0.0)
    b.box(pc, (0.030, 0.010, 0.066), "hardware", rot=(0, 0, theta))
    # two hinge knuckles on the left edge
    for hzz in (-0.085, 0.085):
        _cyl(b, (hx, hy - 0.004, hz + hzz - 0.034), (hx, hy - 0.004, hz + hzz + 0.034), 0.012, "hardware", 6)
        # hinge leaf on the door surface
        leaf = door_point(0.026, -0.0145, hzz)
        b.box(leaf, (0.058, 0.008, 0.040), "hardware", rot=(0, 0, theta))
    # --- inside the cupboard: enamel mug + folded linen -------------------
    mz = 0.2965
    mx, my = 0.074, -0.052
    _cyl(b, (mx, my, mz), (mx, my, mz + 0.085), 0.041, "mug_outer", 10, r1=0.046, cap_start="mug_outer", cap_end=None, smooth=True)
    # flat top disc: rim + tea (painted as a radial top)
    b.cylinder((mx, my, mz + 0.085), (mx, my, mz + 0.0865), 0.0465, 0.0465, 10, "mug_outer",
               cap_start=None, cap_end="mug_top", smooth=False)
    # handle arc on +X side
    hpts = []
    for k in range(9):
        a = math.radians(-78 + 156 * k / 8)
        hpts.append((mx + 0.047 + 0.031 * math.cos(a), my, mz + 0.043 + 0.033 * math.sin(a)))
    b.tube(hpts, 0.0065, 5, "mug_outer", caps=True, smooth=True)
    # two folded linen layers on the upper shelf
    b.beveled_box((-0.095, 0.005, 0.3095), (0.185, 0.155, 0.027), 0.008, "cloth",
                  top_region="cloth", side_region="cloth", bottom_region="cloth", smooth=False)
    b.beveled_box((-0.090, 0.004, 0.3355), (0.176, 0.147, 0.027), 0.010, "cloth",
                  top_region="cloth", side_region="cloth", bottom_region="cloth", rot=(0, 0, 0.07), smooth=False)
    # --- towel rail on the right side -------------------------------------
    for yy in (-0.112, 0.112):
        _cyl(b, (0.250, yy, 0.492), (0.282, yy, 0.492), 0.0075, "hardware", 6)
    _cyl(b, (0.283, -0.145, 0.492), (0.283, 0.145, 0.492), 0.010, "towel_rail", 8, smooth=True)
    # --- inventory label on the right side --------------------------------
    b.quad([(0.2512, -0.078, 0.158), (0.2512, 0.032, 0.158), (0.2512, 0.032, 0.194), (0.2512, -0.078, 0.194)],
           "label_nightstand", normal=(1, 0, 0))
    return b


# ==========================================================================
# TELEPHONE
# ==========================================================================
def _catmull_rom_3d(ctrl, samples_per_seg=14):
    pts = [Vector(p) for p in ctrl]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for s in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[s], ext[s + 1], ext[s + 2], ext[s + 3]
        for i in range(samples_per_seg):
            t = i / samples_per_seg
            t2, t3 = t * t, t * t * t
            v = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(v)
    out.append(pts[-1].copy())
    return out


def _coil_path(ctrl, turns=13, samples=15, coil_radius=0.0085, phase=0.0, ends_taper=0.7):
    base = _catmull_rom_3d(ctrl, 26)
    # cumulative arc length
    cum = [0.0]
    for i in range(1, len(base)):
        cum.append(cum[-1] + (base[i] - base[i - 1]).length)
    total = cum[-1]
    def at(t):
        s = max(0.0, min(1.0, t)) * total
        lo, hi = 0, len(cum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if cum[mid] <= s:
                lo = mid
            else:
                hi = mid
        d = (cum[hi] - cum[lo]) or 1.0
        k = (s - cum[lo]) / d
        return base[lo].lerp(base[hi], k)
    def tangent(t):
        a, b = at(t - 0.003), at(t + 0.003)
        return (b - a).normalized()
    # rotation-minimising parallel transport
    Ts = [tangent(k / samples) for k in range(samples + 1)]
    t0 = Ts[0]
    ref = Vector((0, 0, 1))
    if abs(t0.dot(ref)) > 0.92:
        ref = Vector((0, 1, 0))
    U = ref.cross(t0).normalized()
    Us = []
    for t in Ts:
        U = (U - t * U.dot(t))
        if U.length < 1e-6:
            U = Vector((0, 1, 0)).cross(t)
        U.normalize()
        Us.append(U.copy())
    path = []
    for k in range(samples + 1):
        t = k / samples
        T = Ts[k]
        U = Us[k]
        Vv = T.cross(U).normalized()
        # taper coil near both ends
        end = min(t, 1.0 - t) / 0.06
        amp = coil_radius * (min(1.0, max(0.15, end)) if ends_taper else 1.0)
        ang = 2 * math.pi * turns * t + phase
        path.append(at(t) + amp * (math.cos(ang) * U + math.sin(ang) * Vv))
    return path


def build_phone(meta):
    b = MeshBuilder("phone", meta)
    # --- rubber feet + base plate ----------------------------------------
    for sx in (-1, 1):
        for sy in (-1, 1):
            _cyl(b, (sx * 0.079, sy * 0.071, 0.000), (sx * 0.079, sy * 0.071, 0.012), 0.017, "rubber", 8,
                 r1=0.015, smooth=False, cap_end="rubber")
    b.beveled_box((0, 0, 0.0225), (0.224, 0.202, 0.027), 0.010, "body_side",
                  top_region="body_top", side_region="body_side", bottom_region="body_side", smooth=False)
    # --- sculpted Bakelite body: rounded section loft along Y -------------
    # section: (y, half_width, z_bottom, z_top, chamfer)
    sections = [
        (-0.106, 0.090, 0.035, 0.050, 0.012),
        (-0.098, 0.108, 0.033, 0.070, 0.016),
        (-0.080, 0.115, 0.032, 0.092, 0.019),
        (-0.078, 0.116, 0.032, 0.096, 0.019),
        (-0.020, 0.114, 0.032, 0.112, 0.019),
        (-0.010, 0.112, 0.032, 0.114, 0.019),
        (0.050, 0.105, 0.032, 0.114, 0.019),
        (0.092, 0.095, 0.034, 0.103, 0.018),
        (0.107, 0.082, 0.038, 0.078, 0.016),
    ]
    base = len(b.verts)
    rings = []
    for y, w, z0, z1, c in sections:
        ring = [(-w + c, y, z0), (w - c, y, z0), (w, y, z0 + c), (w, y, z1 - c),
                (w - c, y, z1), (-w + c, y, z1), (-w, y, z1 - c), (-w, y, z0 + c)]
        ids = b._add_verts(ring)
        rings.append(ids)
    # side quads; the strip 4-5 is the top deck
    for si in range(len(sections) - 1):
        for j in range(8):
            j1 = (j + 1) % 8
            rn = "body_top" if j == 4 else "body_side"
            u0, u1 = j / 8.0, (j + 1) / 8.0
            v0, v1 = si / (len(sections) - 1), (si + 1) / (len(sections) - 1)
            cuv = [b.uv(rn, u0, v0), b.uv(rn, u0, v1), b.uv(rn, u1, v1), b.uv(rn, u1, v0)]
            b._face([rings[si][j], rings[si + 1][j], rings[si + 1][j1], rings[si][j1]], cuv, True)
    # front cap (CCW ring as seen from the front) and rear cap
    for ri, is_front in ((0, True), (len(sections) - 1, False)):
        rng_ids = rings[ri]
        if is_front:
            order = rng_ids
        else:
            order = list(reversed(rng_ids))
        cuv = []
        for v in order:
            x, y, z = b.verts[v]
            cuv.append(b.uv("body_side", 0.5 + x / 0.30, 0.5 + (z - 0.07) / 0.14))
        b._face(order, cuv, False)
    # --- sloping rotary dial ---------------------------------------------
    slope = (0.112 - 0.096) / 0.058
    a = math.atan(slope)
    n = Vector((0.0, -math.sin(a), math.cos(a))).normalized()
    cy = -0.047
    deck_z = 0.096 + slope * (cy + 0.080)
    c0 = Vector((0.0, cy, deck_z + 0.003))
    # dark bezel ring
    _cyl(b, c0 - n * 0.004, c0 + n * 0.011, 0.058, "dial_bezel", 16, smooth=False)
    # numbered celluloid dial disc
    _cyl(b, c0 + n * 0.011, c0 + n * 0.017, 0.0515, "dial_bezel", 16, cap_start=None, cap_end="dial_face", smooth=False)
    # centre cap with station number
    _cyl(b, c0 + n * 0.017, c0 + n * 0.022, 0.016, "dial_bezel", 12, cap_start=None, cap_end="dial_center", smooth=False)
    # bent chrome finger stop at the dial's lower-right gap
    U = Vector((1, 0, 0))
    Vv = n.cross(U).normalized()
    # Dial texture gap sits at screen angle ~28 degrees below +U; screen-down is -Vv.
    ang = math.radians(28.0)
    dir_r = (math.cos(ang) * U - math.sin(ang) * Vv).normalized()
    peg0 = c0 + n * 0.017 + dir_r * 0.056
    peg1 = peg0 + n * 0.015
    _cyl(b, peg0, peg1, 0.0055, "hardware", 6, smooth=True)
    _cyl(b, peg1 - dir_r * 0.004 + n * 0.002, peg1 + dir_r * 0.009 + n * 0.002, 0.0065, "hardware", 6, smooth=True)
    # small red signal button on the left side of the dial
    pb = Vector((-0.078, -0.073, 0.101))
    _cyl(b, pb - n * 0.004, pb + n * 0.006, 0.0145, "dial_bezel", 10, smooth=False)
    _cyl(b, pb + n * 0.004, pb + n * 0.014, 0.0095, "dial_bezel", 8, cap_start=None, cap_end="accent_red", smooth=False)
    # --- number card on the front bezel ----------------------------------
    b.box((0.030, -0.1085, 0.054), (0.060, 0.007, 0.026), "number_card",
          faces={"front": "number_card", "back": "body_side", "top": "hardware", "bottom": "hardware",
                 "left": "hardware", "right": "hardware"})
    # --- cradle forks -----------------------------------------------------
    for sx in (-1, 1):
        b.beveled_box((sx * 0.085, 0.014, 0.122), (0.058, 0.078, 0.024), 0.009, "cradle",
                      top_region="cradle", side_region="cradle", bottom_region="cradle")
    _cyl(b, (0.0, 0.006, 0.113), (0.0, 0.006, 0.126), 0.010, "cradle", 8, smooth=True)
    # --- handset ----------------------------------------------------------
    for sx in (-1, 1):
        b.superellipsoid((sx * 0.085, 0.017, 0.135), (0.074, 0.060, 0.047), "handset_cup", "handset_dark",
                         seg_u=10, seg_v=4, exponent=0.62, smooth=True)
    arc_pts = [(-0.056, 0.021, 0.141), (-0.033, 0.021, 0.154), (0.0, 0.021, 0.160),
               (0.033, 0.021, 0.154), (0.056, 0.021, 0.141)]
    b.tube(arc_pts, 0.0195, 8, "handset_dark", caps=True, smooth=True)
    # raised grip rib on top of the bar and two small round receiver insets on top of cups
    b.superellipsoid((0.0, 0.021, 0.164), (0.056, 0.022, 0.015), "handset_dark", "handset_dark",
                     seg_u=8, seg_v=3, exponent=0.55, smooth=True)
    for sx in (-1, 1):
        _cyl(b, (sx * 0.085, 0.017, 0.155), (sx * 0.085, 0.017, 0.161), 0.021, "handset_cup", 10,
             cap_start=None, cap_end="handset_cup", smooth=False)
    # --- handset coil cord -----------------------------------------------
    # strain reliefs at both ends
    p_start_a = Vector((-0.119, 0.022, 0.134))
    p_start_b = Vector((-0.142, 0.026, 0.127))
    _cyl(b, p_start_a, p_start_b, 0.0080, "rubber", 6, r1=0.0065, smooth=True)
    port_a = Vector((-0.1105, -0.060, 0.061))
    port_b = Vector((-0.126, -0.060, 0.061))
    _cyl(b, port_a, port_b, 0.0100, "dial_bezel", 8, smooth=True)
    p_end_a = Vector((-0.138, -0.073, 0.049))
    p_end_b = Vector((-0.125, -0.061, 0.059))
    _cyl(b, p_end_a, p_end_b, 0.0078, "rubber", 6, r1=0.0062, smooth=True)
    ctrl = [(-0.142, 0.026, 0.127), (-0.163, 0.020, 0.115), (-0.179, -0.008, 0.085),
            (-0.180, -0.041, 0.049), (-0.166, -0.064, 0.031), (-0.140, -0.075, 0.032),
            (-0.124, -0.067, 0.046)]
    coil = _coil_path(ctrl, turns=13, samples=12, coil_radius=0.0088, phase=0.6)
    b.tube(coil, 0.0037, 4, "cord", caps=True, smooth=True)
    return b
