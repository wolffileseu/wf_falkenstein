"""Turn often repeated models into client side misc_gamemodels.
q3map2 copies every misc_model into the bsp, vertex by vertex. A player with the default com_hunkmegs 128 runs out of
memory that way (Hunk_Alloc failed). A misc_gamemodel without targetname, scriptname and spawnflags is loaded once and
drawn many times by the client; the server frees the entity at once, so it takes no slot there.
The client draws it only when its origin is in the visible set and lights it there: the origin moves to the middle."""
import math
import re
import struct
from collections import Counter
from pathlib import Path

import lod
import treecards
from mapfmt import ROOT

REL = "models/mapobjects/wf_falkenstein/"
LIMIT = 860                             # MAX_STATIC_GAMEMODELS is 1024, the map places 57 more itself. Every one is a call of its own in every frame: not more than needed for the memory
SHARES = 0.14, 0.25, 0.4, 0.55, 0.7, 0.85   # triangles left in the simpler copies: the smallest share that still looks the same
TAKEN = 6, 10                           # the engine takes the copies from this many radii on: for small parts that is very close
PIXELS, WIRE = 3, 8                     # allowed error on a screen 1600 wide; barbed wire is thin and never close
MIN_SAVED = 180                         # vertices a place in the limit has to save
# large things in the open keep their baked copy: they would vanish with their middle behind a hill
KEEP = re.compile(r"tree_|bush|rock_|siren|sandbags|roof_ac|tree_stand|plant|desk|way_|cctv_|logo_letters|old_rack|forklift|van\b|container|generator|floodlight|dumpster|pipe_stack")


def info(path):
    d = (ROOT / "src" / path).read_bytes()
    n, o = struct.unpack_from("<i", d, 84)[0], struct.unpack_from("<i", d, 100)[0]
    verts = 0
    for _ in range(n):
        verts += struct.unpack_from("<i", d, o + 80)[0]
        o += struct.unpack_from("<i", d, o + 104)[0]
    b = struct.unpack_from("<6f", d, struct.unpack_from("<i", d, 92)[0])
    return verts, [(b[i] + b[i + 3]) / 2 for i in range(3)]


def centred(path, mid):
    """Copy of the model around its middle, with the shaders for entities (<name>_inst)."""
    d = bytearray((ROOT / "src" / path).read_bytes())
    frames, _, surfaces = struct.unpack_from("<3i", d, 76)
    of, _, o = struct.unpack_from("<3i", d, 92)
    r = 0
    for _ in range(surfaces):
        nsh, nv = struct.unpack_from("<2i", d, o + 76)
        osh, _, xyz, end = struct.unpack_from("<4i", d, o + 92)
        for k in range(nsh):
            q = o + osh + 68 * k
            name = d[q:q + 64].split(b"\0")[0].decode()
            d[q:q + 64] = (re.sub(r"\.tga$", "", name) + "_inst.tga").encode().ljust(64, b"\0")
        for k in range(nv):
            p = [v - round(c * 64) for v, c in zip(struct.unpack_from("<3h", d, o + xyz + 8 * k), mid)]
            struct.pack_into("<3h", d, o + xyz + 8 * k, *p)
            r = max(r, math.hypot(*p) / 64)
        o += end
    for f in range(frames):
        b = struct.unpack_from("<6f", d, of + 56 * f)
        struct.pack_into("<10f", d, of + 56 * f, *(b[i] - mid[i % 3] for i in range(6)), 0, 0, 0, r)
    out = path.replace(".md3", "_inst.md3")
    (ROOT / "src" / out).write_bytes(d)
    steps = []
    for far in TAKEN if "cable_tray" not in path else ():                      # a grid turns into a plate
        limit = (WIRE if "nato_coil" in path else PIXELS) * far * r / 800
        steps.append(next((s for s in (lod.simpler(d, q) for q in SHARES) if lod.off(d, s) <= limit), bytes(d)))
    if "nato_coil" in path:                                                    # a picture from there on, as on Fueldump
        steps[1] = treecards.coil(Path(out).stem + "_2")
    if any(s != d for s in steps):
        for i, s in enumerate(steps, 1):
            (ROOT / "src" / out.replace(".md3", f"_{i}.md3")).write_bytes(s)
    return out


def build(m):
    ents = [e for e in m.ents if e.keys["classname"] == "misc_model" and e.keys["model"].startswith(REL)]
    count = Counter(e.keys["model"] for e in ents)
    data = {p: info(p) for p in count}
    for old in (ROOT / "src" / REL).glob("*_inst*.md3"):
        old.unlink()
    chosen, total = {}, 0
    saved = {p: data[p][0] * (n - 1) / n for p, n in count.items()}                    # by every place it takes
    for p in sorted(count, key=lambda q: -saved[q]):
        if saved[p] >= MIN_SAVED and not KEEP.search(p) and total + count[p] <= LIMIT:
            chosen[p] = centred(p, data[p][1])
            total += count[p]
    for e in ents:
        k = e.keys
        if k["model"] not in chosen:
            continue
        assert not any(float(v) for v in k.get("angles", "0 0 0").split()[::2]), ("tilted models need their baked copy", k)
        mid = data[k["model"]][1]
        s = [float(v) for v in k["modelscale_vec"].split()] if "modelscale_vec" in k else [float(k.get("modelscale", 1))] * 3
        a = math.radians(float(k.get("angle", 0)))
        x, y, z = (c * f for c, f in zip(mid, s))
        o = [float(v) for v in k["origin"].split()]
        o = o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a), o[2] + z
        k.update(classname="misc_gamemodel", model=chosen[k["model"]], origin=" ".join(f"{v:.2f}".rstrip("0").rstrip(".") for v in o))
        for q in [q for q in k if q.startswith("_")]:
            del k[q]
    left = sum(count[p] * data[p][0] for p in count if p not in chosen)
    print(f"instances: {total} of {len(chosen)} models, {left} vertices stay in the bsp instead of {sum(count[p] * data[p][0] for p in count)}")
