"""Visible faces of the world that lie on top of each other in the same plane: the graphics card then shows now one, now the other (z-fighting).
Usage: coplanar.py [file.bsp] [smallest area]   Heights are those of the finished map."""
import struct
import sys
from collections import defaultdict

import numpy as np

from common import *


def clip(p, q):
    """Part of the convex polygon p inside the counterclockwise convex polygon q."""
    for a, b in zip(q, np.roll(q, -1, 0)):
        if len(p) < 3:
            return p
        e = b - a
        d = e[0] * (p[:, 1] - a[1]) - e[1] * (p[:, 0] - a[0])
        out = []
        for i in range(len(p)):
            j = (i + 1) % len(p)
            if d[i] >= 0:
                out.append(p[i])
            if d[i] * d[j] < 0:
                out.append(p[i] + (p[j] - p[i]) * d[i] / (d[i] - d[j]))
        p = np.array(out).reshape(-1, 2)
    return p


area = lambda p: 0.0 if len(p) < 3 else 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)))


def find(path, least=16.0):
    raw = open(path, "rb").read()
    g = lambda i: raw[(o := struct.unpack_from("<ii", raw, 8 + 8 * i))[0]:o[0] + o[1]]
    names = [g(1)[i:i + 64].split(b"\0")[0].decode() for i in range(0, len(g(1)), 72)]
    V, I = np.frombuffer(g(10), "<f4").reshape(-1, 11)[:, :3].astype(float), np.frombuffer(g(11), "<i4")
    S, M = np.frombuffer(g(13), "<i4").reshape(-1, 26), np.frombuffer(g(7), "<i4").reshape(-1, 10)[0]
    planes = defaultdict(list)
    for s in range(M[6], M[6] + M[7]):
        d = S[s]
        if d[2] not in (1, 3) or not names[d[0]].startswith("textures/") or "/terrain" in names[d[0]]:
            continue
        for t in (d[3] + I[d[5]:d[5] + d[6]]).reshape(-1, 3):
            p = V[t]
            n = np.cross(p[2] - p[0], p[1] - p[0])                 # clockwise from the front
            l = np.linalg.norm(n)
            if l < 1:
                continue
            n /= l
            planes[(*np.round(n, 3) + 0.0, round(float(n @ p[0]) * 8))].append((s, p))
    found = defaultdict(lambda: [0.0, None])
    for key, tris in planes.items():
        k = int(np.argmax(np.abs(key[:3])))
        uv = [a for a in range(3) if a != k]
        flat = []
        for s, p in tris:
            q = p[:, uv]
            flat.append((s, q if area(q) > 0 else q[::-1], p))
        lo, hi = np.array([q.min(0) for _, q, _ in flat]), np.array([q.max(0) for _, q, _ in flat])
        for i, (s, q, p) in enumerate(flat):
            for j in np.flatnonzero((lo[i + 1:] < hi[i] - .1).all(1) & (hi[i + 1:] > lo[i] + .1).all(1)) + i + 1:
                c = clip(q, flat[j][1])
                a = area(c) / abs(key[k])
                if a > 1:
                    f = found[(min(s, flat[j][0]), max(s, flat[j][0]))]
                    f[0] += a
                    if f[1] is None:
                        m = np.zeros(3)
                        m[uv] = c.mean(0)
                        m[k] = (key[3] / 8 - m @ np.array(key[:3])) / key[k]
                        f[1] = m
    # sheets of water less than 4 units above each other: one ends in a hard edge in the other
    wet = [(s, V[d[3]:d[3] + d[4]], (d[3] + I[d[5]:d[5] + d[6]]).reshape(-1, 3)) for s, d in enumerate(S) if d[2] == 1 and "water" in names[d[0]]]
    for i, (s, a, ta) in enumerate(wet):
        for t, c, tc in wet[i + 1:]:
            if abs(a[:, 2].mean() - c[:, 2].mean()) > 8 or (a.min(0) >= c.max(0))[:2].any() or (c.min(0) >= a.max(0))[:2].any():
                continue
            for q in V[ta][:, :, :2]:
                for r in V[tc][:, :, :2]:
                    k = clip(q if area(q) > 0 else q[::-1], r if area(r) > 0 else r[::-1])
                    if area(k) > 1:
                        found[(s, t)][0] += area(k)
                        found[(s, t)][1] = np.array([*k.mean(0), c[:, 2].mean()])
    short = lambda s: names[S[s][0]].split("/")[-1]
    return sorted(((a, short(s), short(t), m) for (s, t), (a, m) in found.items() if a >= least), key=lambda q: -q[0])


if __name__ == "__main__":
    res = find(sys.argv[1] if len(sys.argv) > 1 else GAME / "maps" / f"{MAPNAME}.bsp", float(sys.argv[2]) if len(sys.argv) > 2 else 16)
    print(f"{len(res)} pairs of faces on top of each other")
    for a, s, t, m in res[:60]:
        print(f"  {a:8.0f}  {s} / {t}  at {np.round(m).astype(int).tolist()}")
    sys.exit(bool(res))
