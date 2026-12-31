"""Which surfaces can be seen from which cluster at all: rays from every place an eye can be to every surface, against walls and ground.
q3map2 only lets structural brushes block the view; hills, detail walls and everything smaller count as air for it.
A pair counts as hidden only when none of RAYS rays gets through; every eye is moved up to JITTER beyond its cluster as a margin."""
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "generators"))
import layout as L                                      # noqa: E402
from common import ROOT, SHIFT                          # noqa: E402

RAYS, EYES, JITTER = 1500, 800, 40
JOBS = 6
_w = {}


def see_through():
    """Shaders with holes or glass; they hide nothing."""
    out = set()
    for f in (ROOT / "src" / "scripts").glob("*.shader"):
        for name, body in re.findall(r"^([^\s{}/][^\s{}]*)\s*\n\{(.*?)^\}", f.read_text(encoding="utf-8", errors="replace"), re.S | re.M):
            if re.search(r"alphaFunc|surfaceparm\s+(trans|sky|fog|water)|qer_trans", body, re.I):
                out.add(name)
    return out


def scene(tris):
    from embreex import rtcore_scene
    from embreex.mesh_construction import TriangleMesh
    s = rtcore_scene.EmbreeScene()
    TriangleMesh(s, tris.astype("f4"))
    return s


def blocked(s, a, b, short=4.0):
    """For every ray from a to b: does something stand in the way?"""
    d = b - a
    l = np.linalg.norm(d, axis=1)
    l[l < 1] = 1
    return s.run(a.astype("f4"), (d / l[:, None]).astype("f4"), dists=np.maximum(l - short, .5).astype("f4"), query="OCCLUDED") >= 0


def occluders(names, flags, surf, verts, index, world):
    holes, out, used = see_through(), [], set()
    for d in surf[world[6]:world[6] + world[7]]:
        n, (sf, ct) = names[d[0]], flags[d[0]]
        if d[2] in (1, 3) and n.startswith("textures/") and n not in holes and ct & 1 and not ct & 0x20000000 and not sf & 0x84:
            out.append(verts[(d[3] + index[d[5]:d[5] + d[6]]).reshape(-1, 3)])
            used.add(n)
    return np.concatenate(out), used


def leaf_of(p, planes, nodes):
    n = np.zeros(len(p), int)
    while (on := n >= 0).any():
        q = planes[nodes[n[on], 0]]
        n[on] = np.where((q[:, :3] * p[on]).sum(1) >= q[:, 3], nodes[n[on], 1], nodes[n[on], 2])
    return -n - 1


def eyes(rng, box, c, planes, nodes, leafs, s, count=EYES):
    """Places in cluster c: half anywhere in the air below the lid, half at the height of a standing or crouching player."""
    w = np.prod(np.maximum(box[:, 3:] - box[:, :3], 1), axis=1) ** (2 / 3)
    out, got = [], 0
    for _ in range(12):
        b = box[rng.choice(len(box), count * 2, p=w / w.sum())]
        p = b[:, :3] + rng.random((len(b), 3)) * (b[:, 3:] - b[:, :3])
        p = p[leafs[leaf_of(p, planes, nodes), 0] == c]
        out.append(p)
        got += len(p)
        if got >= count:
            break
    p = np.concatenate(out)[:count]
    if not len(p):
        return p
    low = p[::2].copy()
    for h in (8, 16, 32, 64, 128, 256, 512):                                    # down to the ground, as far as the way is free
        q = low - [0, 0, h]
        ok = ~blocked(s, low, q, 0) & (leafs[leaf_of(q, planes, nodes), 0] == c)
        low[ok] = q[ok]
    low[:, 2] += rng.uniform(10, 50, len(low))
    near = np.concatenate([p, low])
    q = near + rng.uniform(-JITTER, JITTER, near.shape) * [1, 1, .4]
    ok = ~blocked(s, near, q, 0) & (leafs[leaf_of(q, planes, nodes), 0] >= 0)
    return np.concatenate([near, q[ok]])


def _start(tris, targets, planes, nodes, leafs, boxes, extra):
    _w.update(s=scene(tris), t=targets, planes=planes, nodes=nodes, leafs=leafs, boxes=boxes, extra=extra)


def _cluster(job):
    c, want = job
    rng = np.random.default_rng(c)
    box = _w["boxes"].get(c)
    if box is None:
        return c, want                                                          # above the lid: as before
    e = eyes(rng, box, c, _w["planes"], _w["nodes"], _w["leafs"], _w["s"])
    if c in _w["extra"]:
        e = np.concatenate([e, np.repeat(np.array(_w["extra"][c]), 40, 0)])
    if len(e) < 20:
        return c, want
    seen, left, step = [], want, 4
    done = 0
    while len(left) and done < RAYS:
        a = e[rng.integers(0, len(e), (len(left), step))]
        b = _w["t"][left[:, None], rng.integers(0, _w["t"].shape[1], (len(left), step))]
        free = ~blocked(_w["s"], a.reshape(-1, 3), b.reshape(-1, 3)).reshape(len(left), step)
        hit = free.any(1)
        seen.append(left[hit])
        left = left[~hit]
        done += step
        step = min(step * 2, 128)
    return c, np.concatenate(seen) if seen else left[:0]


def standing(planes, nodes, leafs, count=16000):
    """Places where players really stand (locations.py), by cluster; the eye anywhere between lying and jumping."""
    f = ROOT / "build" / "loc.npz"
    if not f.exists():
        return {}
    rng = np.random.default_rng(3)
    p = np.load(f)["every"] + [0, 0, SHIFT]
    p = p[rng.integers(0, len(p), count)] + rng.uniform([-20, -20, -10], [20, 20, 62], (count, 3))
    c, out = leafs[leaf_of(p, planes, nodes), 0], {}
    for i in np.flatnonzero(c >= 0):
        out.setdefault(int(c[i]), []).append(p[i])
    return out


def _again(job):
    """One eye after the other against everything its cluster would not draw: finds the narrow views that random pairs miss."""
    c, left, places = job
    t, rng, seen = _w["t"], np.random.default_rng(c), []
    mid, size = t[left].mean(1), np.linalg.norm(np.ptp(t[left], axis=1), axis=1)
    for e in places:
        q = np.flatnonzero(size / np.maximum(np.linalg.norm(mid - e, axis=1), 1) > .005)
        if not len(q):
            continue
        b = t[left[q][:, None], rng.integers(0, t.shape[1], (len(q), 48))].reshape(-1, 3)
        hit = ~blocked(_w["s"], np.broadcast_to(e, b.shape).copy(), b).reshape(len(q), 48).all(1)
        seen.append(left[q[hit]])
        keep = np.ones(len(left), bool)
        keep[q[hit]] = False
        left, mid, size = left[keep], mid[keep], size[keep]
    return c, np.concatenate(seen) if seen else left[:0]


def points(surf, verts, index, ids, count=96):
    """Points spread over every surface, half of them corners."""
    rng = np.random.default_rng(1)
    out = np.empty((len(ids), count, 3))
    for i, s in enumerate(ids):
        d = surf[s]
        t = verts[(d[3] + index[d[5]:d[5] + d[6]]).reshape(-1, 3)]
        w = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) + 1e-6
        k = t[rng.choice(len(t), count, p=w / w.sum())]
        r = rng.random((count, 2))
        r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
        out[i] = k[:, 0] + r[:, :1] * (k[:, 1] - k[:, 0]) + r[:, 1:] * (k[:, 2] - k[:, 0])
        out[i, ::2] = verts[d[3] + rng.integers(0, d[4], (count + 1) // 2)]
    return out


def visible(cols, ids, names, flags, planes, nodes, leafs, surf, verts, index, world, cams, targets=None):
    """cols[cluster, surface] without the pairs that no ray connects. Things that are no surfaces bring their own points in targets."""
    tris, _ = occluders(names, flags, surf, verts, index, world)
    lid = L.FLY_TOP + SHIFT
    boxes = {}
    for l in leafs[(leafs[:, 0] >= 0) & (leafs[:, 4] < lid)]:
        boxes.setdefault(int(l[0]), []).append([*l[2:5], l[5], l[6], min(l[7], lid)])
    boxes = {c: np.array(b, float) for c, b in boxes.items()}
    extra = {}
    for p in cams:
        extra.setdefault(int(leafs[leaf_of(np.array([p], float), planes, nodes)[0], 0]), []).append(p)
    out = np.zeros_like(cols)
    jobs = [(c, np.flatnonzero(cols[c])) for c in range(len(cols)) if cols[c].any()]
    with ProcessPoolExecutor(JOBS, initializer=_start, initargs=(tris, points(surf, verts, index, ids) if targets is None else targets, planes, nodes, leafs, boxes, extra)) as ex:
        for c, s in ex.map(_cluster, jobs, chunksize=8):
            out[c, s] = True
        real = standing(planes, nodes, leafs)
        jobs = [(c, np.flatnonzero(cols[c] & ~out[c]), p) for c, p in real.items() if (cols[c] & ~out[c]).any()]
        for c, s in ex.map(_again, sorted(jobs, key=lambda j: -len(j[1]) * len(j[2])), chunksize=1):
            out[c, s] = True
    return out
