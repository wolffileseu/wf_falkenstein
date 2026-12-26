"""Find parts of the own models whose surfaces face inwards: the game does not draw them from outside. Usage: insideout.py [model ...]"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

D = Path(__file__).resolve().parents[1] / "src" / "models" / "mapobjects" / "wf_falkenstein"


def surfaces(p):
    b = p.read_bytes()
    ns, = struct.unpack_from("<i", b, 84)
    o, = struct.unpack_from("<i", b, 100)
    for _ in range(ns):
        name = b[o + 4:o + 68].split(b"\0")[0].decode("latin1")
        nv, nt, ot, _, _, ov, oe = struct.unpack_from("<7i", b, o + 80)
        yield name, np.frombuffer(b, "<i2", nv * 4, o + ov).reshape(-1, 4)[:, :3] / 64, np.frombuffer(b, "<i4", nt * 3, o + ot).reshape(-1, 3)
        o += oe


def parts(v, t):
    """Connected pieces, joined where the positions are the same."""
    _, k = np.unique(np.round(v * 64).astype(int), axis=0, return_inverse=True)
    k = k.ravel()
    up = list(range(k.max() + 1))

    def find(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for a, b, c in k[t]:
        up[find(a)] = find(b)
        up[find(b)] = find(c)
    g = defaultdict(list)
    for i, q in enumerate(k[t][:, 0]):
        g[find(q)].append(i)
    return g.values()


bad = 0
for p in [D / f"{a}.md3" for a in sys.argv[1:]] or sorted(D.glob("*.md3")):
    for name, v, t in surfaces(p):
        for g in parts(v, t):
            q = v[t[g]]
            n = np.cross(q[:, 2] - q[:, 0], q[:, 1] - q[:, 0])                # MD3 triangles are clockwise seen from outside
            area = np.linalg.norm(n, axis=1).sum()
            c = (q.min((0, 1)) + q.max((0, 1))) / 2
            size = np.linalg.norm(q.max((0, 1)) - q.min((0, 1)))
            out = ((q.mean(1) - c) * n).sum() / max(area * size, 1e-9)
            if out < -.03 and area > 8:
                bad += 1
                print(f"{p.stem:24} {name:14} {len(g):4} triangles, size {size:5.1f}, {out:+.2f}, around {np.round(c, 1).tolist()}")
print(bad, "parts face inwards")
sys.exit(1 if bad else 0)
