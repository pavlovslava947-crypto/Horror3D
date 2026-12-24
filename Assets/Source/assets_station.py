"""Exterior of the original Antarctic station «Восток-6» (inspired by Soviet Vostok).

Runs inside Blender.  Z up, front = -Y, origin at ground level on the snow slab,
footprint centred near x=0.  One mesh + one 512px atlas.
"""
from __future__ import annotations

import math
import random

from mathutils import Vector

from mesh_kit import MeshBuilder


def _cyl(b: MeshBuilder, p0, p1, r, region, sides=6, *, r1=None, cap_start=None, cap_end=None,
         smooth=True):
    b.cylinder(p0, p1, r, r if r1 is None else r1, sides, region,
               cap_start=cap_start if cap_start is not None else region,
               cap_end=cap_end if cap_end is not None else region,
               smooth=smooth)


def _interp_curve(ctrl, n):
    pts = [Vector((p[0], p[1], 0.0)) for p in ctrl]
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
    total = cum[-1]
    out = []
    for k in range(n):
        s = total * k / (n - 1)
        lo = 0
        while lo < len(cum) - 2 and cum[lo + 1] < s:
            lo += 1
        d = cum[lo + 1] - cum[lo]
        t = 0.0 if d < 1e-9 else (s - cum[lo]) / d
        p = pts[lo].lerp(pts[lo + 1], t)
        out.append((p.x, p.y))
    return out


def _dome(b, cx, cy, z_base, rx, ry, h, region="snow", sides=12, rot=0.0, seed=0.0, smooth=True):
    """Low-poly irregular snow drift / cap, open underneath, outward normals."""
    cr, sr = math.cos(rot), math.sin(rot)
    rings_spec = [(1.0, 0.0), (0.78, 0.51), (0.43, 0.87)]
    rows, uvs = [], []
    for j, (rad, zf) in enumerate(rings_spec):
        row, uvrow = [], []
        for i in range(sides):
            th = 2 * math.pi * i / sides
            wobble = 1.0 + (0.075 * math.sin(3 * th + seed * 0.71) + 0.05 * math.sin(5 * th + seed * 1.31)) * (1.0 - zf * 0.75)
            lx = rx * rad * wobble * math.cos(th)
            ly = ry * rad * wobble * math.sin(th)
            wx = cx + lx * cr - ly * sr
            wy = cy + lx * sr + ly * cr
            row.append((wx, wy, z_base + h * zf))
            uvrow.append(b.uv(region, 0.5 + 0.5 * rad * math.cos(th), 0.5 + 0.5 * rad * math.sin(th)))
        rows.append(row)
        uvs.append(uvrow)
    b.grid(rows, region, closed_u=True, smooth=smooth, uvs=uvs)
    # top cap fan
    base_last = len(b.verts) - sides
    top_c = Vector((cx + 0.08 * rx * math.cos(seed), cy + 0.08 * ry * math.sin(seed), z_base + h))
    b.verts.append(tuple(top_c))
    cidx = len(b.verts) - 1
    cuv = b.uv(region, 0.5, 0.5)
    for i in range(sides):
        i1 = (i + 1) % sides
        b._face([cidx, base_last + i, base_last + i1], [cuv, cuv, cuv], smooth)


def _icicle(b, x, y, z_top, length, r_top=0.032, seed=0.0, region="icicle"):
    dx = 0.045 * math.sin(seed * 2.3)
    dy = 0.035 * math.cos(seed * 1.7)
    _cyl(b, (x + dx, y + dy, z_top - length), (x, y, z_top + 0.025), 0.005, region, 5,
         r1=r_top, cap_start=region, cap_end=region, smooth=False)


# ==========================================================================
# SNOW SLAB
# ==========================================================================
def _slab(b):
    C00, C10, C11, C01 = (-17.0, -6.4), (13.6, -7.1), (16.0, 3.5), (-18.0, 4.0)
    bottom_ctrl = [C00, (-15.4, -7.9), (-11.0, -8.65), (-5.0, -9.25), (1.0, -9.55),
                   (7.0, -9.3), (11.5, -8.5), C10]
    top_ctrl = [C01, (-15.5, 5.2), (-11.0, 5.55), (-5.0, 5.4), (0.0, 5.85),
                (5.0, 5.7), (10.0, 5.65), (13.5, 5.0), C11]
    # 9 samples each -> 8 columns for the bottom/top curves
    top_pts = _interp_curve(top_ctrl, 9)
    bot_pts = _interp_curve(bottom_ctrl, 9)
    left_pts = _interp_curve([C00, (-17.8, -4.4), (-17.35, -2.2), (-18.1, 0.3), C01], 5)
    right_pts = _interp_curve([C10, (14.8, -5.2), (15.5, -2.0), (15.4, 0.8), C11], 5)
    nc, nr = 8, 4
    rows = []
    for j in range(nr + 1):
        v = j / nr
        row = []
        for i in range(nc + 1):
            u = i / nc
            bx, by = bot_pts[i]
            tx, ty = top_pts[i]
            lx, ly = left_pts[j]
            rx, ry = right_pts[j]
            px = (1 - v) * bx + v * tx + (1 - u) * lx + u * rx - (
                (1 - u) * (1 - v) * C00[0] + u * (1 - v) * C10[0] + (1 - u) * v * C01[0] + u * v * C11[0])
            py = (1 - v) * by + v * ty + (1 - u) * ly + u * ry - (
                (1 - u) * (1 - v) * C00[1] + u * (1 - v) * C10[1] + (1 - u) * v * C01[1] + u * v * C11[1])
            row.append((px, py, 0.0))
        rows.append(row)
    b.grid(rows, "snow", smooth=True)
    # full boundary loop, CCW from above: bottom edge -> right edge -> top edge reversed -> left edge reversed
    loop = []
    loop.extend(rows[0][0:nc + 1])
    loop.extend(rows[j][nc] for j in range(1, nr + 1))
    loop.extend(rows[nr][i] for i in range(nc - 1, -1, -1))
    loop.extend(rows[j][0] for j in range(nr - 1, 0, -1))
    for i in range(len(loop)):
        ax, ay, _ = loop[i]
        bx, by, _ = loop[(i + 1) % len(loop)]
        p = [(ax, ay, 0.0), (ax, ay, -0.24), (bx, by, -0.24), (bx, by, 0.0)]
        b.quad(p, "snow_dirty", normal=(by - ay, -(bx - ax), 0.0))


# ==========================================================================
# ELEVATED BUILDING SHELL + FOUNDATION
# ==========================================================================
def _shell(b):
    x0, x1, y0, y1, z0, z1 = -12.0, 12.0, -4.10, 4.10, 2.15, 8.55
    # facades: texture top = roof edge, bottom = floor edge
    b.quad([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], "facade_front", normal=(0, -1, 0))
    b.quad([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], "facade_back", normal=(0, 1, 0))
    b.quad([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], "side_right", normal=(1, 0, 0))
    b.quad([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], "side_left", normal=(-1, 0, 0))
    # underfloor slab, dark rim, roof slab
    b.box((0, 0, 2.075), (24.5, 8.55, 0.27), "steel_dark")
    b.box((0, 0, 8.615), (24.4, 8.5, 0.13), "steel_dark", faces={"top": "roof"})
    # roof parapet with snow swept along the top edge
    for sy in (-1, 1):
        b.box((0, sy * 4.19, 8.795), (24.2, 0.14, 0.23), "corr_blue",
              faces={"top": "snow", "front": "corr_blue", "back": "corr_blue", "left": "corr_blue",
                     "right": "corr_blue", "bottom": "steel_dark"})
    for sx in (-1, 1):
        b.box((sx * 12.07, 0, 8.795), (0.14, 8.24, 0.23), "corr_blue",
              faces={"top": "snow", "front": "corr_blue", "back": "corr_blue", "left": "corr_blue",
                     "right": "corr_blue", "bottom": "steel_dark"})
    rng = random.Random(406)
    for i, sx in enumerate((-10.0, -6.0, -2.0, 2.2, 6.2, 10.0)):
        h = 0.07 + rng.uniform(0, 0.035)
        b.box((sx, -4.19 + rng.uniform(-0.025, 0.025), 8.93 + h * 0.3),
              (3.55 + rng.uniform(-0.2, 0.25), 0.20 + rng.uniform(-0.02, 0.04), h), "snow",
              rot=(0, 0, rng.uniform(-0.015, 0.015)))
    for sx in (-7.5, -1.2, 5.2, 10.4):
        b.box((sx, 4.19, 8.925), (4.6, 0.18, 0.07), "snow")
    # roof snow fields
    for (cx, cy, rx, ry, h, rot, sd) in [
        (-10.5, -2.5, 1.15, 1.0, 0.25, 0.3, 1.0),
        (-6.2, -2.55, 1.8, 0.95, 0.24, -0.1, 2.0),
        (-3.4, 2.7, 1.25, 0.95, 0.26, 0.4, 3.0),
        (9.9, 0.3, 1.25, 1.35, 0.28, 0.2, 4.0),
        (5.2, -2.8, 1.15, 0.75, 0.22, 0.1, 5.0),
    ]:
        _dome(b, cx, cy, 8.685, rx, ry, h, region="snow", sides=12, rot=rot, seed=sd)
    # --- raised foundation ------------------------------------------------
    xs = [-11.1, -7.9, -4.7, -1.5, 1.7, 4.9, 8.1, 11.1]
    ys = [-3.15, 3.15]
    for x in xs:
        for y in ys:
            b.box((x, y, 0.055), (0.62, 0.62, 0.11), "steel_dark")
            b.box((x, y, 1.10), (0.27, 0.27, 1.90), "steel_dark")
            # bolted base collar
            b.box((x, y, 0.22), (0.36, 0.36, 0.12), "rust_metal")
        # transverse ties across the building width
        for zt in (0.28, 1.86):
            b.beam((x, -3.15, zt), (x, 3.15, zt), 0.11, 0.10, "steel_dark", up_ref=(0, 0, 1))
    # X-bracing on both long sides
    for yb in (-3.19, 3.19):
        for i in range(len(xs) - 1):
            xa, xb = xs[i], xs[i + 1]
            b.beam((xa, yb, 0.22), (xb, yb, 1.88), 0.068, 0.068, "steel_dark", up_ref=(0, 1, 0))
            b.beam((xa, yb, 1.88), (xb, yb, 0.22), 0.068, 0.068, "steel_dark", up_ref=(0, 1, 0))
    # diagonal cross ties in the two end bays
    for x_end in (xs[0], xs[-1]):
        b.beam((x_end, -3.15, 0.25), (x_end, 3.15, 1.85), 0.07, 0.07, "steel_dark", up_ref=(0, 0, 1))
    # underfloor service pipes
    _cyl(b, (-11.2, -2.35, 1.77), (11.3, -2.35, 1.77), 0.078, "rust_metal", 6, smooth=True)
    for fx in (-8.2, -3.4, 2.0, 6.6, 10.0):
        _cyl(b, (fx - 0.075, -2.35, 1.77), (fx + 0.075, -2.35, 1.77), 0.112, "steel_dark", 8, smooth=False)
    _cyl(b, (-10.8, -2.05, 1.90), (10.7, -2.05, 1.90), 0.045, "steel_mid", 6, smooth=True)
    for hx in (-7.0, -1.0, 5.0, 9.0):
        b.box((hx, -2.2, 1.82), (0.07, 0.36, 0.10), "steel_dark")


# ==========================================================================
# ENTRANCE FRAME, PORCH, STAIRWAY
# ==========================================================================
def _entrance(b):
    SD, SM, OR, HW = "steel_dark", "steel_mid", "rail_orange", "hardware"
    dcx = 3.80
    # The door leaf, handle and hinges are deliberately NOT part of the station:
    # they live in 07_Door_Vostok6_Station.fbx so the door can swing in-engine.
    # Only the fixed steel frame stays here; the doorway itself is painted dark
    # on facade_front (see painters_station._paint_open_doorway).
    # steel door frame around the 1.25 x 2.06 m opening
    for sx in (-1, 1):
        b.box((dcx + sx * 0.700, -4.165, 3.25), (0.14, 0.22, 2.25), SM)
    b.box((dcx, -4.165, 4.385), (1.56, 0.24, 0.15), SM)
    # small warm porch lamp above the door (on the facade)
    b.box((dcx, -4.185, 4.56), (0.34, 0.14, 0.10), SD,
          faces={"bottom": "lamp", "top": SD, "front": SD, "back": SD, "left": SD, "right": SD})
    # --- landing ----------------------------------------------------------
    land_y0, land_y1 = -5.86, -4.10
    b.box((dcx, -4.98, 2.055), (2.00, 1.76, 0.13), SD,
          faces={"top": "awning_under", "bottom": SD, "front": SD, "back": SD, "left": SD, "right": SD})
    # under-deck joists
    for yy in (-4.35, -5.05, -5.70):
        b.beam((dcx - 1.02, yy, 1.955), (dcx + 1.02, yy, 1.955), 0.12, 0.12, SD, up_ref=(0, 0, 1))
    # landing support posts
    for sx in (-1, 1):
        px = dcx + sx * 0.94
        b.box((px, -5.70, 1.01), (0.12, 0.12, 1.94), SD)
        b.box((px, -5.70, 0.055), (0.40, 0.40, 0.10), SD)
        b.beam((px, -5.70, 1.42), (px, -4.45, 1.92), 0.065, 0.065, SD, up_ref=(0, 1, 0))
    # --- landing railings -------------------------------------------------
    post_x = (dcx - 0.985, dcx + 0.985)
    for sx, px in enumerate(post_x):
        ys = (-4.22, -5.02, -5.80)
        for yy in ys:
            b.beam((px, yy, 2.12), (px, yy, 3.03), 0.052, 0.052, SM, up_ref=(0, 1, 0))
        _cyl(b, (px, -4.20, 3.035), (px, -5.82, 3.035), 0.030, OR, 6, smooth=True)
        _cyl(b, (px, -4.21, 2.58), (px, -5.82, 2.58), 0.020, SM, 5, smooth=True)
    # returns across the front of the landing either side of the stair opening
    for sx in (-1, 1):
        xa, xb = dcx + sx * 0.985, dcx + sx * 0.585
        for xx in (xa, xb):
            b.beam((xx, -5.82, 2.12), (xx, -5.82, 3.03), 0.052, 0.052, SM, up_ref=(0, 1, 0))
        _cyl(b, (xa, -5.82, 3.035), (xb, -5.82, 3.035), 0.030, OR, 6, smooth=True)
        _cyl(b, (xa, -5.82, 2.58), (xb, -5.82, 2.58), 0.020, SM, 5, smooth=True)
    # --- stairs -----------------------------------------------------------
    top_z = 2.12
    run, rise, nsteps = 0.23, (2.12 - 0.07) / 12.0, 12
    y_edge = land_y0
    stair_half = 0.60
    for i in range(1, nsteps + 1):
        zt = top_z - rise * i
        # tread
        yc = y_edge - run * (i - 0.5)
        b.box((dcx, yc, zt - 0.026), (1.20, run + 0.015, 0.052), SD,
              faces={"top": "stair_tread", "bottom": SD, "front": SD, "back": SD, "left": SD, "right": SD})
        # riser (located at the back of this tread, under the previous nosing)
        yr = y_edge - run * (i - 1) + 0.020
        b.box((dcx, yr, zt + rise * 0.5 - 0.018), (1.20, 0.036, rise - 0.032), SD)
    # side stringers
    for sx in (-1, 1):
        x = dcx + sx * 0.630
        b.beam((x, y_edge + 0.03, 2.075), (x, y_edge - nsteps * run - 0.05, 0.025), 0.145, 0.075, SD, up_ref=(0, 1, 0))
    # stair handrails: posts every third step; top rail follows slope
    for sx in (-1, 1):
        x = dcx + sx * (stair_half + 0.035)
        rail_pts = []
        for i in (0, 3, 6, 9, 12):
            yy = y_edge - run * i
            base_z = top_z - rise * i
            b.beam((x, yy, base_z - 0.02), (x, yy, base_z + 0.94), 0.050, 0.050, SM, up_ref=(0, 1, 0))
            rail_pts.append((x, yy, base_z + 0.94))
        for k in range(len(rail_pts) - 1):
            a, c = Vector(rail_pts[k]), Vector(rail_pts[k + 1])
            b.beam(a, c, 0.060, 0.060, OR, up_ref=(0, 1, 0))
            mid0 = Vector((x, a.y, a.z - 0.47))
            mid1 = Vector((x, c.y, c.z - 0.47))
            # mid-rail breaks at posts to avoid overshooting
            t0 = 0.04 / max(0.1, (a - c).length)
            t1 = 1.0 - t0
            _cyl(b, mid0.lerp(mid1, t0), mid0.lerp(mid1, t1), 0.018, SM, 5, smooth=True)
        # newel at the bottom
        _cyl(b, rail_pts[-1], Vector(rail_pts[-1]) + Vector((0, 0, 0.085)), 0.047, OR, 8, smooth=True)
    # --- porch canopy -----------------------------------------------------
    cy, cz = -5.03, 4.565
    b.box((dcx, cy, cz), (2.52, 2.14, 0.105), SD,
          faces={"top": "roof", "bottom": "awning_under", "front": SD, "back": SD, "left": SD, "right": SD})
    # snow sitting on the canopy
    _dome(b, dcx, cy, cz + 0.053, 1.24, 0.96, 0.20, region="snow", sides=12, seed=4.4)
    _dome(b, dcx - 0.65, cy - 0.05, cz + 0.055, 0.50, 0.72, 0.15, region="snow", sides=10, seed=6.2)
    _dome(b, dcx + 0.62, cy + 0.08, cz + 0.055, 0.52, 0.70, 0.13, region="snow", sides=10, seed=7.9)
    # canopy posts and braces
    for sx in (-1, 1):
        px = dcx + sx * 1.17
        b.box((px, -5.96, 3.33), (0.10, 0.10, 2.44), SD)
        b.beam((px, -5.96, 3.78), (px, -5.23, 4.48), 0.065, 0.065, SD, up_ref=(0, 1, 0))
        b.box((px, -5.96, 2.155), (0.18, 0.18, 0.07), SM)
    # warm lamp under the canopy
    b.box((dcx, -5.30, cz - 0.090), (0.34, 0.20, 0.075), SD,
          faces={"bottom": "lamp", "top": SD, "front": SD, "back": SD, "left": SD, "right": SD})
    # icicles hanging from the canopy lip and landing edge
    rng = random.Random(777)
    for i, xx in enumerate((2.72, 3.02, 3.30, 3.68, 4.04, 4.34, 4.64, 4.94)):
        _icicle(b, xx, cy - 1.06, cz - 0.052, rng.uniform(0.18, 0.46), r_top=rng.uniform(0.022, 0.038), seed=i + 0.4)
    for i, xx in enumerate((2.83, 3.12, 4.55, 4.74)):
        _icicle(b, xx, land_y0 - 0.015, 1.99, rng.uniform(0.14, 0.30), r_top=0.025, seed=i + 11.0)


# ==========================================================================
# DIESEL-GENERATOR ANNEX (left wing)
# ==========================================================================
def _annex(b):
    SD, SM, HW, RM = "steel_dark", "steel_mid", "hardware", "rust_metal"
    cx = -14.35
    # main shed volume
    b.box((cx, 0.0, 2.36), (4.30, 5.40, 3.80), "corr_gray",
          faces={"front": "annex_front", "back": "annex_side", "right": "annex_side",
                 "left": "annex_side", "top": SD, "bottom": SD})
    # skid beams + short posts
    for sy in (-2.32, 2.32):
        b.beam((cx - 2.25, sy, 0.34), (cx + 2.25, sy, 0.34), 0.20, 0.16, SD, up_ref=(0, 0, 1))
        for sx in (-1.80, 1.80):
            b.box((cx + sx, sy, 0.12), (0.30, 0.30, 0.24), SD)
            b.box((cx + sx, sy, 0.20), (0.22, 0.22, 0.32), SD)
    for sx in (-2.03, 2.03):
        for sy in (-2.45, 2.45):
            b.box((cx + sx, sy, 0.22), (0.17, 0.17, 0.47), SD)
    # sloping roof plate
    tilt = -0.093
    rcz = 4.29
    b.box((cx, 0.0, rcz), (4.72, 5.82, 0.12), SD,
          faces={"top": "roof", "bottom": SD, "front": SD, "back": SD, "left": SD, "right": SD},
          rot=(0, tilt, 0))
    # snow on the sloping roof (z = 4.35 + 0.093 * (x - cx))
    for (x, y, rx, ry, h, sd) in [(-15.55, -0.50, 0.95, 1.25, 0.22, 1.1),
                                  (-14.25, 0.85, 1.15, 1.05, 0.21, 2.3),
                                  (-13.30, -1.65, 0.90, 0.85, 0.19, 3.1)]:
        zb = 4.29 + 0.06 + 0.093 * (x - cx)
        _dome(b, x, y, zb, rx, ry, h, region="snow", sides=11, seed=sd)
    # exhaust stack
    sx, sy = -15.45, 1.28
    zb = 4.29 + 0.06 + 0.093 * (sx - cx)
    b.box((sx, sy, zb + 0.01), (0.64, 0.64, 0.10), SD)
    _cyl(b, (sx, sy, zb), (sx, sy, 6.82), 0.22, RM, 10, r1=0.205, smooth=True)
    for zz in (4.78, 5.34, 6.17, 6.73):
        _cyl(b, (sx, sy, zz), (sx, sy, zz + 0.085), 0.252, SD, 10, smooth=False)
    # three small struts holding a conical rain cap over the open stack
    for ang in (0.4, 2.5, 4.6):
        px, py = sx + math.cos(ang) * 0.22, sy + math.sin(ang) * 0.22
        _cyl(b, (px, py, 6.84), (px, py, 6.99), 0.028, SD, 5, smooth=False)
    _cyl(b, (sx, sy, 6.985), (sx, sy, 7.13), 0.45, RM, 12, r1=0.065, cap_start="steel_dark", cap_end="rust_metal", smooth=True)
    # insulated overhead pipe from annex roof into the main building
    pp = [(-13.52, 1.25, 4.42), (-13.15, 1.25, 4.58), (-12.60, 1.25, 4.66),
          (-12.10, 1.25, 4.66), (-11.92, 1.25, 4.66)]
    b.tube(pp, 0.145, 8, RM, caps=True, smooth=True)
    for fx, fz in ((-12.96, 4.625), (-12.12, 4.66)):
        _cyl(b, (fx - 0.06, 1.25, fz), (fx + 0.06, 1.25, fz), 0.198, SD, 10, smooth=False)
    # small hanger brackets for pipe
    for fx in (-13.35, -12.45):
        b.box((fx, 1.25, 4.32), (0.10, 0.46, 0.10), SD)
    # door frame + latch (door itself is painted on annex_front)
    b.box((-16.000, -2.724, 1.53), (0.11, 0.13, 2.15), SD)
    b.box((-15.000, -2.724, 1.53), (0.11, 0.13, 2.15), SD)
    b.box((-15.500, -2.724, 2.63), (1.10, 0.13, 0.10), SD)
    _cyl(b, (-15.145, -2.742, 1.72), (-15.145, -2.790, 1.72), 0.020, HW, 6)
    _cyl(b, (-15.145, -2.790, 1.72), (-15.260, -2.790, 1.70), 0.015, HW, 5)
    # a small junction box and conduit on the side facing the camera
    b.box((-13.05, -2.742, 3.15), (0.30, 0.10, 0.42), "corr_gray")
    _cyl(b, (-13.05, -2.795, 3.36), (-13.05, -2.795, 4.20), 0.027, RM, 5, smooth=True)
    _cyl(b, (-13.05, -2.795, 2.94), (-13.05, -2.795, 2.62), 0.027, RM, 5, smooth=True)
    # icicles along the low front roof edge
    rng = random.Random(806)
    for i, x in enumerate((-16.15, -15.72, -15.30, -14.68, -14.20, -13.72, -13.26)):
        zb = 4.29 + 0.06 + 0.093 * (x - cx) - 0.09
        _icicle(b, x, -2.92, zb, rng.uniform(0.14, 0.35), r_top=0.027, seed=i + 21.0)


# ==========================================================================
# ROOF RADIO CABIN, ANTENNAS, VENTS, MEGAPHONE
# ==========================================================================
def _radio_cabin(b):
    SD, SM = "steel_dark", "steel_mid"
    cx, cy, cz = 2.75, 2.10, 9.38
    sx, sy, sz = 4.60, 2.80, 1.40
    x0, x1, y0, y1, z0, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2
    b.box((cx, cy, cz), (sx, sy, sz), "corr_gray",
          faces={"front": "radio_front", "right": "radio_side", "left": "radio_side",
                 "back": "corr_gray", "top": "roof_radio", "bottom": SD})
    # frame trims and corner posts
    for zz in (z0 + 0.04, z1 - 0.04):
        b.box((cx, y0 - 0.015, zz), (sx + 0.10, 0.07, 0.075), SD)
        b.box((cx, y1 + 0.015, zz), (sx + 0.10, 0.07, 0.075), SD)
        b.box((x0 - 0.015, cy, zz), (0.07, sy + 0.10, 0.075), SD)
        b.box((x1 + 0.015, cy, zz), (0.07, sy + 0.10, 0.075), SD)
    for xx in (x0, x1):
        for yy in (y0, y1):
            b.box((xx, yy, cz), (0.095, 0.095, sz + 0.10), SD)
    # little snow cap drifts on the roof
    _dome(b, cx - 0.95, cy + 0.28, z1 + 0.005, 1.16, 0.86, 0.21, region="snow", sides=11, seed=5.7)
    _dome(b, cx + 1.15, cy + 0.65, z1 + 0.005, 0.92, 0.61, 0.17, region="snow", sides=10, seed=7.2)
    # narrow rain/snow awning over the front windows
    b.box((cx, y0 - 0.29, 9.52), (3.80, 0.56, 0.055), SD,
          faces={"top": "snow", "bottom": "awning_under", "front": SD, "back": SD, "left": SD, "right": SD},
          rot=(0.12, 0, 0))
    for xx in (x0 + 0.22, x1 - 0.22):
        b.beam((xx, y0 - 0.03, 9.37), (xx, y0 - 0.53, 9.49), 0.045, 0.045, SD, up_ref=(0, 1, 0))
    # conduit from cabin to dish mast and to the roof
    b.tube([(x1 + 0.01, 2.48, 9.26), (6.10, 2.42, 9.19), (7.30, 2.15, 9.24), (8.62, 1.96, 9.28)],
           0.030, 5, "steel_dark", caps=True, smooth=True)


def _vent(b, x, y, z=8.68, h=1.28):
    SD, SM, RM = "steel_dark", "steel_mid", "rust_metal"
    _cyl(b, (x, y, z), (x, y, z + 0.08), 0.32, SD, 8, smooth=False)
    _cyl(b, (x, y, z + 0.07), (x, y, z + h), 0.19, SM, 8, r1=0.17, smooth=True)
    _cyl(b, (x, y, z + h * 0.48), (x, y, z + h * 0.48 + 0.065), 0.205, SD, 8, smooth=False)
    _cyl(b, (x, y, z + h - 0.015), (x, y, z + h + 0.17), 0.40, RM, 10, r1=0.055, smooth=True)


def _mast(b):
    SD, SM, SL = "steel_dark", "steel_mid", "steel_light"
    bx, by, bz = -9.4, 2.55, 8.68
    H = 6.86
    def half(h):
        return 0.40 + (0.115 - 0.40) * (h / H)
    def corner(h, k):
        hh = half(h)
        pts = [(-hh, -hh), (hh, -hh), (hh, hh), (-hh, hh)]
        px, py = pts[k % 4]
        return Vector((bx + px, by + py, bz + h))
    # base plate
    b.box((bx, by, bz + 0.035), (1.05, 1.05, 0.07), SD)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((bx + sx * 0.40, by + sy * 0.40, bz + 0.085), (0.27, 0.27, 0.055), "rust_metal")
    # four tapering legs, striped red/white on the top half
    leg_breaks = [(0.0, 2.75, SD), (2.75, 4.15, "mast_red"), (4.15, 5.50, "mast_white"), (5.50, H, "mast_red")]
    for k in range(4):
        for h0, h1, rn in leg_breaks:
            _cyl(b, corner(h0, k), corner(h1, k), 0.043, rn, 5, r1=0.037, smooth=False)
    # horizontal frames
    levels = [0.72, 1.48, 2.24, 3.02, 3.80, 4.58, 5.36, 6.14]
    for j, h in enumerate(levels):
        rn = SD if h < 2.7 else ("mast_red" if j % 2 else "mast_white")
        for k in range(4):
            _cyl(b, corner(h, k), corner(h, k + 1), 0.025, rn, 5, smooth=False)
    # diagonal lattice on front and right faces
    for j in range(len(levels) - 1):
        h0, h1 = levels[j], levels[j + 1]
        for face in (0, 1):
            a = corner(h0, face) if j % 2 == 0 else corner(h1, face)
            c = corner(h1, face + 1) if j % 2 == 0 else corner(h0, face + 1)
            _cyl(b, a, c, 0.020, SD, 5, smooth=False)
    # top platform + lightning rod + beacon
    b.box((bx, by, bz + H + 0.035), (0.54, 0.54, 0.070), SD)
    _cyl(b, (bx, by, bz + H + 0.06), (bx, by, bz + H + 0.60), 0.026, SD, 5, smooth=False)
    b.superellipsoid((bx, by, bz + H + 0.66), (0.135, 0.135, 0.165), "beacon", "beacon",
                     seg_u=8, seg_v=3, exponent=1.0, smooth=True)
    # Yagi aerial boom across the mast
    yz = bz + 6.02
    _cyl(b, (bx - 1.95, by, yz), (bx + 1.95, by, yz), 0.036, SM, 6, smooth=True)
    for k, (dx, ln) in enumerate([(-1.72, 1.00), (-1.14, 1.25), (-0.56, 1.48), (0.0, 1.66),
                                  (0.56, 1.48), (1.14, 1.25), (1.72, 1.02)]):
        _cyl(b, (bx + dx, by - ln / 2, yz), (bx + dx, by + ln / 2, yz), 0.018, SL, 4, smooth=False)
        # tiny insulator sleeves at the boom
        _cyl(b, (bx + dx, by - 0.06, yz), (bx + dx, by + 0.06, yz), 0.031, SD, 5, smooth=False)
    # short horizontal dipole on the opposite side
    zz2 = bz + 5.15
    _cyl(b, (bx - 1.35, by, zz2), (bx + 1.35, by, zz2), 0.027, SL, 5, smooth=True)
    for dx in (-1.35, 1.35):
        _cyl(b, (bx + dx, by, zz2 - 0.22), (bx + dx, by, zz2 + 0.22), 0.022, SL, 5, smooth=True)
    # guy wires + anchor plates
    for k, (ax, ay) in enumerate([(-6.1, 0.7), (-11.35, 0.6), (-8.8, 3.78)]):
        a = Vector((ax, ay, bz + 0.07))
        c = corner(5.45, k % 4)
        b.tube([a, c], 0.012, 4, SD, caps=True, smooth=False)
        b.box((ax, ay, bz + 0.05), (0.24, 0.24, 0.075), SD)
        _cyl(b, (ax, ay, bz + 0.08), (ax, ay, bz + 0.15), 0.045, "rust_metal", 6, smooth=False)


def _dish(b):
    SD, SM, SL, HW, RM = "steel_dark", "steel_mid", "steel_light", "hardware", "rust_metal"
    bx, by, bz = 8.8, 1.90, 8.68
    # pedestal and yoke
    b.box((bx, by, bz + 0.06), (0.76, 0.76, 0.11), SD)
    _cyl(b, (bx, by, bz + 0.10), (bx, by, bz + 0.70), 0.195, SM, 10, r1=0.15, smooth=True)
    _cyl(b, (bx, by, bz + 0.68), (bx, by, bz + 0.78), 0.22, SD, 10, smooth=False)
    b.box((bx, by, bz + 0.875), (0.34, 0.42, 0.19), SM)
    # dish centre and orientation
    C = Vector((8.52, 1.23, 10.42))
    d = Vector((-0.42, -0.86, 0.28)).normalized()
    rup = Vector((0, 0, 1))
    u = d.cross(rup).normalized()
    w = u.cross(d).normalized()
    R = 1.17
    k = 0.31
    rim_off = k * R * R
    thick = 0.045
    sides = 16
    radii = [0.20, 0.48, 0.75, 1.00, R]

    def surf(r, theta, back=False):
        radial = math.cos(theta) * u + math.sin(theta) * w
        off = k * r * r - (thick if back else 0.0)
        return C + radial * r + d * off

    def uv_front(r, theta):
        x, y = (r / R) * math.cos(theta), (r / R) * math.sin(theta)
        return b.uv("dish_front", 0.5 + 0.49 * x, 0.5 + 0.49 * y)

    def uv_back(r, theta):
        x, y = (r / R) * math.cos(theta), (r / R) * math.sin(theta)
        return b.uv("dish_back", 0.5 + 0.49 * x, 0.5 + 0.49 * y)

    # front radial bands (faceted, PS1-style)
    for ri in range(len(radii) - 1):
        r0, r1 = radii[ri], radii[ri + 1]
        for i in range(sides):
            t0 = 2 * math.pi * i / sides
            t1 = 2 * math.pi * (i + 1) / sides
            pts = [surf(r0, t0), surf(r0, t1), surf(r1, t1), surf(r1, t0)]
            uvs = [uv_front(r0, t0), uv_front(r0, t1), uv_front(r1, t1), uv_front(r1, t0)]
            b.quad(pts, "dish_front", uvs=uvs, smooth=True)
            # back face, reversed winding
            pb = [surf(r0, t0, True), surf(r1, t0, True), surf(r1, t1, True), surf(r0, t1, True)]
            uvb = [uv_back(r0, t0), uv_back(r1, t0), uv_back(r1, t1), uv_back(r0, t1)]
            b.quad(pb, "dish_back", uvs=uvb, smooth=True)
    # front centre fan
    for i in range(sides):
        t0 = 2 * math.pi * i / sides
        t1 = 2 * math.pi * (i + 1) / sides
        b.tri([C, surf(radii[0], t0), surf(radii[0], t1)], "dish_front",
              uvs=[uv_front(0, 0), uv_front(radii[0], t0), uv_front(radii[0], t1)], smooth=True)
        b.tri([C - d * thick, surf(radii[0], t1, True), surf(radii[0], t0, True)], "dish_back",
              uvs=[uv_back(0, 0), uv_back(radii[0], t1), uv_back(radii[0], t0)], smooth=True)
    # rim edge
    for i in range(sides):
        t0 = 2 * math.pi * i / sides
        t1 = 2 * math.pi * (i + 1) / sides
        p = [surf(R, t0), surf(R, t1), surf(R, t1, True), surf(R, t0, True)]
        uvs = [uv_front(R, t0), uv_front(R, t1), uv_back(R, t1), uv_back(R, t0)]
        b.quad(p, "dish_back", uvs=uvs, smooth=False)
    # feed horn and tripod struts
    F = C + d * (rim_off + 0.58)
    _cyl(b, F - d * 0.10, F + d * 0.06, 0.070, HW, 8, r1=0.085, smooth=True)
    _cyl(b, F + d * 0.06, F + d * 0.095, 0.060, SD, 8, smooth=False)
    for a in (math.radians(90), math.radians(210), math.radians(330)):
        start = surf(R * 0.985, a) + d * 0.004
        _cyl(b, start, F - d * 0.04, 0.020, SD, 5, smooth=False)
    # yoke arm up to the back of the dish + pivot axle
    B = C - d * (thick + 0.03)
    b.beam((bx, by, bz + 0.92), B + Vector((0, 0.05, 0)), 0.17, 0.15, SM, up_ref=(0, 1, 0))
    _cyl(b, B - u * 0.32, B + u * 0.32, 0.055, HW, 8, smooth=True)
    for sx in (-1, 1):
        _cyl(b, B + u * (sx * 0.29) - d * 0.05, B + u * (sx * 0.29) + d * 0.07, 0.076, SD, 8, smooth=False)
    # a skirt of mounting ribs behind the bowl
    for a in (0.0, math.pi / 2, math.pi, 3 * math.pi / 2):
        rdir = math.cos(a) * u + math.sin(a) * w
        b.beam(B, B + rdir * 0.72 - d * 0.035, 0.045, 0.060, "dish_back", up_ref=tuple(d))
    # loose spiral cable from the feed horn towards the radio cabin
    cable = [F - d * 0.09,
             Vector((7.55, 0.55, 10.55)), Vector((7.05, 0.80, 9.80)),
             Vector((6.65, 1.15, 9.38)), Vector((5.08, 2.0, 9.32))]
    b.tube(cable, 0.024, 5, "rubber", caps=True, smooth=True)


def _loudspeaker(b):
    SD, SL = "steel_dark", "steel_light"
    base = Vector((-9.55, -4.16, 7.05))
    d = Vector((0.16, -0.86, -0.42)).normalized()
    # mounting bracket and driver
    b.box((base.x, -4.15, base.z + 0.05), (0.30, 0.16, 0.30), SD)
    _cyl(b, (-9.55, -4.20, 7.02), (-9.55, -4.36, 6.97), 0.115, SD, 8, r1=0.095, smooth=True)
    p0 = Vector((-9.55, -4.36, 6.97))
    p1 = p0 + d * 0.44
    _cyl(b, p0, p1, 0.075, SL, 10, r1=0.37, cap_start=SD, cap_end="corr_blue", smooth=True)
    # rim ring
    b.cylinder(p1 - d * 0.035, p1 + d * 0.02, 0.385, 0.38, 10, SD, cap_start=None, cap_end=None, smooth=False)
    # a pair of rust brace rods
    a = Vector((-9.55, -4.12, 7.34))
    c = p0 + d * 0.27 + Vector((0, 0, 0.26))
    _cyl(b, a, c, 0.022, SD, 5, smooth=False)
    _cyl(b, Vector((-9.18, -4.12, 7.08)), p0 + d * 0.20 + Vector((0.22, 0, 0.0)), 0.018, SD, 5, smooth=False)


# ==========================================================================
# FINAL DRESSING: ladder, drains, ice, snow mounds
# ==========================================================================
def _dressing(b):
    SD, SM, HW = "steel_dark", "steel_mid", "hardware"
    # right-hand maintenance ladder
    lx = 12.205
    for yy in (-2.42, -1.98):
        _cyl(b, (lx, yy, 0.42), (lx, yy, 8.88), 0.032, SM, 6, smooth=True)
        # a short curved extension above the roof edge
        _cyl(b, (lx, yy, 8.88), (lx - 0.14, yy, 9.18), 0.032, SM, 6, smooth=True)
    for k in range(25):
        zz = 0.72 + k * 0.335
        _cyl(b, (lx, -2.42, zz), (lx, -1.98, zz), 0.022, SM, 6, smooth=False)
    for zz in (2.6, 5.1, 7.6):
        b.box((12.11, -2.2, zz), (0.13, 0.62, 0.06), SD)
    # drainpipes on the front facade, just inside the corners
    for xx in (-11.66, 11.58):
        _cyl(b, (xx, -4.215, 2.40), (xx, -4.215, 8.53), 0.062, SM, 6, smooth=True)
        _cyl(b, (xx, -4.215, 2.35), (xx, -4.30, 2.24), 0.062, SM, 6, smooth=True)
        for zz in (3.15, 5.3, 7.45):
            b.box((xx, -4.17, zz), (0.15, 0.14, 0.055), SD)
    # vertical conduit and clips near the junction box
    _cyl(b, (-3.86, -4.17, 4.98), (-3.86, -4.17, 8.48), 0.026, SD, 5, smooth=True)
    for zz in (5.65, 6.85, 8.05):
        b.box((-3.86, -4.14, zz), (0.10, 0.10, 0.045), HW)
    # junction box
    b.box((-3.86, -4.165, 4.78), (0.34, 0.12, 0.42), "corr_gray",
          faces={"front": "corr_gray", "back": SD, "top": SD, "bottom": SD, "left": SD, "right": SD})
    # service hatch low on the left side of the front
    b.box((-6.42, -4.143, 3.04), (0.80, 0.080, 0.64), SD,
          faces={"front": "hatch", "back": SD, "top": SD, "bottom": SD, "left": SD, "right": SD})
    # roof-edge conduit running from the junction box towards the radio cabin
    _cyl(b, (-11.45, -4.20, 8.46), (-3.86, -4.20, 8.46), 0.030, SD, 5, smooth=True)
    for xx in (-10.0, -7.7, -5.4):
        b.box((xx, -4.13, 8.46), (0.09, 0.14, 0.065), HW)
    # icicles along the main roof edge (front)
    rng = random.Random(912)
    for i, xx in enumerate((-11.0, -10.2, -9.2, -8.4, -7.2, -6.4, -5.2, -4.8, -2.6, -1.9, -0.6,
                            0.5, 1.2, 6.1, 6.8, 7.5, 8.3, 9.0, 9.8, 10.6, 11.3)):
        _icicle(b, xx, -4.285, 8.55, rng.uniform(0.14, 0.48), r_top=rng.uniform(0.020, 0.036), seed=i + 50.0)
    # icicles on the side ladder-side roof edge
    for i, yy in enumerate((-3.6, -2.4, -1.2, 0.0, 1.4, 2.8, 3.8)):
        _icicle(b, 12.17, yy, 8.55, rng.uniform(0.12, 0.36), r_top=0.026, seed=i + 80.0)
    # a drain pipe on the right side down from the corner
    _cyl(b, (12.10, -3.95, 2.40), (12.10, -3.95, 8.48), 0.058, SM, 6, smooth=True)
    # snow drifts at the foot of the building, annex and stilts
    for (cx, cy, rx, ry, h, rot, sd) in [
        (-16.25, -3.70, 1.55, 1.05, 0.46, 0.2, 11.0),
        (-14.15, -3.35, 1.45, 0.85, 0.37, -0.1, 12.0),
        (-11.25, -4.25, 1.85, 1.05, 0.39, 0.1, 13.0),
        (-8.7, -4.25, 0.85, 0.62, 0.24, 0.2, 14.0),
        (-3.65, -4.55, 2.05, 1.15, 0.40, 0.05, 15.0),
        (0.0, -4.60, 0.85, 0.62, 0.26, 0.1, 16.0),
        (7.15, -4.55, 1.55, 1.06, 0.41, -0.05, 17.0),
        (10.85, -3.70, 1.15, 0.88, 0.33, 0.1, 18.0),
        (13.85, -1.3, 0.85, 1.7, 0.34, 0.0, 19.0),
        (13.55, 2.5, 1.1, 1.55, 0.37, 0.3, 20.0),
        (-13.7, 4.9, 2.2, 1.0, 0.42, 0.05, 21.0),
        (-4.0, 4.95, 2.0, 1.0, 0.35, 0.0, 22.0),
        (1.2, 4.70, 1.4, 0.82, 0.29, 0.1, 23.0),
        (8.0, 4.45, 1.5, 0.85, 0.28, -0.1, 24.0),
    ]:
        _dome(b, cx, cy, 0.0, rx, ry, h, region="snow", sides=12, rot=rot, seed=sd)
    # small drifts hugging individual stilt footings on the front
    xs = [-11.1, -7.9, -4.7, -1.5, 1.7, 4.9, 8.1, 11.1]
    for k, xx in enumerate(xs):
        _dome(b, xx + 0.18 * math.sin(k * 2.1), -3.35, 0.002, 0.61, 0.52, 0.23 + 0.05 * math.sin(k * 1.9),
              region="snow_dirty" if k % 3 == 0 else "snow", sides=9, seed=30.0 + k)
        _dome(b, xx, 3.40, 0.002, 0.68, 0.55, 0.27, region="snow", sides=9, seed=40.0 + k)
    # a ridge of snow against the raised building between stilts
    _dome(b, -5.4, -3.55, 0.04, 1.8, 0.52, 0.22, region="snow", sides=10, seed=51.0)
    _dome(b, 2.2, -3.55, 0.04, 1.35, 0.48, 0.19, region="snow", sides=10, seed=52.0)
    _dome(b, 7.0, -3.55, 0.04, 1.45, 0.48, 0.18, region="snow", sides=10, seed=53.0)
    # a few exposed ice/rock humps in the foreground
    _dome(b, -8.9, -7.85, 0.01, 1.25, 0.75, 0.27, region="snow_dirty", sides=11, seed=61.0, rot=0.35)
    _dome(b, 7.7, -8.05, 0.01, 1.55, 0.67, 0.22, region="snow", sides=11, seed=62.0, rot=-0.12)
    _dome(b, -1.1, -8.55, 0.01, 0.95, 0.45, 0.16, region="snow_dirty", sides=9, seed=63.0)


def build_station(meta):
    b = MeshBuilder("station", meta)
    _slab(b)
    _shell(b)
    _entrance(b)
    _annex(b)
    _radio_cabin(b)
    _vent(b, -6.6, 1.60, h=1.32)
    _vent(b, -2.35, 1.15, h=1.10)
    _vent(b, 10.55, -0.95, h=1.24)
    # a square extraction duct between the mast and the radio cabin
    b.box((-1.65, 2.95, 9.45), (0.56, 0.56, 1.54), "corr_gray",
          faces={"front": "corr_gray", "back": "corr_gray", "left": "corr_gray", "right": "corr_gray",
                 "top": "steel_dark", "bottom": "steel_dark"})
    b.box((-1.65, 2.95, 10.28), (0.92, 0.92, 0.10), "steel_dark")
    _dome(b, -1.65, 2.95, 10.33, 0.42, 0.42, 0.13, region="snow", sides=10, seed=71.0)
    _mast(b)
    _dish(b)
    _loudspeaker(b)
    _dressing(b)
    return b
