"""Simpler copies of the models that are baked into the BSP, for the distance. The engine only knows such copies for models it loads
itself. farcull.py gives every surface its own list of places it is drawn from, so a tree can be there twice: the full one for the
places near it, the simple one for all others. Never both at once, never none."""
import hashlib
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
import lod                                              # noqa: E402

CACHE = lod.ROOT / "build" / "fardetail"
VERSION = b"1"
BUDGET = 60000                                          # corners for all copies together: W:ET 2.60b has 128 MB for everything
ANGLE = 0.0016                                          # a shape may be wrong by about 1.3 pixels at 1600 x 900
SHARES = (.45, .18)
LEAVES = ((1300, .5), (2400, .25))                      # distance, share of the cards
LEAST = 24                                              # triangles: below that it is not worth a copy


def parts(tri, pos):
    """Number of the connected piece for every triangle."""
    up = np.arange(pos.max() + 1)

    def root(a):
        while up[a] != a:
            up[a] = up[up[a]]
            a = up[a]
        return a
    for a, b, c in pos[tri]:
        up[root(a)] = up[root(b)] = root(c)
    return np.unique([root(a) for a in pos[tri[:, 0]]], return_inverse=True)[1].ravel()


def leaves(v, tri, share):
    """Fewer cards, each of them larger, the tree keeps its outline. v: whole vertices of the BSP, 11 floats."""
    pos = np.unique(v[:, :3].round(1), axis=0, return_inverse=True)[1].ravel()
    part = parts(tri, pos)
    n = part.max() + 1
    mid = np.array([v[np.unique(tri[part == k]), :3].mean(0) for k in range(n)])
    want = max(4, round(n * share))
    if want >= n:
        return None
    keep, d = [int(mid[:, 2].argmax())], np.linalg.norm(mid - mid[mid[:, 2].argmax()], axis=1)
    while len(keep) < want:                              # cards far from each other
        keep.append(int(d.argmax()))
        d = np.minimum(d, np.linalg.norm(mid - mid[keep[-1]], axis=1))
    lo, hi, grow = v[:, :3].min(0), v[:, :3].max(0), min(1.7, .95 * (n / want) ** .5)
    vs, ts, at = [], [], 0
    for k in keep:
        used, t = np.unique(tri[part == k], return_inverse=True)
        q = v[used].copy()
        q[:, :3] = np.clip(mid[k] + (q[:, :3] - mid[k]) * grow, lo, hi)
        vs.append(q)
        ts.append(t.reshape(-1, 3) + at)
        at += len(q)
    return np.vstack(vs), np.vstack(ts)


def make(job):
    """[(distance, vertices, triangles)] from near to far for one surface."""
    v, tri, leaf = job
    low = v[:, :3].min(0)
    key = hashlib.md5(VERSION + repr((ANGLE, SHARES, LEAVES, leaf)).encode() + (v[:, :3] - low).round(1).tobytes() + v[:, 3:5].tobytes() + tri.tobytes()).hexdigest()
    f = CACHE / key
    if f.exists():
        plan = pickle.loads(f.read_bytes())
    else:
        plan = []
        if leaf:
            for d, share in LEAVES:
                r = leaves(np.c_[v[:, :3] - low, np.arange(len(v)), np.zeros((len(v), 7))], tri, share)
                if r:
                    plan.append((d, r[0][:, 3].astype(int), r[0][:, :3].astype("f4"), r[1]))
        else:
            size = float(np.linalg.norm(v[:, :3].max(0) - low))
            pts = np.unique(v[:, :3], axis=0)
            for share in SHARES:
                want = max(4, round(len(tri) * share))
                t = np.array(lod._simplify(tri, v[:, :3].astype(float), v[:, 3:5].astype(float), want))
                if not len(t) or len(t) > .8 * len(tri) or plan and len(t) > .8 * len(plan[-1][3]):
                    continue
                off = max(lod.deviation(pts[k:k + 200].astype(float), v[t, :3].astype(float)) for k in range(0, len(pts), 200))
                used, t = np.unique(t, return_inverse=True)
                plan.append((max(off / ANGLE, 3.5 * size, 250, plan[-1][0] * 1.3 if plan else 0), used, None, t.reshape(-1, 3)))
        CACHE.mkdir(parents=True, exist_ok=True)
        f.write_bytes(pickle.dumps(plan))
    out = []
    for d, used, xyz, t in plan:
        q = v[used].copy()
        if xyz is not None:
            q[:, :3] = xyz + low
        out.append((d, q, t))
    return out


def copies(surf, verts, index, ids, cols, gap, count, leafy):
    """For the surfaces ids (cols and gap by surface and cluster): (rows of surfaces, vertices, indices, number in ids, cols) to append.
    Takes the places the copies are for out of cols."""
    todo = [i for i in range(len(ids)) if surf[ids[i], 6] // 3 >= LEAST and (cols[i] & (gap[i] >= 250)).any()]
    jobs = []
    for i in todo:
        s = surf[ids[i]]
        jobs.append((verts[s[3]:s[3] + s[4]], index[s[5]:s[5] + s[6]].reshape(-1, 3), bool(leafy[i])))
    with ProcessPoolExecutor(6) as ex:
        made = list(ex.map(make, jobs, chunksize=4))
    rows, vs, ix, src, new, nv, ni, was, now = [], [], [], [], [], len(verts), len(index), 0., 0.
    total = max(count.sum(), 1e-9)

    def worth(i, plan):
        """(drawn triangles of an average view, places by copy) for a choice of copies."""
        edge = [p[0] for p in plan] + [1e9]
        use = [cols[i] & (gap[i] >= p[0]) & (gap[i] < edge[k + 1]) for k, p in enumerate(plan)]
        full = surf[ids[i], 6] // 3
        rest = cols[i] & ~np.any(use, 0) if use else cols[i]
        return ((rest * count).sum() * full + sum((u * count).sum() * len(p[2]) for u, p in zip(use, plan))) / total, use

    offers = []                                            # what every copy saves for its corners, the best ones first
    for i, plan in zip(todo, made):
        none = worth(i, [])[0]
        was += none
        now += none
        for k, p in enumerate(plan):
            offers.append(((none - worth(i, [p])[0]) / (len(p[1]) + 20), i, k))
    chosen, room, plans = {}, BUDGET, dict(zip(todo, made))
    for rate, i, k in sorted(offers, key=lambda o: -o[0]):
        plan, have = plans[i], chosen.get(i, [])
        new_ = sorted([*have, k])
        gain = worth(i, [plan[q] for q in have])[0] - worth(i, [plan[q] for q in new_])[0]
        if len(plan[k][1]) <= room and gain > .01 and gain / (len(plan[k][1]) + 20) > rate * .3:
            chosen[i], room, now = new_, room - len(plan[k][1]), now - gain
    for i, ks in chosen.items():
        plan = [plans[i][k] for k in ks]
        for (d, v, t), c in zip(plan, worth(i, plan)[1]):
            if not c.any():
                continue
            r = surf[ids[i]].copy()
            r[3:7] = nv, len(v), ni, t.size
            rows.append(r)
            vs.append(v)
            ix.append(t.ravel().astype("<i4"))
            nv, ni = nv + len(v), ni + t.size
            src.append(i)
            new.append(c)
    for i, c in zip(src, new):
        cols[i] = cols[i] & ~c
    print(f"fardetail: {len(rows)} simple copies of {len(set(src))} surfaces, {sum(map(len, vs))} vertices more, triangles of these models {100 * now / max(was, 1):.0f} % of before")
    return rows, vs, ix, src, new
