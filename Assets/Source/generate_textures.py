"""Generate every texture atlas for the Antarctic PS1 kit.

Run with the bundled CPython (Pillow + numpy):
    python Source/generate_textures.py [--only station]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from texture_lib import Atlas
from painters_station import register_station
from painters_door import register_door
from painters_props import (
    register_bed,
    register_chair,
    register_nightstand,
    register_phone,
    register_table,
)


def make_all(only: str | None = None):
    out = ROOT / "Textures"
    out.mkdir(exist_ok=True)
    meta = {}
    jobs = {}
    jobs["station"] = (Atlas("station", 512), register_station)
    jobs["table"] = (Atlas("table", 256), register_table)
    jobs["chair"] = (Atlas("chair", 256), register_chair)
    jobs["bed"] = (Atlas("bed", 512), register_bed)
    jobs["phone"] = (Atlas("phone", 256), register_phone)
    jobs["nightstand"] = (Atlas("nightstand", 256), register_nightstand)
    jobs["door"] = (Atlas("door", 128), register_door)
    if only is not None:
        jobs = {k: v for k, v in jobs.items() if k == only}
        if not jobs:
            raise SystemExit(f"unknown asset {only!r}")
    for name, (atlas, register) in jobs.items():
        t = time.time()
        register(atlas)
        atlas.build(out, meta)
        print(f"[atlas] {name}: {atlas.size}px, {len(atlas.defs)} regions, {time.time()-t:.2f}s")
    meta_path = HERE / "atlas_meta.json"
    meta_path.parent.mkdir(exist_ok=True)
    # merge with existing when regenerating one atlas
    existing = {}
    if meta_path.exists():
        try:
            existing = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    existing.update(meta)
    meta_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {meta_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None)
    args = ap.parse_args()
    make_all(args.only)
