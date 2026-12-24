"""Atlas painters for the furniture and rotary phone."""
from __future__ import annotations

import math
import random

import numpy as np

from paint_common import (
    draw_pixel_disc,
    grad_field,
    paint_fabric,
    paint_laminate,
    paint_metal,
    paint_wood,
    pixel_border,
    weather_panel,
)
from texture_lib import (
    Atlas,
    bayer,
    blobs,
    dither_palette,
    draw_pixel_text,
    gradient,
    hexc,
    img_from,
    lowres_noise,
    mix,
    rect,
    rust_spread,
    scratches,
    shade,
    smooth_noise,
    streaks,
)


def _ring(arr, cx, cy, rx, ry, color, strength=0.85, thick=1.1):
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - cx) / max(0.5, rx)) ** 2 + ((yy - cy) / max(0.5, ry)) ** 2)
    ring = np.abs(d - 1.0) * min(rx, ry) <= thick
    hit = ring & (bayer(w, h) < strength)
    arr[hit] = color


def _stitch_border(arr, inset, color, lightcolor, step=3):
    h, w = arr.shape[:2]
    for x in range(inset, w - inset, step):
        if (x // step) % 2 == 0:
            arr[inset, x : min(w - inset, x + 2)] = color
            arr[h - 1 - inset, x : min(w - inset, x + 2)] = lightcolor
    for y in range(inset, h - inset, step):
        if (y // step) % 2 == 0:
            arr[y : min(h - inset, y + 2), inset] = color
            arr[y : min(h - inset, y + 2), w - 1 - inset] = lightcolor


# --------------------------------------------------------------------------
# TABLE — institutional laboratory desk (1.34 × 0.70 × 0.76 m)
# --------------------------------------------------------------------------

def paint_table_top(w=160, h=84, seed=3100):
    base = hexc("b8ae8d")
    arr = paint_laminate(
        w, h, base, seed, contrast=0.27, bias=0.51, chunk=4, scratch=12, rust=0.008,
        grain=0.07,
        stains=[
            dict(seed=seed + 3, count=8, color=hexc("8a7d62"), rmin=3, rmax=13, aspect=0.6, strength=0.72, density=3.8),
            dict(seed=seed + 5, count=4, color=hexc("c9bf9b"), rmin=3, rmax=10, aspect=0.8, strength=0.65, density=3.5),
            dict(seed=seed + 6, count=3, color=hexc("5c503f"), rmin=1, rmax=3, aspect=0.8, strength=0.75, density=4.0),
        ],
    )
    # old cup rings: one complete, one ghosted arc
    _ring(arr, 123, 61, 13, 9.5, hexc("69533e"), 0.72, 1.2)
    _ring(arr, 121, 60, 12, 8.8, hexc("8c7658"), 0.42, 0.9)
    _ring(arr, 31, 62, 8, 6.5, hexc("75614a"), 0.4, 0.9)
    # cigarette burn near the left-back corner
    draw_pixel_disc(arr, 28, 20, 3.2, hexc("3c3028"), hexc("8b6c49"))
    draw_pixel_disc(arr, 27, 19, 1.2, hexc("c0b08a"))
    # ink spill and scratches
    blobs(arr, seed=seed + 11, count=1, color=hexc("2c3e4b"), rmin=2.5, rmax=4.5, aspect=1.1, strength=0.9, density=6.0,
          only_x=(94, 100), only_y=(20, 27))
    scratches(arr, seed=seed + 15, count=10, colors=[hexc("e0d5b1"), hexc("786c55")], max_len=20, strength=0.55)
    _stitch_border(arr, 3, hexc("756a55"), hexc("d0c5a0"), 5)
    return arr


def paint_drawer_face(w=72, h=26, seed=3200, variant=0):
    base = [hexc("6d6a57"), hexc("646759"), hexc("716b57")][variant % 3]
    arr = paint_laminate(w, h, base, seed, contrast=0.28, bias=0.5, chunk=3, scratch=5, rust=0.006,
                         grain=0.06, edge_dark=0.16,
                         stains=[dict(seed=seed + 2, count=2, color=hexc("3f423b"), rmin=2, rmax=6, aspect=0.6, strength=0.65, density=4.0)])
    # inset bevel of the drawer front
    pixel_border(arr, 2, 2, w - 2, h - 2, hexc("363c39"), hexc("9c9580"), 1)
    rect(arr, 4, 4, w - 4, 5, hexc("8d8875"), 0.38, dither=True)
    rect(arr, 4, h - 5, w - 4, h - 4, hexc("252f32"), 0.64, dither=True)
    # stencilled inventory number and tiny edge label
    draw_pixel_text(arr, f"0{variant+1}", w - 15, 5, hexc("b8af91"), size=8, shadow=hexc("313a38"))
    if variant == 0:
        rect(arr, 5, 6, 27, 11, hexc("c4b894"), 0.9, dither=True)
        draw_pixel_text(arr, "ЛАБ.", 6, 6, hexc("2e3a3a"), size=6)
    # keyhole in a small vertical plate
    rect(arr, w - 25, 5, w - 19, 15, hexc("2d3738"), 0.9)
    rect(arr, w - 24, 6, w - 20, 14, hexc("92958a"), 0.9, dither=True)
    rect(arr, w - 23, 8, w - 21, 11, hexc("1b262a"))
    scratches(arr, seed=seed + 44, count=3, colors=[hexc("c4b995")], max_len=10, strength=0.55)
    return arr


def paint_desk_label(w=64, h=16, seed=3300):
    arr = paint_laminate(w, h, hexc("c7bb96"), seed, contrast=0.3, bias=0.52, chunk=2, scratch=3, rust=0.0,
                         grain=0.04, edge_dark=0)
    pixel_border(arr, 0, 0, w, h, hexc("4c493d"), hexc("ded2ab"), 1)
    draw_pixel_text(arr, "СТОЛ-04", 4, 2, hexc("303a3b"), size=9)
    draw_pixel_text(arr, "АМЦ / 1986", 6, 11, hexc("5b5d54"), size=5)
    # torn right-hand corner and a tea-colored stain
    for y in range(0, 7):
        for x in range(w - 7 + y, w):
            arr[y, x] = hexc("586a67")
    blobs(arr, seed=seed + 3, count=2, color=hexc("8c6c50"), rmin=2, rmax=4, aspect=0.7, strength=0.55, density=4.5)
    return arr


def register_table(atlas: Atlas):
    atlas.add("top_lam", 160, 84, lambda w, h: img_from(paint_table_top(w, h, 3100)))
    atlas.add("edge_lam", 64, 12, lambda w, h: img_from(paint_laminate(w, h, hexc("b3a887"), 3105, contrast=0.3, bias=0.5, chunk=2, scratch=3, rust=0.02, grain=0.03, edge_dark=0.25)))
    atlas.add("frame_steel", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("566d68"), 3110, contrast=0.44, bias=0.47, chunk=3, rust=0.035, rust_clusters=1, scratch=7, streak=4, top_rust=True, bottom_rust=True, side_rust=True,
                                                                             factors=(0.45, 0.64, 0.84, 1.0, 1.15, 1.29, 1.42))))
    atlas.add("drawer_body", 64, 64, lambda w, h: img_from(paint_laminate(w, h, hexc("5d675c"), 3120, contrast=0.3, bias=0.47, chunk=4, scratch=4, rust=0.008, grain=0.06,
                                                                                 stains=[dict(seed=3121, count=3, color=hexc("36423f"), rmin=3, rmax=10, aspect=0.7, strength=0.65, density=4.0)])))
    for i, sd in enumerate((3201, 3202, 3203)):
        atlas.add(f"drawer_face_{i+1}", 72, 26, lambda w, h, sd=sd, i=i: img_from(paint_drawer_face(w, h, sd, i)))
    atlas.add("hardware", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("8d9387"), 3210, contrast=0.43, bias=0.49, chunk=2, rust=0.035, rust_clusters=1, scratch=5, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("label_desk", 64, 16, lambda w, h: img_from(paint_desk_label(w, h, 3300)))
    atlas.add("panel_back", 64, 44, lambda w, h: img_from(paint_laminate(w, h, hexc("495f5d"), 3310, contrast=0.32, bias=0.46, chunk=4, scratch=5, rust=0.012, grain=0.07,
                                                                                 stains=[dict(seed=3311, count=3, color=hexc("273d3f"), rmin=3, rmax=11, aspect=0.7, strength=0.65, density=4.0)])))
    atlas.add("rubber", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("273236"), 3320, contrast=0.42, bias=0.44, chunk=2, rust=0.006, scratch=3, streak=0, grad=(0.03, 0.02, 0.03),
                                                                    factors=(0.55, 0.78, 1.0, 1.25, 1.5), weights=(0.16, 0.27, 0.33, 0.18, 0.06))))
    atlas.add("under_wood", 48, 32, lambda w, h: img_from(paint_wood(w, h, hexc("5f5949"), 3330, contrast=0.36, bias=0.42, chunk=3, grad=(0.0, 0.0, 0.1))))


# --------------------------------------------------------------------------
# CHAIR — Soviet tubular chair, green vinyl, torn seat (0.48 × 0.52 × 0.88 m)
# --------------------------------------------------------------------------

def paint_vinyl_seat(w=112, h=112, seed=4100):
    base = hexc("526b5f")
    arr = paint_fabric(
        w, h, base, seed, contrast=0.36, bias=0.48, chunk=3, weave=0.045, weave_size=2, scratch=8,
        stains=[
            dict(seed=seed + 2, count=6, color=hexc("76896f"), rmin=5, rmax=17, aspect=0.75, strength=0.78, density=5.3),
            dict(seed=seed + 3, count=5, color=hexc("2e433e"), rmin=3, rmax=12, aspect=0.8, strength=0.7, density=4.8),
            dict(seed=seed + 4, count=3, color=hexc("9a9a7c"), rmin=2, rmax=6, aspect=0.8, strength=0.7, density=5.0),
        ],
        factors=(0.45, 0.64, 0.82, 0.96, 1.1, 1.24, 1.4),
        weights=(0.07, 0.13, 0.2, 0.28, 0.2, 0.09, 0.03),
        grad=(0.10, 0.05, 0.15), edge_dark=0.35,
    )
    # worn center (sitting area) and a shiny crease
    blobs(arr, seed=seed + 8, count=4, color=hexc("8d9b80"), rmin=8, rmax=20, aspect=0.7, strength=0.52, density=3.8,
          only_x=(24, 88), only_y=(28, 82))
    scratches(arr, seed=seed + 9, count=9, colors=[hexc("a9ae92"), hexc("2d403d")], max_len=28, strength=0.55)
    # inset piping line
    _stitch_border(arr, 5, hexc("2c433f"), hexc("8c9c86"), 4)
    rect(arr, 6, 6, w - 6, 7, hexc("243a38"), 0.45, dither=True)
    rect(arr, 6, h - 7, w - 6, h - 6, hexc("8b9b85"), 0.35, dither=True)
    # tear in the front-right of the seat: dark hole, pale foam rim, pulled threads
    rng = random.Random(seed + 12)
    hx, hy = 80, 86
    yy, xx = np.mgrid[0:h, 0:w]
    ang = np.arctan2(yy - hy, xx - hx)
    rad = 9.0 + 3.0 * np.sin(ang * 3 + 0.6) + 2.0 * np.sin(ang * 5 + 1.7)
    dist = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2)
    arr[(dist <= rad + 3.0) & (bayer(w, h) < 0.62)] = hexc("9f976f")
    arr[(dist <= rad + 1.4) & (xx > hx - 5)] = hexc("b5a574")
    arr[dist <= rad] = hexc("2a2924")
    arr[dist <= rad * 0.7] = hexc("191b1a")
    # foam dots inside the tear
    for _ in range(10):
        a, rr = rng.uniform(0, 6.28), rng.uniform(0, 5.5)
        px, py = int(hx + math.cos(a) * rr), int(hy + math.sin(a) * rr)
        arr[py, px] = hexc("8f835f")
    # pulled vinyl creases around the tear
    for a in (0.5, 2.2, 4.0, 5.3):
        for k in range(4, 15):
            px, py = int(hx + math.cos(a) * (9.5 + k)), int(hy + math.sin(a) * (9.5 + k))
            if 0 <= px < w and 0 <= py < h and rng.random() < 0.7:
                arr[py, px] = hexc("2c433f") if k % 3 else hexc("a0aa8e")
    return arr


def paint_vinyl_back(w=80, h=56, seed=4200):
    arr = paint_fabric(
        w, h, hexc("4f695e"), seed, contrast=0.36, bias=0.48, chunk=3, weave=0.045, weave_size=2, scratch=5,
        stains=[
            dict(seed=seed + 2, count=4, color=hexc("748873"), rmin=4, rmax=13, aspect=0.7, strength=0.75, density=5.0),
            dict(seed=seed + 3, count=4, color=hexc("2e433e"), rmin=3, rmax=10, aspect=0.8, strength=0.68, density=4.8),
        ],
        factors=(0.45, 0.64, 0.82, 0.96, 1.1, 1.24, 1.4),
        weights=(0.08, 0.14, 0.21, 0.28, 0.18, 0.08, 0.03),
        grad=(0.09, 0.03, 0.16), edge_dark=0.35,
    )
    _stitch_border(arr, 4, hexc("2a413e"), hexc("899984"), 4)
    # stencilled inventory number, flaked away in patches
    draw_pixel_text(arr, "ИК-12", 32, 39, hexc("b3ad8d"), size=9, shadow=hexc("2a3e3c"))
    for _ in range(9):
        rng = random.Random(seed + 40 + _)
        rect(arr, rng.randrange(34, 60), rng.randrange(39, 49), rng.randrange(36, 63), rng.randrange(41, 50), hexc("4c645c"), 0.6, dither=True)
    # scratches and a wrinkled crease
    scratches(arr, seed=seed + 15, count=7, colors=[hexc("a1aa91"), hexc("293d3a")], max_len=22, strength=0.5)
    return arr


def register_chair(atlas: Atlas):
    atlas.add("vinyl_seat", 112, 112, lambda w, h: img_from(paint_vinyl_seat(w, h, 4100)))
    atlas.add("vinyl_back", 80, 56, lambda w, h: img_from(paint_vinyl_back(w, h, 4200)))
    atlas.add("vinyl_side", 48, 32, lambda w, h: img_from(paint_fabric(w, h, hexc("4b645b"), 4210, contrast=0.36, bias=0.46, chunk=2, weave=0.05, weave_size=2, scratch=4,
                                                                                 stains=[dict(seed=4211, count=3, color=hexc("2c423f"), rmin=3, rmax=9, aspect=0.8, strength=0.66, density=4.8),
                                                                                         dict(seed=4212, count=2, color=hexc("82927d"), rmin=3, rmax=8, aspect=0.8, strength=0.66, density=4.6)],
                                                                                 factors=(0.45, 0.64, 0.82, 0.96, 1.1, 1.24, 1.4), edge_dark=0.35)))
    atlas.add("frame_steel", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("5b716e"), 4220, contrast=0.45, bias=0.46, chunk=3, rust=0.04, rust_clusters=1, scratch=8, streak=4, top_rust=True, bottom_rust=True, side_rust=True,
                                                                             factors=(0.42, 0.61, 0.82, 1.0, 1.15, 1.3, 1.45))))
    atlas.add("rubber", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("273236"), 4230, contrast=0.42, bias=0.44, chunk=2, rust=0.006, scratch=3, streak=0, grad=(0.03, 0.02, 0.03),
                                                                    factors=(0.55, 0.78, 1.0, 1.25, 1.5), weights=(0.16, 0.27, 0.33, 0.18, 0.06))))
    atlas.add("hardware", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("8c9185"), 4240, contrast=0.43, bias=0.48, chunk=2, rust=0.03, rust_clusters=1, scratch=4, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("foam", 24, 24, lambda w, h: img_from(paint_fabric(w, h, hexc("a89c74"), 4250, contrast=0.42, bias=0.48, chunk=2, weave=0.03, scratch=0, grad=(0.05, 0.02, 0.1),
                                                                          stains=[dict(seed=4251, count=9, color=hexc("4b4232"), rmin=1, rmax=2.2, aspect=0.9, strength=0.9, density=8.0)],
                                                                          factors=(0.42, 0.62, 0.82, 0.98, 1.12, 1.25))))


# --------------------------------------------------------------------------
# BED — iron cot with ticking, sheet, pillow and striped wool blanket
# --------------------------------------------------------------------------

def _creases(arr, seed, count=16, dark=(50, 62, 61), light=(208, 207, 188), max_len=36):
    """Soft dithered cloth folds."""
    h, w = arr.shape[:2]
    rng = random.Random(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    for i in range(count):
        x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        ang = rng.uniform(-0.9, 0.9) + (math.pi / 2 if rng.random() < 0.3 else 0)
        L = rng.uniform(max_len * 0.35, max_len)
        cx, cy = math.cos(ang), math.sin(ang)
        # perpendicular distance to segment
        t = (xx - x0) * cx + (yy - y0) * cy
        d = np.abs(-(xx - x0) * cy + (yy - y0) * cx)
        mask = (t > 0) & (t < L) & (d < 1.15)
        fade = np.clip(1 - t / L, 0.25, 1.0) * rng.uniform(0.35, 0.65)
        hit = mask & (bayer(w, h) < fade)
        arr[hit] = dark if i % 2 == 0 else light
    return arr


def paint_mattress_top(w=80, h=160, seed=5100):
    base = hexc("9ca698")
    arr = paint_fabric(
        w, h, base, seed, contrast=0.32, bias=0.53, chunk=2, weave=0.16, weave_size=2, scratch=5,
        stripes=[
            dict(axis="x", start=7, end=10, color=hexc("536e75"), strength=0.9),
            dict(axis="x", start=12, end=14, color=hexc("536e75"), strength=0.85),
            dict(axis="x", start=66, end=68, color=hexc("536e75"), strength=0.85),
            dict(axis="x", start=70, end=73, color=hexc("536e75"), strength=0.9),
        ],
        stains=[
            dict(seed=seed + 2, count=5, color=hexc("c0beaa"), rmin=6, rmax=21, aspect=0.5, strength=0.72, density=4.2),
            dict(seed=seed + 3, count=4, color=hexc("7e7766"), rmin=5, rmax=14, aspect=0.8, strength=0.68, density=4.4,
                 only_x=(12, 68), only_y=(55, 115)),
            dict(seed=seed + 4, count=2, color=hexc("9d835f"), rmin=2, rmax=5, aspect=1.0, strength=0.72, density=5.0,
                 only_x=(24, 56), only_y=(100, 140)),
        ],
        factors=(0.46, 0.65, 0.82, 0.96, 1.09, 1.2),
        weights=(0.06, 0.12, 0.2, 0.29, 0.22, 0.11),
        grad=(0.03, 0.02, 0.08), edge_dark=0.23,
    )
    _stitch_border(arr, 4, hexc("3e575d"), hexc("c0c3b0"), 5)
    # old sunken impression in the middle
    blobs(arr, seed=seed + 10, count=4, color=hexc("7c8173"), rmin=9, rmax=20, aspect=0.85, strength=0.55, density=3.8,
          only_x=(18, 62), only_y=(55, 105))
    _creases(arr, seed + 14, 10, dark=(78, 86, 79), light=(205, 204, 184), max_len=34)
    return arr


def paint_mattress_side(w=152, h=28, seed=5150):
    arr = paint_fabric(
        w, h, hexc("949e92"), seed, contrast=0.34, bias=0.49, chunk=2, weave=0.16, weave_size=2, scratch=4,
        stripes=[
            dict(axis="x", start=10, end=14, color=hexc("536e75"), strength=0.9),
            dict(axis="x", start=16, end=18, color=hexc("536e75"), strength=0.85),
            dict(axis="x", start=62, end=66, color=hexc("536e75"), strength=0.9),
            dict(axis="x", start=68, end=70, color=hexc("536e75"), strength=0.85),
            dict(axis="x", start=116, end=120, color=hexc("536e75"), strength=0.9),
            dict(axis="x", start=122, end=124, color=hexc("536e75"), strength=0.85),
        ],
        stains=[
            dict(seed=seed + 2, count=4, color=hexc("6d6c60"), rmin=4, rmax=12, aspect=0.45, strength=0.7, density=4.6),
            dict(seed=seed + 3, count=3, color=hexc("bcbba7"), rmin=4, rmax=12, aspect=0.5, strength=0.65, density=4.0),
        ],
        factors=(0.46, 0.65, 0.82, 0.96, 1.09, 1.2),
        weights=(0.08, 0.15, 0.22, 0.27, 0.19, 0.09),
        grad=(0.10, 0.0, 0.06), edge_dark=0.25,
    )
    # brownish damp edge along the bottom and a vertical seam
    blobs(arr, seed=seed + 8, count=5, color=hexc("7d725f"), rmin=3, rmax=11, aspect=0.35, strength=0.7, density=4.8,
          only_y=(h - 8, h - 1))
    rect(arr, w // 2, 1, w // 2 + 1, h - 1, hexc("364e54"), 0.65, dither=True)
    rect(arr, w // 2 + 1, 1, w // 2 + 2, h - 1, hexc("bbbba7"), 0.35, dither=True)
    scratches(arr, seed=seed + 12, count=8, colors=[hexc("c5c5b3"), hexc("5e625b")], max_len=22, strength=0.5)
    return arr


def paint_pillow_top(w=80, h=56, seed=5200):
    base = hexc("b2b2a0")
    arr = paint_fabric(
        w, h, base, seed, contrast=0.31, bias=0.53, chunk=2, weave=0.17, weave_size=2, scratch=4,
        stripes=[
            dict(axis="x", start=7, end=10, color=hexc("60797c"), strength=0.8),
            dict(axis="x", start=12, end=14, color=hexc("60797c"), strength=0.75),
            dict(axis="x", start=66, end=68, color=hexc("60797c"), strength=0.75),
            dict(axis="x", start=70, end=73, color=hexc("60797c"), strength=0.8),
        ],
        stains=[
            dict(seed=seed + 2, count=4, color=hexc("998c70"), rmin=6, rmax=18, aspect=0.65, strength=0.62, density=4.2,
                 only_x=(14, 66), only_y=(8, 48)),
            dict(seed=seed + 3, count=3, color=hexc("d1ceb9"), rmin=5, rmax=13, aspect=0.8, strength=0.6, density=4.0),
            dict(seed=seed + 4, count=2, color=hexc("86745e"), rmin=2, rmax=5, aspect=0.9, strength=0.68, density=4.5),
        ],
        factors=(0.5, 0.68, 0.84, 0.96, 1.07, 1.18),
        weights=(0.06, 0.12, 0.2, 0.29, 0.22, 0.11),
        grad=(0.06, 0.02, 0.12), edge_dark=0.25,
    )
    _stitch_border(arr, 4, hexc("485e61"), hexc("d5d2bd"), 4)
    # ink hospital stamp, faded and partly broken
    draw_pixel_text(arr, "АМЦ", 56, 8, hexc("6e8385"), size=7, shadow=None)
    draw_pixel_text(arr, "1986", 55, 16, hexc("7d8e88"), size=5)
    _creases(arr, seed + 10, 8, dark=(87, 89, 79), light=(207, 206, 188), max_len=24)
    return arr


def paint_pillow_side(w=64, h=24, seed=5250):
    arr = paint_fabric(w, h, hexc("a7a897"), seed, contrast=0.34, bias=0.46, chunk=2, weave=0.16, weave_size=2, scratch=3,
                       stains=[dict(seed=seed + 1, count=3, color=hexc("8d7f66"), rmin=3, rmax=9, aspect=0.5, strength=0.65, density=4.5)],
                       factors=(0.48, 0.66, 0.82, 0.96, 1.08, 1.2), grad=(0.11, 0, 0.08), edge_dark=0.3)
    # shirt-tail opening seam in the pillowcase
    for x in range(0, w, 4):
        rect(arr, x, 8, min(w, x + 2), 10, hexc("c7c5b0"), 0.75, dither=True)
        rect(arr, x, 10, min(w, x + 2), 11, hexc("5c6f6d"), 0.6, dither=True)
    return arr


def paint_sheet_top(w=96, h=96, seed=5300):
    arr = paint_fabric(w, h, hexc("a9ac9e"), seed, contrast=0.29, bias=0.53, chunk=2, weave=0.18, weave_size=2, scratch=4,
                       stains=[
                           dict(seed=seed + 2, count=5, color=hexc("8e8774"), rmin=5, rmax=15, aspect=0.7, strength=0.58, density=4.0),
                           dict(seed=seed + 3, count=4, color=hexc("cfccb8"), rmin=4, rmax=14, aspect=0.6, strength=0.55, density=4.0),
                           dict(seed=seed + 4, count=2, color=hexc("927653"), rmin=2, rmax=5, aspect=0.8, strength=0.62, density=4.8),
                       ],
                       factors=(0.5, 0.68, 0.84, 0.96, 1.07, 1.17),
                       weights=(0.06, 0.13, 0.22, 0.29, 0.21, 0.09),
                       grad=(0.05, 0.02, 0.12), edge_dark=0.22)
    _creases(arr, seed + 10, 24, dark=(80, 87, 81), light=(208, 206, 185), max_len=48)
    return arr


def paint_blanket_top(w=112, h=128, seed=5400):
    base = hexc("895e46")
    arr = paint_fabric(
        w, h, base, seed, contrast=0.39, bias=0.47, chunk=2, weave=0.14, weave_size=2, scratch=8,
        stains=[
            dict(seed=seed + 2, count=7, color=hexc("a4795c"), rmin=5, rmax=18, aspect=0.7, strength=0.65, density=4.3),
            dict(seed=seed + 3, count=6, color=hexc("684434"), rmin=4, rmax=16, aspect=0.75, strength=0.65, density=4.3),
            dict(seed=seed + 4, count=3, color=hexc("4a4138"), rmin=2, rmax=6, aspect=0.8, strength=0.7, density=4.6),
        ],
        stripes=[
            dict(axis="y", start=5, end=10, color=hexc("653931"), strength=0.93),
            dict(axis="y", start=12, end=15, color=hexc("bfb08d"), strength=0.86),
            dict(axis="y", start=17, end=21, color=hexc("3d5050"), strength=0.87),
            dict(axis="y", start=104, end=110, color=hexc("653931"), strength=0.93),
            dict(axis="y", start=112, end=115, color=hexc("bfb08d"), strength=0.85),
            dict(axis="y", start=117, end=121, color=hexc("3d5050"), strength=0.86),
        ],
        factors=(0.43, 0.61, 0.8, 0.96, 1.11, 1.26),
        weights=(0.07, 0.13, 0.21, 0.28, 0.2, 0.11),
        grad=(0.08, 0.02, 0.14), edge_dark=0.26,
    )
    # fuzzy old nap patches
    blobs(arr, seed=seed + 8, count=8, color=hexc("b6a07e"), rmin=3, rmax=13, aspect=0.7, strength=0.42, density=3.5,
          only_x=(18, 95), only_y=(24, 106))
    _creases(arr, seed + 12, 17, dark=(79, 50, 40), light=(169, 126, 98), max_len=65)
    # hem stitching along the two long edges
    for y in range(0, h, 5):
        rect(arr, 3, y, 5, min(h, y + 2), hexc("b49b79"), 0.55, dither=True)
        rect(arr, w - 5, y, w - 3, min(h, y + 2), hexc("b19978"), 0.55, dither=True)
    return arr


def paint_blanket_side(w=112, h=24, seed=5450):
    arr = paint_fabric(w, h, hexc("7a503d"), seed, contrast=0.4, bias=0.46, chunk=2, weave=0.13, weave_size=2, scratch=5,
                       stains=[dict(seed=seed + 2, count=4, color=hexc("4e4a40"), rmin=3, rmax=9, aspect=0.5, strength=0.7, density=4.5),
                               dict(seed=seed + 3, count=3, color=hexc("9d7458"), rmin=3, rmax=8, aspect=0.6, strength=0.62, density=4.0)],
                       stripes=[dict(axis="x", start=6, end=11, color=hexc("3d5050"), strength=0.88),
                                dict(axis="x", start=13, end=16, color=hexc("bfb08d"), strength=0.86),
                                dict(axis="x", start=18, end=22, color=hexc("653931"), strength=0.9)],
                       factors=(0.43, 0.61, 0.8, 0.96, 1.11, 1.26),
                       weights=(0.08, 0.15, 0.22, 0.27, 0.19, 0.09), grad=(0.12, 0.02, 0.08), edge_dark=0.28)
    # hem fold line
    rect(arr, 0, 3, w, 4, hexc("3b2b27"), 0.7, dither=True)
    rect(arr, 0, 4, w, 5, hexc("a98064"), 0.42, dither=True)
    blobs(arr, seed=seed + 8, count=4, color=hexc("353c3a"), rmin=3, rmax=9, aspect=0.4, strength=0.7, density=4.8, only_y=(h - 7, h - 1))
    return arr


def paint_blanket_fold(w=112, h=28, seed=5500):
    arr = paint_fabric(w, h, hexc("91674e"), seed, contrast=0.39, bias=0.49, chunk=2, weave=0.14, weave_size=2, scratch=4,
                       stains=[dict(seed=seed + 2, count=4, color=hexc("ae886a"), rmin=4, rmax=12, aspect=0.5, strength=0.6, density=4.0),
                               dict(seed=seed + 3, count=3, color=hexc("694535"), rmin=3, rmax=9, aspect=0.6, strength=0.62, density=4.2)],
                       stripes=[dict(axis="y", start=18, end=21, color=hexc("653931"), strength=0.92),
                                dict(axis="y", start=22, end=24, color=hexc("bfb08d"), strength=0.86)],
                       factors=(0.5, 0.68, 0.84, 0.97, 1.09, 1.2),
                       weights=(0.06, 0.12, 0.2, 0.28, 0.21, 0.13), grad=(0.15, 0.03, 0.1), edge_dark=0.3)
    rect(arr, 0, 3, w, 5, hexc("443129"), 0.5, dither=True)
    _creases(arr, seed + 5, 6, dark=(86, 57, 44), light=(178, 138, 108), max_len=55)
    return arr


def paint_bed_tag(w=48, h=16, seed=5550):
    arr = paint_metal(w, h, hexc("9a9580"), seed, contrast=0.35, bias=0.5, chunk=2, rust=0.025, scratch=3, streak=1, top_rust=True, bottom_rust=True, side_rust=True)
    pixel_border(arr, 0, 0, w, h, hexc("293b3c"), hexc("c9c4aa"), 1)
    draw_pixel_text(arr, "К-07", 5, 3, hexc("283537"), size=9)
    return arr


def paint_blanket_label(w=48, h=16, seed=5560):
    arr = paint_fabric(w, h, hexc("b7ad92"), seed, contrast=0.28, bias=0.52, chunk=2, weave=0.15, weave_size=2, scratch=1,
                       stains=[dict(seed=seed + 1, count=2, color=hexc("8a7a60"), rmin=2, rmax=5, aspect=0.7, strength=0.57, density=4.0)],
                       factors=(0.6, 0.78, 0.9, 1.0, 1.08, 1.15), grad=(0.02, 0.0, 0.04), edge_dark=0.4)
    draw_pixel_text(arr, "АРТ. 217", 3, 1, hexc("4a4c43"), size=7)
    draw_pixel_text(arr, "ШЕРСТЬ 100%", 3, 9, hexc("59594c"), size=5)
    return arr


def register_bed(atlas: Atlas):
    atlas.add("mattress_top", 80, 160, lambda w, h: img_from(paint_mattress_top(w, h, 5100)))
    atlas.add("mattress_side", 152, 28, lambda w, h: img_from(paint_mattress_side(w, h, 5150)))
    atlas.add("pillow_top", 80, 56, lambda w, h: img_from(paint_pillow_top(w, h, 5200)))
    atlas.add("pillow_side", 64, 24, lambda w, h: img_from(paint_pillow_side(w, h, 5250)))
    atlas.add("sheet_top", 96, 96, lambda w, h: img_from(paint_sheet_top(w, h, 5300)))
    atlas.add("blanket_top", 112, 128, lambda w, h: img_from(paint_blanket_top(w, h, 5400)))
    atlas.add("blanket_side", 112, 24, lambda w, h: img_from(paint_blanket_side(w, h, 5450)))
    atlas.add("blanket_fold", 112, 28, lambda w, h: img_from(paint_blanket_fold(w, h, 5500)))
    atlas.add("frame_paint", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("6c817b"), 5520, contrast=0.42, bias=0.48, chunk=3, rust=0.035, rust_clusters=1, scratch=7, streak=5, top_rust=True, bottom_rust=True, side_rust=True,
                                                                             factors=(0.43, 0.62, 0.82, 1.0, 1.14, 1.28, 1.42))))
    atlas.add("rust_bed", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("7e533d"), 5530, contrast=0.47, bias=0.45, chunk=2, rust=0.05, rust_clusters=1, scratch=4, streak=3, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("hardware", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("858b80"), 5540, contrast=0.43, bias=0.48, chunk=2, rust=0.035, rust_clusters=1, scratch=4, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("rubber", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("263135"), 5545, contrast=0.42, bias=0.44, chunk=2, rust=0.006, scratch=3, streak=0, grad=(0.03, 0.02, 0.03),
                                                                    factors=(0.55, 0.78, 1.0, 1.25, 1.5), weights=(0.16, 0.27, 0.33, 0.18, 0.06))))
    atlas.add("tag_bed", 48, 16, lambda w, h: img_from(paint_bed_tag(w, h, 5550)))
    atlas.add("blanket_label", 48, 16, lambda w, h: img_from(paint_blanket_label(w, h, 5560)))
    atlas.add("sheet_ruffle", 64, 24, lambda w, h: img_from(paint_fabric(w, h, hexc("a6a99b"), 5570, contrast=0.32, bias=0.5, chunk=2, weave=0.17, weave_size=2, scratch=3,
                                                                                  stains=[dict(seed=5571, count=3, color=hexc("8d836e"), rmin=3, rmax=9, aspect=0.6, strength=0.6, density=4.3)],
                                                                                  factors=(0.46, 0.65, 0.82, 0.96, 1.09, 1.2), grad=(0.08, 0.0, 0.1), edge_dark=0.24)))


# --------------------------------------------------------------------------
# ROTARY TELEPHONE — aged bakelite TA-68-style desk phone (0.25 × 0.22 × 0.18 m)
# --------------------------------------------------------------------------

def paint_bakelite(w, h, base, seed, *, contrast=0.34, bias=0.5, chunk=2, scratch=5, highlight=True):
    colors = [shade(base, f) for f in (0.43, 0.62, 0.8, 0.94, 1.06, 1.18, 1.34, 1.52)]
    arr = dither_palette(
        w, h, colors, seed=seed, weights=[0.06, 0.11, 0.16, 0.23, 0.2, 0.13, 0.08, 0.03],
        bias=bias, contrast=contrast, grad=grad_field(w, h, 0.12, 0.05, 0.12), chunk=chunk,
    )
    blobs(arr, seed=seed + 3, count=4, color=shade(base, 0.62), rmin=2, rmax=8, aspect=0.7, strength=0.55, density=4.2)
    blobs(arr, seed=seed + 4, count=3, color=shade(base, 1.23), rmin=2, rmax=7, aspect=0.7, strength=0.5, density=4.0)
    scratches(arr, seed=seed + 7, count=scratch, colors=[shade(base, 1.42), shade(base, 0.55)], max_len=max(5, w // 4), strength=0.55)
    # fine hairline crack
    rng = random.Random(seed + 10)
    x0, y0 = rng.randint(w // 2, w - 5), 3
    for k in range(min(h // 2, 14)):
        px, py = x0 + int(math.sin(k * 0.8) * 2), y0 + k
        if 0 <= px < w and 0 <= py < h:
            arr[py, px] = shade(base, 0.34)
    return arr


def paint_rotary_dial(w=112, h=112, seed=6100):
    cx = cy = (w - 1) / 2
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - cx, yy - cy
    r = np.sqrt(dx * dx + dy * dy)
    bg = hexc("2d2925")
    # face colours — warm aged celluloid / enamel
    face_cols = [hexc("5a5142"), hexc("756b57"), hexc("91856c"), hexc("aa9d81"), hexc("c0b391"), hexc("d1c5a4")]
    fields = grad_field(w, h, 0.11, 0.05, 0.14) + (np.sqrt(((xx - 34) / 56) ** 2 + ((yy - 30) / 56) ** 2) - 0.5) * (-0.16)
    arr = dither_palette(w, h, face_cols, seed=seed, weights=[0.05, 0.11, 0.19, 0.27, 0.25, 0.13],
                         bias=0.5, contrast=0.34, grad=fields, chunk=2)
    # dark outer bezel ring
    bez = dither_palette(w, h, [hexc("15191a"), hexc("252726"), hexc("393831"), hexc("504c40")],
                         seed=seed + 2, weights=[0.17, 0.32, 0.34, 0.17], bias=0.46, contrast=0.35,
                         grad=fields * 0.7, chunk=2)
    arr[r > 47.5] = bez[r > 47.5]
    arr[r > 54.5] = bg
    # raised lip and inner circular groove
    arr[(r > 46.5) & (r <= 47.5)] = hexc("3d362d")
    arr[(r > 45.4) & (r <= 46.5)] = hexc("d8ccad")
    arr[(r > 19.0) & (r <= 21.2)] = hexc("473a30")
    arr[(r > 18.0) & (r <= 19.0)] = hexc("9f9179")
    # ten finger holes and numerals, clockwise; open gap at ~4–5 o'clock for the finger stop
    hole_radius, hole_r, numeral_radius = 28.5, 6.3, 39.3
    start_deg, step_deg = 64.0, 32.0
    for i in range(10):
        ang = math.radians(start_deg + i * step_deg)
        hx, hy = cx + math.cos(ang) * hole_radius, cy + math.sin(ang) * hole_radius
        d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2)
        arr[(d <= hole_r + 1.6) & (d > hole_r + 0.2)] = hexc("e2d6b7")
        arr[(d <= hole_r + 0.2) & (d > hole_r - 1.2)] = hexc("554a3b")
        arr[d <= hole_r - 1.2] = hexc("211d19")
        # inner crescent of light on the underside of each hole
        inner_hi = (d > hole_r - 2.8) & (d <= hole_r - 1.6) & (yy > hy + 1.0)
        arr[inner_hi] = hexc("453c30")
        nx, ny = cx + math.cos(ang) * numeral_radius, cy + math.sin(ang) * numeral_radius
        draw_pixel_text(arr, str((i + 1) % 10), int(round(nx)), int(round(ny)), hexc("2a221c"), size=8, anchor="mm")
    # center number card, slightly dirty
    mask_center = r <= 17.5
    arr[mask_center] = np.where(
        (bayer(w, h) < 0.45)[mask_center][:, None],
        np.asarray(hexc("c6b995"), dtype=np.uint8),
        arr[mask_center],
    )
    draw_pixel_text(arr, "В-6", int(cx), int(cy - 2), hexc("6d362c"), size=13, anchor="mm")
    draw_pixel_text(arr, "АМЦ 01", int(cx), int(cy + 10), hexc("4c4a40"), size=5, anchor="mm")
    # finger-wear ring, smudges, grime in the rim
    sm = np.exp(-((r - 24.0) / 4.0) ** 2) * 0.20
    smudge = (bayer(w, h) < sm) & (r > 20) & (r < 45)
    arr[smudge] = np.where(
        (bayer(w, h)[smudge] < 0.45)[:, None],
        np.asarray(hexc("7b6b53"), dtype=np.uint8),
        arr[smudge],
    )
    blobs(arr, seed=seed + 7, count=5, color=hexc("6d5a45"), rmin=3, rmax=11, aspect=0.8, strength=0.55, density=4.2)
    blobs(arr, seed=seed + 8, count=4, color=hexc("e0d4b6"), rmin=2, rmax=6, aspect=0.8, strength=0.48, density=3.8)
    # chipped lip
    rng = random.Random(seed + 12)
    for _ in range(7):
        a = rng.uniform(0, 6.28)
        rr = rng.uniform(49.2, 53.5)
        px, py = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        draw_pixel_disc(arr, px, py, rng.uniform(0.9, 2.2), rng.choice([hexc("9f9277"), hexc("7a523c")]))
    # outside the bezel is masked dark (geometry is a 14-gon)
    arr[r > 55.5] = bg
    return arr


def paint_dial_center(w=32, h=32, seed=6150):
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:] = hexc("3d342b")
    yy, xx = np.mgrid[0:h, 0:w]
    cy = cx = 15.5
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    face = dither_palette(w, h, [hexc("786d57"), hexc("94886e"), hexc("ad9f80"), hexc("c2b492"), hexc("d5c8a6")],
                          seed=seed, weights=[0.08, 0.17, 0.28, 0.3, 0.17], bias=0.5, contrast=0.33,
                          grad=grad_field(w, h, 0.1, 0.06, 0.12), chunk=1)
    arr[r <= 13.6] = face[r <= 13.6]
    arr[(r > 13.6) & (r <= 15.0)] = hexc("c0b290")
    arr[r > 15.0] = hexc("3a3129")
    draw_pixel_text(arr, "В-6", 15, 13, hexc("6c352c"), size=8, anchor="mm")
    draw_pixel_text(arr, "01", 15, 21, hexc("4c493f"), size=5, anchor="mm")
    blobs(arr, seed=seed + 2, count=1, color=hexc("74664e"), rmin=2, rmax=4, aspect=0.8, strength=0.5, density=4.5)
    return arr


def paint_number_card(w=32, h=16, seed=6200):
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:] = hexc("302c26")
    rect(arr, 1, 1, w - 1, h - 1, hexc("bdb392"), 0.94, dither=True)
    pixel_border(arr, 1, 1, w - 1, h - 1, hexc("2e2b25"), hexc("dbd0ad"), 1)
    draw_pixel_text(arr, "01", 4, 2, hexc("2d302e"), size=10)
    draw_pixel_text(arr, "СВЯЗЬ", 18, 4, hexc("5e3e33"), size=5)
    draw_pixel_text(arr, "В-6", 20, 9, hexc("4a493f"), size=5)
    blobs(arr, seed=seed + 1, count=1, color=hexc("89765a"), rmin=2, rmax=4, aspect=0.6, strength=0.5, density=4.0)
    return arr


def register_phone(atlas: Atlas):
    atlas.add("body_side", 112, 64, lambda w, h: img_from(paint_bakelite(w, h, hexc("928974"), 6101, contrast=0.35, bias=0.48, scratch=7)))
    atlas.add("body_top", 112, 64, lambda w, h: img_from(paint_bakelite(w, h, hexc("a0967e"), 6102, contrast=0.31, bias=0.52, scratch=5)))
    atlas.add("handset_dark", 64, 48, lambda w, h: img_from(paint_bakelite(w, h, hexc("3e3630"), 6103, contrast=0.39, bias=0.48, scratch=4)))
    atlas.add("handset_cup", 48, 32, lambda w, h: img_from(paint_bakelite(w, h, hexc("473e36"), 6104, contrast=0.38, bias=0.5, scratch=3)))
    atlas.add("cradle", 32, 24, lambda w, h: img_from(paint_bakelite(w, h, hexc("776f5e"), 6105, contrast=0.36, bias=0.46, scratch=2)))
    atlas.add("dial_face", 112, 112, lambda w, h: img_from(paint_rotary_dial(w, h, 6110)))
    atlas.add("dial_center", 32, 32, lambda w, h: img_from(paint_dial_center(w, h, 6150)))
    atlas.add("number_card", 32, 16, lambda w, h: img_from(paint_number_card(w, h, 6200)))
    atlas.add("dial_bezel", 32, 32, lambda w, h: img_from(paint_bakelite(w, h, hexc("2e2b27"), 6210, contrast=0.42, bias=0.45, scratch=2)))
    atlas.add("hardware", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("96998d"), 6220, contrast=0.44, bias=0.48, chunk=2, rust=0.032, rust_clusters=1, scratch=5, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("rubber", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("252f33"), 6230, contrast=0.42, bias=0.44, chunk=2, rust=0.006, scratch=3, streak=0, grad=(0.03, 0.02, 0.03),
                                                                    factors=(0.55, 0.78, 1.0, 1.25, 1.5), weights=(0.16, 0.27, 0.33, 0.18, 0.06))))
    atlas.add("cord", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("342d28"), 6240, contrast=0.42, bias=0.48, chunk=2, rust=0.01, scratch=3, streak=0, grad=(0.12, 0.08, 0.06),
                                                                  factors=(0.42, 0.62, 0.85, 1.0, 1.28, 1.55), weights=(0.07, 0.13, 0.2, 0.3, 0.21, 0.09))))
    atlas.add("accent_red", 24, 16, lambda w, h: img_from(paint_metal(w, h, hexc("a44f35"), 6250, contrast=0.4, bias=0.5, chunk=2, rust=0.02, scratch=2, streak=1, grad=(0.08, 0.08, 0.04),
                                                                          factors=(0.5, 0.7, 0.88, 1.0, 1.15, 1.3, 1.45))))


# --------------------------------------------------------------------------
# BEDSIDE CABINET — olive laminate, one drawer, door ajar, mug + linen inside
# --------------------------------------------------------------------------

def paint_nightstand_top(w=112, h=90, seed=7100):
    base = hexc("79816d")
    arr = paint_laminate(
        w, h, base, seed, contrast=0.28, bias=0.5, chunk=4, scratch=11, rust=0.01, grain=0.07,
        stains=[
            dict(seed=seed + 2, count=7, color=hexc("5f6a5d"), rmin=4, rmax=14, aspect=0.65, strength=0.65, density=4.0),
            dict(seed=seed + 3, count=4, color=hexc("969a80"), rmin=4, rmax=12, aspect=0.7, strength=0.62, density=3.8),
            dict(seed=seed + 4, count=2, color=hexc("453b31"), rmin=2, rmax=3.3, aspect=0.9, strength=0.8, density=5.0),
        ],
        factors=(0.64, 0.82, 0.96, 1.08, 1.22),
        weights=(0.08, 0.16, 0.36, 0.28, 0.12),
    )
    # cup rings at the front-left, where a mug used to stand
    _ring(arr, 23, 65, 12.5, 9.5, hexc("4e4438"), 0.76, 1.25)
    _ring(arr, 22, 64, 11.2, 8.4, hexc("9c9a82"), 0.45, 0.8)
    _ring(arr, 93, 24, 7.5, 6.0, hexc("51483b"), 0.48, 0.9)
    # cigarette scorch, chipped front-right corner
    draw_pixel_disc(arr, 91, 72, 3.8, hexc("342d29"), hexc("8a7658"))
    draw_pixel_disc(arr, 90, 71, 1.3, hexc("b2a482"))
    for y in range(0, 13):
        for x in range(w - 14 + y, w):
            if (x + y) % 3 or y > 5:
                arr[y, x] = hexc("5d675f")
    arr[0, :] = hexc("343f3e")
    arr[:, 0] = hexc("343f3e")
    arr[h - 1, :] = hexc("3e4a46")
    arr[:, w - 1] = hexc("2e3b3b")
    scratches(arr, seed=seed + 20, count=9, colors=[hexc("aab096"), hexc("4c574f")], max_len=22, strength=0.55)
    return arr


def paint_nightstand_side(w=64, h=92, seed=7200):
    arr = paint_laminate(w, h, hexc("667568"), seed, contrast=0.3, bias=0.47, chunk=3, scratch=7, rust=0.008, grain=0.09,
                         stains=[dict(seed=seed + 2, count=5, color=hexc("465851"), rmin=4, rmax=14, aspect=0.65, strength=0.65, density=4.0),
                                 dict(seed=seed + 3, count=3, color=hexc("7c8a77"), rmin=3, rmax=10, aspect=0.7, strength=0.58, density=3.8)],
                         edge_dark=0.2)
    # an old varnished water mark and scuffs near the bottom
    _ring(arr, 38, 43, 11, 8, hexc("4d4a3d"), 0.5, 1.0)
    blobs(arr, seed=seed + 7, count=4, color=hexc("354841"), rmin=3, rmax=10, aspect=0.45, strength=0.65, density=4.6,
          only_y=(h - 15, h - 1))
    scratches(arr, seed=seed + 13, count=6, colors=[hexc("9ba189"), hexc("3c4c46")], max_len=18, strength=0.5)
    # round ventilation / cable hole with metal ring near the back upper corner
    yy, xx = np.mgrid[0:h, 0:w]
    hx, hy = 48, 22
    d = np.sqrt((xx - hx) ** 2 + (yy - hy) ** 2)
    arr[(d <= 7.5) & (d > 5.8)] = hexc("36433f")
    arr[(d <= 5.8)] = hexc("17272b")
    arr[(d <= 5.8) & (d > 4.3)] = hexc("596a66")
    return arr


def paint_nightstand_drawer(w=88, h=24, seed=7300):
    base = hexc("697463")
    arr = paint_laminate(w, h, base, seed, contrast=0.28, bias=0.49, chunk=3, scratch=5, rust=0.008, grain=0.07, edge_dark=0.2)
    pixel_border(arr, 2, 2, w - 2, h - 2, hexc("36423e"), hexc("9da188"), 1)
    rect(arr, 4, 4, w - 4, 5, hexc("8c927c"), 0.4, dither=True)
    rect(arr, 4, h - 5, w - 4, h - 4, hexc("232f30"), 0.62, dither=True)
    # keyhole plate
    rect(arr, w - 24, 4, w - 18, 14, hexc("2c3634"), 0.9)
    rect(arr, w - 23, 5, w - 19, 13, hexc("9b9a86"), 0.92, dither=True)
    rect(arr, w - 22, 7, w - 20, 10, hexc("1a2426"))
    draw_pixel_text(arr, "Т-19", 6, 5, hexc("b0ad92"), size=7, shadow=hexc("313d39"))
    scratches(arr, seed=seed + 6, count=4, colors=[hexc("b6b69b"), hexc("3d4c46")], max_len=15, strength=0.5)
    return arr


def paint_nightstand_door(w=88, h=60, seed=7400):
    base = hexc("647162")
    arr = paint_laminate(w, h, base, seed, contrast=0.3, bias=0.48, chunk=3, scratch=8, rust=0.007, grain=0.08, edge_dark=0.24,
                         stains=[dict(seed=seed + 2, count=4, color=hexc("475b53"), rmin=4, rmax=12, aspect=0.65, strength=0.65, density=4.0),
                                 dict(seed=seed + 3, count=3, color=hexc("83907a"), rmin=3, rmax=9, aspect=0.7, strength=0.58, density=3.8)])
    # framed inset panel
    rect(arr, 5, 5, w - 5, 6, hexc("3d4b46"), 0.8)
    rect(arr, 5, 5, 6, h - 5, hexc("3d4b46"), 0.8)
    rect(arr, 5, h - 6, w - 5, h - 5, hexc("9da489"), 0.55, dither=True)
    rect(arr, w - 6, 5, w - 5, h - 5, hexc("9da489"), 0.5, dither=True)
    rect(arr, 11, 11, w - 11, 12, hexc("4a5951"), 0.62, dither=True)
    rect(arr, 11, 11, 12, h - 12, hexc("4a5951"), 0.62, dither=True)
    rect(arr, 11, h - 12, w - 11, h - 11, hexc("8e9680"), 0.4, dither=True)
    rect(arr, w - 12, 11, w - 11, h - 12, hexc("8e9680"), 0.4, dither=True)
    # center panel slightly lighter, old scratched varnish
    blobs(arr, seed=seed + 10, count=4, color=hexc("748270"), rmin=4, rmax=14, aspect=0.65, strength=0.6, density=4.0,
          only_x=(16, w - 16), only_y=(16, h - 16))
    # inventory stencil low on the door, enamel paint
    draw_pixel_text(arr, "Т-19", w - 28, h - 19, hexc("b6b395"), size=8, shadow=hexc("33413c"))
    # drip stain from the bottom hinge area
    streaks(arr, seed=seed + 20, count=2, color=hexc("5a3f32"), max_len=17, x_range=(5, 14), y_start=8, width=1)
    # chipped bottom-right edge showing raw board
    for y in range(h - 8, h):
        for x in range(w - 11 + (h - 1 - y), w):
            if (x + y) % 2 == 0:
                arr[y, x] = hexc("89735b") if (y + x) % 4 else hexc("3c382f")
    scratches(arr, seed=seed + 23, count=6, colors=[hexc("99a088"), hexc("3e4f49")], max_len=18, strength=0.5)
    return arr


def paint_nightstand_interior(w=56, h=56, seed=7500):
    arr = paint_wood(w, h, hexc("5b5140"), seed, vertical=True, contrast=0.36, bias=0.4, chunk=3, grad=(0.08, 0.0, 0.16))
    # damp and dust in the corners
    blobs(arr, seed=seed + 2, count=5, color=hexc("252e2c"), rmin=3, rmax=10, aspect=0.6, strength=0.65, density=4.6)
    blobs(arr, seed=seed + 3, count=3, color=hexc("868771"), rmin=2, rmax=7, aspect=0.7, strength=0.5, density=4.0)
    scratches(arr, seed=seed + 6, count=5, colors=[hexc("8b8168"), hexc("302e27")], max_len=16, strength=0.5)
    return arr


def paint_mug_outer(w=64, h=32, seed=7600):
    arr = paint_fabric(w, h, hexc("b3ad95"), seed, contrast=0.28, bias=0.52, chunk=2, weave=0.03, weave_size=2, scratch=4,
                       stains=[dict(seed=seed + 2, count=5, color=hexc("726b56"), rmin=2, rmax=6, aspect=0.7, strength=0.62, density=4.5),
                               dict(seed=seed + 3, count=3, color=hexc("d6ceb2"), rmin=2, rmax=5, aspect=0.8, strength=0.52, density=4.0)],
                       factors=(0.55, 0.72, 0.86, 0.97, 1.07, 1.17), grad=(0.04, 0.03, 0.06), edge_dark=0.25)
    # cobalt-blue enamel bands at the rim and foot
    for y, col, st in ((1, hexc("2e505c"), 0.94), (2, hexc("436a78"), 0.8), (4, hexc("58727a"), 0.45),
                       (h - 4, hexc("3b5b67"), 0.8), (h - 2, hexc("263f4a"), 0.9)):
        rect(arr, 0, y, w, y + 1, col, st, dither=True)
    # tiny enamel factory mark
    draw_pixel_text(arr, "АМЦ", 27, 13, hexc("4a6570"), size=6)
    # chipped enamel spots -> dark metal/rust
    rng = random.Random(seed + 8)
    for _ in range(8):
        x, y = rng.randrange(w), rng.randrange(3, h - 2)
        c = rng.choice([hexc("3b302a"), hexc("76503b"), hexc("261f1d")])
        rect(arr, x, y, x + rng.randint(1, 3), y + rng.randint(1, 2), c, 0.95)
    # vertical polished highlight streak
    rect(arr, 22, 6, 23, h - 5, hexc("d6cfb6"), 0.35, dither=True)
    return arr


def paint_mug_top(w=24, h=24, seed=7650):
    yy, xx = np.mgrid[0:h, 0:w]
    cx = cy = (w - 1) / 2
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    arr = dither_palette(w, h, [hexc("28241f"), hexc("37312a"), hexc("4a4033"), hexc("66543d")],
                         seed=seed, weights=[0.2, 0.32, 0.3, 0.18], bias=0.46, contrast=0.35,
                         grad=(r / 12.0) * 0.22, chunk=2)
    arr[(r <= 11.6) & (r > 10.2)] = hexc("b9b299")
    arr[(r <= 10.2) & (r > 9.3)] = hexc("6a695c")
    arr[(r <= 9.3) & (r > 8.3)] = hexc("343b3c")
    # a little tea-colored reflection
    arr[(r > 4) & (r < 6) & (xx < cx) & (yy < cy) & (bayer(w, h) < 0.45)] = hexc("74634a")
    arr[r > 12.0] = hexc("b3ad95")
    return arr


def paint_cloth(w=48, h=32, seed=7700):
    arr = paint_fabric(w, h, hexc("697778"), seed, contrast=0.35, bias=0.5, chunk=2, weave=0.2, weave_size=2, scratch=3,
                       stains=[dict(seed=seed + 2, count=3, color=hexc("9a9a88"), rmin=3, rmax=8, aspect=0.7, strength=0.6, density=4.2),
                               dict(seed=seed + 3, count=2, color=hexc("3e4d4f"), rmin=2, rmax=5, aspect=0.8, strength=0.65, density=4.4)],
                       stripes=[dict(axis="x", start=9, end=12, color=hexc("c3beaa"), strength=0.8),
                                dict(axis="x", start=14, end=16, color=hexc("c3beaa"), strength=0.72),
                                dict(axis="x", start=32, end=35, color=hexc("c3beaa"), strength=0.8)],
                       factors=(0.48, 0.67, 0.84, 0.97, 1.08, 1.18), grad=(0.08, 0.02, 0.1), edge_dark=0.3)
    _creases(arr, seed + 8, 6, dark=(54, 68, 71), light=(190, 191, 172), max_len=30)
    return arr


def paint_nightstand_label(w=48, h=16, seed=7750):
    arr = paint_laminate(w, h, hexc("c3b892"), seed, contrast=0.3, bias=0.52, chunk=2, scratch=3, rust=0.0, grain=0.04, edge_dark=0)
    pixel_border(arr, 0, 0, w, h, hexc("494438"), hexc("ded1a7"), 1)
    draw_pixel_text(arr, "Т-19", 4, 2, hexc("303a3b"), size=9)
    draw_pixel_text(arr, "ПАЛАТА 2", 24, 6, hexc("51554f"), size=5)
    blobs(arr, seed=seed + 2, count=1, color=hexc("8d7556"), rmin=2, rmax=4, aspect=0.7, strength=0.5, density=4.0)
    return arr


def register_nightstand(atlas: Atlas):
    atlas.add("top_lam", 112, 90, lambda w, h: img_from(paint_nightstand_top(w, h, 7100)))
    atlas.add("side_lam", 64, 92, lambda w, h: img_from(paint_nightstand_side(w, h, 7200)))
    atlas.add("drawer_face", 88, 24, lambda w, h: img_from(paint_nightstand_drawer(w, h, 7300)))
    atlas.add("door_face", 88, 60, lambda w, h: img_from(paint_nightstand_door(w, h, 7400)))
    atlas.add("interior_back", 56, 56, lambda w, h: img_from(paint_nightstand_interior(w, h, 7500)))
    atlas.add("back_panel", 60, 92, lambda w, h: img_from(paint_laminate(w, h, hexc("53675e"), 7520, contrast=0.3, bias=0.42, chunk=4, scratch=5, rust=0.008, grain=0.08,
                                                                                 stains=[dict(seed=7521, count=4, color=hexc("344840"), rmin=4, rmax=14, aspect=0.65, strength=0.65, density=4.0)])))
    atlas.add("shelf_wood", 56, 16, lambda w, h: img_from(paint_wood(w, h, hexc("655d4b"), 7530, contrast=0.35, bias=0.46, chunk=2, scratches_n=3, grad=(0.03, 0.0, 0.08))))
    atlas.add("edge_wood", 56, 12, lambda w, h: img_from(paint_wood(w, h, hexc("5c5646"), 7535, contrast=0.35, bias=0.46, chunk=2, scratches_n=3, grad=(0.03, 0.0, 0.08))))
    atlas.add("leg_lam", 24, 40, lambda w, h: img_from(paint_laminate(w, h, hexc("5c6b5f"), 7540, contrast=0.3, bias=0.45, chunk=2, scratch=4, rust=0.008, grain=0.09, edge_dark=0.25)))
    atlas.add("hardware", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("8f9182"), 7550, contrast=0.43, bias=0.48, chunk=2, rust=0.04, rust_clusters=1, scratch=5, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("towel_rail", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("969d94"), 7560, contrast=0.42, bias=0.5, chunk=2, rust=0.03, scratch=4, streak=1, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("mug_outer", 64, 32, lambda w, h: img_from(paint_mug_outer(w, h, 7600)))
    atlas.add("mug_top", 24, 24, lambda w, h: img_from(paint_mug_top(w, h, 7650)))
    atlas.add("cloth", 48, 32, lambda w, h: img_from(paint_cloth(w, h, 7700)))
    atlas.add("label_nightstand", 48, 16, lambda w, h: img_from(paint_nightstand_label(w, h, 7750)))
