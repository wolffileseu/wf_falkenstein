"""Turned and shifted copies of MD3 models. Needed for parts that ride on a truck
tag: the engine puts the model origin exactly on the tag, so the offset has to be
baked into the model."""
import math
import struct

from mapfmt import ROOT

DIR = ROOT / "src/models/mapobjects/wf_falkenstein"


def reskin(src, dst, names):
    """Copy of a model with other shader names {old: new}, e.g. for game entities instead of baked models."""
    d = bytearray((DIR / f"{src}.md3").read_bytes())
    used = 0
    for a, b in names.items():
        a, b = (f"models/mapobjects/wf_falkenstein/{q}.tga".encode().ljust(64, b"\0") for q in (a, b))
        used += d.count(a)
        d = d.replace(a, b)
    if not used:
        raise SystemExit(f"{src}.md3 uses none of {list(names)}")
    (DIR / f"{dst}.md3").write_bytes(d)


def moved(src, dst, offset, yaw=0, flat=False):
    """flat: lay an upright model on its back, front up."""
    d = bytearray((DIR / f"{src}.md3").read_bytes())
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    frames, _, surfaces = struct.unpack_from("<3i", d, 76)
    o_frames, _, o = struct.unpack_from("<3i", d, 92)
    pts = []
    for _ in range(surfaces):
        n = struct.unpack_from("<i", d, o + 80)[0]
        xyz, end = struct.unpack_from("<2i", d, o + 100)
        for k in range(n):
            q = o + xyz + 8 * k
            x, y, z, lat, lng = struct.unpack_from("<3hBB", d, q)
            if flat:
                x, z = -z, x
                a, b = lat * math.pi / 128, lng * math.pi / 128
                nx, ny, nz = math.cos(b) * math.sin(a), math.sin(b) * math.sin(a), math.cos(a)
                nx, nz = -nz, nx
                lat, lng = round(math.acos(max(-1, min(1, nz))) * 128 / math.pi) & 255, round(math.atan2(ny, nx) * 128 / math.pi) & 255
            p = (x / 64 * c - y / 64 * s + offset[0], x / 64 * s + y / 64 * c + offset[1], z / 64 + offset[2])
            pts.append(p)
            struct.pack_into("<3hBB", d, q, *(round(v * 64) for v in p), lat, round(lng + yaw * 256 / 360) & 255)
        o += end
    lo, hi = [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]
    for f in range(frames):
        struct.pack_into("<10f", d, o_frames + 56 * f, *lo, *hi, 0, 0, 0, max(math.dist(p, (0, 0, 0)) for p in pts))
    (DIR / f"{dst}.md3").write_bytes(d)


def boxes(dst, parts, shader, uv):
    """A small new model of boxes (x0, y0, z0, x1, y1, z1) in one shader; every side shows the piece uv (u0, v0, u1, v1) of its picture,
    the long way of the side along u."""
    xyz, st, tri = [], [], []
    for b in parts:
        for n in range(3):
            i, j = sorted((q for q in range(3) if q != n), key=lambda q: b[q + 3] - b[q], reverse=True)
            for s in (0, 1):
                k = len(xyz)
                for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    c = [0, 0, 0]
                    c[n], c[i], c[j] = b[n + 3 * s], b[i + 3 * u], b[j + 3 * v]
                    lat, lng = ((64, 0), (64, 64), (0, 0))[n]                    # normal +x, +y, +z, in 1/256 of a turn
                    if not s:
                        lat, lng = (128, 0) if n == 2 else (lat, lng + 128)
                    xyz.append(struct.pack("<3hBB", *(round(q * 64) for q in c), lat, lng))
                    st.append(struct.pack("<2f", uv[0] + u * (uv[2] - uv[0]), uv[1] + v * (uv[3] - uv[1])))
                e = [[0, 0, 0], [0, 0, 0]]
                e[0][i], e[1][j] = 1, 1                                          # clockwise seen from outside
                out = (e[0][(n + 1) % 3] * e[1][(n + 2) % 3] - e[0][(n + 2) % 3] * e[1][(n + 1) % 3]) * (1 if s else -1)
                tri += [(k, k + 2, k + 1), (k, k + 3, k + 2)] if out > 0 else [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    lo, hi = [min(b[i] for b in parts) for i in range(3)], [max(b[i + 3] for b in parts) for i in range(3)]
    path = lambda q: f"models/mapobjects/wf_falkenstein/{q}".encode().ljust(64, b"\0")
    body = path(f"{shader}.tga") + struct.pack("<i", 0) + b"".join(struct.pack("<3i", *t) for t in tri) + b"".join(st) + b"".join(xyz)
    o_tri = 108 + 68
    o_st = o_tri + 12 * len(tri)
    o_xyz = o_st + 8 * len(st)
    surf = struct.pack("<4s64s10i", b"IDP3", b"boxes".ljust(64, b"\0"), 0, 1, 1, len(xyz), len(tri), o_tri, 108, o_st, o_xyz, o_xyz + 8 * len(xyz)) + body
    r = max(math.dist((0, 0, 0), [max(abs(a), abs(c)) for a, c in zip(lo, hi)]), 1)
    frame = struct.pack("<10f16s", *lo, *hi, 0, 0, 0, r, b"box")
    head = struct.pack("<4si64s9i", b"IDP3", 15, path(f"{dst}.md3"), 0, 1, 0, 1, 0, 108, 108 + 56, 108 + 56, 108 + 56 + len(surf))
    (DIR / f"{dst}.md3").write_bytes(head + frame + surf)
