"""Soft blending of the terrain layers in the finished BSP.

q3map2 cuts the terrain triangles and gives every point one whole layer. A cut in the middle of a blend then shows up as a hard
edge. Every point gets the share it has in its own triangle instead. Usage: blend.py file.bsp"""
import re
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "generators"))


def blend(path):
    import terrain as T
    raw = bytearray(open(path, "rb").read())
    lump = lambda i: struct.unpack_from("<ii", raw, 8 + 8 * i)
    t = T.Terrain()
    tris = t.two_layers()
    num, _ = t.raster()
    corners = {v for q in tris for v in q}
    rock = (T.ROCK, T.ROCK_Y, T.ROCK_T)
    o, n = lump(1)
    names = [bytes(raw[k:k + 64]).split(b"\0")[0].decode("latin-1") for k in range(o, o + n, 72)]
    so, sn = lump(13)
    vo, _ = lump(10)
    number = {q.rsplit("/", 1)[1]: k for k, q in enumerate(names) if re.search(r"wf_falkenstein/terrain_\d(to\d)?$", q)}
    changed = switched = hard = 0
    for s in range(so, so + sn, 104):
        shader, _, _, first, count = struct.unpack_from("<5i", raw, s)
        m = re.search(r"wf_falkenstein/terrain_(\d)(?:to(\d))?$", names[shader])
        if not m:
            continue
        points = range(vo + 44 * first, vo + 44 * (first + count), 44)
        share = np.zeros((count, T.LAYERS))
        for k, v in enumerate(points):
            x, y = ((c + T.HALF) / T.L.GRID for c in struct.unpack_from("<ff", raw, v))
            if abs(x - round(x)) + abs(y - round(y)) < 0.01 and (round(x), round(y)) in corners:
                share[k, t.layer[round(x), round(y)]] = 1
                continue
            i, j = (min(max(int(8 * c), 0), len(num) - 1) for c in (x, y))
            q = tris[num[i, j]]
            for w, p in zip(T.weights(q, x, y), q):
                share[k, t.layer[p]] += min(max(w, 0), 1)
        low, top = int(m[1]), int(m[2] or m[1])
        ground = share[:, :T.ROCK]
        if low == top or low >= T.ROCK and ground.max() > 0.1:
            # The corner with the other layer was cut away: a shader with both is needed. Many triangles may share the surface, so the
            # partner is the one that loses least; which side the rock is seen from matters less than grass or rock.
            def lost(pair):
                kept = share[:, sorted(set(pair))].sum(1)
                if pair[1] >= T.ROCK:
                    kept = kept + 0.95 * sum(share[:, k] for k in rock if k not in pair)
                return np.maximum(1 - kept, 0).sum()
            pairs = [(min(i, k), max(i, k)) for i in range(T.LAYERS) for k in range(i) if low in (i, k) or top in (i, k)]
            pairs = [q for q in pairs if f"terrain_{q[0]}to{q[1]}" in number]
            best = min(pairs, key=lost)
            if lost((low, top)) - lost(best) < 0.02:
                if low == top:
                    continue
                best = (low, top)
            switched += best != (low, top)
            pair, (low, top) = f"terrain_{best[0]}to{best[1]}", best
            struct.pack_into("<i", raw, s, number[pair])
        for k in set(rock) - {low, top}:                   # rock stays rock, from whatever side it is textured
            if top >= T.ROCK:
                share[:, top] += share[:, k]
        for k, v in enumerate(points):
            both = share[k, low] + share[k, top]
            hard += both < 0.8
            if both < 0.01:
                continue
            new = round(255 * share[k, top] / both)
            changed += new != raw[v + 43]
            raw[v + 43] = new
    open(path, "wb").write(raw)
    print(f"blend: {changed} terrain points softened, {switched} surfaces with another pair, {hard} points still lose more than a fifth")


if __name__ == "__main__":
    blend(sys.argv[1])
