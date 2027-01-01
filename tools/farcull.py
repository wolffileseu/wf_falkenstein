"""Draws the models baked into the BSP only where they can be made out. Runs last, after the light. Usage: farcull.py in.bsp out.bsp [groups]

The valley is open, from outside nearly every surface of it is in the visible set. The engine has no distance limit for single surfaces,
but it does walk a tree whose leafs are switched by the visible set of the player's cluster. So the surfaces of the models move
into leafs of their own, in a branch no point ever falls into (its plane lies outside the world: collision, entities and the server
notice nothing). Every such leaf has its own cluster, and the row of each real cluster says whether the group is drawn from there:
if it was visible before, and if it still covers a few pixels through the fog. Works in 2.60b and ET: Legacy alike."""
import re
import struct
import sys
from pathlib import Path

import numpy as np

import fardetail
import occlude


ENTITIES = 0
SHADERS, PLANES, NODES, LEAFS, LEAFSURF, MODELS, VERTS, INDEX, SURFACES, VIS = 1, 2, 3, 4, 5, 7, 10, 11, 13, 16
FOG = 5000                                 # fogparms in shaders.py; the engine lays the square root of the share over the picture
PIXEL = 0.002                              # smallest angle worth drawing, below 2 pixels at 1600 x 900
SEEN = 0.002                               # the same after the fog has taken its share of the contrast
RIDGE = 0.12                               # trees stand out against the sky even in thick fog
SMALL = 512                                # brush faces up to this size take part: trims, rails, pipes, lamps. Walls and floors stay, a gap there would show
GROUPS = 900                               # every group costs a row and a column of the visible set, and a player has 128 MB, see hunktest.py
CALL = 40                                  # a surface costs about as much as this many triangles, whatever its size


def reach(size, fog, ridge=False):
    """Distance from which something of this size is not worth drawing any more, also through a scope (field of view 20: 5.7 times larger)."""
    d = np.arange(200, 14000, 25.0)
    t = np.clip(1 - np.sqrt(d / FOG), 0, 1) if fog else np.ones(len(d))
    ok = size / d >= PIXEL
    if fog:
        ok &= size * np.maximum(t, RIDGE if ridge else 0) / d >= SEEN
    return float(d[ok][-1]) if ok.any() else 200.0


def join(cols, weight, mid, area, want, count=None):
    """Put surfaces together that are seen from nearly the same places. Joining draws each of them wherever one of them was drawn:
    always the pair for which that adds the least. Returns lists of indices. count: what a place counts, by cluster."""
    kinds, first = {}, []
    for i, c in enumerate(cols):
        kinds.setdefault((int(area[i]), *(int(q) for q in mid[i] // 512), c.tobytes()), []).append(i)
    first = list(kinds.values())
    A = np.array([cols[g[0]] for g in first], "f4")
    if count is not None:                                                       # a cluster nobody stands in hardly matters
        A = A[:, count > 0] * np.sqrt(count[count > 0]).astype("f4")
    w = np.array([weight[g].sum() for g in first], "f4")
    p, ar = np.array([mid[g].mean(0) for g in first], "f4"), np.array([area[g[0]] for g in first])
    n, both, size = len(first), A @ A.T, (A * A).sum(1)
    far = np.sqrt(((p[:, None] - p[None]) ** 2).sum(2))
    cost = w[:, None] * (size[None] - both) + w[None] * (size[:, None] - both) + 0.02 * far * np.minimum(w[:, None], w[None])
    cost[ar[:, None] != ar[None]] = np.inf
    np.fill_diagonal(cost, np.inf)
    best = cost.argmin(1)
    low = cost[np.arange(n), best]
    alive = np.ones(n, bool)
    for _ in range(max(0, n - want)):
        i = int(low.argmin())
        if not np.isfinite(low[i]):
            break
        j = int(best[i])
        first[i] += first[j]
        p[i] = (p[i] * w[i] + p[j] * w[j]) / (w[i] + w[j])
        A[i] = np.maximum(A[i], A[j])
        w[i] += w[j]
        size[i] = (A[i] * A[i]).sum()
        alive[j] = False
        c = w[i] * (size - A @ A[i]) + w * (size[i] - A @ A[i]) + 0.02 * np.linalg.norm(p - p[i], axis=1) * np.minimum(w, w[i])
        c[~alive | (ar != ar[i])] = np.inf
        c[i] = np.inf
        cost[i], cost[:, i], cost[j], cost[:, j] = c, c, np.inf, np.inf
        low[j] = np.inf
        redo = np.flatnonzero(alive & ((best == i) | (best == j)) | (np.arange(n) == i))
        best[redo] = cost[redo].argmin(1)
        low[redo] = cost[redo, best[redo]]
        less = alive & (c < low)
        best[less], low[less] = i, c[less]
    return [g for g, a in zip(first, alive) if a]


def cull(src, dst, want=GROUPS):
    raw = Path(src).read_bytes()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    arr = lambda i, kind, w: np.frombuffer(lumps[i], kind).reshape(-1, w).copy()
    names = [lumps[SHADERS][i:i + 64].split(b"\0")[0].decode() for i in range(0, len(lumps[SHADERS]), 72)]
    planes, nodes, leafs, marks = arr(PLANES, "<f4", 4), arr(NODES, "<i4", 9), arr(LEAFS, "<i4", 12), arr(LEAFSURF, "<i4", 1)[:, 0]
    surf, verts, world = arr(SURFACES, "<i4", 26), arr(VERTS, "<f4", 11)[:, :3], arr(MODELS, "<i4", 10)[0]
    if abs(planes[:, 3]).max() > 60000:
        raise SystemExit("farcull has already run on this map")
    nc, row = struct.unpack_from("<ii", lumps[VIS])
    vis = np.unpackbits(np.frombuffer(lumps[VIS], "u1", nc * row, 8).reshape(nc, row), axis=1, bitorder="little")[:, :nc].astype(bool)
    model = np.array([n.startswith("models/") or n.endswith("/wear") for n in names])
    pick = np.zeros(len(surf), bool)
    pick[world[6]:world[6] + world[7]] = True
    pick &= np.isin(surf[:, 2], (1, 3)) & (surf[:, 4] > 0) & (surf[:, 6] > 0)
    model = model[surf[:, 0]]
    flags = [struct.unpack_from("<ii", lumps[SHADERS], i + 64) for i in range(0, len(lumps[SHADERS]), 72)]
    for s in np.flatnonzero(pick & ~model):
        v = verts[surf[s, 3]:surf[s, 3] + surf[s, 4]]
        pick[s] = np.linalg.norm(v.max(0) - v.min(0)) < SMALL and not flags[surf[s, 0]][0] & 0x84      # no sky, nothing invisible

    inside = {}                                                                 # the leafs every surface lies in
    for l, (a, n) in enumerate(leafs[:, 8:10]):
        for s in marks[a:a + n]:
            if pick[s]:
                inside.setdefault(int(s), []).append(l)
    lo, hi = np.full((nc, 3), 1e9), np.full((nc, 3), -1e9)                      # boxes of the clusters
    for l in leafs[leafs[:, 0] >= 0]:
        lo[l[0]], hi[l[0]] = np.minimum(lo[l[0]], l[2:5]), np.maximum(hi[l[0]], l[5:8])

    ids, cols, boxes, area, gaps = [], [], [], [], []
    for s, ls in inside.items():
        areas = {int(leafs[l, 1]) for l in ls}
        if len(areas) > 1 or min(leafs[l, 0] for l in ls) < 0:
            continue                                                            # on the border of two areas: stays where it is
        v = verts[surf[s, 3]:surf[s, 3] + surf[s, 4]]
        a, b = v.min(0), v.max(0)
        size, fog = float(np.linalg.norm(b - a)), surf[s, 1] >= 0                # rooms and the roof lie outside the fog
        gap = np.linalg.norm(np.maximum(0, np.maximum(a - hi, lo - b)), axis=1)
        limit = reach(size, fog, names[surf[s, 0]].endswith(("foliage", "bark", "tree_cards")))
        ids.append(s)
        cols.append(vis[:, sorted({int(leafs[l, 0]) for l in ls})].any(1) & (gap < limit))
        boxes.append((a, b))
        gaps.append(gap.astype("f4"))
        area.append(areas.pop())
    ids, cols, boxes, area = np.array(ids), np.array(cols), np.array(boxes), np.array(area)
    weight = surf[ids, 6] // 3 + CALL
    before = (cols * weight[:, None]).sum()
    cams = [[float(q) for q in o.split()] for e in re.findall(r"\{(.*?)\}", lumps[ENTITIES].decode("latin-1"), re.S)
            if re.search(r"camera|intermission", e) and (o := (re.search(r'"origin" "([^"]*)"', e) or [0, ""])[1])]
    cols = occlude.visible(cols.T, ids, names, flags, planes, nodes, leafs, surf, verts, arr(INDEX, "<i4", 1)[:, 0], world, cams).T
    hidden = 1 - (cols * weight[:, None]).sum() / before
    count = np.zeros(nc)                                                        # places to stand in every cluster; the root evens out large and small ones
    ground = occlude.scene(occlude.occluders(names, flags, surf, verts, arr(INDEX, "<i4", 1)[:, 0], world)[0])
    for c, p in occlude.standing(planes, nodes, leafs, ground, 60000).items():
        count[c] = np.sqrt(len(p))
    full, index = arr(VERTS, "<f4", 11), arr(INDEX, "<i4", 1)[:, 0]
    m = np.flatnonzero(model[ids])
    part, leafy = cols[m], np.array([names[surf[s, 0]].endswith("/foliage") for s in ids[m]])
    rows, vs, ix, src_, new = fardetail.copies(surf, full, index, ids[m], part, np.array([gaps[i] for i in m]), count ** 2, leafy)
    cols[m] = part
    if rows:
        src_ = m[src_]
        ids, cols, boxes, area = np.r_[ids, np.arange(len(surf), len(surf) + len(rows))], np.vstack([cols, new]), np.concatenate([boxes, boxes[src_]]), np.r_[area, area[src_]]
        surf, model = np.vstack([surf, rows]).astype("<i4"), np.r_[model, np.ones(len(rows), bool)]
        weight = surf[ids, 6] // 3 + CALL
        whole = np.vstack([full, *vs]).astype("<f4")
        lumps[SURFACES], lumps[VERTS], lumps[INDEX] = surf.tobytes(), whole.tobytes(), np.concatenate([index, *ix]).astype("<i4").tobytes()
    groups = []
    for kind in (True, False):                                                  # models and brush faces apart
        q = np.flatnonzero(model[ids] == kind)
        if len(q):
            groups += [list(q[g]) for g in join(cols[q], weight[q], boxes[q].mean(1), area[q], want, count)]
    n = len(groups)
    col = np.array([cols[g].any(0) for g in groups]).T

    # the tree: a new first node, the old one moves to the end, then a balanced tree over the groups
    gone = np.zeros(len(surf), bool)
    gone[ids] = True
    new_marks, first = [], 0
    for l in leafs:
        q = marks[l[8]:l[8] + l[9]]
        q = q[~gone[q]]
        l[8], l[9] = first, len(q)
        new_marks.append(q)
        first += len(q)
    far = len(planes)
    planes = np.vstack([planes, np.array([[1, 0, 0, -65536], [-1, 0, 0, 65536]], "<f4")])
    items, extra, more = [], [], list(nodes) + [nodes[0].copy()]
    for i, g in enumerate(groups):
        a, b = np.floor(boxes[g, 0].min(0)).astype(int), np.ceil(boxes[g, 1].max(0)).astype(int)
        extra.append([nc + i, area[g[0]], *a, *b, first, len(g), 0, 0])
        new_marks.append(ids[g])
        first += len(g)
        items.append((a, b, -(len(leafs) + i) - 1))

    def branch(q):
        a, b = np.min([w[0] for w in q], 0), np.max([w[1] for w in q], 0)
        if len(q) == 1:
            return q[0][2], a, b
        axis = int(np.argmax(b - a))
        q = sorted(q, key=lambda w: w[0][axis] + w[1][axis])
        at = len(more)
        more.append(None)
        c0, c1 = branch(q[:len(q) // 2])[0], branch(q[len(q) // 2:])[0]
        more[at] = np.array([far, c0, c1, *a, *b], "<i4")
        return at, a, b

    root, a, b = branch(items)
    more[0] = np.array([far, len(nodes), root, *np.minimum(nodes[0][3:6], a), *np.maximum(nodes[0][6:9], b)], "<i4")
    leafs = np.vstack([leafs, np.array(extra, "<i4")])
    total = nc + n
    width = (total + 63) // 64 * 8
    bits = np.zeros((total, width * 8), "u1")
    bits[:nc, :nc], bits[:nc, nc:total] = vis, col
    bits[np.arange(nc, total), np.arange(nc, total)] = 1
    lumps[VIS] = struct.pack("<ii", total, width) + np.packbits(bits, axis=1, bitorder="little").tobytes()
    lumps[PLANES], lumps[NODES] = planes.astype("<f4").tobytes(), np.array(more, "<i4").tobytes()
    lumps[LEAFS], lumps[LEAFSURF] = leafs.astype("<i4").tobytes(), np.concatenate(new_marks).astype("<i4").tobytes()
    head, body, at = [], b"", 8 + 17 * 8
    for q in lumps:
        head.append((at, len(q)))
        q += b"\0" * (-len(q) % 4)
        body += q
        at += len(q)
    Path(dst).write_bytes(raw[:8] + b"".join(struct.pack("<ii", *h) for h in head) + body)
    ideal, real = (cols * weight[:, None] * count).sum(), sum((cols[g].any(0) * count * weight[g].sum()).sum() for g in groups)
    if len(lumps[MODELS]) // 40 > 256:
        sys.exit(f"{len(lumps[MODELS]) // 40} inline models, the game stops at 256")
    print(f"farcull: {len(ids)} of {int(pick.sum())} surfaces ({int(model[ids].sum())} of models) in {n} groups, hidden behind walls {100 * hidden:.0f} %, visible sets {len(lumps[VIS]) / 1e6:.2f} MB, joining draws {100 * (real / ideal - 1):.1f} % more than single surfaces would")


if __name__ == "__main__":
    cull(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else GROUPS)
