"""Atlas painters for the elevated Soviet Antarctic station."""
from __future__ import annotations

import math
import random

import numpy as np
from PIL import Image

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


BLUE_BASE = hexc("52737a")
ORANGE = hexc("a65a3d")
CREAM = hexc("c8b88f")
SNOW_FRAME = hexc("9daaa0")


def _line(arr, x0, y0, x1, y1, color, strength=1.0):
    h, w = arr.shape[:2]
    n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
    for i in range(n + 1):
        t = i / n
        x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
        if 0 <= x < w and 0 <= y < h and (strength >= 1 or bayer(1, 1)[0, 0] < strength):
            arr[y, x] = color


def draw_window(arr, x0, y0, w, h, seed=1, kind="dark", curtain=True):
    """An old Soviet framed window: x0/y0 is the glass rectangle."""
    hh, ww = arr.shape[:2]
    rng = random.Random(seed)
    glass = arr[y0 : y0 + h, x0 : x0 + w].copy()
    if kind == "warm":
        colors = [hexc("3d2821"), hexc("65442e"), hexc("916238"), hexc("bd8c4c"), hexc("dcb46b"), hexc("f0d38c")]
        weights = [0.05, 0.11, 0.2, 0.3, 0.24, 0.1]
        bias = 0.52
    elif kind == "dim":
        colors = [hexc("0c1c24"), hexc("18303a"), hexc("2c4850"), hexc("526b6d"), hexc("7e8f86")]
        weights = [0.14, 0.28, 0.28, 0.2, 0.1]
        bias = 0.48
    else:
        colors = [hexc("071218"), hexc("0e222c"), hexc("18343f"), hexc("294b57"), hexc("456671"), hexc("839794")]
        weights = [0.13, 0.24, 0.29, 0.21, 0.1, 0.03]
        bias = 0.44
    gfield = grad_field(w, h, vertical=0.18 if kind == "warm" else -0.10, horizontal=0.02, radial=0.08)
    # diagonal reflection stripes
    yy, xx = np.mgrid[0:h, 0:w]
    diag = (xx + yy * 0.85) / max(1, w + h * 0.85)
    if kind != "warm":
        gfield += np.exp(-((diag - 0.34) / 0.08) ** 2) * 0.13
        gfield += np.exp(-((diag - 0.52) / 0.035) ** 2) * 0.10
    else:
        gfield += np.exp(-((diag - 0.44) / 0.16) ** 2) * 0.10
    glass_arr = dither_palette(w, h, colors, seed=seed, weights=weights, bias=bias, contrast=0.38, grad=gfield, chunk=2)
    if curtain:
        cw = max(2, w // 5)
        for side in ("l", "r"):
            for i in range(cw):
                px = i if side == "l" else w - 1 - i
                fold = 0.68 + 0.12 * math.sin(i * 2.2)
                for py in range(h):
                    if rng.random() < 0.86:
                        col = hexc("9c805d") if kind == "warm" else hexc("586b6c")
                        glass_arr[py, px] = shade(col, fold + (0.06 if (py % 5 < 2) else -0.04))
        # curtain tie / valance
        rect(glass_arr, 0, 0, w, 1, shade(hexc("6a6c61"), 0.88), 0.75)
    if kind == "broken":
        # a jagged black hole and pale fractures
        for py in range(2, h - 2):
            for px in range(w // 2 - 3, w // 2 + 4):
                jag = 2.0 * math.sin(py * 1.7) + 1.2 * math.sin(py * 3.9)
                if abs(px - w // 2) < 1.8 + jag * 0.5 and py > 2 and py < h - 3:
                    glass_arr[py, px] = hexc("050b10")
        for a, b in [((w // 2 - 1, 1), (w // 2 - 3, h - 2)), ((w // 2, 1), (w // 2 + 2, h - 2)),
                     ((1, 3), (w // 2 - 2, 4)), ((w // 2 + 2, h // 2), (w - 2, h // 2 - 2)),
                     ((w - 2, 2), (w // 2 + 2, 5))]:
            _line(glass_arr, *a, *b, hexc("6f8c92"), 1.0)
    # mullions
    mull = hexc("293b40")
    hi = hexc("7f918d")
    vx = w // 2
    hy = int(h * 0.45)
    rect(glass_arr, vx, 0, vx + 1, h, mull, 1.0)
    rect(glass_arr, 0, hy, w, hy + 1, mull, 1.0)
    if w >= 12:
        rect(glass_arr, vx + 1, 0, vx + 2, h, hi, 0.25, dither=True)
        rect(glass_arr, 0, hy + 1, w, hy + 2, hi, 0.22, dither=True)
    arr[y0 : y0 + h, x0 : x0 + w] = glass_arr
    # wooden/metal frame, 2 px around glass, drawn inside provided margin
    fx0, fy0, fx1, fy1 = x0 - 2, y0 - 2, x0 + w + 2, y0 + h + 2
    frame = hexc("899990")
    dark = hexc("2c3e43")
    light = hexc("bcc2af")
    rect(arr, fx0, fy0, fx1, fy0 + 2, frame, 0.94, dither=True)
    rect(arr, fx0, fy1 - 2, fx1, fy1, frame, 0.94, dither=True)
    rect(arr, fx0, fy0, fx0 + 2, fy1, frame, 0.94, dither=True)
    rect(arr, fx1 - 2, fy0, fx1, fy1, frame, 0.94, dither=True)
    rect(arr, fx0, fy0, fx1, fy0 + 1, light, 0.7, dither=True)
    rect(arr, fx0, fy1 - 1, fx1, fy1, dark, 0.8, dither=True)
    rect(arr, fx0, fy0, fx0 + 1, fy1, light, 0.5, dither=True)
    rect(arr, fx1 - 1, fy0, fx1, fy1, dark, 0.75, dither=True)
    # sill and its shadow
    if fy1 + 2 < hh:
        rect(arr, fx0 - 1, fy1, fx1 + 1, fy1 + 1, light, 0.82, dither=True)
        rect(arr, fx0 - 1, fy1 + 1, fx1 + 1, fy1 + 2, dark, 0.78, dither=True)
        streaks(arr, seed=seed + 100, count=2, color=hexc("5d3d30"), max_len=max(4, h // 2), x_range=(fx0 + 2, fx1 - 3), y_start=fy1 + 2, width=1)


def _clad_field(w, h, seed, cell_w, cell_h, *, vertical=0.07, horizontal=0.02, radial=0.06, variance=0.10):
    rng = random.Random(seed + 77)
    fields = grad_field(w, h, vertical, horizontal, radial)
    rows = math.ceil(h / cell_h)
    cols = math.ceil(w / cell_w)
    for j in range(rows):
        for i in range(cols):
            off = rng.uniform(-variance, variance)
            fields[j * cell_h : min(h, (j + 1) * cell_h), i * cell_w : min(w, (i + 1) * cell_w)] += off
    return fields


def _draw_clad_seams(arr, cols, rows, cell_w, cell_h, base):
    h, w = arr.shape[:2]
    for i in range(cols + 1):
        x = min(w - 1, round(i * cell_w))
        rect(arr, x, 0, x + 1, h, shade(base, 0.43), 0.56, dither=True)
        if x + 1 < w:
            rect(arr, x + 1, 0, x + 2, h, shade(base, 1.38), 0.27, dither=True)
    for j in range(rows + 1):
        y = min(h - 1, round(j * cell_h))
        rect(arr, 0, y, w, y + 1, shade(base, 0.43), 0.5, dither=True)
        if y + 1 < h:
            rect(arr, 0, y + 1, w, y + 2, shade(base, 1.38), 0.25, dither=True)


def _cornice_and_skirt(arr, seed, *, cornice=5, skirt=8):
    h, w = arr.shape[:2]
    corn = paint_metal(w, h, hexc("879b95"), seed + 4, contrast=0.35, bias=0.5, chunk=3, seam=None) if False else None
    # cornice band
    if cornice:
        band = dither_palette(
            w, cornice, [hexc("3d5053"), hexc("5c7377"), hexc("7f9693"), hexc("a4b3a6"), hexc("c2cbb9")],
            seed=seed + 5, weights=[0.08, 0.18, 0.32, 0.3, 0.12], bias=0.5, contrast=0.38,
            grad=grad_field(w, cornice, 0.16, 0.02, 0.05), chunk=3,
        )
        arr[:cornice, :] = band
        rect(arr, 0, cornice - 1, w, cornice, hexc("24373e"), 0.85)
        rect(arr, 0, cornice, w, cornice + 1, hexc("1e3037"), 0.42, dither=True)
        rust_spread(arr, seed=seed + 6, amount=0.035, edge=0.8, bottom=True)
    if skirt:
        y0 = h - skirt
        pal = [hexc("1f3138"), hexc("30484f"), hexc("456168"), hexc("607a7b"), hexc("81958f")]
        yy, xx = np.mgrid[0:skirt, 0:w]
        gf = grad_field(w, skirt, 0.08, 0.02, 0.05) + (((yy % 3) == 0) * 2 - 1) * 0.075
        band = dither_palette(w, skirt, pal, seed=seed + 8, weights=[0.1, 0.21, 0.31, 0.26, 0.12], bias=0.46, contrast=0.42, grad=gf, chunk=2)
        arr[y0:, :] = band
        rect(arr, 0, y0, w, y0 + 1, hexc("182b33"), 0.9)
        rect(arr, 0, y0 + 1, w, y0 + 2, hexc("8b9d96"), 0.38, dither=True)
        rust_spread(arr, seed=seed + 9, amount=0.065, edge=0.8, bottom=True, clusters=2)


def _paint_open_doorway(arr, x0, x1, y0, h, seed):
    """Cold, empty vestibule behind the removable door leaf.

    The exterior station has no real interior rooms, so this is a painted dark
    recess: it reads as an opening when the separate door FBX is swung aside.
    """
    w = x1 - x0
    hh = h - y0
    # deep dark reveal
    rect(arr, x0 - 1, y0 - 1, x1 + 1, h, hexc("081219"))
    pal = [hexc("02070a"), hexc("050e14"), hexc("091921"), hexc("102932"), hexc("1b3a43"), hexc("2c535a")]
    grad = grad_field(w, hh, 0.28, 0.0, 0.14)
    inner = dither_palette(w, hh, pal, seed=seed, weights=[0.20, 0.26, 0.24, 0.17, 0.10, 0.03],
                           bias=0.38, contrast=0.42, grad=grad, chunk=2)
    arr[y0:h, x0:x1] = inner
    # inner wall panel seams, just visible in the dark
    for frac in (0.34, 0.67):
        sx = x0 + int(round(w * frac))
        rect(arr, sx, y0 + 3, sx + 1, h - 4, hexc("040c11"), 0.65, dither=True)
        rect(arr, sx + 1, y0 + 3, sx + 2, h - 4, hexc("21434a"), 0.26, dither=True)
    # cold ceiling lamp deep in the passage
    lx = x0 + w // 2
    rect(arr, lx - 2, y0 + 3, lx + 2, y0 + 4, hexc("92b0ae"))
    rect(arr, lx - 2, y0 + 4, lx + 2, y0 + 5, hexc("486e76"), 0.85, dither=True)
    # soft dithered cone below the lamp
    yy, xx = np.mgrid[0:hh, 0:w]
    cone = np.exp(-((xx - (w - 1) / 2) / (1.1 + yy * 0.17)) ** 2) * np.exp(-yy / (hh * 0.62))
    cone *= 0.16 * (yy > 3)
    add = bayer(w, hh) < cone
    sub = arr[y0:h, x0:x1]
    sub[add] = (sub[add].astype(np.int16) + np.array([7, 14, 16])).clip(0, 255).astype(np.uint8)
    # lit inner reveals of the doorway
    rect(arr, x0, y0, x0 + 1, h, hexc("3e5e64"), 0.8, dither=True)
    rect(arr, x0 + 1, y0, x0 + 2, h, hexc("1d373e"), 0.8, dither=True)
    rect(arr, x1 - 2, y0, x1 - 1, h, hexc("142b33"), 0.8, dither=True)
    rect(arr, x1 - 1, y0, x1, h, hexc("071118"), 0.95)
    rect(arr, x0, y0, x1, y0 + 2, hexc("071219"), 0.92)
    rect(arr, x0 + 1, y0 + 2, x1 - 1, y0 + 3, hexc("4d6b6e"), 0.55, dither=True)
    # dusty threshold, built-up snow and scuffs at the sill
    rect(arr, x0, h - 4, x1, h, hexc("192a30"), 0.9, dither=True)
    rect(arr, x0 + 1, h - 5, x1 - 1, h - 4, hexc("4d6465"), 0.55, dither=True)
    rect(arr, x0 + 1, h - 3, x1 - 1, h - 2, hexc("071117"), 0.85, dither=True)
    rng = random.Random(seed + 21)
    for _ in range(7):
        px = rng.randrange(x0 + 1, x1 - 2)
        py = rng.randrange(h - 4, h)
        rect(arr, px, py, px + rng.randint(1, 3), py + 1, hexc("a6bebd") if rng.random() < 0.5 else hexc("567178"), 0.8, dither=True)
    # faint cold reflection near the upper-left reveal
    for k in range(5):
        rect(arr, x0 + 3, y0 + 6 + k * 3, x0 + 4, y0 + 7 + k * 3, hexc("345760"), 0.45, dither=True)


def paint_long_wall(w=276, h=76, seed=101, *, front=True):
    base = BLUE_BASE
    cell_w, cell_h = 18, 10
    cols, rows = math.ceil(w / cell_w), math.ceil(h / cell_h)
    fields = _clad_field(w, h, seed, cell_w, cell_h, variance=0.12)
    pal = [hexc("294650"), hexc("3a5963"), hexc("4f7077"), hexc("648588"), hexc("7e9996"), hexc("a2b2a5")]
    arr = dither_palette(w, h, pal, seed=seed, weights=[0.07, 0.15, 0.24, 0.26, 0.2, 0.08],
                         bias=0.46, contrast=0.48, grad=fields, chunk=3)
    _draw_clad_seams(arr, cols, rows, cell_w, cell_h, base)
    # broad faded orange identification belt between the floors
    belt_y, belt_h = 40, 4
    belt = dither_palette(w, belt_h, [hexc("5c382c"), hexc("874a35"), hexc("aa5b3c"), hexc("c2734c")],
                          seed=seed + 21, weights=[0.12, 0.26, 0.42, 0.2], bias=0.5, contrast=0.35,
                          grad=grad_field(w, belt_h, 0.1, 0.0, 0.04), chunk=3)
    arr[belt_y : belt_y + belt_h, :] = belt
    rect(arr, 0, belt_y - 1, w, belt_y, hexc("1e3239"), 0.55, dither=True)
    rect(arr, 0, belt_y + belt_h, w, belt_y + belt_h + 1, hexc("b2b09e"), 0.45, dither=True)
    rect(arr, 0, belt_y + belt_h + 1, w, belt_y + belt_h + 2, hexc("1b3038"), 0.55, dither=True)
    # chipped paint on the belt
    rng = random.Random(seed + 3)
    for _ in range(w // 12):
        x = rng.randrange(w)
        y = rng.randrange(belt_y, belt_y + belt_h - 1)
        rect(arr, x, y, x + rng.randint(1, 4), y + rng.randint(1, 2), hexc("4f6d73"), rng.uniform(0.4, 0.85), dither=True)

    # windows
    centers = [round(20 + i * (w - 40) / 8) for i in range(9)]
    wg = 13
    upper_y, lower_y = 25, 50
    doorway_px = None
    if front:
        lit_upper = {1: "warm", 5: "warm", 8: "dim"}
        lit_lower = {3: "warm", 7: "dim", 2: "dim"}
        broken_upper = {4}
        skip_lower = {5, 6}
    else:
        lit_upper = {0: "dim", 6: "warm"}
        lit_lower = {2: "dim", 7: "warm", 4: "dim"}
        broken_upper = {7}
        skip_lower = {4}
    for i, cx in enumerate(centers):
        x0 = cx - wg // 2
        ku = lit_upper.get(i, "dark")
        if i in broken_upper:
            ku = "broken"
        draw_window(arr, x0, upper_y, wg, 12, seed=seed + i * 11, kind=ku, curtain=(ku != "broken"))
        if i not in skip_lower:
            kl = lit_lower.get(i, "dark")
            draw_window(arr, x0, lower_y, wg, 12, seed=seed + 200 + i * 11, kind=kl, curtain=True)

    if front:
        # large hand-painted station name
        sign_x, sign_y = 37, 6
        tw, th = draw_pixel_text(arr, "ВОСТОК-6", sign_x, sign_y, hexc("d3c197"), size=15, anchor="lt",
                                shadow=hexc("203740"))
        # paint wear over the lettering
        for _ in range(11):
            x = rng.randrange(sign_x, min(w, sign_x + tw + 2))
            y = rng.randrange(sign_y, min(h, sign_y + th + 2))
            rect(arr, x, y, x + rng.randint(1, 3), y + rng.randint(1, 2), hexc("4a6870"), 0.85)
        rect(arr, sign_x + 2, sign_y + th + 2, sign_x + tw - 2, sign_y + th + 4, ORANGE, 0.85, dither=True)
        # round expedition emblem (ring + compass star)
        ex, ey, er = 137, 13, 7
        yy, xx = np.mgrid[0:h, 0:w]
        dist = np.sqrt(((xx - ex) / 1.0) ** 2 + ((yy - ey) / 0.94) ** 2)
        arr[(dist <= er + 1) & (dist > er - 0.3)] = hexc("1f363e")
        arr[(dist <= er - 0.5) & (dist > er - 2.0)] = hexc("b3603e")
        arr[dist <= er - 2.0] = hexc("cabb95")
        for ang in range(0, 360, 45):
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang)) * 0.94
            _line(arr, ex + c * 1.5, ey + s * 1.5, ex + c * (er - 2.3), ey + s * (er - 2.3), hexc("2c4f5b"), 1.0)
        rect(arr, ex - 1, ey - 1, ex + 2, ey + 2, ORANGE)
        # tiny unit number near cornice at right
        draw_pixel_text(arr, "АМЦ-6", w - 47, 6, hexc("b9b79f"), size=7, anchor="lt", shadow=hexc("253d45"))
        # the doorway is painted dark and empty; the door leaf is its own FBX
        dcx = round((3.8 + 12) / 24 * w)
        half_door = max(7, round(0.625 / 24.0 * w))
        doorway_px = (dcx - half_door, dcx + half_door, 51)
        # conduit crossing the facade under the belt
        cy = 46
        rect(arr, 0, cy, w, cy + 1, hexc("243a41"), 0.8, dither=True)
        rect(arr, 0, cy + 1, w, cy + 2, hexc("8c9c94"), 0.45, dither=True)
        for bx in range(16, w, 48):
            rect(arr, bx, cy - 2, bx + 4, cy + 3, hexc("657a79"), 0.9)
            rect(arr, bx + 1, cy - 1, bx + 3, cy + 2, hexc("2a4047"), 0.95)
    else:
        # rear service hatch and a small stencilled workshop number
        hx0, hy0 = centers[4] - 11, 52
        rect(arr, hx0 - 2, hy0 - 2, hx0 + 24, hy0 + 20, hexc("1c3037"))
        hatch = dither_palette(22, 18, [hexc("3e5455"), hexc("56706f"), hexc("708783"), hexc("91a098")],
                               seed=seed + 53, weights=[0.14, 0.27, 0.35, 0.24], bias=0.48, contrast=0.36,
                               grad=grad_field(22, 18, 0.1, 0, 0.04), chunk=2)
        arr[hy0 + 1 : hy0 + 19, hx0 + 1 : hx0 + 23] = hatch
        pixel_border(arr, hx0 + 1, hy0 + 1, hx0 + 23, hy0 + 19, hexc("20343b"), hexc("b1b6a4"), 1)
        for ry in range(hy0 + 4, hy0 + 17, 4):
            rect(arr, hx0 + 4, ry, hx0 + 20, ry + 1, hexc("2b4148"))
        draw_pixel_text(arr, "ДГ-2", centers[4] - 18, 8, hexc("b8b59d"), size=13, anchor="lt", shadow=hexc("233b43"))
        # round ventilation louver in the wall
        lx, ly = centers[1], 57
        yy, xx = np.mgrid[0:h, 0:w]
        dd = np.sqrt((xx - lx) ** 2 + (yy - ly) ** 2)
        arr[(dd <= 7) & (dd > 5)] = hexc("1d3239")
        arr[dd <= 5] = hexc("3e575b")
        for sy in range(ly - 4, ly + 5, 2):
            rect(arr, lx - 4, sy, lx + 5, sy + 1, hexc("162a32"))

    _cornice_and_skirt(arr, seed + 13, cornice=5, skirt=8 if not front else 7)
    # frost line on the cornice and roof-edge snow drips
    for x in range(w):
        if rng.random() < 0.72:
            arr[0, x] = rng.choice([hexc("c7d3ca"), hexc("a9bdb9"), hexc("dce1d4")])
        if rng.random() < 0.16:
            rect(arr, x, 0, x + 1, rng.randint(2, 4), hexc("c5d0c8"), 0.8, dither=True)
    # rust drips under window sills and at stress points
    for i, cx in enumerate(centers):
        streaks(arr, seed=seed + 300 + i, count=1 if i % 2 else 2, color=hexc("603d31"),
                max_len=rng.randint(5, 13), x_range=(cx - 5, cx + 5), y_start=upper_y + 17, width=1)
    rust_spread(arr, seed=seed + 45, amount=0.03, edge=1.0, clusters=3, top=True, bottom=True, sides=True)
    streaks(arr, seed=seed + 48, count=7, color=hexc("2e4348"), max_len=17)
    scratches(arr, seed=seed + 51, count=12, max_len=18, strength=0.45)
    # dirty / damp band at the bottom
    blobs(arr, seed=seed + 54, count=6, color=hexc("243d45"), strength=0.7, rmin=5, rmax=13, aspect=0.65,
          only_y=(int(h * 0.74), h - 4), density=5.5)
    if doorway_px is not None:
        _paint_open_doorway(arr, doorway_px[0], doorway_px[1], doorway_px[2], h, seed + 91)
    return arr


def paint_side(w=100, h=78, seed=222, *, right=True):
    base = BLUE_BASE
    cell_w, cell_h = 17, 10
    cols, rows = math.ceil(w / cell_w), math.ceil(h / cell_h)
    fields = _clad_field(w, h, seed, cell_w, cell_h, variance=0.12)
    pal = [hexc("294650"), hexc("3a5963"), hexc("4f7077"), hexc("648588"), hexc("7e9996"), hexc("a2b2a5")]
    arr = dither_palette(w, h, pal, seed=seed, weights=[0.07, 0.15, 0.24, 0.26, 0.2, 0.08],
                         bias=0.46, contrast=0.48, grad=fields, chunk=3)
    _draw_clad_seams(arr, cols, rows, cell_w, cell_h, base)
    arr[41:45, :] = dither_palette(w, 4, [hexc("5c382c"), hexc("874a35"), hexc("aa5b3c"), hexc("c2734c")],
                                   seed=seed + 1, weights=[0.12, 0.26, 0.42, 0.2], bias=0.5, contrast=0.35,
                                   grad=grad_field(w, 4, 0.1, 0, 0.04), chunk=3)
    rect(arr, 0, 40, w, 41, hexc("1e3239"), 0.55, dither=True)
    rect(arr, 0, 45, w, 46, hexc("b2b09e"), 0.42, dither=True)
    wg = 13
    for i, cx in enumerate((25, 75)):
        for row, y0 in enumerate((25, 50)):
            k = "dark"
            if right and (i, row) == (1, 0):
                k = "dim"
            if (not right) and (i, row) == (0, 1):
                k = "dark"
            draw_window(arr, cx - wg // 2, y0, wg, 12, seed=seed + 20 + i * 7 + row * 3, kind=k, curtain=True)
    if right:
        draw_pixel_text(arr, "6", 12, 7, hexc("c8ba93"), size=25, anchor="lt", shadow=hexc("203840"))
        # small rusted wall plaque
        rect(arr, 62, 8, 89, 18, hexc("1d323a"))
        rect(arr, 63, 9, 88, 17, hexc("7d8b81"), 0.88, dither=True)
        draw_pixel_text(arr, "АМЦ", 66, 10, hexc("1f363f"), size=8)
    else:
        draw_pixel_text(arr, "6", 66, 8, hexc("b9af90"), size=22, anchor="lt", shadow=hexc("203840"))
        # hazard sign plate
        rect(arr, 10, 8, 36, 21, hexc("1b3038"))
        rect(arr, 11, 9, 35, 20, hexc("b18a4c"), 0.9, dither=True)
        # black lightning-like zigzag
        _line(arr, 22, 10, 19, 15, hexc("222d30"))
        _line(arr, 19, 15, 26, 14, hexc("222d30"))
        _line(arr, 26, 14, 23, 19, hexc("222d30"))
        _line(arr, 23, 19, 20, 15, hexc("222d30"))
    _cornice_and_skirt(arr, seed + 13, cornice=5, skirt=7)
    rng = random.Random(seed + 59)
    for x in range(w):
        if rng.random() < 0.7:
            arr[0, x] = rng.choice([hexc("c7d3ca"), hexc("a9bdb9"), hexc("dce1d4")])
    rust_spread(arr, seed=seed + 61, amount=0.035, edge=1.0, clusters=2, top=True, bottom=True, sides=True)
    streaks(arr, seed=seed + 62, count=7, max_len=22)
    scratches(arr, seed=seed + 64, count=8, max_len=14, strength=0.45)
    blobs(arr, seed=seed + 65, count=4, color=hexc("243d45"), strength=0.65, rmin=5, rmax=12, aspect=0.7,
          only_y=(int(h * 0.75), h - 4), density=5.0)
    return arr


def paint_roof(w=256, h=80, seed=333):
    rng = random.Random(seed)
    pal = [hexc("263b43"), hexc("354e56"), hexc("48636a"), hexc("5d787c"), hexc("78908e"), hexc("93a6a0")]
    fields = grad_field(w, h, 0.08, 0.02, 0.08)
    # snow lying in large soft dithered patches
    sn = smooth_noise(w, h, seed + 4, 34) * 0.7 + lowres_noise(w, h, seed + 9, 8, 8) * 0.3
    arr = dither_palette(w, h, pal, seed=seed, weights=[0.09, 0.18, 0.26, 0.25, 0.16, 0.06],
                         bias=0.47, contrast=0.45, grad=fields, chunk=3)
    # seams
    for sy in range(0, h, 16):
        rect(arr, 0, sy, w, sy + 1, hexc("172b33"), 0.8, dither=True)
        rect(arr, 0, sy + 1, w, sy + 2, hexc("8ca19b"), 0.33, dither=True)
        for rx in range(6 + (sy // 16 % 2) * 12, w, 24):
            arr[sy : sy + 1, rx : rx + 2] = hexc("93a29a")
    for sx in range(0, w, 32):
        rect(arr, sx, 0, sx + 1, h, hexc("172b33"), 0.55, dither=True)
    snow_pal = [hexc("4c6872"), hexc("6d8b93"), hexc("91acaf"), hexc("b5c7c3"), hexc("d9e0d5")]
    snow = dither_palette(w, h, snow_pal, seed=seed + 7, weights=[0.08, 0.17, 0.32, 0.31, 0.12],
                          bias=0.49, contrast=0.46, grad=fields * 0.8 + (sn - 0.5) * 0.3, chunk=5)
    cov = np.zeros((h, w), dtype=bool)
    yy, xx = np.mgrid[0:h, 0:w]
    edge_dist = np.minimum.reduce([xx.astype(np.float32), yy.astype(np.float32), (w - 1 - xx).astype(np.float32), (h - 1 - yy).astype(np.float32)])
    cov |= sn > (0.58 - 0.10 * np.clip(1 - edge_dist / 8.0, 0, 1))
    # add drifting banks at top-left and bottom-right
    bank = np.exp(-(((xx - w * 0.22) / (w * 0.24)) ** 2 + ((yy - h * 0.30) / (h * 0.25)) ** 2) * 2.0)
    bank += np.exp(-(((xx - w * 0.80) / (w * 0.26)) ** 2 + ((yy - h * 0.78) / (h * 0.28)) ** 2) * 2.0)
    cov |= (bank * 0.8 + (lowres_noise(w, h, seed + 12, 7, 7) - 0.5) * 0.5) > 0.24
    arr[cov] = snow[cov]
    # snow-free rim grime and rust leaks
    rust_spread(arr, seed=seed + 15, amount=0.035, edge=0.8, clusters=3, top=True, bottom=True, sides=True)
    blobs(arr, seed=seed + 17, count=5, color=hexc("385259"), strength=0.55, rmin=4, rmax=10, aspect=0.8)
    return arr


def paint_annex_front(w=112, h=84, seed=444):
    base = hexc("627c7c")
    arr = paint_metal(w, h, base, seed, contrast=0.45, bias=0.47, chunk=3, rib="fine_v", rib_period=4,
                      seams_y=(12, 62), rivets=[(6, 14, 1), (w - 8, 14, 1), (6, 60, 1), (w - 8, 60, 1)],
                      rust=0.02, scratch=7, streak=5, top_rust=True, bottom_rust=True, side_rust=True)
    # dark recess and generator hatch door
    dx0, dx1, dy0, dy1 = 13, 39, 37, h - 1
    rect(arr, dx0 - 2, dy0 - 2, dx1 + 2, dy1, hexc("142930"))
    door = paint_metal(dx1 - dx0, dy1 - dy0, hexc("7c5945"), seed + 4, contrast=0.45, bias=0.48, chunk=2,
                       seams_y=(int((dy1 - dy0) * 0.25),), rust=0.035, scratch=6, streak=3, top_rust=True, bottom_rust=True,
                       grad=(0.06, 0, 0.05))
    arr[dy0:dy1, dx0:dx1] = door
    pixel_border(arr, dx0, dy0, dx1, dy1, hexc("26343a"), hexc("a2a99d"), 1)
    # small dirty window
    gy0, gy1 = dy0 + 7, dy0 + 21
    rect(arr, dx0 + 5, gy0 - 2, dx1 - 5, gy1 + 2, hexc("2f454b"))
    draw_window(arr, dx0 + 8, gy0, dx1 - dx0 - 16, gy1 - gy0, seed=seed + 5, kind="dim", curtain=False)
    # recessed door panels + handle + warning plate
    rect(arr, dx0 + 5, gy1 + 7, dx1 - 5, gy1 + 8, hexc("422f2a"), 0.85)
    rect(arr, dx0 + 5, gy1 + 8, dx1 - 5, gy1 + 9, hexc("a67c5e"), 0.55, dither=True)
    rect(arr, dx0 + 5, gy1 + 19, dx1 - 5, gy1 + 20, hexc("422f2a"), 0.85)
    rect(arr, dx0 + 5, gy1 + 20, dx1 - 5, gy1 + 21, hexc("a67c5e"), 0.55, dither=True)
    rect(arr, dx1 - 8, gy1 + 9, dx1 - 6, gy1 + 16, hexc("28363a"))
    rect(arr, dx1 - 9, gy1 + 12, dx1 - 5, gy1 + 14, hexc("abb0a1"))
    draw_pixel_text(arr, "ДГ-2", 50, 13, hexc("d0bd91"), size=19, anchor="lt", shadow=hexc("1e343c"))
    draw_pixel_text(arr, "ДИЗЕЛЬ-ГЕНЕРАТОР", 50, 32, hexc("9eaa9d"), size=6)
    # louvered vent
    vx0, vy0, vx1, vy1 = 52, 40, 84, 63
    rect(arr, vx0, vy0, vx1, vy1, hexc("1a2e35"))
    rect(arr, vx0 + 1, vy0 + 1, vx1 - 1, vy1 - 1, hexc("4a605f"), 0.85, dither=True)
    for sy in range(vy0 + 4, vy1 - 2, 3):
        rect(arr, vx0 + 3, sy, vx1 - 3, sy + 1, hexc("192e36"))
        rect(arr, vx0 + 3, sy + 1, vx1 - 3, sy + 2, hexc("80948e"), 0.6, dither=True)
    pixel_border(arr, vx0, vy0, vx1, vy1, hexc("172a31"), hexc("98a79e"), 1)
    # triangular high-voltage warning plate
    wx, wy = 92, 44
    yy, xx = np.mgrid[0:h, 0:w]
    yy0 = yy - wy
    inside = (yy0 >= 0) & (yy0 <= 20) & (np.abs(xx - wx) <= yy0 * 0.55 + 0.5)
    arr[inside] = hexc("202e31")
    inside2 = (yy0 >= 2) & (yy0 <= 18) & (np.abs(xx - wx) <= (yy0 - 1) * 0.55 - 0.4)
    arr[inside2] = hexc("c4a151")
    _line(arr, wx + 1, wy + 4, wx - 3, wy + 11, hexc("1e2c2f"), 1.6)
    _line(arr, wx - 3, wy + 11, wx + 4, wy + 10, hexc("1e2c2f"), 1.6)
    _line(arr, wx + 4, wy + 10, wx, wy + 17, hexc("1e2c2f"), 1.6)
    # small stencilled inventory number
    draw_pixel_text(arr, "№ 02", 82, 69, hexc("b7b69f"), size=9, shadow=hexc("1f373f"))
    # bottom silt / frost
    blobs(arr, seed=seed + 19, count=5, color=hexc("2e464d"), strength=0.72, rmin=5, rmax=12, aspect=0.45,
          only_y=(h - 17, h - 1), density=6.0)
    return arr


def paint_annex_side(w=112, h=84, seed=555):
    arr = paint_metal(w, h, hexc("5c7778"), seed, contrast=0.45, bias=0.47, chunk=3, rib="fine_v", rib_period=4,
                      seams_y=(15, 63), rivets=[(6, 17, 1), (w - 8, 17, 1), (6, 61, 1), (w - 8, 61, 1)],
                      rust=0.02, scratch=8, streak=6, top_rust=True, bottom_rust=True, side_rust=True)
    # long vent + insulated pipe route
    vx0, vy0, vx1, vy1 = 27, 36, 83, 51
    rect(arr, vx0, vy0, vx1, vy1, hexc("1a2d35"))
    rect(arr, vx0 + 1, vy0 + 1, vx1 - 1, vy1 - 1, hexc("4a605f"), 0.88, dither=True)
    for sy in range(vy0 + 3, vy1 - 2, 3):
        rect(arr, vx0 + 3, sy, vx1 - 3, sy + 1, hexc("182c34"))
        rect(arr, vx0 + 3, sy + 1, vx1 - 3, sy + 2, hexc("82938e"), 0.6, dither=True)
    pixel_border(arr, vx0, vy0, vx1, vy1, hexc("172a31"), hexc("99a79d"), 1)
    draw_pixel_text(arr, "ДИЗЕЛЬ", 12, 11, hexc("c8ba97"), size=16, shadow=hexc("1d353d"))
    draw_pixel_text(arr, "220 В", 33, 57, hexc("b9b69f"), size=9, shadow=hexc("1f373f"))
    # faded warning chevrons at the bottom
    for x in range(0, w, 20):
        rect(arr, x, h - 17, x + 7, h - 8, hexc("b28e50"), 0.72, dither=True)
        rect(arr, x + 8, h - 17, x + 10, h - 8, hexc("242f31"), 0.85, dither=True)
    blobs(arr, seed=seed + 19, count=6, color=hexc("2d454d"), strength=0.68, rmin=5, rmax=12, aspect=0.5,
          only_y=(h - 12, h - 1), density=5.5)
    streaks(arr, seed=seed + 88, count=5, color=hexc("2b444b"), max_len=28)
    return arr


def paint_radio_front(w=112, h=40, seed=606):
    arr = paint_metal(w, h, hexc("4d686c"), seed, contrast=0.44, bias=0.46, chunk=3, rib="fine_v", rib_period=4,
                      seams_y=(3, 15, 33), rust=0.018, scratch=4, streak=4, top_rust=True, bottom_rust=True, side_rust=True)
    rect(arr, 0, h - 4, w, h, hexc("2b444c"), 0.95)
    rect(arr, 0, h - 5, w, h - 4, hexc("91a39b"), 0.5, dither=True)
    draw_pixel_text(arr, "РАДИО", 8, 5, hexc("d0be98"), size=12, shadow=hexc("1c343c"))
    rect(arr, 52, 6, 105, 13, hexc("1e333a"))
    draw_pixel_text(arr, "СВЯЗЬ 01", 57, 7, hexc("bc8751"), size=8)
    for i in range(4):
        x0 = 8 + i * 25
        kind = "warm" if i in (1, 3) else ("dim" if i == 0 else "dark")
        draw_window(arr, x0, 20, 15, 10, seed=seed + 10 + i, kind=kind, curtain=True)
    rust_spread(arr, seed=seed + 44, amount=0.025, edge=1.0, clusters=1, top=True, bottom=True, sides=True)
    streaks(arr, seed=seed + 45, count=4, color=hexc("293f45"), max_len=18)
    return arr


def paint_radio_side(w=56, h=40, seed=707):
    arr = paint_metal(w, h, hexc("496367"), seed, contrast=0.44, bias=0.47, chunk=3, rib="fine_v", rib_period=4,
                      seams_y=(3, 15, 33), rivets=[(5, 6, 1), (w - 6, 6, 1), (5, 34, 1), (w - 6, 34, 1)],
                      rust=0.02, scratch=3, streak=4, top_rust=True, bottom_rust=True, side_rust=True)
    rect(arr, 0, h - 4, w, h, hexc("283f47"), 0.95)
    rect(arr, 0, h - 5, w, h - 4, hexc("91a39b"), 0.5, dither=True)
    draw_window(arr, 17, 18, 15, 10, seed=seed + 2, kind="dim", curtain=True)
    rect(arr, 38, 18, 49, 29, hexc("1c3037"))
    rect(arr, 39, 19, 48, 28, hexc("6b807c"), 0.9, dither=True)
    for sy in range(21, 27, 2):
        rect(arr, 40, sy, 47, sy + 1, hexc("1c3037"))
    draw_pixel_text(arr, "Р-6", 32, 6, hexc("c5b691"), size=8, shadow=hexc("1e353d"))
    streaks(arr, seed=seed + 45, count=3, color=hexc("293f45"), max_len=18)
    return arr


def paint_door_orange(w=40, h=72, seed=808):
    arr = paint_metal(w, h, hexc("a55d40"), seed, contrast=0.42, bias=0.5, chunk=2, seams_y=(), rust=0.015,
                      scratch=5, streak=3, top_rust=True, bottom_rust=True, side_rust=True,
                      factors=(0.45, 0.65, 0.84, 1.0, 1.12, 1.25, 1.4))
    # outer dark metal rebate and cream inner frame
    pixel_border(arr, 0, 0, w, h, hexc("28383d"), hexc("b6ae99"), 2)
    # upper glazed porthole, warm dimly lit
    gx0, gy0, gw, gh = 8, 7, w - 16, 23
    rect(arr, gx0 - 3, gy0 - 3, gx0 + gw + 3, gy0 + gh + 3, hexc("33484e"))
    draw_window(arr, gx0, gy0, gw, gh, seed=seed + 10, kind="warm", curtain=True)
    # two recessed lower panels
    for py0, py1 in ((38, 52), (56, 65)):
        pixel_border(arr, 6, py0, w - 6, py1, hexc("54362e"), hexc("c3815c"), 1)
        rect(arr, 8, py0 + 2, w - 8, py0 + 3, hexc("bc7955"), 0.45, dither=True)
    # letter plate and kickplate
    rect(arr, 11, 31, 29, 37, hexc("c4b791"), 0.94, dither=True)
    draw_pixel_text(arr, "ВХОД", 12, 32, hexc("2e3b3b"), size=7)
    rect(arr, 4, h - 7, w - 4, h - 2, hexc("6e7770"), 0.9, dither=True)
    for sx in range(7, w - 5, 4):
        rect(arr, sx, h - 7, sx + 1, h - 2, hexc("3c4747"), 0.85)
    # lock escutcheon near the handle (handle is 3D)
    rect(arr, w - 12, 39, w - 7, 48, hexc("303c3e"), 0.96)
    rect(arr, w - 11, 40, w - 8, 47, hexc("8f958b"), 0.88, dither=True)
    rect(arr, w - 10, 42, w - 9, 45, hexc("1e282b"))
    rust_spread(arr, seed=seed + 9, amount=0.055, edge=0.9, clusters=2, bottom=True, sides=True, top=True)
    streaks(arr, seed=seed + 14, count=4, color=hexc("53372d"), max_len=22)
    return arr


def paint_stair_tread(w=40, h=16, seed=909):
    arr = paint_metal(w, h, hexc("42585b"), seed, contrast=0.44, bias=0.46, chunk=2, seams_y=(),
                      rust=0.035, scratch=6, streak=0, top_rust=True, bottom_rust=True, side_rust=True)
    for y in range(2, h - 2, 3):
        rect(arr, 1, y, w - 1, y + 1, hexc("1e3239"), 0.78, dither=True)
        rect(arr, 1, y + 1, w - 1, y + 2, hexc("83948e"), 0.4, dither=True)
    # worn bright strips in the middle
    rect(arr, w // 3, 3, 2 * w // 3, h - 3, hexc("7e8f89"), 0.2, dither=True)
    return arr


def paint_hatch(w=48, h=40, seed=1010):
    arr = paint_metal(w, h, hexc("61797a"), seed, contrast=0.42, bias=0.48, chunk=2, seams_y=(),
                      rust=0.02, scratch=6, streak=4, top_rust=True, bottom_rust=True, side_rust=True)
    pixel_border(arr, 0, 0, w, h, hexc("20343b"), hexc("b0b6a5"), 2)
    rect(arr, 5, 5, w - 5, 6, hexc("324a4f"), 0.8, dither=True)
    rect(arr, 5, 5, 6, h - 5, hexc("324a4f"), 0.8, dither=True)
    rect(arr, 5, h - 6, w - 5, h - 5, hexc("aab2a2"), 0.5, dither=True)
    for i in (1, 3, 5, 7, 9):
        rect(arr, 4 + i * 4, 8, 5 + i * 4, 13, hexc("25393f"))
        rect(arr, 4 + i * 4, h - 12, 5 + i * 4, h - 7, hexc("25393f"))
    # painted sign / lock
    rect(arr, 13, 15, 36, 25, hexc("c1b891"), 0.92, dither=True)
    draw_pixel_text(arr, "ЩИТ-2", 14, 17, hexc("283437"), size=8)
    rect(arr, 36, 27, 43, 34, hexc("29373a"))
    rect(arr, 38, 28, 41, 33, hexc("969b8f"), 0.9, dither=True)
    rect(arr, 39, 30, 40, 32, hexc("1e2b2e"))
    rust_spread(arr, seed=seed + 5, amount=0.06, edge=0.9, clusters=2, top=True, bottom=True, sides=True)
    streaks(arr, seed=seed + 9, count=4, color=hexc("54382e"), max_len=20)
    return arr


def paint_dish_front(w=96, h=96, seed=1111):
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    nx, ny = (xx - cx) / (w * 0.5), (yy - cy) / (h * 0.5)
    r = np.sqrt(nx * nx + ny * ny)
    ang = np.arctan2(ny, nx)
    base = hexc("9ba59b")
    colors = [shade(base, f) for f in (0.42, 0.62, 0.8, 1.0, 1.14, 1.27)]
    fields = (r - 0.5) * 0.22 + (lowres_noise(w, h, seed, 6, 6) - 0.5) * 0.16
    # radial shading ribs
    sector = (ang / (2 * math.pi) * 12.0) % 1.0
    fields += np.where(sector < 0.035, -0.18, 0.0) + np.where((sector > 0.04) & (sector < 0.07), 0.06, 0.0)
    # concentric pressed rings
    for rr in (0.37, 0.67, 0.93):
        fields += -0.22 * np.exp(-((r - rr) / 0.022) ** 2)
    arr = dither_palette(w, h, colors, seed=seed, weights=[0.06, 0.12, 0.21, 0.31, 0.21, 0.09],
                         bias=0.5, contrast=0.36, grad=fields, chunk=3)
    # faded stencil lettering near lower quadrant
    draw_pixel_text(arr, "М-6", 58, 61, hexc("4e666b"), size=10, shadow=None)
    # rust clusters at the rim especially lower side
    rng = random.Random(seed)
    for _ in range(22):
        a = rng.uniform(0.25, 2.75)
        rr = rng.uniform(0.86, 0.985)
        px, py = cx + math.cos(a) * rr * w / 2, cy + math.sin(a) * rr * h / 2
        draw_pixel_disc(arr, px, py, rng.uniform(1.2, 3.0), rng.choice([hexc("6e4938"), hexc("8d573e"), hexc("b07750")]))
    rim = (r > 0.985)
    arr[rim] = hexc("3a5056")
    rimhi = (r > 0.95) & (r <= 0.985)
    arr[rimhi & (bayer(w, h) < 0.45)] = hexc("637b7c")
    # bolt heads on ring
    for k in range(12):
        a = k / 12 * 2 * math.pi + 0.26
        px, py = cx + math.cos(a) * w * 0.448, cy + math.sin(a) * h * 0.448
        draw_pixel_disc(arr, px, py, 1.5, hexc("c2c5b1"), hexc("30474d"))
    return arr


def paint_dish_back(w=64, h=64, seed=1212):
    yy, xx = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2, (h - 1) / 2
    nx, ny = (xx - cx) / (w * 0.5), (yy - cy) / (h * 0.5)
    r = np.sqrt(nx * nx + ny * ny)
    ang = np.arctan2(ny, nx)
    base = hexc("4d6468")
    colors = [shade(base, f) for f in (0.4, 0.62, 0.82, 1.0, 1.18, 1.36)]
    fields = (r - 0.5) * 0.25 + np.cos(ang * 12) * 0.08
    arr = dither_palette(w, h, colors, seed=seed, weights=[0.1, 0.17, 0.25, 0.27, 0.15, 0.06],
                         bias=0.47, contrast=0.42, grad=fields, chunk=3)
    arr[r > 0.97] = hexc("273c43")
    rust_spread(arr, seed=seed + 5, amount=0.035, edge=1.0, clusters=2, top=True, bottom=True, sides=True)
    return arr


def paint_icicle(w=16, h=32, seed=1313):
    pal = [hexc("557586"), hexc("7898a5"), hexc("9fb9bf"), hexc("bccfce"), hexc("d9e1d8"), hexc("eff0e5")]
    fields = grad_field(w, h, vertical=0.45, horizontal=0.18, radial=0.08)
    arr = dither_palette(w, h, pal, seed=seed, weights=[0.08, 0.15, 0.24, 0.27, 0.18, 0.08],
                         bias=0.51, contrast=0.35, grad=fields, chunk=2)
    # vertical glassy highlight
    for y in range(h):
        if y % 7 != 5:
            x = 4 + int(round(math.sin(y / 8) * 1.0))
            arr[y, x] = hexc("e9eee5")
        if y % 5 != 2:
            arr[y, w - 4] = hexc("6e919f")
    return arr


def paint_radial(w=24, h=24, seed=1414, colors=None):
    colors = colors or [hexc("6a382a"), hexc("a54d2e"), hexc("d58438"), hexc("edc15e"), hexc("f6dd91")]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2)
    fields = (0.65 - r) * 0.9
    return dither_palette(w, h, colors, seed=seed, weights=[0.08, 0.15, 0.25, 0.3, 0.22],
                          bias=0.42, contrast=0.3, grad=fields, chunk=2)


def register_station(atlas: Atlas):
    atlas.add("facade_front", 276, 76, lambda w, h: img_from(paint_long_wall(w, h, 101, front=True)))
    atlas.add("facade_back", 276, 72, lambda w, h: img_from(paint_long_wall(w, h, 202, front=False)))
    atlas.add("side_right", 100, 78, lambda w, h: img_from(paint_side(w, h, 303, right=True)))
    atlas.add("side_left", 100, 78, lambda w, h: img_from(paint_side(w, h, 404, right=False)))
    atlas.add("roof", 256, 80, lambda w, h: img_from(paint_roof(w, h, 505)))
    atlas.add("roof_radio", 72, 46, lambda w, h: img_from(paint_metal(w, h, hexc("526e70"), 512, contrast=0.42, bias=0.45, chunk=3, seams_y=(15, 32), rivets=[(5, 16, 1), (w - 6, 16, 1)], rust=0.03, scratch=4, streak=3, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("annex_front", 112, 84, lambda w, h: img_from(paint_annex_front(w, h, 606)))
    atlas.add("annex_side", 112, 84, lambda w, h: img_from(paint_annex_side(w, h, 707)))
    atlas.add("radio_front", 112, 40, lambda w, h: img_from(paint_radio_front(w, h, 808)))
    atlas.add("radio_side", 56, 40, lambda w, h: img_from(paint_radio_side(w, h, 909)))
    atlas.add("hatch", 48, 40, lambda w, h: img_from(paint_hatch(w, h, 1111)))
    atlas.add("stair_tread", 40, 16, lambda w, h: img_from(paint_stair_tread(w, h, 1212)))
    atlas.add("dish_front", 96, 96, lambda w, h: img_from(paint_dish_front(w, h, 1313)))
    atlas.add("dish_back", 64, 64, lambda w, h: img_from(paint_dish_back(w, h, 1414)))
    atlas.add("corr_blue", 56, 56, lambda w, h: img_from(paint_metal(w, h, hexc("56767a"), 1515, contrast=0.43, bias=0.47, chunk=3, rib="fine_v", rib_period=4, seams_y=(27,), rivets=[(5, 5, 1), (w - 6, 5, 1), (5, 29, 1), (w - 6, 29, 1), (5, h - 6, 1), (w - 6, h - 6, 1)], rust=0.028, scratch=4, streak=4, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("corr_rust", 56, 56, lambda w, h: img_from(paint_metal(w, h, hexc("805c49"), 1616, contrast=0.45, bias=0.46, chunk=3, rib="fine_v", rib_period=4, seams_y=(27,), rivets=[(5, 5, 1), (w - 6, 5, 1), (5, 29, 1), (w - 6, 29, 1), (5, h - 6, 1), (w - 6, h - 6, 1)], rust=0.045, scratch=5, streak=5, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("corr_gray", 56, 56, lambda w, h: img_from(paint_metal(w, h, hexc("708684"), 1717, contrast=0.4, bias=0.46, chunk=3, rib="fine_v", rib_period=4, seams_y=(27,), rivets=[(5, 5, 1), (w - 6, 5, 1), (5, 29, 1), (w - 6, 29, 1), (5, h - 6, 1), (w - 6, h - 6, 1)], rust=0.03, scratch=4, streak=4, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("steel_dark", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("334950"), 1818, contrast=0.44, bias=0.45, chunk=3, rust=0.02, scratch=5, streak=2)))
    atlas.add("steel_mid", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("647c7c"), 1919, contrast=0.42, bias=0.49, chunk=3, rust=0.022, scratch=5, streak=3, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("steel_light", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("9aa69c"), 2020, contrast=0.37, bias=0.5, chunk=3, rust=0.022, scratch=5, streak=3, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("hardware", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("8f9488"), 2021, contrast=0.43, bias=0.48, chunk=2, rust=0.03, rust_clusters=1, scratch=4, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("rubber", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("283337"), 2022, contrast=0.42, bias=0.44, chunk=2, rust=0.006, scratch=3, streak=0, grad=(0.03, 0.02, 0.03),
                                                                    factors=(0.55, 0.78, 1.0, 1.25, 1.5), weights=(0.16, 0.27, 0.33, 0.18, 0.06))))
    atlas.add("rust_metal", 48, 48, lambda w, h: img_from(paint_metal(w, h, hexc("79523e"), 2121, contrast=0.48, bias=0.46, chunk=3, rust=0.035, rust_clusters=1, scratch=5, streak=3, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("rail_orange", 32, 32, lambda w, h: img_from(paint_metal(w, h, hexc("a75d3d"), 2222, contrast=0.42, bias=0.48, chunk=2, rust=0.025, scratch=4, streak=2, top_rust=True, bottom_rust=True, side_rust=True)))
    atlas.add("mast_red", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("a24a38"), 2323, contrast=0.4, bias=0.5, chunk=2, rust=0.018, scratch=2, streak=1, grad=(0.08, 0.08, 0.03))))
    atlas.add("mast_white", 24, 24, lambda w, h: img_from(paint_metal(w, h, hexc("bcb9a6"), 2424, contrast=0.32, bias=0.51, chunk=2, rust=0.016, scratch=2, streak=1, grad=(0.08, 0.08, 0.03))))
    atlas.add("snow", 80, 80, lambda w, h: img_from(paint_fabric(w, h, hexc("a8bebf"), 2525, contrast=0.48, bias=0.5, chunk=5, weave=0.0, scratch=0, grad=(0.10, 0.03, 0.12),
                                                                         stains=[dict(seed=2526, count=9, color=hexc("daddd2"), rmin=3, rmax=13, aspect=0.55, strength=0.75, density=4.5),
                                                                                 dict(seed=2527, count=7, color=hexc("52727f"), rmin=3, rmax=12, aspect=0.5, strength=0.75, density=4.5)],
                                                                         factors=(0.42, 0.61, 0.8, 0.94, 1.07, 1.2), weights=(0.06, 0.12, 0.22, 0.28, 0.22, 0.10))))
    atlas.add("icicle", 16, 32, lambda w, h: img_from(paint_icicle(w, h, 2626)))
    atlas.add("lamp", 24, 24, lambda w, h: img_from(paint_radial(w, h, 2727)))
    atlas.add("beacon", 16, 16, lambda w, h: img_from(paint_radial(w, h, 2828, colors=[hexc("632c29"), hexc("a23a2d"), hexc("dc5338"), hexc("f58a4b"), hexc("ffd18a")])))
    atlas.add("snow_dirty", 48, 48, lambda w, h: img_from(paint_fabric(w, h, hexc("8fa9ad"), 2929, contrast=0.45, bias=0.46, chunk=4, weave=0.0, scratch=0, grad=(0.10, 0.03, 0.13),
                                                                            stains=[dict(seed=2930, count=5, color=hexc("4f6c76"), rmin=3, rmax=11, aspect=0.5, strength=0.7, density=4.5)],
                                                                            factors=(0.45, 0.64, 0.82, 0.96, 1.08, 1.2))))
    atlas.add("awning_under", 48, 32, lambda w, h: img_from(paint_metal(w, h, hexc("4b6266"), 3030, contrast=0.42, bias=0.46, chunk=3, seams_y=(4, 13, 23), rivets=[(4, 5, 1), (w - 5, 5, 1), (4, 24, 1), (w - 5, 24, 1)], rust=0.025, scratch=3, streak=4)))
