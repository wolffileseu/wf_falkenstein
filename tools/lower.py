"""Moves the finished BSP down by L.SHIFT. All sources, tools and tests keep their own heights.

The game tells the map of every player the height only in steps of 128, cut off towards 0. Ground floor and -1 then fall into
the same step, and players on -1 (one's own dot as well) vanish from the picture of that floor. 128 lower, every floor has a
step of its own. "q3map2 -shift" is no help: it moves models with an origin twice and forgets the bounds of the patches.
Whatever is written for the running game goes through lower_z() / lower_cfg() in common.py. Usage: lower.py file.bsp"""
import re
import struct
import sys

import numpy as np

from common import SHIFT

ENTS, PLANES, NODES, LEAFS, MODELS, BRUSHES, SIDES, VERTS, SURFACES = 0, 2, 3, 4, 7, 8, 9, 10, 13


def lower(path, dz=SHIFT):
    raw = open(path, "rb").read()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    ents = lumps[ENTS].rstrip(b"\0").decode("latin-1")
    if '"lowered"' in ents:
        raise SystemExit("already lowered")
    blocks = re.findall(r"\{[^{}]*\}", ents)
    keys = [dict(re.findall(r'"([^"]*)" "([^"]*)"', b)) for b in blocks]
    # brush models with an origin are stored relative to it: only the origin moves
    own = {int(k["model"][1:]) for k in keys if k.get("model", "").startswith("*") and "origin" in k}

    def arr(i, kind, width):
        return np.frombuffer(lumps[i], kind).reshape(-1, width).copy()

    planes, nodes, leafs = arr(PLANES, "<f4", 4), arr(NODES, "<i4", 9), arr(LEAFS, "<i4", 12)
    models, brushes, sides = arr(MODELS, "<f4", 10), arr(BRUSHES, "<i4", 3), arr(SIDES, "<i4", 2)
    verts, surf = arr(VERTS, "<f4", 11), arr(SURFACES, "<i4", 26)
    index = models.view("<i4")[:, 6:]                                        # first surface, surfaces, first brush, brushes
    old, extra = planes.copy(), {}
    assert not (surf[:, 2] == 5).any(), "foliage is not handled"
    planes[:, 3] += dz * planes[:, 2]
    keep = np.zeros(len(verts), bool)
    other = np.zeros(len(verts), bool)
    fsurf = surf.view("<f4")
    for n, (s0, sn, b0, bn) in enumerate(index):
        for s in surf[s0:s0 + sn]:
            (keep if n in own else other)[s[3]:s[3] + s[4]] = True
        if n not in own:
            models[n, [2, 5]] += dz
            bent = np.arange(s0, s0 + sn)
            fsurf[bent, 14] += dz
            bent = bent[surf[bent, 2] == 2]                                    # patches keep their bounds here
            fsurf[np.ix_(bent, (17, 20))] += dz
            continue
        for first, count, _ in brushes[b0:b0 + bn]:
            for q in sides[first:first + count]:
                pair = int(q[0]) & ~1
                if pair not in extra:
                    extra[pair] = len(planes) + 2 * len(extra)
                q[0] = extra[pair] + (int(q[0]) & 1)
    assert not (keep & other).any(), "vertices shared between models"
    if extra:
        planes = np.vstack([planes] + [old[p:p + 2] for p in extra])
    verts[~keep, 2] += dz
    nodes[:, [5, 8]] += dz
    leafs[:, [4, 7]] += dz

    def moved(b):
        return re.sub(r'"origin" "(\S+) (\S+) (\S+)"', lambda m: f'"origin" "{m[1]} {m[2]} {float(m[3]) + dz:g}"', b)

    blocks = [b if keys[n].get("classname") == "worldspawn" else moved(b) for n, b in enumerate(blocks)]
    # the heights that part the pictures of the command map are given in the heights of the game already
    blocks[0] = blocks[0].replace("{", f'{{\n"lowered" "{dz}"', 1)
    lumps[ENTS] = ("\n".join(blocks) + "\n").encode("latin-1") + b"\0"
    for i, a in ((PLANES, planes), (NODES, nodes), (LEAFS, leafs), (MODELS, models), (SIDES, sides), (VERTS, verts), (SURFACES, surf)):
        lumps[i] = a.tobytes()
    head, body, at = raw[:8], b"", 8 + 8 * 17
    table = b""
    for q in lumps:
        table += struct.pack("<ii", at + len(body), len(q))
        body += q + b"\0" * (-len(q) % 4)
    open(path, "wb").write(head + table + body)
    print(f"lowered by {-dz}: {len(own)} models with an origin, {2 * len(extra)} planes added")


if __name__ == "__main__":
    lower(sys.argv[1])
