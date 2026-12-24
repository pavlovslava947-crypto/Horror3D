"""Atlas painters for the separate, hinge-ready station door."""
from __future__ import annotations

import random

from paint_common import paint_metal, pixel_border
from painters_station import draw_window, paint_door_orange
from texture_lib import (
    Atlas,
    blobs,
    draw_pixel_text,
    hexc,
    img_from,
    rect,
    rust_spread,
    scratches,
    streaks,
)


def paint_door_back(w=40, h=72, seed=1210):
    """Interior face of the orange steel door: cold window, 'ВЫХОД', worn plates."""
    arr = paint_metal(w, h, hexc("9b5940"), seed, contrast=0.42, bias=0.49, chunk=2, seams_y=(),
                      rust=0.018, scratch=5, streak=3, top_rust=True, bottom_rust=True, side_rust=True,
                      factors=(0.45, 0.65, 0.84, 1.0, 1.12, 1.25, 1.4))
    pixel_border(arr, 0, 0, w, h, hexc("28383d"), hexc("b6ae99"), 2)
    # cold landing window, no warm light from this side
    gx0, gy0, gw, gh = 8, 7, w - 16, 23
    rect(arr, gx0 - 3, gy0 - 3, gx0 + gw + 3, gy0 + gh + 3, hexc("33484e"))
    draw_window(arr, gx0, gy0, gw, gh, seed=seed + 10, kind="dim", curtain=False)
    # two recessed stamped panels
    for py0, py1 in ((38, 52), (56, 65)):
        pixel_border(arr, 6, py0, w - 6, py1, hexc("54362e"), hexc("c3815c"), 1)
        rect(arr, 8, py0 + 2, w - 8, py0 + 3, hexc("bc7955"), 0.4, dither=True)
        rect(arr, 8, py1 - 3, w - 8, py1 - 2, hexc("673e32"), 0.45, dither=True)
    # painted instruction instead of the entry plate
    draw_pixel_text(arr, "ВЫХОД", 8, 31, hexc("c8b995"), size=7, shadow=hexc("4a302b"))
    # scuffed kickplate and back-side escutcheon (round knob is real geometry)
    rect(arr, 4, h - 7, w - 4, h - 2, hexc("6e7770"), 0.9, dither=True)
    for sx in range(7, w - 5, 4):
        rect(arr, sx, h - 7, sx + 1, h - 2, hexc("3c4747"), 0.85)
    rect(arr, w - 12, 39, w - 7, 48, hexc("303c3e"), 0.96)
    rect(arr, w - 11, 40, w - 8, 47, hexc("797b71"), 0.86, dither=True)
    rect(arr, w - 10, 42, w - 9, 45, hexc("1e282b"))
    # extra wear: dark hand grime around the back knob, rusty bottom edge
    blobs(arr, seed=seed + 19, count=2, color=hexc("5f4035"), rmin=2, rmax=5, aspect=0.9, strength=0.55, density=4.0,
          only_x=(w - 17, w - 3), only_y=(33, 52))
    rust_spread(arr, seed=seed + 9, amount=0.058, edge=0.9, clusters=2, top=True, bottom=True, sides=True)
    streaks(arr, seed=seed + 14, count=4, color=hexc("53372d"), max_len=22)
    scratches(arr, seed=seed + 17, count=4, colors=[hexc("cf9a74"), hexc("52372f")], max_len=14, strength=0.55)
    return arr


def register_door(atlas: Atlas):
    atlas.add("door_orange", 40, 72, lambda w, h: img_from(paint_door_orange(w, h, 808)))
    atlas.add("door_back", 40, 72, lambda w, h: img_from(paint_door_back(w, h, 1210)))
    atlas.add("door_edge", 32, 16, lambda w, h: img_from(paint_metal(
        w, h, hexc("96573e"), 1220, contrast=0.44, bias=0.48, chunk=2, rust=0.035, rust_clusters=1,
        scratch=4, streak=2, top_rust=True, bottom_rust=True, side_rust=True,
        factors=(0.45, 0.65, 0.84, 1.0, 1.12, 1.25, 1.4))))
    atlas.add("hardware", 32, 32, lambda w, h: img_from(paint_metal(
        w, h, hexc("8f9488"), 1230, contrast=0.43, bias=0.48, chunk=2, rust=0.04, rust_clusters=1,
        scratch=5, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
