"""Gives the trunks of the tree models roots: without them a trunk on a slope ends like a pole and seems to float.
Every root is a ridge that runs from the trunk down into the ground; it goes into the surface of the bark, so nothing more has
to be drawn as a surface of its own. Run once per model (a marked model is left alone). Usage: rootflare.py"""
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "src/models/mapobjects/wf_falkenstein"
TREES = {"tree_spruce_a": 6, "tree_spruce_b": 5, "tree_spruce_c": 5, "tree_birch": 5, "tree_dead": 6}


def normal(n):
    x, y, z = n / (np.linalg.norm(n) or 1)
    lng, lat = math.acos(max(-1, min(1, z))), math.atan2(y, x)
    return int(lat * 255 / (2 * math.pi)) & 255, int(lng * 255 / (2 * math.pi)) & 255


def roots(radius, count, rng, uv0, uv1):
    """Triangles of the roots: point, uv, normal per corner; clockwise from outside, as the game wants them."""
    out = []
    for i in range(count):
        a = 2 * math.pi * (i + rng.uniform(-.25, .25)) / count
        long, wide, high = radius * rng.uniform(2.0, 3.1), radius * rng.uniform(.38, .55), radius * rng.uniform(1.5, 2.4)
        d, s = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        bend = s * rng.uniform(-.5, .5) * radius
        up = np.array([0, 0, 1.])
        ring = []
        for t, w, h in ((.55, 1.25, high), (.5 + .5 * long / radius * .5, .85, high * .36), (long / radius, .35, -6)):
            c = d * radius * t + bend * max(0, t - .6)
            ring.append((c - s * wide * w - up * 14, c + up * h, c + s * wide * w - up * 14))
        for k in range(2):
            for j in range(2):
                p = [ring[k][j], ring[k + 1][j], ring[k + 1][j + 1], ring[k][j + 1]]
                n = np.cross(p[1] - p[0], p[2] - p[0])
                if n @ (p[0] - (ring[k][0] + ring[k][2]) / 2 + up * 3 + s * (-1 if j == 0 else 1) * 3) < 0:
                    n, p = -n, [p[0], p[3], p[2], p[1]]
                uv = lambda q: (uv0[0] + (uv1[0] - uv0[0]) * ((i * .31 + .2 * j + .1 * k) % .8 + (.15 if q[2] > 0 else 0)), uv0[1] + (uv1[1] - uv0[1]) * (np.clip((q[2] + 14) / 90, 0, 1)))
                for tri in ((0, 2, 1), (0, 3, 2)):                          # counter-clockwise seen from n turned round
                    out.append([(p[q], uv(p[q]), n) for q in tri])
    return out


def add(name, count):
    f = DIR / f"{name}.md3"
    d = bytearray(f.read_bytes())
    if b"roots" in d[8:72]:
        return print(name, "has roots")
    n, o = struct.unpack_from("<i", d, 84)[0], struct.unpack_from("<i", d, 100)[0]
    head, surfs = bytes(d[:o]), []
    for _ in range(n):
        end = struct.unpack_from("<i", d, o + 104)[0]
        surfs.append(bytes(d[o:o + end]))
        o += end
    for i, s in enumerate(surfs):
        flags, frames, nsh, nv, nt, otri, osh, ost, oxyz, oend = struct.unpack_from("<10i", s, 68)
        if b"bark" not in s[osh:osh + 64]:
            continue
        xyz = np.frombuffer(s, "<i2", 4 * nv, oxyz).reshape(-1, 4)
        st = np.frombuffer(s, "<f4", 2 * nv, ost).reshape(-1, 2)
        p = xyz[:, :3] / 64
        low = np.abs(p[:, 2]) < 30
        low = low if low.sum() > 3 else p[:, 2] < 30
        r = min(12.5, float(np.percentile(np.hypot(*p[low][:, :2].T), 80)))     # the lowest branch of the dead tree is no trunk
        tris = roots(r, count, np.random.default_rng(len(name) * 7 + count), st[low].min(0), st[low].max(0))
        px, ps, pt = [], [], []
        for tri in tris:
            pt.append([nv + len(px) + k for k in range(3)])
            for q, uv, nn in tri:
                lat, lng = normal(nn)
                px.append(struct.pack("<3h2B", *(int(round(v * 64)) for v in q), lng, lat))
                ps.append(struct.pack("<2f", *uv))
        tri = s[otri:otri + 12 * nt] + np.array(pt, "<i4").tobytes()
        sh, stb = s[osh:osh + 68 * nsh], s[ost:ost + 8 * nv] + b"".join(ps)
        xb = s[oxyz:oxyz + 8 * nv] + b"".join(px)
        a = 108
        offs = [a + len(sh), a, a + len(sh) + len(tri), a + len(sh) + len(tri) + len(stb), a + len(sh) + len(tri) + len(stb) + len(xb)]
        surfs[i] = s[:68] + struct.pack("<10i", flags, frames, nsh, nv + len(px), nt + len(pt), *offs) + sh + tri + stb + xb
        print(f"{name}: trunk radius {r:.1f}, {len(pt)} triangles of roots, bark {nv} -> {nv + len(px)} vertices")
    head = bytearray(head)
    head[8:72] = f"{name} roots".encode().ljust(64, b"\0")
    struct.pack_into("<i", head, 104, len(head) + sum(map(len, surfs)))
    f.write_bytes(bytes(head) + b"".join(surfs))


for t, c in TREES.items():
    add(t, c)
