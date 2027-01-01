"""What the game draws without the player seeing any of it, all over the map: waste.py map.bsp [places] [seed]
At every place (locations.py, spread evenly) in four directions: the surfaces the engine would draw against those that a ray from the
eye reaches. Prints the share by area, by kind and by reason."""
import struct
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

import occlude
from common import ROOT, SHIFT

CALL = 40
_g = {}


def load(f):
    B = open(f, "rb").read()
    L = [struct.unpack_from("<2i", B, 8 + 8 * i) for i in range(17)]
    A = lambda i, k, w: np.frombuffer(B, k, L[i][1] // 4, L[i][0]).reshape(-1, w)
    names = [B[L[1][0] + 72 * i:][:64].split(b"\0")[0].decode() for i in range(L[1][1] // 72)]
    flags = [struct.unpack_from("<2i", B, L[1][0] + 72 * i + 64) for i in range(L[1][1] // 72)]
    P, N, Lf, M, mod, V, I, S = (A(2, "<f4", 4), A(3, "<i4", 9), A(4, "<i4", 12), A(5, "<i4", 1)[:, 0], A(7, "<i4", 10), A(10, "<f4", 11)[:, :3],
                                 A(11, "<i4", 1)[:, 0], A(13, "<i4", 26))
    nc, rb = struct.unpack_from("<2i", B, L[16][0])
    vis = np.unpackbits(np.frombuffer(B, "u1", nc * rb, L[16][0] + 8).reshape(nc, rb), axis=1, bitorder="little")[:, :nc].astype(bool)
    return names, flags, P, N, Lf, M, mod, V, I, S, vis


def start(f):
    names, flags, P, N, Lf, M, mod, V, I, S, vis = load(f)
    w = mod[0]
    tri = lambda s: V[(S[s, 3] + I[S[s, 5]:S[s, 5] + S[s, 6]]).reshape(-1, 3)]
    holes = occlude.see_through()
    walls, _ = occlude.occluders(names, flags, S, V, I, w)
    solid = [tri(s) for s in range(w[6], w[6] + w[7]) if S[s, 2] in (1, 3) and names[S[s, 0]] not in holes and not flags[S[s, 0]][0] & 0x84 and "foliage" not in names[S[s, 0]]]
    tree, st = [], [0]
    while st:
        n = st.pop()
        if n < 0:
            tree.append(-1 - n)
        else:
            st += N[n, 1:3].tolist()
    ids = np.array([s for s in range(w[6], w[6] + w[7]) if S[s, 2] in (1, 3) and S[s, 6] > 0 and not flags[S[s, 0]][0] & 0x84])
    at = np.full(len(S), -1)
    at[ids] = np.arange(len(ids))
    pair = [(l, at[s]) for l in tree if Lf[l, 0] >= 0 for s in M[Lf[l, 8]:Lf[l, 8] + Lf[l, 9]] if at[s] >= 0]
    box = np.array([(V[S[s, 3]:S[s, 3] + S[s, 4]].min(0), V[S[s, 3]:S[s, 3] + S[s, 4]].max(0)) for s in ids])
    far = {int(l) for l in np.flatnonzero(Lf[:, 0] >= Lf[:, 0].max() - 900 * 2)}
    _g.update(P=P, N=N, Lf=Lf, vis=vis, pl=np.array([p[0] for p in pair]), ps=np.array([p[1] for p in pair]), box=box, t=occlude.points(S, V, I, ids, 96),
              walls=occlude.scene(walls), solid=occlude.scene(np.concatenate(solid)), n=len(ids))
    return [names[S[s, 0]].split("/")[-1] for s in ids], S[ids, 6] // 3


def place(job):
    e, yaws = job
    g = _g
    me = g["Lf"][occlude.leaf_of(e[None], g["P"], g["N"])[0]]
    if me[0] < 0:
        return None
    ok = g["vis"][me[0]][g["Lf"][g["pl"], 0]] & (g["Lf"][g["pl"], 1] == me[1])
    d = np.zeros(g["n"], bool)
    d[g["ps"][ok]] = True
    q = np.flatnonzero(d)
    b = g["t"][q].reshape(-1, 3)
    a = np.broadcast_to(e, b.shape).copy()
    seen = (~occlude.blocked(g["solid"], a, b, 6)).reshape(len(q), -1).any(1)
    wall = (~occlude.blocked(g["walls"], a, b, 6)).reshape(len(q), -1).any(1)
    c = np.stack([g["box"][q][:, [i >> 2 & 1, i >> 1 & 1, i & 1], [0, 1, 2]] for i in range(8)], 1) - e
    out = []
    for y in yaws:
        f, r = np.array([np.cos(y), np.sin(y), 0]), np.array([np.sin(y), -np.cos(y), 0])
        x, s, u = c @ f, c @ r, c[..., 2]
        cull = (x < 4).all(1) | (s > x).all(1) | (-s > x).all(1) | (u > x * .5625).all(1) | (-u > x * .5625).all(1)
        out.append((q[~cull], seen[~cull], wall[~cull]))
    return out


if __name__ == "__main__":
    f, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 240
    names, tris = start(f)
    z = np.load(ROOT / "build" / "loc.npz")
    P, lab = z["every"] + [0, 0, SHIFT], z["label"].astype(object)
    names_, flags, _, _, _, _, mod, V, I, S, _ = load(f)
    G = occlude.outdoors(occlude.scene(occlude.occluders(names_, flags, S, V, I, mod[0])[0])) + [0, 0, 24]
    inner = len(P)
    P, lab = np.concatenate([P, G]), np.concatenate([lab, np.where(np.hypot(*np.maximum(0, np.abs(G[:, :2] - [-192, 448]) - 1600).T) < 1100, "Valley near the fence", "Valley far away")])
    Q, k = P * [1, 1, 3], []
    for a, b, m in ((0, inner, n * 2 // 3), (inner, len(P), n // 3)):           # two thirds in and around the building
        d, i = np.full(b - a, 1e9), a
        for _ in range(m):
            k.append(i)
            d = np.minimum(d, np.linalg.norm(Q[a:b] - Q[i], axis=1))
            i = a + int(d.argmax())
    yaws = np.radians([20, 110, 200, 290])
    with ProcessPoolExecutor(5, initializer=start, initargs=(f,)) as ex:
        R = list(ex.map(place, [(P[i] + [0, 0, 32], yaws) for i in k], chunksize=4))
    cost = tris + CALL
    area, kind, tot, where = defaultdict(lambda: np.zeros(5)), defaultdict(lambda: np.zeros(3)), np.zeros(5), defaultdict(float)
    for i, r in zip(k, R):
        for q, s, w in r or ():
            v = np.array([len(q), tris[q].sum(), (~s).sum(), tris[q[~s]].sum(), tris[q[~w]].sum()])
            tot += v
            area[str(lab[i])] += v
            for j, a, b in zip(q, s, w):
                kind[names[j]] += [tris[j], 0 if a else tris[j], 0 if a else 1]
    m = 4 * sum(r is not None for r in R)
    print(f"{f}: {m} views, drawn {tot[0] / m:.0f} surfaces {tot[1] / m:.0f} triangles; not to be seen {tot[2] / tot[0]:.0%} of the surfaces, {tot[3] / tot[1]:.0%} of the triangles (behind walls alone {tot[4] / tot[1]:.0%})")
    print("  area                     surfaces triangles  unseen s / t")
    c = defaultdict(int)
    for i, r in zip(k, R):
        c[str(lab[i])] += 4 * (r is not None)
    for a, v in sorted(area.items(), key=lambda t: -t[1][3] / max(c[t[0]], 1))[:22]:
        print(f"  {a:24} {v[0] / c[a]:8.0f} {v[1] / c[a]:9.0f}   {v[2] / v[0]:4.0%} {v[3] / v[1]:4.0%}")
    print("  drawn for nothing, triangles per view:", ", ".join(f"{a} {v[1] / m:.0f} ({v[1] / v[0]:.0%})" for a, v in sorted(kind.items(), key=lambda t: -t[1][1])[:24]))
    print("  drawn for nothing, surfaces per view:", ", ".join(f"{a} {v[2] / m:.1f}" for a, v in sorted(kind.items(), key=lambda t: -t[1][2])[:20]))
