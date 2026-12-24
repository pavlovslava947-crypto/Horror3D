"""Reusable hand-painted surface recipes (all deterministic)."""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from texture_lib import (
    FONT_DIR,
    Atlas,
    arr_from,
    bayer,
    blobs,
    dither_palette,
    draw_pixel_text,
    gradient,
    hexc,
    img_from,
    lowres_noise,
    mix,
    outline,
    rect,
    rust_spread,
    scratches,
    shade,
    smooth_noise,
    streaks,
)


def grad_field(w, h, vertical=0.0, horizontal=0.0, radial=0.0):
    g = np.zeros((h, w), dtype=np.float32)
    if vertical:
        g += np.linspace(vertical / 2, -vertical / 2, h, dtype=np.float32)[:, None]
    if horizontal:
        g += np.linspace(horizontal / 2, -horizontal / 2, w, dtype=np.float32)[None, :]
    if radial:
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.sqrt(((xx - (w - 1) / 2) / max(1, w / 2)) ** 2 + ((yy - (h - 1) / 2) / max(1, h / 2)) ** 2)
        g += (d - 0.6) * radial
    return g


def paint_metal(
    w,
    h,
    base,
    seed,
    *,
    contrast=0.42,
    bias=0.48,
    chunk=3,
    rib=None,
    rib_period=4,
    seams_y=(),
    seams_x=(),
    rivets=(),
    rust=0.02,
    rust_clusters=0,
    scratch=4,
    streak=2,
    top_rust=False,
    bottom_rust=False,
    side_rust=False,
    blobs_spec=None,
    factors=(0.52, 0.72, 0.9, 1.0, 1.14, 1.28, 1.42),
    weights=(0.07, 0.11, 0.17, 0.27, 0.21, 0.12, 0.05),
    grad=(0.05, 0.0, 0.03),
    edge_dark=0.05,
):
    colors = [shade(base, f) for f in factors]
    fields = grad_field(w, h, *grad)
    yy, xx = np.mgrid[0:h, 0:w]
    if rib == "v":
        pat = np.array([0.0, 0.08, -0.06, 0.03], dtype=np.float32)
        fields += pat[xx % rib_period]
    elif rib == "h":
        pat = np.array([0.0, 0.08, -0.06, 0.03], dtype=np.float32)
        fields += pat[yy % rib_period]
    elif rib == "fine_v":
        fields += (((xx // max(1, rib_period // 2)) % 2) * 2 - 1) * 0.045
    arr = dither_palette(
        w, h, colors, seed=seed, weights=weights, bias=bias, contrast=contrast, grad=fields, chunk=chunk
    )
    # seams read as pressed metal folds
    for sy in seams_y:
        sy = int(sy)
        rect(arr, 0, sy, w, sy + 1, shade(base, 0.35), 0.75, dither=True)
        rect(arr, 0, sy + 1, w, sy + 2, shade(base, 1.46), 0.45, dither=True)
    for sx in seams_x:
        sx = int(sx)
        rect(arr, sx, 0, sx + 1, h, shade(base, 0.35), 0.75, dither=True)
        rect(arr, sx + 1, 0, sx + 2, h, shade(base, 1.46), 0.45, dither=True)
    for rx, ry, r in rivets:
        rr = max(1, int(r))
        draw_pixel_disc(arr, rx, ry, rr, shade(base, 1.55), shade(base, 0.28))
    if edge_dark:
        # darken the outermost pixel, like an inked edge
        border = (xx == 0) | (yy == 0) | (xx == w - 1) | (yy == h - 1)
        arr[border] = (arr[border].astype(np.float32) * (1.0 - edge_dark)).astype(np.uint8)
    for spec in blobs_spec or []:
        blobs(arr, **spec)
    if rust:
        rust_spread(
            arr,
            seed=seed + 71,
            amount=rust,
            edge=0.9,
            clusters=rust_clusters,
            top=top_rust,
            bottom=bottom_rust,
            sides=side_rust,
        )
    if scratch:
        scratches(arr, seed=seed + 91, count=scratch, max_len=max(5, min(w, h) // 3), strength=0.65)
    if streak:
        streaks(arr, seed=seed + 131, count=streak, max_len=max(6, h // 3))
    return arr


def draw_pixel_disc(arr, cx, cy, r, fill, rim=None):
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    if rim is not None:
        arr[(dist <= r + 1) & (dist > r - 0.1)] = rim
    arr[dist <= r] = fill


def paint_laminate(
    w,
    h,
    base,
    seed,
    *,
    contrast=0.28,
    bias=0.5,
    chunk=4,
    scratch=7,
    rust=0.006,
    stains=(),
    grain=0.0,
    factors=(0.7, 0.86, 1.0, 1.12, 1.24),
    weights=(0.08, 0.16, 0.38, 0.29, 0.09),
    grad=(0.04, 0.025, 0.035),
    edge_dark=0.1,
):
    colors = [shade(base, f) for f in factors]
    fields = grad_field(w, h, *grad)
    yy, xx = np.mgrid[0:h, 0:w]
    if grain:
        lines = lowres_noise(w, h, seed + 8, chunk_x=max(6, chunk * 3), chunk_y=2)
        fields += (lines - 0.5) * grain
    arr = dither_palette(
        w, h, colors, seed=seed, weights=weights, bias=bias, contrast=contrast, grad=fields, chunk=chunk
    )
    # small clusters of "speck" laminate flecks
    rng = random.Random(seed + 4)
    for _ in range(max(3, (w * h) // 500)):
        x, y = rng.randrange(w), rng.randrange(h)
        col = rng.choice([colors[1], colors[-2], shade(base, 0.62)])
        rect(arr, x, y, x + rng.randint(1, 2), y + rng.randint(1, 2), col, strength=0.75, dither=True)
    for spec in stains:
        blobs(arr, **spec)
    if rust:
        rust_spread(arr, seed=seed + 11, amount=rust, edge=1.0, top=True, bottom=True, sides=True)
    if scratch:
        scratches(arr, seed=seed + 31, count=scratch, max_len=max(4, min(w, h) // 2), strength=0.68)
    if edge_dark:
        yy, xx = np.mgrid[0:h, 0:w]
        edge = (xx == 0) | (yy == 0) | (xx == w - 1) | (yy == h - 1)
        arr[edge] = shade(base, 0.45)
        edge2 = (xx == 1) | (yy == 1) | (xx == w - 2) | (yy == h - 2)
        arr[edge2] = np.where(
            (bayer(w, h)[edge2] < 0.30)[:, None], np.asarray(shade(base, 0.62), dtype=np.uint8), arr[edge2]
        )
    return arr


def paint_wood(
    w,
    h,
    base,
    seed,
    *,
    vertical=False,
    contrast=0.38,
    bias=0.48,
    chunk=3,
    scratches_n=4,
    factors=(0.5, 0.69, 0.86, 1.0, 1.12, 1.24),
    weights=(0.07, 0.13, 0.2, 0.3, 0.2, 0.1),
    grad=(0.06, 0.0, 0.05),
):
    colors = [shade(base, f) for f in factors]
    fields = grad_field(w, h, *grad)
    yy, xx = np.mgrid[0:h, 0:w]
    if vertical:
        band = lowres_noise(w, h, seed + 2, chunk_x=2, chunk_y=max(12, chunk * 5))
        wave = np.sin((xx / max(2.0, w * 0.11)) + lowres_noise(w, h, seed + 3, max(8, w // 2), max(8, h // 4)) * 4.0)
        fields += (band - 0.5) * 0.39 + wave * 0.065
    else:
        band = lowres_noise(w, h, seed + 2, chunk_x=max(12, chunk * 5), chunk_y=2)
        wave = np.sin((yy / max(2.0, h * 0.11)) + lowres_noise(w, h, seed + 3, max(8, w // 4), max(8, h // 2)) * 4.0)
        fields += (band - 0.5) * 0.39 + wave * 0.065
    arr = dither_palette(
        w, h, colors, seed=seed, weights=weights, bias=bias, contrast=contrast, grad=fields, chunk=chunk
    )
    rng = random.Random(seed)
    # long pores / grain strokes
    if vertical:
        scratches(arr, seed=seed + 5, count=max(3, w // 4), colors=[colors[1], colors[0], colors[-2]], max_len=h // 2,
                  horizontal=False, angle_jitter=0.06, strength=0.42)
    else:
        scratches(arr, seed=seed + 5, count=max(3, h // 3), colors=[colors[1], colors[0], colors[-2]], max_len=w // 2,
                  horizontal=True, angle_jitter=0.06, strength=0.42)
    # a couple of knot eyes
    for _k in range(max(1, (w * h) // 5000)):
        kx, ky = rng.randrange(4, max(5, w - 4)), rng.randrange(4, max(5, h - 4))
        rw, rh = (1, 2) if not vertical else (2, 1)
        arr = black_ellipse(arr, kx, ky, rw + 1, rh + 1, colors[0])
        arr = black_ellipse(arr, kx, ky, rw, rh, colors[1])
    if scratches_n:
        scratches(arr, seed=seed + 17, count=scratches_n, colors=[colors[-1], colors[-2]], max_len=max(5, w // 4), strength=0.5)
    return arr


def black_ellipse(arr, cx, cy, rx, ry, color):
    h, w = arr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    hit = ((xx - cx) / max(0.5, rx)) ** 2 + ((yy - cy) / max(0.5, ry)) ** 2 <= 1.0
    arr[hit] = color
    return arr


def paint_fabric(
    w,
    h,
    base,
    seed,
    *,
    contrast=0.35,
    bias=0.5,
    chunk=2,
    weave=0.11,
    weave_size=2,
    stains=(),
    stripes=(),
    scratch=3,
    factors=(0.52, 0.7, 0.86, 1.0, 1.14, 1.27),
    weights=(0.07, 0.12, 0.18, 0.28, 0.23, 0.12),
    grad=(0.06, 0.0, 0.08),
    edge_dark=None,
):
    colors = [shade(base, f) for f in factors]
    fields = grad_field(w, h, *grad)
    yy, xx = np.mgrid[0:h, 0:w]
    if weave:
        checker = (((xx // weave_size) + (yy // weave_size)) % 2).astype(np.float32) * 2 - 1
        fields += checker * weave
        # little thread dashes
        fields += (((xx % weave_size) == 0) & ((yy // weave_size) % 2 == 0)) * (weave * 0.55)
    arr = dither_palette(
        w, h, colors, seed=seed, weights=weights, bias=bias, contrast=contrast, grad=fields, chunk=chunk
    )
    for spec in stains:
        blobs(arr, **spec)
    for stripe in stripes:
        # stripe = dict(axis='y'|'x', start, end, color, strength, pattern)
        axis = stripe.get("axis", "y")
        a, b = int(stripe["start"]), int(stripe["end"])
        color = stripe["color"]
        strength = stripe.get("strength", 0.92)
        alpha = stripe.get("pattern")
        if axis == "y":
            sub = arr[a:b, :]
            if alpha == "check":
                yy2, xx2 = np.mgrid[0 : b - a, 0:w]
                hit = (((xx2 // 2) + (yy2 // 2)) % 2 == 0) & (bayer(w, b - a) < strength)
            else:
                hit = bayer(w, b - a) < strength
            sub[hit] = color
        else:
            sub = arr[:, a:b]
            if alpha == "check":
                yy2, xx2 = np.mgrid[0:h, 0 : b - a]
                hit = (((xx2 // 2) + (yy2 // 2)) % 2 == 0) & (bayer(b - a, h) < strength)
            else:
                hit = bayer(b - a, h) < strength
            sub[hit] = color
    if scratch:
        scratches(arr, seed=seed + 43, count=scratch, colors=[colors[-1], colors[-2]], max_len=max(5, w // 4), strength=0.45)
    if edge_dark is not None:
        yy, xx = np.mgrid[0:h, 0:w]
        edge = (xx == 0) | (yy == 0) | (xx == w - 1) | (yy == h - 1)
        arr[edge] = shade(base, edge_dark)
    return arr


def pixel_border(arr, x0, y0, x1, y1, dark, light, inset=1):
    rect(arr, x0, y0, x1, y0 + 1, dark, 0.8, dither=True)
    rect(arr, x0, y0, x0 + 1, y1, dark, 0.8, dither=True)
    rect(arr, x0, y1 - 1, x1, y1, light, 0.6, dither=True)
    rect(arr, x1 - 1, y0, x1, y1, light, 0.6, dither=True)


def weather_panel(arr, seed, *, rust=0.015, clusters=1, edge=0.9, top=True, bottom=True, scratch=3, streaks_n=2):
    rust_spread(arr, seed=seed, amount=rust, edge=edge, clusters=clusters, top=top, bottom=bottom, sides=True)
    if scratch:
        scratches(arr, seed=seed + 11, count=scratch, max_len=min(arr.shape[1], arr.shape[0]) // 2, strength=0.55)
    if streaks_n:
        streaks(arr, seed=seed + 17, count=streaks_n, max_len=max(8, arr.shape[0] // 3))
