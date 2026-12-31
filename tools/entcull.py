"""Draws the client side misc_gamemodels only where they can be made out. Runs after farcull.py. Usage: entcull.py in.bsp out.bsp [clusters]

The client game draws such a model when the point of its origin lies in the visible set of the eye (trap_R_inPVS) and its radius in
the picture. From the yard the visible set goes through every window and door deep into the building, walls inside are no help. So the
origin of every model gets a leaf of its own, a cube of one unit cut out of the leaf it lies in, with the brushes of that leaf and a
cluster of its own. The column of that cluster says from where the model is drawn: rays from every place an eye can be to the model.
An eye inside the cube still sees what it saw before. Collision and the server notice nothing. Works in every mod."""
import math
import re
import struct
import sys
from pathlib import Path

import numpy as np

import occlude
from farcull import CALL, ENTITIES, INDEX, LEAFS, LEAFSURF, MODELS, NODES, PLANES, SHADERS, SURFACES, VERTS, VIS, join, reach

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
import layout as L                                      # noqa: E402
from common import ROOT                                 # noqa: E402

CLUSTERS = 500                              # they cost memory, see hunktest.py
COUNT = 160                                 # points on every model
HALF = 0.5


def md3_tris(path):
    d, out = path.read_bytes(), []
    n, at = struct.unpack_from("<i", d, 84)[0], struct.unpack_from("<i", d, 100)[0]
    for _ in range(n):
        nv, nt, ot = struct.unpack_from("<3i", d, at + 80)
        ov, end = struct.unpack_from("<2i", d, at + 100)
        v = np.frombuffer(d, "<i2", nv * 4, at + ov).reshape(-1, 4)[:, :3] / 64
        out.append(v[np.frombuffer(d, "<i4", nt * 3, at + ot).reshape(-1, 3)])
        at += end
    return np.concatenate(out)


def turn(k):
    p, y, r = (float(q) for q in k["angles"].split()) if "angles" in k else (0, float(k.get("angle", 0)), 0)
    (sp, cp), (sy, cy), (sr, cr) = ((math.sin(math.radians(a)), math.cos(math.radians(a))) for a in (p, y, r))
    f = [cp * cy, cp * sy, -sp]                                                 # AngleVectors, the left side instead of the right
    left = [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, sr * cp]
    up = [cr * sp * cy + sr * sy, cr * sp * sy - sr * cy, cr * cp]
    return np.array([f, left, up])


def spread(t, rng):
    """Points all over the triangles of a model, half of them corners."""
    w = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) + 1e-6
    k, r = t[rng.choice(len(t), COUNT, p=w / w.sum())], rng.random((COUNT, 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    p = k[:, 0] + r[:, :1] * (k[:, 1] - k[:, 0]) + r[:, 1:] * (k[:, 2] - k[:, 0])
    p[::2] = t.reshape(-1, 3)[rng.integers(0, len(t) * 3, (COUNT + 1) // 2)]
    return p


def cull(src, dst, want=CLUSTERS):
    raw = Path(src).read_bytes()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    arr = lambda i, kind, w: np.frombuffer(lumps[i], kind).reshape(-1, w).copy()
    names = [lumps[SHADERS][i:i + 64].split(b"\0")[0].decode() for i in range(0, len(lumps[SHADERS]), 72)]
    flags = [struct.unpack_from("<ii", lumps[SHADERS], i + 64) for i in range(0, len(lumps[SHADERS]), 72)]
    planes, nodes, leafs = arr(PLANES, "<f4", 4), arr(NODES, "<i4", 9), arr(LEAFS, "<i4", 12)
    nc, row = struct.unpack_from("<ii", lumps[VIS])
    vis = np.unpackbits(np.frombuffer(lumps[VIS], "u1", nc * row, 8).reshape(nc, row), axis=1, bitorder="little")[:, :nc].astype(bool)
    text = lumps[ENTITIES].decode("latin-1")
    ents = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', b)) for b in re.findall(r"\{(.*?)\}", text, re.S)]
    # the bounds of the clusters, for the distance
    lo, hi = np.full((nc, 3), 1e9), np.full((nc, 3), -1e9)
    for l in leafs[leafs[:, 0] >= 0]:
        lo[l[0]], hi[l[0]] = np.minimum(lo[l[0]], l[2:5]), np.maximum(hi[l[0]], l[5:8])
    rng, shapes = np.random.default_rng(1), {}
    org, pts, cols, area, weight, left = [], [], [], [], [], 0
    for k in ents:
        if k.get("classname") != "misc_gamemodel" or any(q in k for q in ("targetname", "scriptname", "spawnflags")):
            continue                                                            # the others are entities of the server
        f = ROOT / "src" / k["model"]
        if not f.exists():
            left += 1                                                           # a model of the game itself: stays as it is
            continue
        if f not in shapes:
            shapes[f] = md3_tris(f)
        o = np.array([float(q) for q in k["origin"].split()])
        scale = np.array([float(q) for q in k["modelscale_vec"].split()]) if "modelscale_vec" in k else float(k.get("modelscale", 1))
        t = (shapes[f] * scale) @ turn(k) + o
        p = spread(t, rng)
        home = leafs[occlude.leaf_of(o[None], planes, nodes)[0]]
        near = np.unique(leafs[occlude.leaf_of(p, planes, nodes), 0])           # an origin inside a wall: the game never drew it
        a, b = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        gap = np.linalg.norm(np.maximum(0, np.maximum(a - hi, lo - b)), axis=1)
        inside = L.BX <= o[0] <= L.BX + L.BW and L.BY <= o[1] <= L.BY + L.BL       # no fog for what stands in the building
        limit = reach(float(np.linalg.norm(b - a)), not inside)
        org.append(o)
        pts.append(p)
        area.append(home[1])
        weight.append(len(t) + CALL)
        cols.append(vis[:, np.unique(np.r_[home[0], near][np.r_[home[0], near] >= 0])].any(1) & (gap < limit))
    org, cols, weight = np.array(org), np.array(cols), np.array(weight)
    was = np.array([vis[:, leafs[l, 0]] & (leafs[l, 0] >= 0) for l in occlude.leaf_of(org, planes, nodes)])
    cams = [[float(q) for q in k["origin"].split()] for k in ents if re.search("camera|intermission", k.get("classname", "")) and "origin" in k]
    cols = occlude.visible(cols.T, None, names, flags, planes, nodes, leafs, arr(SURFACES, "<i4", 26), arr(VERTS, "<f4", 11)[:, :3],
                           arr(INDEX, "<i4", 1)[:, 0], arr(MODELS, "<i4", 10)[0], cams, np.array(pts)).T
    groups = join(cols, weight, org, np.zeros(len(org), int), want)
    n = len(groups)

    # cut the cubes out of the tree, one after the other
    planes, nodes, leafs, col, rows = list(planes), list(nodes), list(leafs), np.zeros((nc, n), bool), np.zeros((n, nc), bool)
    cube = {}                                                                   # new leaf -> its cluster
    for i, g in enumerate(groups):
        for m in g:
            o, at, side = org[m], 0, None
            while at >= 0:
                q = planes[nodes[at][0]]
                side = 1 if (q[:3] * o).sum() >= q[3] else 2
                parent, at = at, int(nodes[at][side])
            l = -at - 1
            if l in cube:                                                       # two models in one place share the cube
                col[:, cube[l]] |= cols[m]
                continue
            old, a, b = leafs[l], np.floor(o - HALF).astype(int), np.ceil(o + HALF).astype(int)
            col[:, i] |= cols[m]
            if old[0] >= 0:
                rows[i] |= vis[old[0]]
            first = len(nodes)
            for axis in range(3):
                for sign, edge in ((1, o[axis] - HALF), (-1, -(o[axis] + HALF))):
                    v = [0.0] * 3
                    v[axis] = float(sign)
                    planes += [np.array([*v, edge], "f4"), np.array([*(-q for q in v), -edge], "f4")]     # planes come in pairs
                    nodes.append(np.array([len(planes) - 2, len(nodes) + 1, at, *old[2:8]], "<i4"))
            leafs.append(np.array([nc + i, old[1], *a, *b, 0, 0, old[10], old[11]], "<i4"))
            nodes[-1][1] = -len(leafs)
            nodes[parent][side] = first
            cube[len(leafs) - 1] = i
    total = nc + n
    width = (total + 63) // 64 * 8
    bits = np.zeros((total, width * 8), "u1")
    bits[:nc, :nc], bits[:nc, nc:total], bits[nc:total, :nc] = vis, col, rows
    bits[nc:total, nc:total] = (rows.astype("f4") @ col.astype("f4")) > 0
    bits[np.arange(nc, total), np.arange(nc, total)] = 1
    lumps[VIS] = struct.pack("<ii", total, width) + np.packbits(bits, axis=1, bitorder="little").tobytes()
    lumps[PLANES], lumps[NODES] = np.array(planes, "<f4").tobytes(), np.array(nodes, "<i4").tobytes()
    lumps[LEAFS] = np.array(leafs, "<i4").tobytes()
    head, body, at = [], b"", 8 + 17 * 8
    for q in lumps:
        head.append((at, len(q)))
        q += b"\0" * (-len(q) % 4)
        body += q
        at += len(q)
    Path(dst).write_bytes(raw[:8] + b"".join(struct.pack("<ii", *h) for h in head) + body)
    w = weight[:, None]
    real = sum((col[:, i] * weight[g].sum()).sum() for i, g in enumerate(groups))
    print(f"entcull: {len(org)} models in {n} clusters, {left} left alone, drawn {100 * real / (was * w).sum():.0f} % of before (single {100 * (cols * w).sum() / (was * w).sum():.0f} %), visible sets {len(lumps[VIS]) / 1e6:.2f} MB")


if __name__ == "__main__":
    cull(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else CLUSTERS)
