"""Cuts surfaces that are too big for the original engine (see md3limits.py) into several ones. The picture stays the same.
Usage: md3split.py file.md3 ..."""
import struct
import sys
from pathlib import Path

VERTS, TRIS = 1000, 2000


def split(d):
    head = bytearray(d[:struct.unpack_from("<i", d, 100)[0]])
    n, o = struct.unpack_from("<i", d, 84)[0], len(head)
    out = []
    for _ in range(n):
        magic, name, flags, frames, shaders, nv, nt, o_tri, o_sh, o_st, o_xyz, end = struct.unpack_from("<4s64s10i", d, o)
        if nv <= VERTS and nt <= TRIS:
            out.append(d[o:o + end])
            o += end
            continue
        tris = [struct.unpack_from("<3i", d, o + o_tri + 12 * i) for i in range(nt)]
        st = [d[o + o_st + 8 * i:o + o_st + 8 * i + 8] for i in range(nv)]
        xyz = [[d[o + o_xyz + 8 * (f * nv + i):o + o_xyz + 8 * (f * nv + i) + 8] for f in range(frames)] for i in range(nv)]
        sh = d[o + o_sh:o + o_sh + 68 * shaders]
        parts, index, verts, tri = [], {}, [], []
        for t in tris:
            keys = [(st[i], *xyz[i]) for i in t]
            if len(verts) + sum(k not in index for k in set(keys)) > VERTS or len(tri) >= TRIS:
                parts.append((verts, tri))
                index, verts, tri = {}, [], []
            ids = []
            for k in keys:
                if k not in index:
                    index[k] = len(verts)
                    verts.append(k)
                ids.append(index[k])
            tri.append(ids)
        parts.append((verts, tri))
        for k, (v, t) in enumerate(parts):
            a = 108
            b = a + 12 * len(t)
            c = b + len(sh)
            e = c + 8 * len(v)
            z = e + 8 * len(v) * frames
            nm = name.rstrip(b"\0")[:60] + (b"_%d" % k if k else b"")
            out.append(struct.pack("<4s64s10i", magic, nm, flags, frames, shaders, len(v), len(t), a, b, c, e, z) + b"".join(struct.pack("<3i", *i) for i in t) + sh + b"".join(q[0] for q in v) + b"".join(q[1 + f] for f in range(frames) for q in v))
        o += end
    struct.pack_into("<i", head, 84, len(out))
    struct.pack_into("<i", head, 104, len(head) + sum(map(len, out)))
    return bytes(head) + b"".join(out)


if __name__ == "__main__":
    for p in map(Path, sys.argv[1:]):
        d = p.read_bytes()
        q = split(d)
        p.write_bytes(q)
        print(p.name, struct.unpack_from("<i", d, 84)[0], "->", struct.unpack_from("<i", q, 84)[0], "surfaces")
