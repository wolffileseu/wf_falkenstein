"""Models against the limits of the original engine (W:ET 2.60b); ET: Legacy accepts far more.
Usage: md3limits.py [folder or pk3 ...]; without arguments all models under src/. Exit code 1 if something does not fit."""
import struct
import sys
import zipfile
from pathlib import Path

VERTS, INDEXES, SURFACES, FRAMES = 1025, 6 * 1025, 32, 1024


def check(name, d):
    bad = []
    if d[:4] != b"IDP3":
        return [f"{name}: no MD3"]
    frames, _, n = struct.unpack_from("<3i", d, 76)
    o = struct.unpack_from("<i", d, 100)[0]
    if n > SURFACES or frames > FRAMES:
        bad.append(f"{name}: {n} surfaces, {frames} frames")
    for i in range(n):
        v, t = struct.unpack_from("<2i", d, o + 80)
        if v > VERTS or t * 3 > INDEXES:
            bad.append(f"{name}: surface {i} has {v} points, {t} triangles")
        o += struct.unpack_from("<i", d, o + 104)[0]
    return bad


def main(paths):
    out, count = [], 0
    for p in paths:
        p = Path(p)
        if p.is_dir():
            items = [(q.name, q.read_bytes()) for q in sorted(p.rglob("*.md3"))]
        else:
            z = zipfile.ZipFile(p)
            items = [(q, z.read(q)) for q in z.namelist() if q.endswith((".md3", ".mdc"))]
        count += len(items)
        for name, d in items:
            out += check(name, d)
    print("\n".join(out))
    print(f"md3limits: {count} models, " + (f"{len(out)} PROBLEMS" if out else "OK for 2.60b"))
    return bool(out)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or [Path(__file__).resolve().parents[1] / "src"]))
