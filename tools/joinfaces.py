"""By Pinn (github.com/pinickitty/wf_falkenstein). Joins flat faces that lie in one plane next to each other and have the same shader and lightmap into one surface.

q3map2 makes a surface of its own for every brush side; the engine tests, sorts and lights every one of them alone. No corner,
triangle or light value changes, only the lists. A joined piece is drawn as soon as one part of it is visible, so pieces are
only joined when they are seen from nearly the same cells (SAME of the cells), and none grows beyond SIZE units.
Runs on the finished BSP, last. Cells are asked who sees them, not whom they see: the groups of farcull.py and entcull.py look back at nobody. Usage: joinfaces.py file.bsp"""
import collections
import re
import struct
import sys

import numpy as np

from common import BUILD, ROOT

SIZE, SAME, FLAT = 640, 0.8, 0.1                  # units, share of the cells, units off the plane
MAXVERTS, MAXINDEX = 900, 5400                    # W:ET 2.60b draws at most 1025 corners and 6150 indexes at once
SHADERS, LEAFS, LEAFSURF, MODELS, VERTS, INDEX, SURFACES, VIS = 1, 4, 5, 7, 10, 11, 13, 16
MOVING = re.compile(r"deformvertexes|portal|autosprite", re.I)


def moving_shaders():
    """Portals and shaders that bend their surface stay one piece per face."""
    names = set()
    for p in [*(BUILD / "ref" / "scripts").glob("*.shader"), *(ROOT / "src" / "scripts").glob("*.shader")]:
        text = re.sub(r"//[^\n]*", "", p.read_text("latin-1"))
        names |= {n.lower() for n, body in re.findall(r"(\S+)\s*\{((?:[^{}]|\{[^{}]*\})*)\}", text) if MOVING.search(body)}
    return names


def join(path, same=SAME):
    raw = open(path, "rb").read()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    arr = lambda i, kind, width: np.frombuffer(lumps[i], kind).reshape(-1, width).copy()
    shader = [lumps[SHADERS][i:i + 64].split(b"\0")[0].decode().replace("\\", "/").lower() for i in range(0, len(lumps[SHADERS]), 72)]
    sky = arr(SHADERS, "<i4", 18)[:, 16] & 4
    surf, leafs, models = arr(SURFACES, "<i4", 26), arr(LEAFS, "<i4", 12), arr(MODELS, "<i4", 10)
    leafsurf, index, raws = arr(LEAFSURF, "<i4", 1)[:, 0], arr(INDEX, "<i4", 1)[:, 0], arr(VERTS, "V44", 1)[:, 0]
    xyz = arr(VERTS, "<f4", 11)[:, :3].astype(float)
    clusters, row = struct.unpack_from("<ii", lumps[VIS])
    bits = np.unpackbits(np.frombuffer(lumps[VIS], "u1", clusters * row, 8).reshape(clusters, row), axis=1, bitorder="little")[:, :clusters]
    seen = [int.from_bytes(c.tobytes(), "little") for c in np.packbits(bits.T, axis=1, bitorder="little")]
    sees = collections.defaultdict(int)                                      # surface -> the cells it is seen from
    for leaf in leafs:
        if leaf[0] >= 0:
            for s in leafsurf[leaf[8]:leaf[8] + leaf[9]]:
                sees[int(s)] |= seen[leaf[0]]
    fixed, planes = moving_shaders(), collections.defaultdict(list)
    for n, (first, count) in enumerate(models[:, 6:8]):
        for i in range(first, first + count):
            s = surf[i]
            normal = s[21:24].view("<f4").astype(float)
            if s[2] != 1 or sky[s[0]] or shader[s[0]] in fixed or abs(normal @ normal - 1) > 1e-3:
                continue
            p = xyz[s[3]:s[3] + s[4]]
            d = p @ normal
            if d.max() - d.min() <= FLAT:
                planes[n, s[0], s[1], s[7], *np.round(normal, 4) + 0.0].append((d.min(), d.max(), i, p.min(0), p.max(0)))
    parts = {}                                                               # first surface of a piece -> all of them
    for key, faces in planes.items():
        faces.sort(key=lambda f: f[:3])
        while faces:
            level = [f for f in faces if f[1] - faces[0][0] <= FLAT]
            faces = [f for f in faces if f[1] - faces[0][0] > FLAT]
            pieces = [[lo, hi, sees[i], int(surf[i][4]), int(surf[i][6]), [i]] for _, _, i, lo, hi in level]
            while True:
                best = None
                for a, A in enumerate(pieces):
                    for b in range(a + 1, len(pieces)):
                        B = pieces[b]
                        size = (np.maximum(A[1], B[1]) - np.minimum(A[0], B[0])).max()
                        if size > SIZE or A[3] + B[3] > MAXVERTS or A[4] + B[4] > MAXINDEX or best and size >= best[0]:
                            continue
                        if key[0] == 0 and (A[2] & B[2]).bit_count() < same * (A[2] | B[2]).bit_count():
                            continue
                        best = size, a, b
                if not best:
                    break
                B, A = pieces.pop(best[2]), pieces[best[1]]
                pieces[best[1]] = [np.minimum(A[0], B[0]), np.maximum(A[1], B[1]), A[2] | B[2], A[3] + B[3], A[4] + B[4], A[5] + B[5]]
            parts.update({min(p[5]): sorted(p[5]) for p in pieces if len(p[5]) > 1})
    member = {i: first for first, p in parts.items() for i in p}
    ends = np.append(np.unique(surf[:, 3]), len(raws))                       # corners of a surface: up to where the next one starts
    new, corners, order, place, shared = [], [], [], {}, {}
    total = used = 0
    last = int((models[:, 6] + models[:, 7]).max())
    for n in range(len(models) + 1):
        if n < len(models):
            first, count = models[n, 6:8]
            models[n, 6] = len(new)
        else:
            first, count = last, len(surf) - last                            # the copies of fardetail.py stand behind all models
        for i in range(first, first + count):
            if member.get(i, i) != i:
                place[i] = place[member[i]]
                continue
            s = surf[i].copy()
            if i in parts:
                v = np.concatenate([raws[surf[q][3]:surf[q][3] + surf[q][4]] for q in parts[i]])
                p = np.concatenate([xyz[surf[q][3]:surf[q][3] + surf[q][4]] for q in parts[i]])
                off = np.cumsum([0] + [surf[q][4] for q in parts[i]])
                ix = np.concatenate([index[surf[q][5]:surf[q][5] + surf[q][6]] + o for q, o in zip(parts[i], off)])
                k = int((p @ s[21:24].view("<f4").astype(float)).argmin())       # the engine takes the plane from corner 0: the rearmost, so nothing is culled too early
                v[[0, k]] = v[[k, 0]]
                swap = np.arange(len(v))
                swap[[0, k]] = k, 0
                ix = swap[ix]
                s[8:12] = 0
                s[15:21].view("<f4")[:] = np.r_[p.min(0), p.max(0)]
                s[4], s[6] = len(v), len(ix)
            else:
                v = raws[s[3]:ends[np.searchsorted(ends, s[3], "right")]]
                ix = index[s[5]:s[5] + s[6]]
            if ix.tobytes() not in shared:                                   # equal lists are stored once, as q3map2 does
                shared[ix.tobytes()] = used
                used += len(ix)
                order.append(ix)
            s[3], s[5] = total, shared[ix.tobytes()]
            total += len(v)
            place[i] = len(new)
            new.append(s)
            corners.append(v)
        if n < len(models):
            models[n, 7] = len(new) - models[n, 6]
    lists = []
    for leaf in leafs:
        q = list(dict.fromkeys(place[int(s)] for s in leafsurf[leaf[8]:leaf[8] + leaf[9]]))
        leaf[8], leaf[9] = len(lists), len(q)
        lists += q
    for i, a in ((SURFACES, np.array(new)), (VERTS, np.concatenate(corners)), (INDEX, np.concatenate(order)), (LEAFS, leafs), (LEAFSURF, np.array(lists)), (MODELS, models)):
        lumps[i] = a.astype("<i4").tobytes() if a.dtype.kind == "i" else a.tobytes()
    head, body, pos = raw[:8], b"", 8 + 8 * 17
    table = b""
    for q in lumps:
        table += struct.pack("<ii", pos + len(body), len(q))
        body += q + b"\0" * (-len(q) % 4)
    open(path, "wb").write(head + table + body)
    print(f"flat faces joined: {len(surf)} -> {len(new)} surfaces, {len(leafsurf)} -> {len(lists)} entries in the leafs")


if __name__ == "__main__":
    join(sys.argv[1], *map(float, sys.argv[2:]))
