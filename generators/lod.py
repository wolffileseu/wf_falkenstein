"""Simpler copies of a model for the distance. The engine looks for <name>_1.md3 and <name>_2.md3 beside <name>.md3
and takes them by itself when the model gets small on the screen, in 2.60b as well as in ET: Legacy.

Half edge collapse with quadrics: a corner always moves onto an existing one, so texture coordinates and normals stay valid."""
import hashlib
import heapq
import struct

import numpy as np

from mapfmt import ROOT

CACHE = ROOT / "build" / "lod"
VERSION = b"4"
SLIP = 0.3                                # weight of a slipping texture against a changed shape


def _simplify(tri, xyz, uv, want):
    """tri: corners as indices of md3 vertices. Returns the remaining triangles."""
    key, pos = np.unique(xyz, axis=0, return_inverse=True)
    pos, P = pos.ravel(), key.astype(float)
    Q = np.zeros((len(P), 4, 4))
    tris = {i: list(map(int, t)) for i, t in enumerate(tri)}
    at, edges = [set() for _ in P], {}
    for i, t in list(tris.items()):
        a, b, c = pos[t]
        if len({a, b, c}) < 3:
            del tris[i]
            continue
        n = np.cross(P[b] - P[a], P[c] - P[a])
        area = np.linalg.norm(n)
        if area:
            n /= area
            p = np.append(n, -n @ P[a])
            for v in (a, b, c):
                Q[v] += np.outer(p, p) * area
        for v in (a, b, c):
            at[v].add(i)
        for u, v in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(u, v), max(u, v)), []).append((i, n))
    for (u, v), f in edges.items():                          # open borders keep their line
        if len(f) == 1:
            e = P[v] - P[u]
            n = np.cross(e, f[0][1])
            if np.linalg.norm(n):
                n /= np.linalg.norm(n)
                p = np.append(n, -n @ P[u])
                Q[u] += np.outer(p, p) * (e @ e) * 4
                Q[v] += np.outer(p, p) * (e @ e) * 4
    stamp, heap = [0] * len(P), []

    def push(u, v):
        for a, b in ((u, v), (v, u)):
            h = np.append(P[b], 1)
            d = P[a] - P[b]
            heapq.heappush(heap, (float(h @ (Q[a] + Q[b]) @ h) + 1e-3 * float(d @ d), int(a), int(b), stamp[a], stamp[b], False))

    def collapse(a, b):
        """(new triangles, triangles that vanish, how far the picture slips: area x distance squared) or None."""
        both = at[a] & at[b]
        if not both:
            return None
        swap = {}
        for i in both:                                       # same patch of the texture: corner of a -> corner of b
            t = tris[i]
            swap[next(q for q in t if pos[q] == a)] = next(q for q in t if pos[q] == b)
        move, slip = {}, 0.0
        for i in at[a] - both:
            t = tris[i]
            q = next(q for q in t if pos[q] == a)
            r = swap.get(q)
            if r is None:
                r = min(swap.values(), key=lambda w: float(np.sum((uv[w] - uv[q]) ** 2)))
            new = [r if x == q else x for x in t]
            A, B, C = (P[pos[x]] for x in t)
            o, m = np.cross(B - A, C - A), np.cross(*(P[pos[x]] - P[pos[new[0]]] for x in new[1:]))
            if o @ m < 0.1 * np.linalg.norm(o) * np.linalg.norm(m):
                return None
            # where the old triangle, carried on to the new corner, would have the picture
            e1, e2, w = B - A, C - A, P[b] - A
            g = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
            u1, u2 = uv[t[1]] - uv[t[0]], uv[t[2]] - uv[t[0]]
            flat, area = abs(u1[0] * u2[1] - u1[1] * u2[0]), np.linalg.norm(o)
            if abs(np.linalg.det(g)) > 1e-6 and flat > 1e-9:
                k = np.linalg.solve(g, (e1 @ w, e2 @ w))
                off = uv[t[0]] + k[0] * u1 + k[1] * u2 - uv[r]
                slip += np.linalg.norm(m) * float(off @ off) * area / flat
            move[i] = new
        return move, both, slip

    for u, v in edges:
        push(u, v)
    while len(tris) > want and heap:
        cost, a, b, sa, sb, full = heapq.heappop(heap)
        if stamp[a] != sa or stamp[b] != sb or not at[a]:
            continue
        c = collapse(a, b)
        if c is None:
            continue
        move, both, slip = c
        if not full and slip > 1e-6:                         # back into the queue with its real price
            heapq.heappush(heap, (cost + SLIP * slip, a, b, sa, sb, True))
            continue
        for i in both:
            for q in tris.pop(i):
                at[pos[q]].discard(i)
        for i, new in move.items():
            tris[i] = new
            at[b].add(i)
        at[a] = set()
        Q[b] += Q[a]
        stamp[a] += 1
        stamp[b] += 1
        for v in {int(pos[q]) for i in at[b] for q in tris[i]} - {b}:
            push(b, v)
    return list(tris.values())


def deviation(p, tri):
    """Largest distance of the points from the triangles (n x 3 x 3)."""
    a, ab, ac = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    det = np.maximum(d00 * d11 - d01 * d01, 1e-9)
    ap = p[:, None] - a[None]
    d20, d21 = (ap * ab).sum(2), (ap * ac).sum(2)
    v, w = (d11 * d20 - d01 * d21) / det, (d00 * d21 - d01 * d20) / det
    best = np.where((v >= 0) & (w >= 0) & (v + w <= 1), np.linalg.norm(ap - v[..., None] * ab - w[..., None] * ac, axis=2), 1e9)
    for o, e in ((a, ab), (a, ac), (tri[:, 1], tri[:, 2] - tri[:, 1])):
        q = p[:, None] - o[None]
        t = np.clip((q * e).sum(2) / np.maximum((e * e).sum(1), 1e-9), 0, 1)
        best = np.minimum(best, np.linalg.norm(q - t[..., None] * e, axis=2))
    return float(best.min(1).max())


def mesh(data):
    """(points, triangles) of all surfaces of an md3."""
    o, pts, tri, n = struct.unpack_from("<i", data, 100)[0], [], [], 0
    for _ in range(struct.unpack_from("<i", data, 84)[0]):
        nv, nt, ot = struct.unpack_from("<3i", data, o + 80)
        ox, end = struct.unpack_from("<2i", data, o + 100)
        pts.append(np.frombuffer(data, "<i2", nv * 4, o + ox).reshape(-1, 4)[:, :3] / 64)
        tri.append(np.frombuffer(data, "<i4", nt * 3, o + ot).reshape(-1, 3) + n)
        n, o = n + nv, o + end
    return np.vstack(pts), np.vstack(tri)


def off(data, less):
    """How far the simpler model is away from the full one, in units. Also finds parts that are missing altogether."""
    p, (q, u) = np.unique(mesh(data)[0], axis=0), mesh(less)
    return max(deviation(p[k:k + 400], q[u]) for k in range(0, len(p), 400))


def simpler(data, share):
    """Copy of an md3 (one frame) with about this share of its triangles."""
    d = bytes(data)
    c = CACHE / f"{hashlib.md5(VERSION + str(share).encode() + d).hexdigest()}.md3"
    if c.exists():
        return c.read_bytes()
    head = list(struct.unpack_from("<4si64s9i", d, 0))
    assert head[4] == 1, "only models without animation"
    o, body, n_surf = head[10], b"", 0
    for _ in range(head[6]):
        s = list(struct.unpack_from("<4s64s10i", d, o))
        _, _, _, nf, nsh, nv, nt, otri, osh, ost, oxyz, oend = s
        tri = np.frombuffer(d, "<i4", nt * 3, o + otri).reshape(-1, 3)
        raw = np.frombuffer(d, "<i2", nv * 4, o + oxyz).reshape(-1, 4)
        uv = np.frombuffer(d, "<f4", nv * 2, o + ost).reshape(-1, 2)
        left = _simplify(tri, raw[:, :3], uv, max(4, round(nt * share)))
        if left:
            used, idx = np.unique(np.array(left), return_inverse=True)
            sh, t = d[o + osh:o + osh + 68 * nsh], idx.reshape(-1, 3).astype("<i4").tobytes()
            st, xyz = uv[used].tobytes(), raw[used].tobytes()
            a = 108 + len(t)
            body += struct.pack("<4s64s10i", s[0], s[1], s[2], nf, nsh, len(used), len(left), 108, a, a + len(sh), a + len(sh) + len(st), a + len(sh) + len(st) + len(xyz)) + t + sh + st + xyz
            n_surf += 1
        o += oend
    first = d[108:108 + 56 * head[4]] if head[8] == 108 else d[head[8]:head[8] + 56 * head[4]]
    head[5], head[6], head[8], head[9], head[10] = 0, n_surf, 108, 108 + len(first), 108 + len(first)
    head[11] = head[10] + len(body)
    out = struct.pack("<4si64s9i", *head) + first + body
    CACHE.mkdir(parents=True, exist_ok=True)
    c.write_bytes(out)
    return out
