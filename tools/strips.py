"""Put the triangles of every surface into the order of strips. Usage: strips.py in.bsp out.bsp, or strips.py in.md3 out.md3

W:ET 2.60b finds no compiled vertex arrays on the drivers of today (the list of extensions is too long for it) and sends
every corner by itself (R_DrawStripElements in tr_shade.c). It saves corners only where a triangle continues the one before
in exactly this way:  (a b c) (c b d) (c d e) (e d f) ...  The same triangles in another order, nothing looks different."""
import struct
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np


def cost(idx):
    """Corners sent, strips begun: what the engine does with this list."""
    last, even, sent, begun = idx[:3], False, 3, 1
    for i in range(3, len(idx), 3):
        a, b, c = idx[i:i + 3]
        if (b == last[2] and a == last[0]) if even else (a == last[2] and b == last[1]):
            sent, even = sent + 1, not even
        else:
            sent, begun, even = sent + 3, begun + 1, False
        last = (a, b, c)
    return sent, begun


def strip(idx):
    """The same triangles with the same winding, as few strips as a greedy search finds."""
    n = len(idx) // 3
    tri = [tuple(idx[3 * i:3 * i + 3]) for i in range(n)]
    edge = {}
    for t, (a, b, c) in enumerate(tri):
        for p, q, r in ((a, b, c), (b, c, a), (c, a, b)):
            edge.setdefault((p, q), []).append((t, r))
    used = [False] * n

    def free(p, q, seen):
        return next(((t, r) for t, r in edge.get((p, q), ()) if not used[t] and t not in seen), None)

    def near(t):
        a, b, c = tri[t]
        return sum(free(q, p, (t,)) is not None for p, q in ((a, b), (b, c), (c, a)))

    def walk(t, k):
        a, b, c = tri[t][k:] + tri[t][:k]
        out, seen, even = [(a, b, c)], {t}, False
        while True:
            a, b, c = out[-1]
            p, q = (a, c) if even else (c, b)
            f = free(p, q, seen)
            if f is None:
                return out, seen
            seen.add(f[0])
            out.append((p, q, f[1]))
            even = not even

    out = []
    level = [[], [], [], []]
    for t in range(n - 1, -1, -1):
        level[near(t)].append(t)
    left = n
    while left:
        t = None                                            # a triangle with few free neighbours first, it would stay alone later
        for d in range(4):
            while level[d]:
                q = level[d].pop()
                if used[q]:
                    continue
                e = near(q)
                if e != d:
                    level[e].append(q)
                    if e < d:
                        break
                    continue
                t = q
                break
            if t is not None:
                break
        if t is None:
            continue
        best, seen = max((walk(t, k) for k in range(3)), key=lambda w: len(w[0]))
        out += best
        for q in seen:
            used[q] = True
            for x in range(3):
                a, b = tri[q][x], tri[q][(x + 1) % 3]
                for r, _ in edge.get((b, a), ()):
                    if not used[r]:
                        level[near(r)].append(r)
        left -= len(seen)
    return [v for q in out for v in q]


def job(idx):
    if len(idx) < 6:
        return idx, cost(idx), cost(idx)
    new, old = strip(idx), cost(idx)
    now = cost(new)
    return (new, old, now) if now < old else (idx, old, old)


def same(a, b):
    """Same triangles, same winding."""
    def key(x):
        x = np.asarray(x).reshape(-1, 3)
        k = x.argmin(1)[:, None]
        x = np.take_along_axis(x, (k + [0, 1, 2]) % 3, 1)
        return x[np.lexsort(x.T)]
    return np.array_equal(key(a), key(b))


def bsp(data):
    b = bytearray(data)
    so, sl = struct.unpack_from("<2i", b, 8 + 8 * 13)
    io_, il = struct.unpack_from("<2i", b, 8 + 8 * 11)
    I = np.frombuffer(bytes(b[io_:io_ + il]), "<i4").copy()
    S = [struct.unpack_from("<7i", b, i) for i in range(so, so + sl, 104)]       # shader fog type vert verts index indexes
    spans = sorted({(s[5], s[6]) for s in S if s[6] >= 3 and s[6] % 3 == 0})
    last = 0                                                                     # two surfaces may share a list, but only the whole of it
    good = []
    for a, n in spans:
        if a >= last:
            good.append((a, n))
            last = a + n
        else:
            print("overlapping index list left alone", a, n)
            if good and good[-1][0] + good[-1][1] > a:
                good.pop()
            last = max(last, a + n)
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(job, [I[a:a + n].tolist() for a, n in good], chunksize=64))
    for (a, n), (new, *_), in zip(good, res):
        assert same(I[a:a + n], new)
        I[a:a + n] = new
    b[io_:io_ + il] = I.tobytes()
    return bytes(b), [r[1] for r in res], [r[2] for r in res], sum(n for _, n in good) // 3


def md3(data):
    b, old, now, tris = bytearray(data), [], [], 0
    o = struct.unpack_from("<i", b, 100)[0]
    for _ in range(struct.unpack_from("<i", b, 84)[0]):
        n, t = struct.unpack_from("<2i", b, o + 84)
        end = struct.unpack_from("<i", b, o + 104)[0]
        idx = list(struct.unpack_from(f"<{3 * n}i", b, o + t))
        if n:
            new, c0, c1 = job(idx)
            assert same(idx, new)
            struct.pack_into(f"<{3 * n}i", b, o + t, *new)
            old.append(c0)
            now.append(c1)
            tris += n
        o += end
    return bytes(b), old, now, tris


if __name__ == "__main__":
    src, dst = sys.argv[1:3]
    data = open(src, "rb").read()
    out, old, now, tris = (bsp if data[:4] == b"IBSP" else md3)(data)
    open(dst, "wb").write(out)
    f = lambda c: f"{sum(x[0] for x in c) / tris:.2f} corners and {sum(x[1] for x in c) / tris:.2f} strips"
    print(f"strips: {tris} triangles, {f(old)} per triangle -> {f(now)}")
