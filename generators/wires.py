"""Overhead lines of the yard: from the lamp posts to the building, the shed and the watchtower. Every span is a small model of its own,
two sagging wires with three sides each, and a bracket with insulators where it meets a wall."""
import math
import struct

import layout as L
from mapfmt import ROOT, box
from mats import METAL_L

REL = "models/mapobjects/wf_falkenstein/"
SCALE = 4                                  # an md3 reaches no further than 512 units: stored smaller, enlarged by the entity
SPAN, GAP = 8, 7                           # pieces of a wire, half the distance between the two
E, W, S = L.BX + L.BW, L.BX, L.BY
WALL = L.Z[1] - 8                          # height of the floor slab: no windows there
TOP = 292                                  # hooks of the lamp posts
#      from, to, sag; a wall end carries the direction the wall faces
LINES = [((400, 1000, TOP), (E, 1000, WALL), 14, (1, 0)), ((400, 0, TOP), (E, 0, WALL), 14, (1, 0)), ((400, 1000, TOP), (400, 0, TOP), 34, None),
         ((400, 0, TOP), (400, L.C[1] + 40, TOP), 34, None), ((400, 1000, TOP), (L.C[2] - 40, 900, TOP), 34, None),
         ((L.C[0] + 40, 1000, TOP), (W, 960, WALL), 20, (-1, 0)), ((L.C[0] + 40, -300, TOP), (W, -330, WALL), 20, (-1, 0)),
         ((L.C[0] + 40, 1000, TOP), (L.C[0] + 40, -300, TOP), 40, None), ((-1000, S, WALL), (-1000, L.SHED[3] - 6, 204), 6, (0, -1))]


def model(name, a, b, sag):
    """MD3 around the first end: two wires from a to b."""
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    side = -(b[1] - a[1]) / n, (b[0] - a[0]) / n
    pts, tri = [], []
    for s in (-GAP, GAP):
        for i in range(SPAN + 1):
            t = i / SPAN
            for k in range(3):
                w = 2 * math.pi * k / 3 + math.pi / 2
                u, v = s + 1.1 * math.cos(w), 1.1 * math.sin(w)
                pts.append((t * (b[0] - a[0]) + side[0] * u, t * (b[1] - a[1]) + side[1] * u, t * (b[2] - a[2]) - 4 * sag * t * (1 - t) + v))
        first = len(pts) - 3 * (SPAN + 1)
        for i in range(SPAN):
            for k in range(3):
                p, q = first + 3 * i + k, first + 3 * i + (k + 1) % 3
                tri += [(p, q, p + 3), (q, q + 3, p + 3)]
    pts = [tuple(v / SCALE for v in p) for p in pts]
    lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
    r = max(math.dist(p, (0, 0, 0)) for p in pts)
    f = struct.pack("<10f16s", *lo, *hi, 0, 0, 0, r, b"wire")
    sh = struct.pack("<64si", f"{REL}overhead_wire.tga".encode(), 0)
    t = b"".join(struct.pack("<3i", *q) for q in tri)
    st = b"".join(struct.pack("<2f", .5, .5) for _ in pts)
    xyz = b"".join(struct.pack("<3hBB", *(round(v * 64) for v in p), 0, 0) for p in pts)
    o = 108 + len(sh)
    surf = struct.pack("<4s64s10i", b"IDP3", b"wire", 0, 1, 1, len(pts), len(tri), o, 108, o + len(t), o + len(t) + len(st), o + len(t) + len(st) + len(xyz)) + sh + t + st + xyz
    head = struct.pack("<4si64s9i", b"IDP3", 15, name.encode(), 0, 1, 0, 1, 0, 108, 164, 164, 164 + len(surf))
    (ROOT / "src" / REL / f"{name}.md3").write_bytes(head + f + surf)


def build(m, terrain):
    for i, (a, b, sag, wall) in enumerate(LINES, 1):
        end = b
        if wall:
            dx, dy = wall
            at = a if a[:2] == (-1000, S) else b
            x, y, z = at
            c = [(x, y), (x + dx * 10, y + dy * 10)]
            q = GAP + 3
            lo = min(c[0][0], c[1][0]) - q * abs(dy), min(c[0][1], c[1][1]) - q * abs(dx)
            hi = max(c[0][0], c[1][0]) + q * abs(dy), max(c[0][1], c[1][1]) + q * abs(dx)
            m.add(box(*lo, z - 3, *hi, z, METAL_L, True))
            hook = x + dx * 8, y + dy * 8, z + 2
            a, end = (hook, b) if at is a else (a, hook)
        model(f"overhead_{i}", a, end, sag)
        m.ent("misc_model", origin=a, model=f"{REL}overhead_{i}.md3", modelscale=SCALE, _cs=0)
