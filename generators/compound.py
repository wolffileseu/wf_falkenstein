"""Yard, fence, gate, watchtower, outposts, outbuilding with service tunnel."""
import layout as L
from building import ladder, rail
from geom import flight, slab, subtract, wall
from mapfmt import CAULK, box, hull
from mats import *

C = L.C
S = L.SHED
FENCE_H, WIRE_H = 160, 200
TZ = L.Z[-2]
# Underground voids that the hull and the yard slab must leave open.
STAIRS = (S[0] + 192, S[1] + 16, S[0] + 640, S[1] + 144)                 # 28 steps of 16
PIT = (S[0] + 48, S[1], S[0] + 656, S[1] + 160)
TUNNEL = (S[0] + 48, S[1] + 160, S[0] + 208, L.BY)
HOLES = [(L.BX, L.BY, L.BX + L.BW, L.BY + L.BL), PIT, TUNNEL]
YARD_HOLES = HOLES[:2]                       # the yard runs across the tunnel


RUNS = []                                    # (axis, line, from, to) of every stretch of fence


def fence_models(m):
    """Y posts every 128 units, NATO wire on top, a second coil in front of the south side, warning signs outside."""
    rel, posts = "models/mapobjects/wf_falkenstein/", set()

    def put(name, axis, at, u, z, yaw, **k):
        m.ent("misc_model", origin=(round(u), at, z) if axis == "x" else (at, round(u), z), angle=yaw, model=f"{rel}{name}.md3", **k)
    for axis, at, u0, u1 in RUNS:
        n = max(1, round((u1 - u0) / 128))
        yaw = 90 if axis == "x" else 0
        out = {C[0]: 180, C[1]: 270, C[2]: 0, C[3]: 90}[at]
        dx, dy = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[out]
        for i in range(n + 1):
            u = u0 + (u1 - u0) * i / n
            key = (axis, at, round(u))
            blocked = axis == "y" and L.BREACH_W[0] - 20 < u < L.BREACH_W[1] + 20
            if key not in posts and not blocked:
                posts.add(key)
                put("fence_post_y", axis, at, u, 0, yaw)
            if i == n:
                break
            c, s = u + (u1 - u0) / n / 2, f"1 {(u1 - u0) / n / 128:.4f} 1"
            put("nato_coil", axis, at, c, 199, yaw, modelscale_vec=s)
            if i % 4 == 1:
                m.ent("misc_model", origin=(round(c), at + 3 * dy, 104) if axis == "x" else (at + 3 * dx, round(c), 104), angle=out, model=f"{rel}fence_sign.md3")
        # second coil on the ground outside, along the whole fence except at the ways through it; it cuts whoever steps in
        ways = {C[3]: [L.BREACH_N], C[0]: [(L.BREACH_W[0] - 16, L.BREACH_W[1] + 16)]}.get(at, [])
        if any(a <= u0 and u1 <= b for a, b in ways):
            continue
        ends = (C[0], C[2]) if axis == "x" else (C[1], C[3])                  # at a corner both coils run on until they cross
        a = u0 + (40 if any(abs(u0 - w[1]) < 2 for w in ways) else -54 if u0 == ends[0] else 0)
        b = u1 - (40 if any(abs(u1 - w[0]) < 2 for w in ways) else -54 if u1 == ends[1] else 0)
        side, k = 1 if out in (0, 90) else -1, max(1, round((b - a) / 128))
        for i in range(k):
            put("nato_coil_ground", axis, at + 36 * side, a + (b - a) * (i + .5) / k, 0, yaw, modelscale_vec=f"1 {(b - a) / k / 128:.4f} 1")
        lo, hi = sorted((at + 16 * side, at + 54 * side))
        m.ent("trigger_hurt", [box(round(a), lo, 0, round(b), hi, 36, "common/trigger") if axis == "x" else box(lo, round(a), 0, hi, round(b), 36, "common/trigger")],
              dmg=8, spawnflags=16)                              # once per second, with the barbed wire sound of the game


def fence_run(o, axis, at, u0, u1):
    """Twin-wire mesh panels; posts and NATO wire are models, see fence_models()."""
    f = T("fence_panel", 0.125)
    RUNS.append((axis, at, u0, u1))
    if axis == "x":
        o.append(box(u0, at - 1, 0, u1, at + 1, FENCE_H, {"n": f, "s": f, "*": CAULK}, True))
    else:
        o.append(box(at - 1, u0, 0, at + 1, u1, FENCE_H, {"e": f, "w": f, "*": CAULK}, True))
    clip = "common/clip"
    o.append(box(u0, at - 4, FENCE_H, u1, at + 4, 480, clip, True) if axis == "x"
             else box(at - 4, u0, FENCE_H, at + 4, u1, 480, clip, True))
    # low kerb
    o.append(box(u0, at - 8, 0, u1, at + 8, 8, YARD, True) if axis == "x" else box(at - 8, u0, 0, at + 8, u1, 8, YARD, True))


def yard():
    # The yard floor doubles as part of the sealed hull.
    o = [box(a, b, -16, c, d, 0, {"t": YARD, "*": CAULK}) for a, b, c, d in subtract(C, YARD_HOLES)]
    o.append(box(TUNNEL[0], TUNNEL[1], TZ + 144, TUNNEL[2], TUNNEL[3], -16, CAULK))
    return o


def fences():
    o = []
    g, bn, bw = L.GATE, L.BREACH_N, L.BREACH_W
    fence_run(o, "x", C[1], C[0], g[0] - 32); fence_run(o, "x", C[1], g[1] + 32, C[2])
    fence_run(o, "x", C[3], C[0], bn[0]); fence_run(o, "x", C[3], bn[1], C[2])
    fence_run(o, "y", C[0], C[1], bw[0] - 16); fence_run(o, "y", C[0], bw[1] + 16, C[3])
    fence_run(o, "y", C[2], C[1], C[3])
    # gate portal with a beam that carries the logo
    y = C[1]
    for x in (g[0] - 32, g[1]):
        o.append(box(x, y - 16, 0, x + 32, y + 16, 208, {"*": EXT}, True))
    o.append(box(g[0] - 32, y - 16, 208, g[1] + 32, y + 16, 288, {"*": METAL}, True))
    o.append(box(g[0] - 32, y - 12, 288, g[1] + 32, y + 12, 520, "common/clip", True))
    # breach N: posts stay when the segment is gone
    # turnstile between two plates, the fence goes on above it
    for a, b in ((bn[0], bn[0] + 12), (bn[1] - 12, bn[1])):
        o.append(box(a, C[3] - 6, 0, b, C[3] + 6, 124, METAL_L, True))
    f = T("fence_panel", 0.125)
    o.append(box(bn[0], C[3] - 1, 124, bn[1], C[3] + 1, FENCE_H, {"n": f, "s": f, "*": CAULK}, True))
    RUNS.append(("x", C[3], *bn))
    o.append(box(bn[0], C[3] - 4, 124, bn[1], C[3] + 4, 480, "common/clip", True))
    # breach W: concrete culvert through the fence line, 96 high
    x = C[0]
    o += [box(x - 96, bw[0] - 16, 0, x + 96, bw[0], 112, PLINTH, True), box(x - 96, bw[1], 0, x + 96, bw[1] + 16, 112, PLINTH, True),
          box(x - 96, bw[0] - 16, 112, x + 96, bw[1] + 16, 128, {"t": YARD, "*": PLINTH}, True)]
    f = T("fence_panel", 0.125)
    RUNS.append(("y", x, bw[0] - 16, bw[1] + 16))
    o.append(box(x - 1, bw[0] - 16, 128, x + 1, bw[1] + 16, FENCE_H, {"e": f, "w": f, "*": CAULK}, True))
    o.append(box(x - 4, bw[0] - 16, 192, x + 4, bw[1] + 16, 480, "common/clip", True))
    return o


TOWER_Z = 288


def tower():
    cx, cy = L.TOWER
    r, z = 96, TOWER_Z
    o = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(box(cx + sx * r - 9, cy + sy * r - 9, 0, cx + sx * r + 9, cy + sy * r + 9, z + 120, METAL, True))
    # X bracing
    for k in range(2):
        za, zb = 8 + k * 136, 136 + k * 136
        for s in (-1, 1):
            o.append(hull([(cx - r, cy + s * r - 2, za), (cx - r, cy + s * r + 2, za), (cx - r, cy + s * r - 2, za + 10), (cx - r, cy + s * r + 2, za + 10),
                           (cx + r, cy + s * r - 2, zb - 10), (cx + r, cy + s * r + 2, zb - 10), (cx + r, cy + s * r - 2, zb), (cx + r, cy + s * r + 2, zb)], METAL, True))
            if s > 0:
                o.append(hull([(cx + s * r - 2, cy - r, za), (cx + s * r + 2, cy - r, za), (cx + s * r - 2, cy - r, za + 10), (cx + s * r + 2, cy - r, za + 10),
                               (cx + s * r - 2, cy + r, zb - 10), (cx + s * r + 2, cy + r, zb - 10), (cx + s * r - 2, cy + r, zb), (cx + s * r + 2, cy + r, zb)], METAL, True))
    hole = (cx - r - 8, cy - 32, cx - r + 56, cy + 32)
    o += slab(cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8, z - 12, z, {"t": GRATE, "b": GRATE, "*": METAL}, [hole], True)
    o += rail(cx - r, cy + r, cx + r, cy + r + 8, z) + rail(cx - r, cy - r - 8, cx + r, cy - r, z) + rail(cx + r, cy - r, cx + r + 8, cy + r, z)
    o += rail(cx - r - 8, cy + 32, cx - r, cy + r, z) + rail(cx - r - 8, cy - r, cx - r, cy - 32, z)
    o += rail(cx - r - 8, cy - 32, cx - r, cy + 32, z)
    o += ladder("x", cx - r - 12 + 4, cy, 0, z + 8, face=1)
    # nobody climbs over the rail behind the ladder by accident
    o.append(box(cx - r - 8, cy - 32, z + 40, cx - r, cy + 32, z + 120, "common/clip", True))
    # mesh plate behind the ladder: it can only be climbed from inside the tower
    o.append(box(cx - r - 12, cy - 32, 0, cx - r - 8, cy + 32, z - 12, {"e": GRATE, "w": GRATE, "*": METAL}, True))
    rf = r + 24
    o.append(hull([(cx - rf, cy - rf, z + 120), (cx + rf, cy - rf, z + 120), (cx - rf, cy + rf, z + 120), (cx + rf, cy + rf, z + 120),
                   (cx - 16, cy, z + 192), (cx + 16, cy, z + 192)], METAL_L, True))
    return o


def outposts():
    """Small guard posts at the two red circles near the fence (sketch 01)."""
    o = []
    for (cx, cy), dx in ((L.OUTPOST_NW, 1), (L.OUTPOST_SE, -1)):
        a, b, c, d, h = cx - 112, cy - 80, cx + 112, cy + 80, 128
        o.append(box(a, b, 0, c, d, 4, {"t": FLOOR_C, "*": PLINTH}, True))
        ops_long = [(cx - 40, cx + 40, 48, 96)]
        # door towards the yard centre, slits to the fence
        o += wall("x", b, 12, a, c, 4, h, EXT, ops_long if dx < 0 else [(cx - 32, cx + 32, 4, 108)], True)
        o += wall("x", d - 12, 12, a, c, 4, h, EXT, ops_long if dx > 0 else [(cx - 32, cx + 32, 4, 108)], True)
        o += wall("y", a, 12, b + 12, d - 12, 4, h, EXT, [(cy - 32, cy + 32, 48, 96)] if dx > 0 else [(cy - 28, cy + 28, 4, 108)], True)
        o += wall("y", c - 12, 12, b + 12, d - 12, 4, h, EXT, [(cy - 32, cy + 32, 48, 96)] if dx < 0 else [(cy - 28, cy + 28, 4, 108)], True)
        o.append(box(a - 12, b - 12, h, c + 12, d + 12, h + 12, {"t": ROOF, "*": EXT_TRIM, "b": CEIL_C}, True))
    return o


def shed():
    """Generator house with the stairs down to the service tunnel."""
    x0, y0, x1, y1 = S
    h = 176
    o = []
    e = {"*": EXT}
    ox = {"s": EXT, "n": CONC, "*": EXT_TRIM}
    o += wall("x", y0, 16, x0, x1, 0, h, {"s": EXT, "n": CONC, "*": EXT_TRIM})
    o += wall("x", y1 - 16, 16, x0, x1, 0, h, {"n": EXT, "s": CONC, "*": EXT_TRIM}, [(x0 + 336, x0 + 432, 0, D_ := 112)])
    o += wall("y", x0, 16, y0 + 16, y1 - 16, 0, h, {"w": EXT, "e": CONC, "*": EXT_TRIM}, [(y1 - 144, y1 - 48, 0, 112)])
    o += wall("y", x1 - 16, 16, y0 + 16, y1 - 16, 0, h, {"e": EXT, "w": CONC, "*": EXT_TRIM}, [(y0 + 32, y0 + 128, 0, 112)])
    o.append(box(x0 - 8, y0 - 8, h, x1 + 8, y1 + 8, h + 16, {"t": ROOF, "b": CEIL_C, "*": EXT_TRIM}))
    # one screed over everything that ends at floor level (yard slab, pit walls, pit cover)
    o += [box(a, b, 0, c, d, 1, {"t": FLOOR_C, "*": CONC}, True) for a, b, c, d in
          subtract((x0 + 16, y0 + 16, x1 - 16, y1 - 16), [(STAIRS[0] - 32, PIT[1] + 16, STAIRS[2], PIT[3] - 16)])]
    # shaft walls below ground
    p, st = PIT, STAIRS
    z = TZ
    o.append(box(p[0], p[1], L.Z_BOTTOM, p[2], p[3], z, {"t": FLOOR_C, "*": CAULK}))
    o += wall("x", p[1], 16, p[0], p[2], z, 0, CONC)
    o += wall("x", p[3] - 16, 16, p[0], p[2], z, -16, CONC, [(p[0] + 16, p[0] + 144, z, z + 128)])
    o += wall("y", p[0], 16, p[1] + 16, p[3] - 16, z, 0, CONC)
    o += wall("y", p[2] - 16, 16, p[1] + 16, p[3] - 16, z, 0, CONC)
    # yard-level floor over the parts of the pit that are not stairs
    o.append(box(p[0], p[3] - 16, -16, p[2], p[3], 0, {"t": FLOOR_C, "*": CONC}))
    o.append(box(p[0] + 16, p[1] + 16, -16, st[0] - 32, p[3] - 16, 0, {"t": FLOOR_C, "*": CONC}))
    o += flight(st[0], st[2], st[1], st[3], z, 28, STEP, CONC, solid_to=None, thick=32)
    o += rail(st[0] - 32, p[3] - 16, st[2] - 40, p[3] - 8, 0) + rail(st[0] - 40, p[1] + 16, st[0] - 32, p[3] - 8, 0)
    # tunnel to the plant room on -2
    t = TUNNEL
    o.append(box(t[0], t[1], z - 16, t[2], t[3], z, {"t": FLOOR_C, "*": CONC}))
    o.append(box(t[0], t[1], z + 128, t[2], t[3], z + 144, {"b": CONC, "*": CAULK}))
    o += wall("y", t[0], 16, t[1], t[3], z, z + 128, CONC) + wall("y", t[2] - 16, 16, t[1], t[3], z, z + 128, CONC)
    return o


def build(m):
    RUNS.clear()
    m.add(yard(), fences(), tower(), outposts(), shed())
    fence_models(m)
