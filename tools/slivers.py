"""Long, very thin triangles on the large faces of the world: on some graphics cards they show the wrong part of the picture (dark wedges on
ceilings that change with the direction of view). Usage: slivers.py [file.bsp] [length] [length : height]"""
import struct
import sys
from collections import defaultdict

import numpy as np

from common import *


def find(path, length=700, ratio=60):
    raw = open(path, "rb").read()
    g = lambda i: raw[(o := struct.unpack_from("<ii", raw, 8 + 8 * i))[0]:o[0] + o[1]]
    names = [g(1)[i:i + 64].split(b"\0")[0].decode() for i in range(0, len(g(1)), 72)]
    V, I, S = np.frombuffer(g(10), "<f4").reshape(-1, 11)[:, :3].astype(float), np.frombuffer(g(11), "<i4"), np.frombuffer(g(13), "<i4").reshape(-1, 26)
    out = defaultdict(list)
    for d in S:
        if d[2] != 1 or d[6] == 0:
            continue
        t = V[(d[3] + I[d[5]:d[5] + d[6]]).reshape(-1, 3)]
        l = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1)
        c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        h = np.linalg.norm(c, axis=1) / np.maximum(l, 1e-6)
        for k in np.flatnonzero((l > length) & (l > ratio * h)):
            n = c[k] / max(np.linalg.norm(c[k]), 1e-9)
            out[names[d[0]].split("/")[-1], "ceiling or floor" if abs(n[2]) > .7 else "wall"].append((l[k], h[k], t[k].mean(0)))
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    res = find(a[0] if a else GAME / "maps" / f"{MAPNAME}.bsp", *[float(q) for q in a[1:]])
    for (n, k), v in sorted(res.items(), key=lambda q: -len(q[1])):
        l, h, m = max(v, key=lambda q: q[0] / max(q[1], .01))
        print(f"  {n:20s} {k:17s} {len(v):4d}  worst {l:.0f} x {h:.1f} at {np.round(m).astype(int).tolist()}")
    print(sum(len(v) for v in res.values()), "thin triangles")
