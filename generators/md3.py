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
