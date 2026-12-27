"""What the points of a BSP are used for. Usage: bspverts.py file.bsp ..."""
import collections
import struct
import sys

import numpy as np

V = 44                                             # bytes of a point in ET: position, texture, lightmap, normal, colour
for f in sys.argv[1:]:
    d = open(f, "rb").read()
    L = [struct.unpack_from("<2i", d, 8 + 8 * i) for i in range(17)]
    lump = lambda i: d[L[i][0]:L[i][0] + L[i][1]]
    v = np.frombuffer(lump(10), f"V{V}")
    ix, S = np.frombuffer(lump(11), "<i4"), np.frombuffer(lump(13), "<i4").reshape(-1, 26)
    used, T, shaders = np.zeros(len(v), bool), collections.defaultdict(lambda: [0] * 5), collections.Counter()
    names = [lump(1)[72 * i:72 * i + 64].split(b"\0")[0].decode() for i in range(L[1][1] // 72)]
    shared = 0
    for s in S:
        a, n, i0, ni = map(int, s[3:7])
        t = T[int(s[2])]
        for k, x in enumerate((1, n, ni // 3, len(set(v[a:a + n].tolist())), len(np.unique(ix[i0:i0 + ni])))):
            t[k] += x
        shared += int(used[a:a + n].sum())
        used[a:a + n] = True
        shaders[names[s[0]]] += n
    print(f"{f}: {len(v)} points, {used.sum()} in surfaces, {shared} shared")
    for k, t in sorted(T.items()):
        print("   type %d: %d surfaces, %d points, %d triangles, %d different points, %d referenced" % (k, *t))
    print("   " + ", ".join(f"{a.split('/')[-1]} {b}" for a, b in shaders.most_common(12)))
