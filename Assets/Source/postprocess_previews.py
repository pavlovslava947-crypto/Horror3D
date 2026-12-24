"""Analog/CRT grade + contact sheet for the Antarctic PS1 asset pack.

Run with CPython (Pillow + numpy):
    python Source/postprocess_previews.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from texture_lib import BAYER4, lowres_noise

RAW = ROOT / "_work" / "renders"
OUT = ROOT / "Previews"
OUT.mkdir(exist_ok=True)
FONTS = Path(r"C:\Windows\Fonts")

ANALOG = {
    "station":       dict(gamma=0.95, sat=1.16, contrast=1.06, grain=0.011, bloom=0.20, scan=0.018, vig=0.24, ca=0.0010),
    "station_rear":  dict(gamma=0.96, sat=1.12, contrast=1.06, grain=0.011, bloom=0.17, scan=0.018, vig=0.22, ca=0.0009),
    "table":         dict(gamma=0.88, sat=1.10, contrast=1.07, grain=0.009, bloom=0.14, scan=0.015, vig=0.20, ca=0.0007),
    "chair":         dict(gamma=0.88, sat=1.16, contrast=1.07, grain=0.009, bloom=0.15, scan=0.015, vig=0.22, ca=0.0007),
    "bed":           dict(gamma=0.93, sat=1.12, contrast=1.06, grain=0.009, bloom=0.17, scan=0.015, vig=0.22, ca=0.0007),
    "phone":         dict(gamma=0.95, sat=1.12, contrast=1.07, grain=0.009, bloom=0.20, scan=0.015, vig=0.24, ca=0.0007),
    "nightstand":    dict(gamma=0.90, sat=1.12, contrast=1.07, grain=0.009, bloom=0.13, scan=0.015, vig=0.22, ca=0.0007),
    "group":         dict(gamma=0.92, sat=1.13, contrast=1.07, grain=0.010, bloom=0.18, scan=0.015, vig=0.23, ca=0.0008),
    "door":          dict(gamma=0.92, sat=1.12, contrast=1.07, grain=0.009, bloom=0.16, scan=0.015, vig=0.22, ca=0.0007),
    "station_door_open": dict(gamma=0.96, sat=1.15, contrast=1.06, grain=0.011, bloom=0.20, scan=0.018, vig=0.23, ca=0.0009),
}


def font(name, size):
    try:
        return ImageFont.truetype(str(FONTS / name), size)
    except Exception:
        return ImageFont.load_default()


def bayer(h, w):
    return np.tile(BAYER4, (math.ceil(h / 4), math.ceil(w / 4)))[:h, :w]


def blur(arr, radius):
    """Gaussian blur for float RGB in [0,1], returns float array."""
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB")
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0


def channel_zoom(arr, scale, channel):
    """Scale one channel around the image centre (tiny chromatic aberration)."""
    h, w = arr.shape[:2]
    ch = (np.clip(arr[..., channel], 0, 1) * 255).astype(np.uint8)
    im = Image.fromarray(ch, "L")
    cx, cy = w / 2, h / 2
    coeffs = (1.0 / scale, 0.0, cx - cx / scale, 0.0, 1.0 / scale, cy - cy / scale)
    im2 = im.transform((w, h), Image.Transform.AFFINE, coeffs, Image.Resampling.BICUBIC)
    return np.asarray(im2, dtype=np.float32) / 255.0


def analog_finish(im: Image.Image, cfg: dict, seed: int = 1) -> Image.Image:
    x = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    h, w = x.shape[:2]
    rng = np.random.default_rng(seed)
    # exposure / midtone lift
    x = np.clip(x, 0, 1) ** cfg["gamma"]
    # mild contrast around 0.42
    x = np.clip(0.42 + (x - 0.42) * cfg["contrast"], 0, 1)
    # saturation
    lum = (x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722)
    x = np.clip(lum[..., None] + (x - lum[..., None]) * cfg["sat"], 0, 1)
    # teal shadows / gently warm highlights
    x[..., 0] += -0.015 * (1 - lum) + 0.020 * lum
    x[..., 1] += 0.002 * (1 - lum) + 0.004 * lum
    x[..., 2] += 0.028 * (1 - lum) - 0.018 * lum
    x = np.clip(x, 0, 1)
    # halation/bloom from bright areas
    bright = np.clip((lum - 0.63) / 0.37, 0, 1) ** 1.5
    src = x * bright[..., None]
    rad = max(2.5, min(w, h) * 0.010)
    glow = blur(src, rad * 1.25) * 0.62 + blur(src, rad * 3.4) * 0.38
    x = 1.0 - (1.0 - x) * (1.0 - np.clip(glow * cfg["bloom"] * 2.7, 0, 0.6))
    # chromatic aberration: red out, blue in by a fraction of a percent
    eps = cfg["ca"]
    x[..., 0] = channel_zoom(x, 1.0 + eps, 0)
    x[..., 2] = channel_zoom(x, 1.0 - eps, 2)
    # vignette
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.sqrt(((xx - (w - 1) / 2) / (w / 2)) ** 2 + ((yy - (h - 1) / 2) / (h / 2)) ** 2) / math.sqrt(2)
    vign = 1.0 - cfg["vig"] * np.clip(rr, 0, 1) ** 2.1
    x = np.clip(x * vign[..., None], 0, 1)
    # film grain (luma + small chroma), slightly heavier in midtones
    nl = rng.normal(0, cfg["grain"], (h, w, 1)).astype(np.float32)
    nc = rng.normal(0, cfg["grain"] * 0.35, (h, w, 3)).astype(np.float32)
    weighted = 0.65 + 0.45 * (1 - np.abs(lum - 0.45) * 1.3)
    x = np.clip(x + nl * weighted[..., None] + nc, 0, 1)
    # faint CRT scanline triplet
    scan = np.ones((h, 1, 1), dtype=np.float32)
    scan[1::3] = 1.0 - cfg["scan"]
    scan[2::3] = 1.0 - cfg["scan"] * 0.35
    x = np.clip(x * scan, 0, 1)
    # 15-bit console palette (5 bits per channel) + ordered dithering
    b = bayer(h, w)[..., None]
    x = np.floor(np.clip(x, 0, 1) * 31.0 + b) / 31.0
    return Image.fromarray(np.clip(x * 255 + 0.5, 0, 255).astype(np.uint8), "RGB")


def save(im, name):
    path = OUT / name
    im.save(path, optimize=True)
    return path


def fit_cover(im, size):
    tw, th = size
    iw, ih = im.size
    s = max(tw / iw, th / ih)
    resized = im.resize((round(iw * s), round(ih * s)), Image.Resampling.LANCZOS)
    x0 = (resized.width - tw) // 2
    y0 = (resized.height - th) // 2
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def fit_contain(im, size, bg=(9, 14, 16)):
    tw, th = size
    iw, ih = im.size
    s = min(tw / iw, th / ih)
    resized = im.resize((round(iw * s), round(ih * s)), Image.Resampling.LANCZOS)
    panel = Image.new("RGB", (tw, th), bg)
    panel.paste(resized, ((tw - resized.width) // 2, (th - resized.height) // 2))
    return panel


def draw_tracked(draw, xy, text, fnt, fill, track=0, anchor="la"):
    """Draw text with widened tracking (simple per-character advance)."""
    if track == 0:
        draw.text(xy, text, font=fnt, fill=fill, anchor=anchor)
        return
    # measure
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + track * (len(text) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, cw in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill, anchor="l" + anchor[1])
        x += cw + track


def overview(images, report):
    W, H = 1920, 1520
    canvas = Image.new("RGB", (W, H), (12, 18, 20))
    d = ImageDraw.Draw(canvas)
    cream = (211, 197, 165)
    dim = (112, 137, 134)
    orange = (190, 108, 70)
    line = (44, 63, 64)
    # background paper/CRT texture: very subtle dithered gradient + scanlines
    arr = np.zeros((H, W, 3), dtype=np.float32)
    arr[:] = np.array([11, 17, 19], dtype=np.float32)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    arr += yy[..., None] * np.array([3, 4, 4], dtype=np.float32)
    noise = lowres_noise(W, H, 1986, 5, 5)[..., None]
    arr += (noise - 0.5) * 3.5
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(canvas)
    # top header
    d.rectangle((48, 28, 60, 42), fill=orange)
    draw_tracked(d, (72, 25), "АМЦ-6  /  ПОЛЕВОЙ АРХИВ  /  ДЕЛО 061-1986", font("consola.ttf", 18), dim, 1)
    d.text((48, 53), "АНТАРКТИЧЕСКИЙ КОМПЛЕКТ", font=font("bahnschrift.ttf", 62), fill=cream)
    d.text((51, 125), "PS1-STYLE LOW-POLY MODELS  //  СТАНЦИЯ «ВОСТОК-6», СЪЁМНАЯ ДВЕРЬ И ПОЛЕВОЕ ИМУЩЕСТВО", font=font("consola.ttf", 19), fill=(129, 155, 151))
    draw_tracked(d, (W - 48, 44), "7 × FBX", font("consolab.ttf", 28), orange, 0, "ra")
    draw_tracked(d, (W - 48, 79), "1 ATLAS / МОДЕЛЬ  •  ВСТРОЕННЫЕ ТЕКСТУРЫ", font("consola.ttf", 16), dim, 0, "ra")
    draw_tracked(d, (W - 48, 103), "256–512 PX  •  15-BIT LOOK  •  POINT FILTER", font("consola.ttf", 16), dim, 0, "ra")
    d.line((48, 158, W - 48, 158), fill=line, width=1)
    # station hero panel (crop top/bottom slightly to a wide panorama)
    hero = images["station"]
    hero_panel = fit_cover(hero, (1824, 872))
    canvas.paste(hero_panel, (48, 174))
    d.rectangle((48, 174, 1871, 1045), outline=(54, 76, 76), width=1)
    # hero caption strip
    ycap = 1054
    d.rectangle((48, ycap, 1871, ycap + 45), fill=(15, 23, 25))
    d.rectangle((48, ycap, 52, ycap + 45), fill=orange)
    d.text((66, ycap + 9), "01  /  «ВОСТОК-6»", font=font("bahnschrift.ttf", 25), fill=cream)
    station_meta = next((r for r in report if r["key"] == "station"), None)
    station_tris = station_meta["triangles"] if station_meta else 11915
    d.text((270, ycap + 11), f"НАРУЖНЫЙ КОМПЛЕКС  •  {station_tris} ТРЕУГОЛЬНИКОВ  •  34.1 × 15.5 × 16.5 М", font=font("consola.ttf", 16), fill=dim)
    d.text((W - 64, ycap + 11), "ДВЕРЬ — ОТДЕЛЬНЫЙ FBX  •  ПРОТОТИП: СОВЕТСКИЙ «ВОСТОК»", font=font("consola.ttf", 16), fill=dim, anchor="ra")
    # prop tiles
    tiles = [
        ("table", "02  СТОЛ-04", "ЛАБОРАТОРНЫЙ СТОЛ"),
        ("chair", "03  СТУЛ ИК-12", "ТРУБЧАТЫЙ КАРКАС"),
        ("bed", "04  КОЙКА К-07", "ЖЕЛЕЗНАЯ КОЙКА"),
        ("phone", "05  ТЕЛЕФОН ТА-68", "РОТАТИВНЫЙ ДИСК"),
        ("nightstand", "06  ТУМБОЧКА Т-19", "ШКАФЧИК С ЯЩИКОМ"),
        ("door", "07  ДВЕРЬ СТАНЦИИ", "ШАРНИР В ORIGIN • FBX"),
    ]
    yt = 1114
    tile_img_h = 228
    gap = 14
    tile_w = (1824 - gap * 5) // 6
    x = 48
    for key, title, subtitle in tiles:
        img = fit_contain(images[key], (tile_w, tile_img_h), bg=(9, 14, 16))
        canvas.paste(img, (x, yt))
        d.rectangle((x, yt, x + tile_w - 1, yt + tile_img_h), outline=(50, 70, 71), width=1)
        d.text((x + 2, yt + tile_img_h + 8), title, font=font("bahnschrift.ttf", 20), fill=cream)
        meta = next((r for r in report if r["key"] == key), None)
        dims = meta["dimensions_m"] if meta else [0, 0, 0]
        line2 = f"{meta['triangles']} tris  •  {dims[0]:.2f} × {dims[1]:.2f} × {dims[2]:.2f} м" if meta else ""
        d.text((x + 2, yt + tile_img_h + 35), subtitle, font=font("consola.ttf", 11), fill=dim)
        d.text((x + 2, yt + tile_img_h + 50), line2, font=font("consola.ttf", 11), fill=(91, 114, 113))
        # small index mark
        d.line((x, yt - 8, x + 22, yt - 8), fill=orange, width=2)
        x += tile_w + gap
    # footer
    d.line((48, H - 56, W - 48, H - 56), fill=line, width=1)
    d.text((48, H - 42), "МАСШТАБ 1 UNIT = 1 М   •   ORIGIN НА УРОВНЕ ПОЛА   •   FRONT = −Y (BLENDER)" , font=font("consola.ttf", 15), fill=dim)
    d.text((W - 48, H - 42), "FBX 7.4 BINARY  /  EMBEDDED RGB  /  SINGLE MATERIAL", font=font("consola.ttf", 15), fill=dim, anchor="ra")
    # very subtle scanlines over the whole sheet, no extra palette crunch
    arr = np.asarray(canvas, dtype=np.float32)
    arr[1::3] *= 0.985
    canvas = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")
    return canvas


def main():
    report = []
    rp = HERE / "build_report.json"
    if rp.exists():
        report = json.loads(rp.read_text(encoding="utf-8"))
    mapping = [
        ("station", "01_station_vostok6.png"),
        ("table", "02_table_lab.png"),
        ("chair", "03_chair_tube.png"),
        ("bed", "04_bed_cot.png"),
        ("phone", "05_telephone_rotary.png"),
        ("nightstand", "06_nightstand_t19.png"),
        ("group", "07_furniture_set.png"),
        ("station_rear", "08_station_rear.png"),
        ("door", "09_door_station.png"),
        ("station_door_open", "10_station_door_open.png"),
    ]
    finished = {}
    for idx, (key, fname) in enumerate(mapping):
        raw = Image.open(RAW / f"{key}.png").convert("RGB")
        fin = analog_finish(raw, ANALOG[key], seed=1986 + idx * 17)
        save(fin, fname)
        finished[key] = fin
        a = np.asarray(fin, dtype=np.float32)
        L = a.mean(2)
        print(f"[preview] {fname}: {fin.size[0]}x{fin.size[1]}, mean={a.mean():.1f}, p1/50/99={np.percentile(L, [1,50,99]).round(1)}")
    sheet = overview(finished, report)
    save(sheet, "00_overview.png")
    print("[preview] 00_overview.png:", sheet.size)
    # a compact props-only sheet for easy sharing
    pw, ph = 1920, 790
    ps = Image.new("RGB", (pw, ph), (12, 18, 20))
    d = ImageDraw.Draw(ps)
    cream, dim, orange, line = (211, 197, 165), (112, 137, 134), (190, 108, 70), (44, 63, 64)
    d.rectangle((48, 28, 60, 42), fill=orange)
    draw_tracked(d, (72, 25), "АМЦ-6  /  ПОЛЕВОЙ АРХИВ  /  ПРЕДМЕТЫ БЫТА", font("consola.ttf", 18), dim, 1)
    d.text((48, 55), "ПОЛЕВОЕ ИМУЩЕСТВО СТАНЦИИ", font=font("bahnschrift.ttf", 50), fill=cream)
    d.text((51, 118), "СТОЛ  •  СТУЛ  •  КОЙКА  •  ТЕЛЕФОН  •  ТУМБОЧКА", font=font("consola.ttf", 18), fill=(129, 155, 151))
    d.text((pw - 48, 70), "5 × FBX  /  PS1-STYLE", font=font("consolab.ttf", 22), fill=orange, anchor="ra")
    d.line((48, 154, pw - 48, 154), fill=line, width=1)
    # tile 5 assets; each panel 350x520? show at 345x500, arrange 5 across
    tile_w, tile_h, gap = 350, 570, 18
    x = 48
    for key, title, dims, tris in [
        ("table", "СТОЛ-04", "1.34 × 0.70 × 0.76 м", "638"),
        ("chair", "СТУЛ ИК-12", "0.47 × 0.54 × 0.90 м", "724"),
        ("bed", "КОЙКА К-07", "0.98 × 1.99 × 1.04 м", "1906"),
        ("phone", "ТЕЛЕФОН ТА-68", "0.31 × 0.22 × 0.18 м", "1292"),
        ("nightstand", "ТУМБОЧКА Т-19", "0.56 × 0.56 × 0.62 м", "818"),
    ]:
        tile = fit_contain(finished[key], (tile_w, 474), bg=(9, 14, 16))
        ps.paste(tile, (x, 176))
        d.rectangle((x, 176, x + tile_w - 1, 176 + 474), outline=(50, 70, 71), width=1)
        d.text((x + 2, 664), title, font=font("bahnschrift.ttf", 24), fill=cream)
        d.text((x + 2, 700), f"{tris} TRIS  /  {dims}", font=font("consola.ttf", 13), fill=dim)
        d.line((x, 652, x + 24, 652), fill=orange, width=2)
        x += tile_w + gap
    d.line((48, 746, pw - 48, 746), fill=line, width=1)
    d.text((48, 757), "ВСЕ ТЕКСТУРЫ ВСТРОЕНЫ В FBX  •  256–512 PX  •  POINT FILTER  •  ОРТОГОНАЛЬНЫЕ РАЗМЕРЫ В МЕТРАХ", font=font("consola.ttf", 14), fill=dim)
    save(ps, "00_props_overview.png")
    print("[preview] 00_props_overview.png:", ps.size)


if __name__ == "__main__":
    main()
