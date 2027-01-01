"""Parts the places where players stand into small cells, each with a visible set of its own. Runs on the lit BSP, right before farcull.py.

farcull.py and entcull.py decide for a whole cluster what is drawn from it. q3map2 makes a room with a window, or a piece of the yard
with all the air above it, one cluster: what can be seen from the window or from high above is then drawn everywhere in it.
A leaf that holds standing places (locations.py) is cut along a grid of CELL units and above the heads of its players. The new leafs
keep the brushes and the area of the old one, and the visible set starts as a copy, so collision, server and picture stay the same.
Usage: cells.py in.bsp out.bsp [size]"""
import struct
import sys
from pathlib import Path

import numpy as np

import occlude
from common import ROOT, SHIFT
import layout as L                          # noqa: E402  (occlude.py knows the way)

SHADERS, PLANES, NODES, LEAFS, LEAFSURF, MODELS, VERTS, INDEX, SURFACES, VIS = 1, 2, 3, 4, 5, 7, 10, 11, 13, 16
CELL, THIN, HEAD = 256, 64, 112                     # size of a cell, thinnest slice, room for a jump above the eyes
NEAR, WIDE = 1100, 512                              # so far from the fence the cells in the valley are small, farther away this size


def cut(src, dst, size=CELL):
    raw = Path(src).read_bytes()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    arr = lambda i, t, w: np.frombuffer(lumps[i], t).reshape(-1, w).copy()
    planes, nodes, leafs, marks = arr(PLANES, "<f4", 4), arr(NODES, "<i4", 9), arr(LEAFS, "<i4", 12), arr(LEAFSURF, "<i4", 1)[:, 0]
    surf, verts = arr(SURFACES, "<i4", 26), arr(VERTS, "<f4", 11)[:, :3]
    if abs(planes[:, 3]).max() > 60000:
        raise SystemExit("cells.py has to run before farcull.py")
    nc, row = struct.unpack_from("<ii", lumps[VIS])
    vis = np.unpackbits(np.frombuffer(lumps[VIS], "u1", nc * row, 8).reshape(nc, row), axis=1, bitorder="little")[:, :nc]
    f = ROOT / "build" / "loc.npz"
    names = [lumps[SHADERS][i:i + 64].split(b"\0")[0].decode() for i in range(0, len(lumps[SHADERS]), 72)]
    flags = [struct.unpack_from("<ii", lumps[SHADERS], i + 64) for i in range(0, len(lumps[SHADERS]), 72)]
    ground = occlude.scene(occlude.occluders(names, flags, surf, verts, arr(INDEX, "<i4", 1)[:, 0], arr(MODELS, "<i4", 10)[0])[0])
    eyes = np.concatenate([np.load(f)["every"] + [0, 0, SHIFT + 40], occlude.outdoors(ground) + [0, 0, 64]])
    home = occlude.leaf_of(eyes, planes, nodes)
    parent = {}                                     # leaf -> (node, side)
    for i, n in enumerate(nodes):
        for k in (1, 2):
            if n[k] < 0:
                parent[-1 - int(n[k])] = (i, k)
    known = {}
    planes, nodes, leafs, marks = list(planes), list(nodes), list(leafs), list(marks)
    origin, cell, before = [], {}, len(leafs)

    def plane(axis, at):
        if (axis, at) not in known:
            known[axis, at] = len(planes)
            n = np.zeros(4, "f4")
            n[axis], n[3] = 1, at
            planes.extend([n, -n])
        return known[axis, at]

    def split(l, lo, hi, p):
        """The leaf l between lo and hi with the eyes p: a node over two halves, or a leaf."""
        at = None
        if len(p):
            top = np.ceil((p[:, 2].max() + HEAD) / 32) * 32
            if hi[2] - top > 128:
                at = 2, top
            else:
                best = THIN - 1
                for a in (0, 1):
                    for v in np.arange(np.ceil((lo[a] + 1) / grid) * grid, hi[a], grid):
                        room = min(v - lo[a], hi[a] - v)
                        if room > best:
                            at, best = (a, v), room
        if at is None:
            old = leafs[l]
            new = old.copy()
            new[2:5], new[5:8] = np.floor(lo), np.ceil(hi)
            if len(p):
                key = (int(old[0]), *np.floor((lo[:2] + hi[:2]) / 2 / grid).astype(int).tolist())
                if key not in cell:
                    cell[key] = nc + len(origin)
                    origin.append(int(old[0]))
                new[0] = cell[key]
            made.append((new, lo, hi))
            return ("leaf", len(made) - 1)
        a, v = at
        mid0, mid1 = lo.copy(), hi.copy()
        mid0[a], mid1[a] = v, v
        up = p[:, a] >= v
        return ("node", a, float(v), lo, hi, split(l, mid0, hi, p[up]), split(l, lo, mid1, p[~up]))

    def write(t):
        if t[0] == "leaf":
            return where[t[1]]
        i = len(nodes)
        nodes.append(None)
        kids = write(t[5]), write(t[6])
        nodes[i] = np.array([plane(t[1], t[2]), *kids, *np.floor(t[3]), *np.ceil(t[4])], "<i4")
        return i

    for l in np.unique(home):
        l = int(l)
        if leafs[l][0] < 0 or l not in parent:
            continue
        made = []
        mid = (leafs[l][2:4] + leafs[l][5:7]) / 2
        half = (leafs[l][5:7] - leafs[l][2:4]) / 2
        gap = np.maximum(0, np.maximum(np.array(L.C[:2]) - mid, mid - np.array(L.C[2:])) - half)
        grid = size if np.hypot(*gap) < NEAR else WIDE
        t = split(l, leafs[l][2:5].astype(float), leafs[l][5:8].astype(float), eyes[home == l])
        own = [int(s) for s in marks[leafs[l][8]:leafs[l][8] + leafs[l][9]]]
        box = {s: (verts[surf[s, 3]:surf[s, 3] + surf[s, 4]].min(0), verts[surf[s, 3]:surf[s, 3] + surf[s, 4]].max(0)) for s in own if surf[s, 4] > 0}
        where = []
        hold = [[s for s in own if s in box and (box[s][0] <= hi + 1).all() and (box[s][1] >= lo - 1).all()] for _, lo, hi in made]
        lost = set(own) - set().union(*hold)        # lies a little outside: goes along with every part
        for (new, _, _), h in zip(made, hold):
            new[8], new[9] = len(marks), len(h) + len(lost)
            marks.extend(h + sorted(lost))
            where.append(-1 - (l if not where else len(leafs)))
            if len(where) == 1:
                leafs[l] = new
            else:
                leafs.append(new)
        if t[0] == "node":
            i, k = parent[l]
            nodes[i][k] = write(t)
    frm = np.concatenate([np.arange(nc), np.array(origin, int)])
    vis = vis[frm][:, frm]
    width = (len(frm) + 63) // 64 * 8
    bits = np.zeros((len(frm), width * 8), "u1")
    bits[:, :len(frm)] = vis
    lumps[VIS] = struct.pack("<ii", len(frm), width) + np.packbits(bits, axis=1, bitorder="little").tobytes()
    lumps[PLANES], lumps[NODES] = np.array(planes, "<f4").tobytes(), np.array(nodes, "<i4").tobytes()
    lumps[LEAFS], lumps[LEAFSURF] = np.array(leafs, "<i4").tobytes(), np.array(marks, "<i4").tobytes()
    head, body, at = [], [], 8 + 17 * 8
    for q in lumps:
        head.append(struct.pack("<ii", at, len(q)))
        q += b"\0" * (-len(q) % 4)
        body.append(q)
        at += len(q)
    Path(dst).write_bytes(raw[:8] + b"".join(head + body))
    print(f"cells: {len(np.unique(home))} leafs with standing places parted into {len(leafs) - before + len(np.unique(home))}, clusters {nc} -> {len(frm)}")
    return home


if __name__ == "__main__":
    cut(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else CELL)
