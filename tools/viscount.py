"""Potentially visible set per camera, split by floor and outdoors. Usage: viscount.py [regex]"""
import json
import re
import sys

import numpy as np

from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L

d = (BUILD / "stage" / "etmain" / "maps" / f"{MAPNAME}.bsp").read_bytes()
lump = lambda i, t: np.frombuffer(d, t, offset=np.frombuffer(d, "<i4", 2, 8 + 8 * i)[0], count=np.frombuffer(d, "<i4", 2, 8 + 8 * i)[1] // np.dtype(t).itemsize)
planes = lump(2, "<f4").reshape(-1, 4)
nodes = lump(3, "<i4").reshape(-1, 9)
leafs = lump(4, "<i4").reshape(-1, 12)
nclus, size = np.frombuffer(d, "<i4", 2, np.frombuffer(d, "<i4", 2, 8 + 8 * 16)[0])
vis = np.frombuffer(d, "u1", nclus * size, np.frombuffer(d, "<i4", 2, 8 + 8 * 16)[0] + 8).reshape(nclus, size)
print(nclus, "clusters,", len(set(leafs[:, 1])) - 1, "areas")
kind = np.array(["?"] * nclus, dtype=object)
faces = np.zeros(nclus, int)
where = {}
for l in leafs:
    c = l[0]
    if c < 0:
        continue
    m = (l[2:5] + l[5:8]) / 2 - (L.BX, L.BY, 0)
    faces[c] += l[9 - 0] if False else l[9]
    if 0 < m[0] < L.BW and 0 < m[1] < L.BL and m[2] < L.Z[3] - 10:
        kind[c] = f"{max((k for k in L.Z if L.Z[k] - 20 <= m[2]), default=-2)}"
    else:
        kind[c] = "out" if m[2] < L.Z[3] + 40 else "air"
    where[c] = [int(v) for v in (*l[2:5], *l[5:8])]


def cluster(p):
    n = 0
    while n >= 0:
        pl = planes[nodes[n][0]]
        n = nodes[n][1] if np.dot(pl[:3], p) - pl[3] >= 0 else nodes[n][2]
    return leafs[-n - 1][0], leafs[-n - 1][1]


kinds = sorted(set(kind))
print(" " * 22, " ".join(f"{k:>5s}" for k in kinds), " total", [int((kind == k).sum()) for k in kinds])
for c in json.loads((ROOT / "tools" / "cameras.json").read_text())[MAPNAME]:
    if re.search(sys.argv[1] if len(sys.argv) > 1 else ".", c["name"]):
        k, area = cluster(np.array(c["view"][:3], float))
        if k < 0:
            print(c["name"], "in solid")
            continue
        see = np.unpackbits(vis[k], bitorder="little")[:nclus].astype(bool)
        print(f"{c['name']:22s}", " ".join(f"{int((see & (kind == q)).sum()):5d}" for q in kinds), f"{see.sum():6d}  area {area}")
