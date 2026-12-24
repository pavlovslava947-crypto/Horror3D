"""Hinge-ready removable main door for the «Восток-6» station exterior.

Local origin is on the hinge axis at the bottom edge of the leaf.  The leaf
extends along +X from the hinge, front faces -Y, and the door is 2.06 m tall.
Rotate around the vertical axis through the origin (Z in Blender) to swing it.
"""
from __future__ import annotations

import math

from mesh_kit import MeshBuilder


def _cyl(b, p0, p1, r, region, sides=8, *, r1=None, cap_start=None, cap_end=None, smooth=True):
    b.cylinder(p0, p1, r, r if r1 is None else r1, sides, region,
               cap_start=cap_start if cap_start is not None else region,
               cap_end=cap_end if cap_end is not None else region, smooth=smooth)


def build_door(meta):
    b = MeshBuilder("door", meta)
    W, H, T = 1.25, 2.06, 0.075
    # main steel leaf.  Front (-Y) is the outside orange face with ВХОД;
    # back (+Y) is the inside face with cold window and ВЫХОД.
    b.box((W / 2, 0.0, H / 2), (W, T, H), "door_edge",
          faces={"front": "door_orange", "back": "door_back", "top": "door_edge",
                 "bottom": "door_edge", "left": "door_edge", "right": "door_edge"})
    fy = -T / 2
    # --- outside lever handle -------------------------------------------
    hx, hz = 0.953, 0.94
    _cyl(b, (hx, fy - 0.008, hz), (hx, fy - 0.030, hz), 0.033, "hardware", 8)
    _cyl(b, (hx, fy - 0.030, hz), (hx, fy - 0.058, hz), 0.023, "hardware", 8)
    _cyl(b, (hx, fy - 0.058, hz), (hx - 0.164, fy - 0.058, hz - 0.016), 0.018, "hardware", 6)
    # a rivet and end cap on the lever
    _cyl(b, (hx, fy - 0.030, hz), (hx, fy - 0.035, hz), 0.036, "hardware", 8)
    # --- inside knob ------------------------------------------------------
    _cyl(b, (hx, T / 2 + 0.008, hz), (hx, T / 2 + 0.032, hz), 0.034, "hardware", 8)
    b.superellipsoid((hx, T / 2 + 0.045, hz), (0.062, 0.042, 0.060), "hardware", "hardware",
                     seg_u=8, seg_v=3, exponent=0.85, smooth=True)
    # --- three visible hinges, exactly on the local origin axis ----------
    for hzz in (0.20, 1.03, 1.86):
        _cyl(b, (0.0, 0.0, hzz - 0.060), (0.0, 0.0, hzz + 0.060), 0.028, "hardware", 8)
        # thin pin caps
        _cyl(b, (0.0, 0.0, hzz + 0.060), (0.0, 0.0, hzz + 0.072), 0.016, "hardware", 6)
        _cyl(b, (0.0, 0.0, hzz - 0.072), (0.0, 0.0, hzz - 0.060), 0.016, "hardware", 6)
        # hinge leaves riveted to both faces
        for yy, sy in ((fy - 0.004, -1), (T / 2 + 0.004, 1)):
            b.box((0.074, yy, hzz), (0.118, 0.010, 0.078), "hardware")
            for rx in (0.036, 0.110):
                _cyl(b, (rx, yy + sy * 0.015, hzz - 0.022), (rx, yy + sy * 0.015, hzz + 0.022),
                     0.007, "hardware", 5)
    return b
