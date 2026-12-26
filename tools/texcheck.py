"""Does every model still wear the right part of its texture? Usage: texcheck.py [git revision, default the newest release tag]

Many models share one picture. When a new part is added, the others can move inside the picture, and every model that was
not exported again shows something else (1.0.2: smoke detectors with letters of a sign on them). For each model the colour
under every triangle is compared with the last release. Everything listed has to be looked at: wanted or broken."""
import io
import struct
import subprocess
import sys

import numpy as np
from PIL import Image

from common import ROOT

REL = "src/models/mapobjects/wf_falkenstein"
git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True)
ref = sys.argv[1] if len(sys.argv) > 1 else git("describe", "--tags", "--abbrev=0", "--match", "1.*", "HEAD").stdout.decode().strip() or "HEAD"
old_files = set(git("ls-tree", "-r", "--name-only", ref, REL).stdout.decode().split())
cache = {}


def data(path, old):
    if not old:
        p = ROOT / path
        return p.read_bytes() if p.exists() else None
    return git("show", f"{ref}:{path}").stdout if path in old_files else None


def picture(name, old):
    if (name, old) not in cache:
        b = data(f"{REL}/{name}.tga", old)
        cache[name, old] = np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype(float) if b else None
    return cache[name, old]


def colours(b, old):
    """[(texture, mean colour per triangle)] of a model."""
    out, o = [], struct.unpack_from("<i", b, 100)[0]
    for _ in range(struct.unpack_from("<i", b, 84)[0]):
        h = struct.unpack_from("<4s64s10i", b, o)
        nv, nt, ot, osh, ost = h[5], h[6], h[7], h[8], h[9]
        name = b[o + osh:o + osh + 64].split(b"\0")[0].decode().split("/")[-1].split(".")[0]
        t = np.frombuffer(b, "<i4", nt * 3, o + ot).reshape(-1, 3)
        uv = np.frombuffer(b, "<f4", nv * 2, o + ost).reshape(-1, 2)
        img = picture(name, old)
        if img is not None:
            c = 0
            for w in ((.34, .33, .33), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7)):
                q = np.einsum("tvk,v->tk", uv[t], np.array(w))
                c = c + img[(q[:, 1] * img.shape[0]).astype(int) % img.shape[0], (q[:, 0] * img.shape[1]).astype(int) % img.shape[1]] / 4
            out.append((name, c))
        o += h[11]
    return out


bad = n = 0
for p in sorted((ROOT / REL).glob("*.md3")):
    path = f"{REL}/{p.name}"
    a, b = data(path, True), p.read_bytes()
    if a is None:
        continue
    n += 1
    for (na, ca), (_, cb) in zip(colours(a, True), colours(b, False)):
        if len(ca) != len(cb):
            print(f"  {p.stem:26} {na}: another shape, {len(ca)} and {len(cb)} triangles")
            bad += 1
            continue
        far = np.abs(ca - cb).max(1) > 45
        if far.mean() > .08:
            print(f"  {p.stem:26} {na}: other colours on {far.mean():.0%} of the triangles")
            bad += 1
print(f"texcheck against {ref}: {n} models, {bad} differences")
sys.exit(1 if bad else 0)
