"""Furniture that belongs against a wall: distance from its back to the next wall.
Usage: backcheck.py [map file]   Reports a gap over 3 units, a back that is only partly covered and a back inside the wall."""
import sys
from pathlib import Path

import numpy as np

from geocheck import md3_bounds
from navcheck import ROOT, parse
import layout as L

BACKED = ("locker", "shelf_binders", "shelf_steel", "shelf_blue", "coffee_station", "sofa", "vending_cola", "vending_snack", "vending_coffee", "old_rack_a", "old_rack_b", "workbench")
FLAT = ("whiteboard", "fire_panel", "fire_extinguisher", "first_aid", "wall_clock", "clock")     # hang on the wall
SKIP = ("common/", "nonsolid")
LIMIT = 3


def planes(b):
    out = []
    for f in b:
        n, d = np.array(f[0], float), float(f[1])
        out.append((n, d))
    return out


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src/maps/wf_falkenstein.map"
    ents = parse(path)
    solid = [planes(b) for k, bs in ents if k.get("classname") in ("worldspawn", "func_group") for b in bs
             if not all(any(s in f[2] for s in SKIP) for f in b)]
    N = np.zeros((len(solid), max(map(len, solid)), 3)); D = np.full(N.shape[:2], 1e9)
    for i, b in enumerate(solid):
        for j, (n, d) in enumerate(b):
            N[i, j], D[i, j] = n, d
    inside = lambda p: bool(((N @ p - D) < -.05).all(1).any())
    bad = seen = 0
    for k, _ in ents:
        name = Path(k.get("model", "")).stem.replace("_inst", "")
        if k.get("classname") not in ("misc_model", "misc_gamemodel") or name not in BACKED + FLAT:
            continue
        seen += 1
        o = np.array([float(v) for v in k["origin"].split()])
        if not (L.BX < o[0] < L.BX + 1408 and L.BY < o[1] < L.BY + 2048):       # scrap outside lies as it fell
            continue
        lo, hi = md3_bounds(ROOT / "src" / k["model"])[:2]
        a = np.radians(float(k.get("angle", 0))); fw, lt = np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0])
        gaps = []
        for v in (lo[1] + 3, (lo[1] + hi[1]) / 2, hi[1] - 3):
            for z in (lo[2] + min(20, (hi[2] - lo[2]) / 4), (lo[2] + hi[2]) / 2):
                p = o + lt * v + np.array([0, 0, z]) + fw * lo[0]
                gaps.append(next((g for g in np.arange(-4, 40, .5) if inside(p - fw * g)), 40))
        if max(gaps) > LIMIT or min(gaps) < -1:
            bad += 1
            print(f"  {name:15} at {o[0]-L.BX:.0f} {o[1]-L.BY:.0f} {o[2]:.0f} yaw {k.get('angle')}: gap {min(gaps)} to {max(gaps)}")
    print(f"backcheck: {seen} pieces, {bad} not against a wall")


if __name__ == "__main__":
    main()
