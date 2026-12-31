"""Wear and dirt on walls and floors of the finished BSP. Runs after the light, before farcull.py. Usage: wear.py in.bsp out.bsp [list of the stains.json]

Two parts. Soft dirt goes into the lightmaps: grime above the floor, runs below ledges and ceilings, worn ways at the doors, big faint
patches that hide the repeats of the textures. The game draws the lightmaps anyway, so this costs no frame rate at all.
Stains with fine detail (generators/wear_tex.py) lie on top as small faces, all from one picture, lit like the wall behind them."""
import json
import re
import struct
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import occlude

ENTITIES, SHADERS, PLANES, NODES, LEAFS, LEAFSURF, MODELS, VERTS, INDEX, SURFACES, LIGHT = 0, 1, 2, 3, 4, 5, 7, 10, 11, 13, 14
B = "textures/wf_falkenstein/"
WEAR = B + "wear"
# name: (grime at the edge, runs from above, big patches)
KIND = {"ext_concrete": (.42, .42, .20), "ext_plinth": (.42, .20, .18), "ext_siding": (.36, .34, .14), "ext_trim": (.20, .25, .14), "fence_panel": (.42, .36, .20),
        "gate": (.35, .25, .14), "int_concrete": (.38, .26, .16), "ceil_concrete": (.0, .0, .16), "int_wall": (.26, .08, .08), "int_wall_fine": (.26, .08, .08),
        "int_white": (.22, .06, .06), "wc_tile": (.26, .12, .08), "rack_bulkhead": (.26, .08, .10), "skirting": (.16, .0, .14), "lining": (.14, .0, .10),
        "metal_light": (.0, .0, .12), "metal_dark": (.0, .0, .12), "metal_soft": (.0, .0, .10), "metal_yellow": (.0, .0, .16), "pyramid_tile": (.14, .06, .06),
        "sewer_wall": (.35, .35, .20), "sewer_vault": (.0, .25, .20), "sewer_ceil": (.0, .0, .20), "sewer_floor": (.20, .0, .20), "hazard": (.2, .1, .16),
        "floor_lino": (.34, 0, .11), "floor_tile": (.30, 0, .10), "floor_raised": (.32, 0, .12), "floor_carpet": (.22, 0, .10), "floor_concrete": (.36, 0, .16),
        "yard_concrete": (.38, 0, .20), "roof_felt": (.34, 0, .20), "stair_step": (.24, 0, .12), "wc_floor": (.30, 0, .10)}
RUNS = {"ext_concrete": 1., "ext_siding": .8, "fence_panel": .9, "int_concrete": .55}
DAMP = {"ext_concrete": 1., "ext_plinth": 1., "fence_panel": 1.}
SPOTS = {"yard_concrete": 1., "floor_concrete": .8, "roof_felt": .7}            # on lino and in the server hall they look stuck on
TINT = np.array([.90, 1., 1.12])                                                # dirt is brown: it takes most from the blue


def noise(p, seed):
    """Smooth random numbers from -1 to 1 for points in space."""
    q = np.floor(p).astype(np.int64)
    f = p - q
    f = f * f * (3 - 2 * f)
    out = 0
    for c in range(8):
        d = np.array([c & 1, c >> 1 & 1, c >> 2])
        k = ((q + d) * (73856093, 19349663, 83492791)).sum(1) + seed * 6542989
        k = (k ^ k >> 13) * 1274126177 & 0x7FFFFFFF
        k = (k ^ k >> 16) * 1103515245 & 0x7FFFFFFF
        out = out + np.prod(np.where(d, f, 1 - f), 1) * (k / 0x3FFFFFFF - 1)
    return out


def dist(s, p, d, far):
    d = np.broadcast_to(np.asarray(d, "f4"), p.shape)
    r = s.run(p.astype("f4"), d.astype("f4"), dists=np.full(len(p), far, "f4"), query="DISTANCE")
    return np.where(np.isfinite(r) & (r < far), r, far)


def luxels(surf, verts, index, first, count, names):
    """Position, normal and owner of every point of the lightmaps that a wall or floor of the world reads."""
    out = []
    for s in range(first, first + count):
        q = surf[s]
        n = names[q[0]].removeprefix(B)
        if q[7] < 0 or q[2] != 1 or n not in KIND:
            continue
        v = verts[q[3]:q[3] + q[4]]
        for t in index[q[5]:q[5] + q[6]].reshape(-1, 3):
            xyz, uv = v[t, :3].astype(float), v[t, 5:7].astype(float) * 128 - .5
            e1, e2 = uv[1] - uv[0], uv[2] - uv[0]
            det = e1[0] * e2[1] - e1[1] * e2[0]
            c = np.cross(xyz[1] - xyz[0], xyz[2] - xyz[0])
            l = np.linalg.norm(c)
            if abs(det) < 1e-3 or l < 1:
                continue
            lo, hi = np.floor(uv.min(0)).astype(int), np.floor(uv.max(0)).astype(int) + 1
            x, y = [g.ravel() for g in np.meshgrid(np.arange(max(lo[0], 0), min(hi[0], 127) + 1), np.arange(max(lo[1], 0), min(hi[1], 127) + 1))]
            ok = np.ones(len(x), bool)
            for i in range(3):                                                  # only points the picture is mixed from inside the triangle
                a, d = uv[i], uv[(i + 1) % 3] - uv[i]
                m = np.array([d[1], -d[0]]) * (1 if det > 0 else -1)
                ok &= (x - a[0]) * m[0] + (y - a[1]) * m[1] <= np.abs(m).sum()
            x, y = x[ok], y[ok]
            a = ((x - uv[0, 0]) * e2[1] - (y - uv[0, 1]) * e2[0]) / det
            b = (e1[0] * (y - uv[0, 1]) - e1[1] * (x - uv[0, 0])) / det
            p = xyz[0] + a[:, None] * (xyz[1] - xyz[0]) + b[:, None] * (xyz[2] - xyz[0])
            nn = np.sign(v[t, 7:10].mean(0) @ c) * c / l
            out.append((q[7] * 16384 + y * 128 + x, p, np.broadcast_to(nn, p.shape), np.full(len(p), s)))
    return [np.concatenate(z) for z in zip(*out)]


def dirt(p, n, kinds, s, doors):
    """Share of the light that the dirt takes away, 0 to 1."""
    k = np.array([KIND[q] for q in kinds]) * 1.45
    a = np.clip(.5 * noise(p / 190, 1) + .5 * noise(p / 70, 2) + .15, 0, 1) * k[:, 2] * 1.5
    e = p + n * 3
    wall = np.abs(n[:, 2]) < .5
    rag = 1 + .9 * noise(p / (38, 38, 70), 3)
    w = np.flatnonzero(wall)
    down, up = dist(s, e[w], (0, 0, -1), 200.), dist(s, e[w], (0, 0, 1), 200.)
    a[w] += k[w, 0] * np.exp(-down / (15 * np.clip(rag[w], .35, 2))) * (down < 199)
    along = np.where(np.abs(n[w, 0]) > np.abs(n[w, 1]), p[w, 1], p[w, 0])
    line = np.stack([along, np.zeros(len(w)), p[w, 2] * .06], 1)
    run = np.clip(noise(line / 22, 4) * .7 + noise(line / 60, 5) * .6, 0, 1)
    a[w] += k[w, 1] * run * np.exp(-up / 95) * (up < 199)
    f = np.flatnonzero(n[:, 2] > .7)
    near = np.full(len(f), 90.)
    for g in np.arange(8) * np.pi / 4:
        near = np.minimum(near, dist(s, e[f] + (0, 0, 7), (np.cos(g), np.sin(g), 0), 90.))
    a[f] += k[f, 0] * np.exp(-near / (13 * np.clip(rag[f], .35, 2)))
    if len(doors):
        d = np.linalg.norm((p[f, None] - doors[None]) * (1, 1, 1.5), axis=2).min(1)
        a[f] += .18 * np.exp(-(d / 85) ** 2) * (1 + .7 * noise(p[f] / 26, 6))
    return np.clip(a, 0, .68)


class Stains:
    """Finds free places and makes the faces."""
    CELL = {"run": [(i / 4, 0, .25, .5) for i in range(4)], "damp": [(0, .5, .5, .25), (.5, .5, .5, .25)], "spot": [(i / 4, .75, .25, .25) for i in range(4)]}

    def __init__(self, s, p, n, col, owner, kinds, rng):
        self.s, self.p, self.n, self.col, self.owner, self.kinds, self.rng, self.out = s, p, n, col, owner, kinds, rng, []
        self.tree = cKDTree(np.hstack([p, n * 60]))

    def free(self, c, u, v, n, w, h, m=9):
        g = np.linspace(.03, .97, m)
        q = c + (g[:, None, None] * u * w + g[None, :, None] * v * h).reshape(-1, 3)
        return (np.abs(dist(self.s, q + n * 9, -n, 12.) - 9) < .15).all()       # flat, whole and nothing in front of it

    def put(self, kind, table, count, gap, size):
        w = np.array([table.get(k, 0) for k in self.kinds])
        good = np.flatnonzero(w > 0)
        done = []
        for i in self.rng.permutation(good):
            if len(done) >= count:
                break
            if self.rng.random() > w[i] or any(np.linalg.norm(self.p[i] - d) < gap for d in done):
                continue
            p, n = self.p[i], self.n[i]
            if kind == "spot":
                if n[2] < .99:
                    continue
                g, q = self.rng.random() * 2 * np.pi, self.rng.uniform(*size)
                u, v = np.array([np.cos(g), np.sin(g), 0]), np.array([np.sin(g), -np.cos(g), 0])
                wid, hei = q, q * self.rng.uniform(.7, 1.)
                c = p - u * wid / 2 - v * hei / 2
            else:
                if abs(n[2]) > .02:
                    continue
                u, v = np.array([-n[1], n[0], 0]), np.array([0, 0, -1.])
                wid = self.rng.uniform(*size)
                up, down = dist(self.s, (p + n * 1.)[None], (0, 0, 1), 400.)[0], dist(self.s, (p + n * 1.)[None], (0, 0, -1), 400.)[0]
                if kind == "run":
                    if up > 90 or up + down < 70:
                        continue
                    hei = min(wid * self.rng.uniform(1.3, 2.), up + down - 6)
                    c = p + (0, 0, up - .5) - u * wid / 2
                else:
                    if down > 40:
                        continue
                    hei = wid * self.rng.uniform(.34, .5)
                    c = p - (0, 0, down - .3) + (0, 0, hei) - u * wid / 2
            if not self.free(c, u, v, n, wid, hei):
                continue
            done.append(p)
            self.out.append((kind, int(self.rng.integers(len(self.CELL[kind]))), c + n * .15, u * wid, v * hei, n, self.owner[i], bool(self.rng.random() < .5)))
        return len(done)

    def faces(self):
        for kind, k, c, u, v, n, owner, flip in self.out:
            g = np.linspace(0, 1, 4)
            a, b = [q.ravel() for q in np.meshgrid(g, g)]
            pos = c + a[:, None] * u + b[:, None] * v
            d, i = self.tree.query(np.hstack([pos, np.broadcast_to(n * 60, pos.shape)]), k=3)
            col = (self.col[i] / np.maximum(d, 1)[..., None]).sum(1) / (1 / np.maximum(d, 1)).sum(1)[:, None]
            x, y, w, h = self.CELL[kind][k]
            st = np.stack([x + w * (1 - a if flip else a), y + h * b], 1)
            tri = np.array([(r * 4 + q, r * 4 + q + 1, r * 4 + q + 5, r * 4 + q, r * 4 + q + 5, r * 4 + q + 4) for r in range(3) for q in range(3)]).reshape(-1, 3)
            if np.cross(pos[tri[0, 1]] - pos[tri[0, 0]], pos[tri[0, 2]] - pos[tri[0, 0]]) @ n > 0:   # the game wants them clockwise
                tri = tri[:, ::-1]
            yield owner, pos, st, n, np.clip(col, 0, 255), tri


def wear(src, dst, note=None):
    raw = Path(src).read_bytes()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    arr = lambda i, kind, w: np.frombuffer(lumps[i], kind).reshape(-1, w).copy()
    names = [lumps[SHADERS][i:i + 64].split(b"\0")[0].decode() for i in range(0, len(lumps[SHADERS]), 72)]
    if WEAR in names:
        raise SystemExit("wear has already run on this map")
    planes, nodes, leafs, marks = arr(PLANES, "<f4", 4), arr(NODES, "<i4", 9), arr(LEAFS, "<i4", 12), arr(LEAFSURF, "<i4", 1)[:, 0]
    surf, verts, index, models = arr(SURFACES, "<i4", 26), arr(VERTS, "<f4", 11), arr(INDEX, "<i4", 1)[:, 0], arr(MODELS, "<i4", 10)
    first, count = models[0, 6:8]
    see = [names[q[0]] for q in surf[first:first + count]]
    skip = ("water", "logo_halo", "logo_tag", "cobweb", "foliage", "glow", "beam", "sky")
    solid = [q for q, n in zip(surf[first:first + count], see) if q[2] in (1, 3) and q[6] and not any(k in n for k in skip)]
    s = occlude.scene(np.concatenate([verts[q[3] + index[q[5]:q[5] + q[6]], :3].reshape(-1, 3, 3) for q in solid]))
    at, p, n, own = luxels(surf, verts, index, first, count, names)

    # the compiler lets equal lightmaps share their points: such a point lies in several places and stays as it is
    order = np.argsort(at, kind="stable")
    at, p, n, own = at[order], p[order], n[order], own[order]
    start = np.flatnonzero(np.r_[True, at[1:] != at[:-1]])
    size = np.diff(np.r_[start, len(at)])
    lo, hi = np.minimum.reduceat(p, start), np.maximum.reduceat(p, start)
    one = (hi - lo).max(1) < 14
    keep = start[one]
    share = size[one].sum() / size.sum()
    at, p, n, own = at[keep], (lo[one] + hi[one]) / 2, n[keep], own[keep]
    kinds = [names[surf[q, 0]].removeprefix(B) for q in own]
    doors = []
    for e in re.findall(r"\{(.*?)\}", lumps[ENTITIES].decode("latin-1"), re.S):
        k = dict(re.findall(r'"([^"]*)" "([^"]*)"', e))
        if k.get("classname", "").startswith("func_door") and k.get("model", "").startswith("*"):
            m = models[int(k["model"][1:])].view("<f4")
            doors.append([*((m[:2] + m[3:5]) / 2 + ([float(q) for q in k["origin"].split()][:2] if "origin" in k else (0, 0))), m[2] + (float(k["origin"].split()[2]) if "origin" in k else 0)])
    a = dirt(p, n, kinds, s, np.array(doors))
    light = np.frombuffer(lumps[LIGHT], "u1").reshape(-1, 3).copy()
    was = light[at].astype(float)
    now = was * (1 - np.clip(a[:, None] * TINT, 0, .7))
    grain = np.random.default_rng(1).random(now.shape)                            # rounding would draw rings into soft shades
    light[at] = np.clip(np.floor(now + grain * (a[:, None] > .004) + .5 * (a[:, None] <= .004)), 0, 255)

    st = Stains(s, p, n, light[at].astype(float), own, kinds, np.random.default_rng(7))
    got = [st.put("run", RUNS, 64, 210, (46, 104)), st.put("damp", DAMP, 40, 260, (90, 190)), st.put("spot", SPOTS, 48, 210, (38, 100))]
    if note:
        Path(note).write_text(json.dumps([(o[0], [round(float(q), 1) for q in o[2] + o[3] / 2 + o[4] / 2], [round(float(q), 3) for q in o[5]], names[surf[o[6], 0]].removeprefix(B)) for o in st.out]))
    ref = next(i for i, q in enumerate(names) if q.endswith("/logo_tag"))        # same properties: not solid, no marks, see-through
    lumps[SHADERS] += WEAR.encode().ljust(64, b"\0") + lumps[SHADERS][ref * 72 + 64:ref * 72 + 72]
    home = {}
    for l, q in enumerate(leafs):
        for m in marks[q[8]:q[8] + q[9]]:
            home.setdefault(int(m), []).append(l)
    new, nv, ni, inside, vbytes = [], len(verts), len(index), {}, b""
    add_i = []
    for j, (owner, pos, tex, nn, col, tri) in enumerate(st.faces()):
        row = np.zeros(26, "<i4")
        row[:12] = len(names), surf[owner, 1], 3, nv, len(pos), ni, tri.size, -3, 0, 0, 0, 0
        new.append(row)
        for q, t, c in zip(pos, tex, col):
            vbytes += struct.pack("<10f4B", *q, *t, 0, 0, *nn, *(int(z) for z in c), 255)
        add_i.append(tri.ravel())
        nv, ni = nv + len(pos), ni + tri.size
        # detail walls may stand inside of a structural one: then the stain is where its wall is
        there = {int(l) for l in np.ravel([occlude.leaf_of(pos + nn * k, planes, nodes) for k in (.5, 8)]) if leafs[l, 0] >= 0}
        for l in there or home[owner]:
            inside.setdefault(l, []).append(first + count + j)
    end = first + count
    models[1:, 6] += np.where(models[1:, 6] >= end, len(new), 0)
    models[0, 7] += len(new)
    marks = marks + np.where(marks >= end, len(new), 0)
    surf = np.vstack([surf[:end], *[r[None] for r in new], surf[end:]])
    lists, at0 = [], 0
    for l, q in enumerate(leafs):
        m = np.concatenate([marks[q[8]:q[8] + q[9]], np.array(inside.get(l, []), "<i4")]).astype("<i4")
        q[8], q[9] = at0, len(m)
        lists.append(m)
        at0 += len(m)
    lumps[LEAFS], lumps[LEAFSURF], lumps[MODELS] = leafs.tobytes(), np.concatenate(lists).tobytes(), models.tobytes()
    lumps[SURFACES], lumps[VERTS], lumps[INDEX] = surf.astype("<i4").tobytes(), lumps[VERTS] + vbytes, np.concatenate([index, *add_i]).astype("<i4").tobytes()
    lumps[LIGHT] = light.tobytes()
    head, body, pos = [], [], 8 + 17 * 8
    for q in lumps:
        head.append((pos, len(q)))
        q += b"\0" * (-len(q) % 4)
        body.append(q)
        pos += len(q)
    Path(dst).write_bytes(raw[:8] + b"".join(struct.pack("<ii", *h) for h in head) + b"".join(body))
    print(f"wear: dirt on {len(at)} points of the lightmaps (mean {100 * a.mean():.0f} %, {100 - 100 * share:.0f} % shared ones left out), stains: {got[0]} runs, {got[1]} damp, {got[2]} on floors")


if __name__ == "__main__":
    wear(*sys.argv[1:4])
