"""Triangles per shader in the potentially visible set of a camera. Usage: viscost.py camera [...]"""
import collections
import json
import sys

import numpy as np

from common import *

d = (BUILD / "stage" / "etmain" / "maps" / f"{MAPNAME}.bsp").read_bytes()


def lump(i, t):
    o, n = np.frombuffer(d, "<i4", 2, 8 + 8 * i)
    return np.frombuffer(d, t, n // np.dtype(t).itemsize, o)


sh = [bytes(r[:64]).split(b"\0")[0].decode() for r in lump(1, "u1").reshape(-1, 72)]
planes, nodes, leafs = lump(2, "<f4").reshape(-1, 4), lump(3, "<i4").reshape(-1, 9), lump(4, "<i4").reshape(-1, 12)
lsurf, surf = lump(5, "<i4"), lump(13, "<i4").reshape(-1, 26)
o = np.frombuffer(d, "<i4", 2, 8 + 8 * 16)[0]
nc, size = np.frombuffer(d, "<i4", 2, o)
vis = np.frombuffer(d, "u1", nc * size, o + 8).reshape(nc, size)
cams = {c["name"]: c["view"] for c in json.loads((ROOT / "tools" / "cameras.json").read_text())[MAPNAME]}
for name in sys.argv[1:]:
    n = 0
    while n >= 0:
        p = planes[nodes[n][0]]
        n = nodes[n][1] if np.dot(p[:3], cams[name][:3]) - p[3] >= 0 else nodes[n][2]
    see = np.unpackbits(vis[leafs[-n - 1][0]], bitorder="little")
    s = set()
    for l in leafs:
        if l[0] >= 0 and see[l[0]]:
            s.update(lsurf[l[8]:l[8] + l[9]])
    c, k = collections.Counter(), collections.Counter()
    for i in s:
        c[sh[surf[i][0]].split("/")[-1]] += surf[i][6] // 3
        k[sh[surf[i][0]].split("/")[-1]] += 1
    print(name, sum(c.values()), "tris", len(s), "surfs", *[f"\n   {v:7d} {k[q]:5d} {q}" for q, v in c.most_common(12)])
