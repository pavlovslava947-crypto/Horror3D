"""Tiny software texture kit for the Antarctic PS1 asset pack.

Everything is painted pixel-by-pixel with Pillow + numpy: no external artwork,
no AI textures.  Coordinates inside a painter are top-left based.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


BAYER4 = np.array(
    [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]],
    dtype=np.float32,
) / 16.0
FONT_DIR = Path(r"C:\Windows\Fonts")


def hexc(value: str):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def shade(color, factor: float):
    return tuple(int(max(0, min(255, round(c * factor)))) for c in color)


def mix(a, b, t: float):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def bayer(w: int, h: int):
    return np.tile(BAYER4, (math.ceil(h / 4), math.ceil(w / 4)))[:h, :w]


def lowres_noise(w: int, h: int, seed: int, chunk_x: int = 3, chunk_y: int | None = None):
    """Blocky value noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    cy = chunk_y or chunk_x
    gw, gh = math.ceil(w / chunk_x), math.ceil(h / cy)
    grid = rng.random((gh, gw), dtype=np.float32)
    return np.repeat(np.repeat(grid, cy, axis=0), chunk_x, axis=1)[:h, :w]


def smooth_noise(w: int, h: int, seed: int, chunk: int = 8):
    """Cheap bilinear-ish upscaled value noise, still quantised and blocky."""
    rng = np.random.default_rng(seed)
    gw, gh = max(2, w // chunk), max(2, h // chunk)
    grid = rng.random((gh, gw), dtype=np.float32)
    im = Image.fromarray((grid * 255).astype(np.uint8), "L").resize((w, h), Image.Resampling.BILINEAR)
    return np.asarray(im, dtype=np.float32) / 255.0


def gradient(w: int, h: int, axis: str = "v", lo: float = 0.0, hi: float = 1.0):
    if axis == "v":
        g = np.repeat(np.linspace(lo, hi, h, dtype=np.float32)[:, None], w, axis=1)
    else:
        g = np.repeat(np.linspace(lo, hi, w, dtype=np.float32)[None, :], h, axis=0)
    return g


def dither_palette(
    w: int,
    h: int,
    colors,
    *,
    seed: int = 1,
    weights=None,
    bias: float = 0.45,
    contrast: float = 0.45,
    grad: np.ndarray | None = None,
    chunk: int = 3,
    dither: float = 0.34,
):
    """Ordered-dither between a short ramp of colours."""
    rng = np.random.default_rng(seed)
    layer = np.zeros((h, w, 3), dtype=np.float32)
    ramp = np.asarray(colors, dtype=np.float32)
    if weights is None:
        weights = np.ones(len(colors), dtype=np.float32) / len(colors)
    cdf = np.cumsum(np.asarray(weights, dtype=np.float32))
    cdf = cdf / cdf[-1]
    # a smooth + a chunky octave gives the hand-painted "cluster" feel
    field = (
        0.55 * lowres_noise(w, h, seed + 11, chunk, chunk)
        + 0.45 * smooth_noise(w, h, seed + 17, max(4, chunk * 3))
    )
    value = bias + (field - 0.5) * contrast + (bayer(w, h) - 0.5) * dither
    if grad is not None:
        value = value + grad
    value = np.clip(value, 0.0001, 0.9999)
    indices = np.digitize(value, cdf[:-1])
    layer[:] = ramp[indices]
    return np.asarray(layer, dtype=np.uint8).copy()


def img_from(arr) -> Image.Image:
    return Image.fromarray(np.asarray(arr, dtype=np.uint8), "RGB")


def arr_from(im: Image.Image):
    return np.asarray(im.convert("RGB"), dtype=np.uint8).copy()


def rect(arr, x0, y0, x1, y1, color, strength: float = 1.0, seed: int = 0, dither: bool = False):
    h, w = arr.shape[:2]
    x0, x1 = max(0, int(x0)), min(w, int(x1))
    y0, y1 = max(0, int(y0)), min(h, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    if not dither or strength >= 0.999:
        arr[y0:y1, x0:x1] = color
    else:
        thr = bayer(x1 - x0, y1 - y0) < strength
        sub = arr[y0:y1, x0:x1]
        sub[thr] = color


def outline(arr, x0, y0, x1, y1, color, width: int = 1, strength: float = 1.0):
    for i in range(width):
        rect(arr, x0 + i, y0 + i, x1 - i, y0 + i + 1, color, strength)
        rect(arr, x0 + i, y1 - i - 1, x1 - i, y1 - i, color, strength)
        rect(arr, x0 + i, y0 + i, x0 + i + 1, y1 - i, color, strength)
        rect(arr, x1 - i - 1, y0 + i, x1 - i, y1 - i, color, strength)


def blobs(arr, *, seed: int, count: int, color, rmin: int = 2, rmax: int = 8,
          strength: float = 0.6, aspect: float = 1.0, margin: int = 0, density: float = 7.0,
          only_x=None, only_y=None):
    """Dithered soft stains, optionally restricted to an area."""
    h, w = arr.shape[:2]
    rng = random.Random(seed)
    xs = np.arange(w, dtype=np.float32)[None, :]
    ys = np.arange(h, dtype=np.float32)[:, None]
    mask = np.zeros((h, w), dtype=np.float32)
    span_x = w - 2 * margin if only_x is None else only_x[1] - only_x[0]
    span_y = h - 2 * margin if only_y is None else only_y[1] - only_y[0]
    ox = margin if only_x is None else only_x[0]
    oy = margin if only_y is None else only_y[0]
    for _ in range(count):
        cx = ox + rng.random() * max(1, span_x)
        cy = oy + rng.random() * max(1, span_y)
        rx = rng.uniform(rmin, rmax)
        ry = rx * aspect * rng.uniform(0.65, 1.3)
        d = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
        contribution = np.exp(-d * 2.2).astype(np.float32)
        np.maximum(mask, contribution, out=mask)
    prob = np.clip(mask * strength, 0, 1)
    # concentrate darker cores in the middle rather than a flat wash
    choose = (prob * density / 2.0) > bayer(w, h)
    arr[choose] = color
    return mask


def rust_spread(arr, *, seed: int, amount: float = 0.04, colors=None, edge: float = 0.75,
                clusters: int = 0, cluster_radius: int = 5, top: bool = False, bottom: bool = False,
                sides: bool = False):
    """Speckled corrosion with an optional edge bias."""
    h, w = arr.shape[:2]
    if colors is None:
        colors = [hexc("3c2922"), hexc("6d3f2c"), hexc("995a36"), hexc("b77a47")]
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float32)
    edge_factor = np.exp(-dist / 4.5) * edge
    # add top/bottom weighted bands (rust running down from the roof etc.)
    band = np.zeros((h, w), dtype=np.float32)
    if top:
        band += np.exp(-(yy / max(2.0, h * 0.09)) ** 2) * 0.8
    if bottom:
        band += np.exp(-((h - 1 - yy) / max(2.0, h * 0.09)) ** 2) * 0.8
    if sides:
        band += np.exp(-(xx / max(2.0, w * 0.06)) ** 2) * 0.5
        band += np.exp(-((w - 1 - xx) / max(2.0, w * 0.06)) ** 2) * 0.5
    noise = lowres_noise(w, h, seed + 3, 3, 3)
    prob = amount * (0.3 + edge_factor + band + (noise - 0.5) * 1.5)
    if clusters:
        for _ in range(clusters):
            cx, cy = rng.integers(0, w), rng.integers(0, h)
            r = rng.uniform(cluster_radius * 0.5, cluster_radius)
            d = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
            prob += np.exp(-d * 2.2) * amount * 5.0
    hit = np.clip(prob, 0, 1) > bayer(w, h)
    # choose a warm tone from dark to light based on noise
    tone = np.clip((lowres_noise(w, h, seed + 5, 2, 2) * 0.85 + 0.05), 0, 0.999)
    tones = np.asarray(colors, dtype=np.uint8)
    chosen = tones[np.floor(tone * len(tones)).astype(int)]
    arr[hit] = chosen[hit]


def scratches(arr, *, seed: int, count: int = 10, colors=None, max_len: int = 14,
              horizontal: bool = True, angle_jitter: float = 0.28, strength: float = 0.7):
    h, w = arr.shape[:2]
    if colors is None:
        colors = [shade(tuple(int(v) for v in arr[h // 2, w // 2]), 1.35)]
    rng = random.Random(seed)
    for _ in range(count):
        x = rng.uniform(1, w - 2)
        y = rng.uniform(1, h - 2)
        ang = (0 if horizontal else math.pi / 2) + rng.uniform(-angle_jitter, angle_jitter)
        length = rng.uniform(3, max_len)
        col = rng.choice(colors)
        for i in range(int(length)):
            px, py = int(x + math.cos(ang) * i), int(y + math.sin(ang) * i)
            if 0 <= px < w and 0 <= py < h and rng.random() < strength:
                arr[py, px] = col
            if rng.random() < 0.25:
                y += rng.choice([-1, 1]) * 0.4


def streaks(arr, *, seed: int, count: int = 6, color=None, max_len: int = 24,
            x_range=None, y_start=None, width: int = 1):
    h, w = arr.shape[:2]
    rng = random.Random(seed)
    col = color or shade(tuple(int(v) for v in arr[h // 2, w // 2]), 0.62)
    for _ in range(count):
        x = rng.randint(0, w - 1) if x_range is None else rng.randint(*x_range)
        y = rng.randint(0, max(0, h // 2)) if y_start is None else y_start + rng.randint(-2, 2)
        for _j in range(rng.randint(max(3, max_len // 2), max_len)):
            yy = y + _j
            if yy >= h:
                break
            if rng.random() < 0.82:
                rect(arr, x, yy, min(w, x + width), yy + 1, col, strength=rng.uniform(0.35, 0.85), dither=True)
            if rng.random() < 0.10:
                x += rng.choice([-1, 1])


def draw_pixel_text(arr, text: str, x: int, y: int, color, *, size: int = 12,
                    font: str = "consolab.ttf", anchor: str = "lt", shadow=None,
                    threshold: int = 110, italic: bool = False):
    """Thresholded true-type text -> crisp hand-placed pixel lettering."""
    fpath = FONT_DIR / font
    if not fpath.exists():
        fpath = FONT_DIR / "arialbd.ttf"
    fnt = ImageFont.truetype(str(fpath), size)
    tmp = Image.new("L", (max(8, len(text) * size * 2), size * 3), 0)
    d = ImageDraw.Draw(tmp)
    try:
        box = d.textbbox((0, 0), text, font=fnt)
    except Exception:
        box = (0, 0, len(text) * size, size)
    tw, th = box[2] - box[0], box[3] - box[1]
    d.text((-box[0], -box[1]), text, font=fnt, fill=255)
    mask = np.asarray(tmp.crop((0, 0, tw, th)), dtype=np.uint8) >= threshold
    if anchor[0] == "m":
        x -= tw // 2
    elif anchor[0] == "r":
        x -= tw
    if anchor[1] == "m":
        y -= th // 2
    elif anchor[1] == "b":
        y -= th
    h, w = arr.shape[:2]
    if shadow is not None:
        ys, xs = np.where(mask)
        for dx, dy in ((1, 1),):
            px, py = xs + x + dx, ys + y + dy
            ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            arr[py[ok], px[ok]] = shadow
    ys, xs = np.where(mask)
    px, py = xs + x, ys + y
    ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
    arr[py[ok], px[ok]] = color
    return tw, th


def bezier(points, steps: int = 24):
    """Polyline Catmull-Rom through control points (x,y)."""
    pts = [np.asarray(p, dtype=np.float32) for p in points]
    if len(pts) == 2:
        return [tuple(pts[0] + (pts[1] - pts[0]) * (i / steps)) for i in range(steps + 1)]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    nseg = len(pts) - 1
    for s in range(nseg):
        p0, p1, p2, p3 = ext[s], ext[s + 1], ext[s + 2], ext[s + 3]
        local_steps = max(2, steps // nseg)
        for i in range(local_steps):
            t = i / local_steps
            t2, t3 = t * t, t * t * t
            v = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append(tuple(v))
    out.append(tuple(pts[-1]))
    return out


class Atlas:
    """Skyline-packed texture atlas with a JSON-friendly UV map."""

    def __init__(self, name: str, size: int, pad: int = 3, bg=(18, 23, 26)):
        self.name = name
        self.size = size
        self.pad = pad
        self.bg = bg
        self.defs = []
        self.names = set()

    def add(self, name: str, w: int, h: int, fn):
        if name in self.names:
            raise ValueError(f"duplicate region {name}")
        self.names.add(name)
        self.defs.append((name, int(w), int(h), fn))
        return name

    def _pack(self):
        S, p = self.size, self.pad
        order = sorted(self.defs, key=lambda d: (max(d[1], d[2]), d[1] * d[2], d[2]), reverse=True)
        # skyline segments: [x, width, y]
        sky = [(0, S, 0)]
        placed = {}
        for name, w, h, _fn in order:
            need_w, need_h = w + 2 * p, h + 2 * p
            best = None
            for i in range(len(sky)):
                x = sky[i][0]
                if x + need_w > S:
                    continue
                y_candidates = {sky[j][2] for j in range(i, len(sky)) if sky[j][0] < x + need_w}
                y = max(y_candidates) if y_candidates else 0
                if y + need_h > S:
                    continue
                # score: lowest top, then leftmost
                score = (y, x)
                if best is None or score < best[0]:
                    best = (score, x, y)
            if best is None:
                raise RuntimeError(f"atlas {self.name}: no room for {name} ({w}x{h}); occupied through y={max(s[2] for s in sky)}")
            _, x, y = best
            placed[name] = (x + p, y + p, w, h)
            # update skyline: remove covered segments and insert new platform
            new = []
            x0, x1, top = x, x + need_w, y + need_h
            inserted = False
            for sx, sw, sy in sky:
                se = sx + sw
                if se <= x0 or sx >= x1:
                    if not inserted and sx >= x1:
                        new.append((x0, x1 - x0, top))
                        inserted = True
                    new.append((sx, sw, sy))
                else:
                    if sx < x0:
                        new.append((sx, x0 - sx, sy))
                    if se > x1:
                        new.append((x1, se - x1, sy))
            if not inserted:
                new.append((x0, x1 - x0, top))
            # merge adjacent segments on same height
            new.sort()
            merged = []
            for sx, sw, sy in new:
                if sw <= 0:
                    continue
                if merged and merged[-1][2] == sy and merged[-1][0] + merged[-1][1] == sx:
                    px, pw, py = merged[-1]
                    merged[-1] = (px, pw + sw, py)
                else:
                    merged.append((sx, sw, sy))
            sky = merged
        return placed

    def build(self, out_dir: str | Path, meta: dict):
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        placed = self._pack()
        S, p = self.size, self.pad
        atlas = np.zeros((S, S, 3), dtype=np.uint8)
        atlas[:] = self.bg
        region_meta = {}
        for name, w, h, fn in self.defs:
            x, y, _, _ = placed[name]
            arr = np.asarray(fn(w, h).convert("RGB"), dtype=np.uint8)
            if arr.shape[:2] != (h, w):
                raise ValueError(f"{self.name}/{name}: painter returned {arr.shape[1]}x{arr.shape[0]}, expected {w}x{h}")
            # paste with edge-extended padding so bilinear sampling never picks atlas background
            padded = np.pad(arr, ((p, p), (p, p), (0, 0)), mode="edge")
            atlas[y - p : y + h + p, x - p : x + w + p] = padded
            region_meta[name] = {
                "uv": [
                    round(x / S, 7),
                    round(1.0 - (y + h) / S, 7),
                    round((x + w) / S, 7),
                    round(1.0 - y / S, 7),
                ],
                "px": [x, y, w, h],
            }
        image_path = out_dir / f"{self.name}.png"
        img_from(atlas).save(image_path, optimize=False)
        meta[self.name] = {"file": image_path.name, "size": S, "regions": region_meta}
        # debug visualisation with region labels
        debug = img_from(atlas).resize((S * 2, S * 2), Image.Resampling.NEAREST).convert("RGB")
        d = ImageDraw.Draw(debug)
        f = ImageFont.truetype(str(FONT_DIR / "consola.ttf"), 10)
        for name, info in region_meta.items():
            x, y, w, h = info["px"]
            d.rectangle((x * 2, y * 2, (x + w) * 2 - 1, (y + h) * 2 - 1), outline=(255, 80, 80))
            d.text((x * 2 + 3, y * 2 + 2), name, font=f, fill=(255, 255, 120), stroke_width=2, stroke_fill=(0, 0, 0))
        (out_dir / "_debug").mkdir(exist_ok=True)
        debug.save(out_dir / "_debug" / f"{self.name}_debug.png")
        return region_meta
