"""Construction check on the generated map: things that work technically but look
or play wrong. Usage: geocheck.py [map file]

  floors    walkable spots whose visible ground is caulk (missing floor)
  gaps      slits between solid parts that are too narrow for a player
  windows   openings of the outer wall that are cut by an inner wall
  doorways  cabinets, guns, command post standing in front of a door
  guns      machine guns a player cannot mount
  truck     its road under the terrain, in the air, too steep, or sticking out of the tunnel
  escape    a way up the rim on any of the four sides
  ceiling   lamps that hang in the air
  flicker   faces of two brushes in the same plane with different textures (z-fighting)
  overlap   furniture and props stuck in each other or in a cabinet
  lamps     posts on the carriageway or not facing their road / spawn"""
import math
import struct
import sys
from itertools import combinations

import numpy as np
from scipy.ndimage import label

from navcheck import *
import building
import lighting
from terrain import Terrain

TOOL = ("common/areaportal", "common/clip", "common/trigger", "common/hint", "common/skip", "common/origin", "common/ladder", "clipweap", "clipmissile", "clipshot", "fence", "fence_panel", "razorwire", "falkenstein/fog")
SOLID_ENTS = ("worldspawn", "func_group", "func_static", "func_constructible", "func_explosive")


def interval(b, X, Y, eps=-1e-3):
    """Vertical extent of a brush at the points (X, Y), NaN outside."""
    za, zb, ok = np.full(X.shape, -1e9), np.full(X.shape, 1e9), np.ones(X.shape, bool)
    for n, d, _ in b:
        r = d - n[0] * X - n[1] * Y
        if abs(n[2]) < 1e-6:
            ok &= r > -eps
        elif n[2] > 0:
            zb = np.minimum(zb, r / n[2])
        else:
            za = np.maximum(za, r / n[2])
    ok &= zb > za + 1e-3
    return za, zb, ok


def prepare(ents):
    """[(class, brush, x/y extent, lowest z, highest z, is a plain box)] of all visible solid parts."""
    out = []
    for keys, brushes in ents:
        if keys["classname"] in SOLID_ENTS:
            for b in brushes:
                if not is_tool(b):
                    lo = max([-d for n, d, _ in b if n[2] < -0.999] or [-1e9])
                    hi = min([d for n, d, _ in b if n[2] > 0.999] or [1e9])
                    out.append((keys["classname"], b, extent(b), lo, hi, len(b) == 6 and all(max(abs(n)) > 0.999 for n, _, _ in b)))
    return out


def extent(b):
    e = [-1e9, 1e9, -1e9, 1e9]
    for n, d, _ in b:
        for k in (0, 1):
            if n[k] > 0.999: e[2 * k + 1] = min(e[2 * k + 1], d)
            if n[k] < -0.999: e[2 * k] = max(e[2 * k], -d)
    if max(map(abs, e)) > 1e8:                  # slanted sides: take the corner points
        N, D = np.array([f[0] for f in b]), np.array([f[1] for f in b])
        t = np.array(list(combinations(range(len(b)), 3)))
        A, R = N[t], D[t]
        ok = abs(np.linalg.det(A)) > 1e-6
        P = np.linalg.solve(A[ok], R[ok][..., None])[..., 0]
        P = P[(P @ N.T <= D + 0.1).all(1)]
        e = [P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max()]
    return e


def loc(x, y):
    return f"world ({x:.0f} {y:.0f}) local ({x - L.BX:.0f} {y - L.BY:.0f})"


def is_tool(b):
    return any(t in b[0][2] for t in TOOL)


def floors(nav, ents):
    reach = nav.dist(PLACES["gate (outside)"])
    top = {}
    want = {}
    for k, (cell, z) in enumerate(nav.nodes):
        if np.isfinite(reach[k]):
            want.setdefault(cell, []).append((k, z))
    best = np.full(len(nav.nodes), -1e9)
    caulk = np.zeros(len(nav.nodes), bool)
    for _, b, e, lo, hi, _ in prepare(ents):
        i0, i1 = np.searchsorted(XS, e[0]), np.searchsorted(XS, e[1])
        j0, j1 = np.searchsorted(YS, e[2]), np.searchsorted(YS, e[3])
        if i0 >= i1 or j0 >= j1:
            continue
        X, Y = np.meshgrid(XS[i0:i1], YS[j0:j1], indexing="ij")
        za, zb, ok = interval(b, X, Y, 0.05)
        tex = max(b, key=lambda f: f[0][2])[2]
        for i, j in zip(*np.nonzero(ok)):
            for k, z in want.get((i + i0) * NY + j + j0, ()):
                if zb[i, j] <= z + 1 and zb[i, j] > best[k] + 0.01:
                    best[k], caulk[k] = zb[i, j], tex == "common/caulk"
    bad = np.zeros((NX, NY), bool)
    zz = np.zeros((NX, NY))
    for k in np.nonzero(caulk)[0]:
        i, j = divmod(nav.nodes[k][0], NY)
        bad[i, j], zz[i, j] = True, nav.nodes[k][1]
    lab, n = label(bad)
    return [f"no floor at {loc(XS[np.nonzero(lab == q)[0]].mean(), YS[np.nonzero(lab == q)[1]].mean())} z {zz[lab == q].min():.0f}, {(lab == q).sum()} cells" for q in range(1, n + 1)]


def raster(parts, r, z, step=4):
    xs, ys = np.arange(r[0] + step / 2, r[2], step), np.arange(r[1] + step / 2, r[3], step)
    g = np.zeros((len(xs), len(ys)), bool)
    for _, b, e, lo, hi, plain in parts:
        if lo >= z or hi <= z:
            continue
        i0, i1, j0, j1 = np.searchsorted(xs, e[0]), np.searchsorted(xs, e[1]), np.searchsorted(ys, e[2]), np.searchsorted(ys, e[3])
        if i0 >= i1 or j0 >= j1:
            continue
        if plain:
            g[i0:i1, j0:j1] = True
            continue
        X, Y = np.meshgrid(xs[i0:i1], ys[j0:j1], indexing="ij")
        za, zb, ok = interval(b, X, Y)
        g[i0:i1, j0:j1] |= ok & (za < z) & (zb > z)
    return xs, ys, g


def gaps(ents, step=4, limit=36):
    out = []
    parts = prepare(ents)
    areas = [(f"level {k}", (L.BX, L.BY, L.BX + L.BW, L.BY + L.BL), z) for k, z in L.Z.items()] + [("outbuilding", L.SHED, 0)]
    for name, r, z0 in areas:
        for h in (24, 70, 130, 190):
            if name == "level 3" and h > 24:
                continue
            xs, ys, g = raster(parts, r, z0 + h, step)
            slit = np.zeros_like(g)
            for a, s in ((g, slit), (g.T, slit.T)):
                for q in range(a.shape[1]):
                    c = np.r_[False, a[:, q], False].astype(int)
                    d = np.diff(c)
                    ends, starts = np.nonzero(d == -1)[0], np.nonzero(d == 1)[0]
                    for e in ends:
                        n = starts[starts > e]
                        if len(n) and 0 < (n[0] - e) * step < limit:
                            s[e:n[0], q] = True
            lab, n = label(slit)
            for q in range(1, n + 1):
                i, j = np.nonzero(lab == q)
                w, d = (np.ptp(i) + 1) * step, (np.ptp(j) + 1) * step
                # furniture feet, ladder stand-off and the roof lamps at the parapet are fine
                if max(w, d) >= 24 and min(w, d) > 4 and not (name == "level 3" and max(w, d) <= 28):
                    out.append(f"slit {name} height {h}: {w} x {d} at {loc(xs[i].mean(), ys[j].mean())}")
    return out


def windows(ents):
    out = []
    for axis, at, th, u0, u1, z0, z1, _ in building.WINDOWS:
        inner = at + (-3 if at > 100 else th + 3)
        us = np.arange(u0 + 1, u1, 4.0)
        X, Y = (us + L.BX, np.full(us.shape, inner + L.BY)) if axis == "x" else (np.full(us.shape, inner + L.BX), us + L.BY)
        for keys, brushes in ents:
            if keys["classname"] != "worldspawn":
                continue
            for b in brushes:
                if is_tool(b):
                    continue
                za, zb, ok = interval(b, X, Y)
                hit = ok & (za < z1 - 4) & (zb > z0 + 8)
                if hit.any():
                    out.append(f"window on {axis}={at} {u0}..{u1} z {z0} is cut at {us[hit].min():.0f}..{us[hit].max():.0f}")
    return out


def bbox(brushes):
    e = np.array([extent(b) for b in brushes])
    return e[:, 0].min(), e[:, 2].min(), e[:, 1].max(), e[:, 3].max()


def zspan(brushes):
    return min(-d for b in brushes for n, d, _ in b if n[2] < -.99), max(d for b in brushes for n, d, _ in b if n[2] > .99)


def doorways(ents):
    zones = []
    for k, br in ents:
        if k["classname"] in ("func_door", "func_door_rotating"):
            br = [b for b in br if "origin" not in b[0][2]]
            x0, y0, x1, y1 = bbox(br)
            z0, z1 = zspan(br)
            zones.append((k.get("targetname", k.get("team", "door")), (x0 - 8, y0 - 56, x1 + 8, y1 + 56) if x1 - x0 > y1 - y0 else (x0 - 56, y0 - 8, x1 + 56, y1 + 8), z0, z1))
    # openings without a door: read from the wall definitions
    calls = []
    orig = building.wall

    def spy(axis, at, th, u0, u1, z0, z1, tex, openings=(), detail=False):
        for a, b, c, d in openings:
            if b - a <= 220 and c <= z0:
                calls.append((axis, at, th, a, b, c, d))
        return orig(axis, at, th, u0, u1, z0, z1, tex, openings, detail)
    building.wall = spy
    building.level_eg(), building.level_p1(), building.level_p2(), building.level_m1(), building.level_m2()
    building.wall = orig
    for axis, at, th, a, b, c, d in calls:
        r = (a, at - 48, b, at + th + 48) if axis == "x" else (at - 48, a, at + th + 48, b)
        zones.append((f"opening {axis}={at}", (r[0] + L.BX, r[1] + L.BY, r[2] + L.BX, r[3] + L.BY), c, d))
    out = []
    for k, br in ents:
        cn = k["classname"]
        if cn.startswith("misc_cabinet"):
            x, y, z = map(float, k["origin"].split()); r, z1 = (x - 14, y - 14, x + 14, y + 14), z + 70
        elif cn == "misc_mg42":
            x, y, z = map(float, k["origin"].split()); r, z1 = (x - 24, y - 24, x + 24, y + 24), z + 30
        elif k.get("targetname") == "cp_clip":
            r = bbox(br); z, z1 = zspan(br)
        else:
            continue
        for name, q, z0, zt in zones:
            if r[0] < q[2] and r[2] > q[0] and r[1] < q[3] and r[3] > q[1] and z < zt and z1 > z0 + 1:
                out.append(f"{k.get('targetname', cn)} stands in the way of {name} at {loc((r[0] + r[2]) / 2, (r[1] + r[3]) / 2)}")
    return out


def guns(nav, ents):
    out = []
    for k, _ in ents:
        if k["classname"] != "misc_mg42":
            continue
        x, y, z = map(float, k["origin"].split())
        a = math.radians(float(k.get("angle", 0)))
        px, py = x - 36 * math.cos(a), y - 36 * math.sin(a)
        n = nav.find((px, py, z - 28))
        i, j = int((px - X0) // G), int((py - Y0) // G)
        near = [nz for a_ in (i - 1, i, i + 1) for b_ in (j - 1, j, j + 1) for _, nz, _ in nav.cells[a_ * NY + b_]
                if math.hypot(XS[a_] - px, YS[b_] - py) < 14 and 0 <= z + 24 - (nz + 24) < 40]
        if n is None or not near:
            out.append(f"gun at ({x:.0f} {y:.0f} {z:.0f}) cannot be mounted from ({px:.0f} {py:.0f})")
    return out


def lamps():
    t = Terrain()

    class Sink:
        def add(self, *a): pass
        def ent(self, *a, **k): pass
    lighting.MASTS.clear(), lighting.LAMPS.clear()
    lighting.build(Sink(), t)
    out, n = [], 0
    for x, y, dx, dy in lighting.MASTS:
        if L.C[0] - 420 < x < L.C[2] + 420 and L.C[1] - 420 < y < L.C[3] + 420:
            continue
        if t.path_tree.query([x, y])[0] < 130:            # lamps of the foot paths
            continue
        n += 1
        d, i = t.tree.query([x, y])
        q = t.pts[i]
        sp = min(L.SPAWN.values(), key=lambda s: math.hypot(x - s[0], y - s[1]))
        q = sp if math.hypot(x - sp[0], y - sp[1]) < 420 else q
        dot = ((q[0] - x) * dx + (q[1] - y) * dy) / math.hypot(q[0] - x, q[1] - y)
        if d < L.ROAD_HALF + 16 or dot < 0.95 or (q is not sp and d > L.ROAD_HALF + 80):
            out.append(f"lamp at ({x} {y}): {d:.0f} from the road centre, facing {dot:.2f}")
    print(f"{n} road and spawn lamps")
    return out


def escape():
    """Flood fill over the terrain mesh from the spawns. A player walks on ground with a
    normal of at least 0.7 and jumps up to 48 units; the rim has to stop him well before
    the clip walls, otherwise he runs into something invisible."""
    from scipy.ndimage import map_coordinates
    from terrain import HALF
    t = Terrain()
    H = t.mesh_heights()
    st = 16
    ax = np.arange(-L.PLAY - 200, L.PLAY + 201, st)
    X, Y = np.meshgrid(ax, ax, indexing="ij")
    Zt = map_coordinates(H, [(X + HALF) / L.GRID, (Y + HALF) / L.GRID], order=1)
    gx, gy = np.gradient(Zt, st)
    walk = 1 / np.sqrt(1 + gx * gx + gy * gy) >= 0.7
    # steep strips a player can still jump across
    n = len(ax)
    idx = np.arange(n * n).reshape(n, n)
    A, B = [], []
    for di, dj in ((1, 0), (0, 1), (2, 0), (0, 2), (3, 0), (0, 3)):
        a, b = idx[:n - di, :n - dj], idx[di:, dj:]
        d = Zt[di:, dj:] - Zt[:n - di, :n - dj]
        ok = walk[:n - di, :n - dj] & walk[di:, dj:]
        A += [a[ok & (d < 48)], b[ok & (d > -48)]]
        B += [b[ok & (d < 48)], a[ok & (d > -48)]]
    A, B = np.concatenate(A), np.concatenate(B)
    g = coo_matrix((np.ones(len(A)), (A, B)), shape=(n * n, n * n)).tocsr()
    from scipy.sparse.csgraph import breadth_first_order
    seen = np.zeros(n * n, bool)
    for sx, sy in L.SPAWN.values():
        s = idx[int((sx - ax[0]) // st), int((sy - ax[0]) // st)]
        if not seen[s]:
            seen[breadth_first_order(g, s, return_predecessors=False)] = True
    seen = seen.reshape(n, n)
    out = []
    cy = L.SPAWN["SE"][1]
    tube = (X > L.PORTAL_X - 100) & (abs(Y - cy) < 440)              # closed by the tunnel
    for name, d in (("west", -X), ("east", X), ("south", -Y), ("north", Y)):
        r = seen & ~tube & (d > L.PLAY + 60)
        far = d[seen & ~tube].max()
        print(f"  escape {name}: players get as far as {far:.0f} (limit {L.PLAY + 60}), clip wall at {L.PLAY + 150}")
        if r.any():
            lab, k = label(r)
            for q in range(1, k + 1):
                i, j = np.nonzero(lab == q)
                out.append(f"way out {name} at ({ax[i].mean():.0f} {ax[j].mean():.0f}) z {Zt[lab == q].mean():.0f}, {len(i)} cells")
    return out


def truck_route():
    import truck
    t = Terrain()
    mid, ctl = truck.spline(t)
    P = lambda p: np.array([p[0], p[1], round(p[2]) + 1.0])
    pts, out = [], []
    for i in range(len(mid) - 1):
        a, b, c = P(mid[i]), P(ctl[i]), P(mid[i + 1])
        for s in np.linspace(0, 1, 40, endpoint=False):
            pts.append((i, (a * (1 - s) + b * s) * (1 - s) + (b * (1 - s) + c * s) * s))
    n = truck.segments()
    pos = np.array([p for _, p in pts])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pos, axis=0), axis=1))]
    for k, (i, p) in enumerate(pts):
        if i >= n:
            break
        f = pos[min(np.searchsorted(run, run[k] + 240), len(pos) - 1)]
        pitch = math.degrees(math.atan2(f[2] - p[2], np.hypot(*(f - p)[:2])))
        dz = p[2] - truck.road_z(t, p[:2])
        if abs(pitch) > 12 or abs(dz) > 14:
            out.append(f"truck segment {i} at ({p[0]:.0f} {p[1]:.0f} {p[2]:.0f}): pitch {pitch:.0f}, {dz:.0f} above the road")
    end = P(mid[n])
    if end[0] < L.PORTAL_X or end[0] + 285 > L.PORTAL_X + L.PORTAL_LEN - 8:
        out.append(f"truck stops at x {end[0]:.0f}, tunnel {L.PORTAL_X}..{L.PORTAL_X + L.PORTAL_LEN}")
    return out


def ceiling(ents):
    """The middle of every fitting must touch something solid above and be free below."""
    parts, out = prepare(ents), []
    for x, y, z in lighting.LAMPS:
        X, Y = np.array([x + 1.0]), np.array([y + 1.0])       # off the seams between brushes
        above = below = False
        for _, b, e, lo, hi, _ in parts:
            if e[0] < X[0] < e[1] and e[2] < Y[0] < e[3]:
                za, zb, ok = interval(b, X, Y)
                above |= bool(ok[0] and za[0] <= z + 1 < zb[0])
                below |= bool(ok[0] and za[0] < z - 20 < zb[0])
        if not above or below:
            out.append(f"lamp at {loc(x, y)} z {z}: " + ("hangs in the air" if not above else "stuck in something"))
    print(f"{len(lighting.LAMPS)} ceiling lamps")
    return out


def flicker(ents):
    """Overlapping coplanar faces of plain boxes; both visible, different texture."""
    planes, solid, out = {}, [], []
    for keys, brushes in ents:
        if keys["classname"] not in SOLID_ENTS:
            continue
        for b in brushes:
            if len(b) != 6 or not all(max(abs(n)) > 0.999 for n, _, _ in b):
                continue
            f = {(int(np.abs(n).argmax()), int(np.sign(n[np.abs(n).argmax()]))): (d, t) for n, d, t in b}
            lo, hi = [-f[(k, -1)][0] for k in range(3)], [f[(k, 1)][0] for k in range(3)]
            if any(q in b[0][2] for q in ("clip", "trigger", "origin", "fog", "hint", "skip", "areaportal")):
                continue
            solid.append((*lo, *hi))
            for (k, s), (d, t) in f.items():
                if "common/" not in t and not (k == 2 and s < 0 and abs(d) < 1):      # undersides on the ground
                    planes.setdefault((k, s, round(d * s, 2)), []).append((lo, hi, t, keys.get("targetname", ""), len(solid) - 1))
    solid = np.array(solid)
    for (k, s, c), fs in planes.items():
        if len(fs) < 2:
            continue
        u, v = [q for q in range(3) if q != k]
        A = np.array([(f[0][u], f[1][u], f[0][v], f[1][v]) for f in fs])
        for i in range(len(fs) - 1):
            w = np.minimum(A[i, 1], A[i + 1:, 1]) - np.maximum(A[i, 0], A[i + 1:, 0])
            h = np.minimum(A[i, 3], A[i + 1:, 3]) - np.maximum(A[i, 2], A[i + 1:, 2])
            for j in np.nonzero((w > 1) & (h > 1) & (w * h > 12))[0] + i + 1:
                if fs[i][2] == fs[j][2] or fs[i][3] and fs[j][3]:        # same picture, or parts switched by the script
                    continue
                p = np.zeros(3)
                p[k] = c + 0.5 * s
                p[u] = (max(A[i, 0], A[j, 0]) + min(A[i, 1], A[j, 1])) / 2
                p[v] = (max(A[i, 2], A[j, 2]) + min(A[i, 3], A[j, 3])) / 2
                if ((solid[:, :3] < p) & (p < solid[:, 3:])).all(1).any():
                    continue
                out.append(f"{fs[i][2].split('/')[-1]} / {fs[j][2].split('/')[-1]} at {tuple(int(q) for q in p)}")
    return out


def md3_bounds(path, cache={}):
    if path not in cache:
        d = (ROOT / "src" / path).read_bytes()
        cache[path] = np.array(struct.unpack_from("<6f", d, struct.unpack_from("<i", d, 92)[0])).reshape(2, 3)
    return cache[path]


def overlap(ents):
    skip = ("water_", "author_", "soap_dispenser", "rack_slim", "cable_run", "tree_", "bush", "grass", "rock_", "log.", "chair", "logo_", "dish_", "nato_", "fence_", "pallet.", "old_rack")
    items = []
    for keys, _ in ents:
        cn, mdl = keys["classname"], keys.get("model", keys.get("model2", ""))
        if "origin" not in keys:
            continue
        o = np.array([float(q) for q in keys["origin"].split()])
        a = math.radians(float(keys.get("angle", 0)))
        if cn.startswith("misc_cabinet"):
            lo, hi, n = np.array([-11, -22, 0]), np.array([11, 22, 70]), cn
        elif cn in ("misc_model", "misc_gamemodel") and "wf_falkenstein/" in mdl and not any(q in mdl for q in skip) and "_wreck" not in mdl and "_bed" not in mdl:
            (lo, hi), n = md3_bounds(mdl), mdl.split("/")[-1]
        else:
            continue
        c = np.array([(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])])
        items.append((n, o + [*c.min(0), lo[2]], o + [*c.max(0), hi[2]]))
    out = []
    for (n, a, b), (q, c, d) in combinations(items, 2):
        if n.startswith("cable_tray") and q.startswith("cable_tray"):       # joined pieces
            continue
        if any(k.startswith(("shelf_", "workbench")) for k in (n, q)) and any(k.startswith(("part_", "carton_", "bench_lamp", "multimeter")) for k in (n, q)):
            continue
        if (np.minimum(b, d) - np.maximum(a, c) > 2.5).all():
            out.append(f"{n} in {q} at {tuple(int(v) for v in np.maximum(a, c))}")
    return out


def main():
    p = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src/maps/wf_falkenstein.map"
    ents = parse(p)
    nav = Nav(ents)
    building.WINDOWS.clear()
    building.shell()
    bad = 0
    for name, res in (("floors", floors(nav, ents)), ("gaps", gaps(ents)), ("windows", windows(ents)), ("doorways", doorways(ents)),
                      ("guns", guns(nav, ents)), ("truck", truck_route()), ("escape", escape()), ("lamps", lamps()), ("ceiling", ceiling(ents)), ("flicker", flicker(ents)), ("overlap", overlap(ents))):
        print(f"{name}: {len(res) or 'ok'}")
        for r in res:
            print("   ", r)
        bad += len(res)
    print("geocheck:", "OK" if not bad else f"{bad} FINDINGS")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
