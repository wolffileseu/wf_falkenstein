"""The brook in front of the west fence, the outfall in its bank and the sewer that runs below the yard into the server hall.

The brook comes out of a culvert under the north road and leaves through another one towards Wolfsgrund (map 2).
terrain.py cuts the bed with the functions in the first part, compound.py leaves the space below the yard open (HOLES)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import layout as L
from geom import wall
from mapfmt import CAULK, ROOT, Patch, Tex, box, hull, prism
from mats import CONC, GRATE, HAZARD, METAL, METAL_L, YELLOW, P, T

# --- brook ---------------------------------------------------------------------------
Y0, Y1 = -1408, 2368                       # the bed is open between the two culverts
CX, DEEP, WET = -2016, 14, 118            # middle, depth of the water, half width of the water (its edges lie in the banks)
MOUTH_X = -1936                            # front of the outfall
CUT = (-1920, 0, L.C[0], 128)              # no terrain here: the outfall stands in it
# behind the masonry at both ends the brook goes on underground, only to be seen: y of the masonry, direction, top of the masonry, height of the opening
ENDS = ((Y0, 1, 18, 66), (Y1, -1, 40, 44))
DEPTH = 320                                # length of these two culverts, as far as one can see through the bars
CUTS = [CUT, (-2112, Y0 - 64, -1920, Y0), (-2112, Y1, -1920, Y1 + 64)]


def middle(y):
    y = np.asarray(y, float)
    return CX + (22 * np.sin(y / 390.) + 12 * np.sin(y / 171.)) * np.clip(np.abs(y - 64) / 300 - .4, 0, 1)


def bed(y):
    return np.interp(y, (Y0, 0, 128, 1500, Y1), (-150, -136, -136, -86, -62))


def carve(X, Y, h):
    """Bed and banks: steep towards the fence, easy to climb on the other side, a ramp where the path comes down."""
    d, near = X - middle(Y), np.clip((np.abs(Y - 64) - 90) / 200, 0, 1)
    end = np.clip(1.5 - np.minimum(np.abs(Y - Y0), np.abs(Y - Y1)) / 170, 0, 1)            # in front of the masonry the bed is wide: no corner of the bank in the opening
    half = 44 + 58 * end
    # the edge of the water swings in and out, on both sides in its own way; straight at the outfall and the masonry
    swing = near * (1 - end)
    west_half = half + swing * (26 * np.sin(Y / 97. + 1) + 14 * np.sin(Y / 53.))
    east_half = half + swing * (20 * np.sin(Y / 83. + 4) + 11 * np.sin(Y / 47. + 2))
    west, east = np.maximum(-d - west_half, 0) * (.5 + .34 * near + .35 * end), np.maximum(d - east_half, 0) * (1.1 + .5 * end)
    west = west + np.maximum(-d - 330, 0) * (1.1 - .34 * near)                           # the bank ends at the hill instead of cutting through it
    q = bed(Y) + west + east
    q = np.where((Y >= 0) & (Y <= 128) & (X > CX) & (X <= CUT[0]), bed(Y), q)
    ok = (Y >= Y0) & (Y <= Y1) & (X < L.C[0] - 32)
    for y, face, top, _ in ENDS:                                                         # the ground meets the top of the masonry
        h = np.where((Y == y - 64 * face) & (X >= CUTS[1][0]) & (X <= CUTS[1][2]), np.minimum(h, top - 4), h)
    return np.where(ok, np.minimum(h, q), h), ok & (np.abs(d) < 60)


# --- sewer ---------------------------------------------------------------------------
# A square shell of caulk below the yard, and in it a round vault of curved surfaces with soft bends.
F, CEILING = L.Z[-1], -24                  # floor level with the server hall, ceiling below the slab of the yard
G = F - 8                                  # bottom of the gutter
AX, BX0, BX1 = L.C[0], -1568, -1440        # first leg from the fence, second leg
Y2 = (-328, -200)                          # third leg into the building
XM, YM = (BX0 + BX1) // 2, (Y2[0] + Y2[1]) // 2
C1, C2, R = (BX0 - 32, -32), (BX1 + 32, Y2[1] + 32), 96       # centres and radius of the two bends
CHAMBER = (-156, -76)                      # manhole chamber with flat walls in the second leg
NOOK = (-1696, -168, BX0, -64)
NOOK_DOOR = (-150, -82)
# space below the yard; the two small ones give the inner side of the bends room
POCKETS = [(BX0 - 48, -48, BX0 - 16, -16), (BX1 + 16, Y2[1] + 16, BX1 + 48, Y2[1] + 48)]
HOLES = [(AX, -16, BX1 + 16, 144), (BX0 - 16, Y2[0] - 16, BX1 + 16, -16), (BX1 + 16, Y2[0] - 16, L.BX, Y2[1] + 16),
         (NOOK[0] - 16, NOOK[1] - 16, BX0 - 16, NOOK[3] + 16), *POCKETS]
DOOR = (88, 216)                           # opening in the west wall of the basement, building coordinates
END = L.BX + 176                           # where the vault meets the aisle of the server hall
PASSAGE = [(L.C[0] - 144, 0, BX1, 128), (BX0, Y2[0], BX1, 0), (BX1, Y2[0], END, Y2[1]), NOOK]     # for the plans
SW = Tex(P + "sewer_wall", 0.125)          # 128 units per repeat, the waterline is painted at the floor
SF = Tex(P + "sewer_floor", 0.125)
SC = Tex(P + "sewer_ceil", 0.125)          # the same concrete without the waterline
RIM = Tex(P + "sewer_rim", 0.125)         # lip of the ribs, see tunnel()
RUST = Tex(P + "sewer_rust", 0.125)
RUST_OPEN = Tex(P + "sewer_rust_open", 0.125)     # the same without collision, for what is left of a grate
WATER, FLOW = P + "water", P + "sewer_water_"       # + direction of the current: w or n
HW, SPRING = 63, 32                        # half width of the vault, height where it starts to curve
# cross section as control points of a quadratic surface: offset from the middle, height, texture t
K = math.tan(math.pi / 8)
_q = [(-1, 0), (-1, K), (-math.sqrt(.5), math.sqrt(.5)), (-K, 1), (0, 1)]
_q += [(-a, b) for a, b in _q[-2::-1]]
SECTION = [(-HW, 0, .9375), (-HW, SPRING / 2, .8)] + [(HW * a, SPRING + HW * b, .70 - .68 * (1 - abs(i - 4) / 4)) for i, (a, b) in enumerate(_q)] \
    + [(HW, SPRING / 2, .8), (HW, 0, .9375)]


def height(v, hw=HW, spring=SPRING):
    """Height of the vault above the floor, v off the middle."""
    return spring + math.sqrt(max(hw * hw - v * v, 0))


def vault(path, s0=0.):
    """Curved surface over three or five rings (point, direction to the right, texture s)."""
    grid = [[(x + rx * v, y + ry * v, F + z, s / 128, t) for (x, y), (rx, ry), s in path] for v, z, t in SECTION[::-1]]
    return Patch(grid, P + "sewer_vault")


def straight(axis, a, b, at):
    """Vault from a to b, a < b."""
    rings = []
    for u in (a, (a + b) / 2, b):
        rings.append(((u, at), (0, -1), u) if axis == "x" else ((at, u), (-1, 0), -u))
    o = [vault(rings if axis == "x" else rings[::-1])]
    for side in (-1, 1):                                          # collision for the navigation, just behind the surface
        pt = (lambda u, v, z: (u, at + side * v, z)) if axis == "x" else (lambda u, v, z: (at + side * v, u, z))
        o.append(hull([pt(u, v, z) for u in (a, b) for v, z in ((64, CEILING), (32, CEILING), (64, CEILING - 32))], "common/clip", True))
    return o


def bend(c, a0, a1):
    """Quarter of a ring around c; the angle runs with the water's edge on the left."""
    rings, mid = [], (a0 + a1) / 2
    k = 1 / math.cos(math.pi / 8)
    for i, (ang, q) in enumerate(((a0, 1), ((a0 * 3 + a1) / 4, k), (mid, 1), ((a0 + a1 * 3) / 4, k), (a1, 1))):
        u, w = math.cos(ang), math.sin(ang)
        sg = 1 if a1 < a0 else -1                                  # right hand side: towards the centre when turning right
        rings.append(((c[0] + R * q * u, c[1] + R * q * w), (-u * q * sg, -w * q * sg), i * R * math.pi / 8))
    o, n = [vault(rings)], 8
    cor = (c[0] + 160 * (1 if math.cos(mid) > 0 else -1), c[1] + 160 * (1 if math.sin(mid) > 0 else -1))
    ring = lambda rad: [(round(c[0] + rad * math.cos(a0 + (a1 - a0) * i / n)), round(c[1] + rad * math.sin(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    ccw = lambda p: p if (p[1][0] - p[0][0]) * (p[2][1] - p[0][1]) - (p[1][1] - p[0][1]) * (p[2][0] - p[0][0]) > 0 else p[::-1]
    fan = lambda centre, q, z0, z1, t: [prism(ccw([centre, a, b]), z0, z1, t, True) for a, b in zip(q, q[1:])]
    o += fan(cor, ring(162), F, CEILING, "common/clip") + fan(c, ring(30), F, CEILING, "common/clip")
    # floor: benches inside and outside of the gutter
    out = ring(112)
    o += fan(c, ring(80), G, F, SF) + fan(cor, out, G, F, SF)
    for e in (out[0], out[-1]):
        d = max((abs(e[0] - cor[0]), 0), (abs(e[1] - cor[1]), 1))[1]
        far = (e[0], cor[1]) if d == 0 else (cor[0], e[1])
        o.append(prism(ccw([cor, e, far]), G, F, SF, True))
    return o


def rib(axis, a, b, at, hw=58, spring=33, tex=SW, detail=True, z1=CEILING, w=64):
    """Frame that fills the square shell around an arch: covers the ends of the curved surfaces."""
    n = 14
    vs = [round(hw * math.cos(math.pi * k / n)) for k in range(n + 1)][::-1]
    pt = (lambda u, v, z: (u, at + v, z)) if axis == "x" else (lambda u, v, z: (at + v, u, z))
    o = []
    for side in (-1, 1) if hw < w else ():
        o.append(hull([pt(u, side * v, z) for u in (a, b) for v in (hw, w) for z in (G, z1)], tex, detail))
    for v0, v1 in zip(vs, vs[1:]):
        h0, h1 = (F + round(height(v, hw, spring)) for v in (v0, v1))
        def face(n):                                              # seen from below the picture of the wall would lie on its side, waterline and all
            t = tex(n) if callable(tex) else tex
            return SC if t is SW and n[2] < 0 and abs(n[2]) >= max(abs(n[0]), abs(n[1])) else t
        o.append(hull([pt(u, v, z) for u in (a, b) for v, h in ((v0, h0), (v1, h1)) for z in (h, z1)], face, detail))
    return o


def lamp(m, x, y, light, color, power=150, axis="x"):
    a, b = (14, 6) if axis == "x" else (6, 14)
    m.add(box(x - a, y - b, CEILING - 5, x + a, y + b, CEILING, {"b": T(light, fit=(1, 1)), "*": T("lamp_housing_dim", 0.25)}, True))
    m.ent("light", origin=(x, y, CEILING - 26), light=power, spawnflags=3, _color=color)


def pipe(x, y0, y1, z, r, tex):
    q = [(r * math.cos(math.pi / 8 + k * math.pi / 4), r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    return hull([(round(x + a), y, round(z + b)) for y in (y0, y1) for a, b in q], tex, True)


def outfall(m):
    x0, x1, up = MOUTH_X, AX, 4
    o = [box(x0, -64, -210, x1, 192, G, SF, True)]
    o += [box(x0, -64, G, x1, 0, up, SW, True), box(x0, 128, G, x1, 192, up, SW, True), box(x0, 0, CEILING, x1, 128, up, SW, True)]
    o += rib("x", x0, x0 + 26, 64, 60, 34)
    # raised ring around the opening
    ring = [(64 + rr * math.cos(math.pi * k / 14), F + 34 + rr * math.sin(math.pi * k / 14)) for rr in (60, 72) for k in range(15)]
    for k in range(14):
        q = [ring[k], ring[k + 1], ring[k + 15], ring[k + 16]]
        o.append(hull([(x, round(y), round(z)) for x in (x0 - 4, x0) for y, z in q], CONC, True))
    for a, b in ((-8, 4), (124, 136)):
        o.append(box(x0 - 4, a, G - 10, x0, b, F + 34, CONC, True))
    o.append(box(x0 - 6, -70, up, x0 + 10, 198, up + 6, CONC, True))                       # coping
    for y in range(-62, 200, 42):
        o.append(box(x0, y - 2, up + 6, x0 + 4, y + 2, up + 44, METAL, True))
    for z in (24, 44):
        o.append(hull([(x0 + 2 + round(2.4 * math.cos(k * math.pi / 3)), y, up + z + round(2.4 * math.sin(k * math.pi / 3))) for y in (-64, 194) for k in range(6)], METAL, True))
    o.append(box(x0, -64, up + 48, x0 + 4, 194, up + 96, "common/clip", True))
    m.add(o)


def tunnel(m):
    o, S = [], SW
    lo = L.Z_BOTTOM
    for h in HOLES:
        o.append(box(h[0], h[1], lo, h[2], h[3], G, {"t": SF, "*": CAULK}))
    c0, c1 = BX0, BX1
    w = lambda ax, at, a, b, ops=(): o.extend(wall(ax, at, 16, a, b, G, -16, S, ops))
    w("x", -16, AX, c0 - 32); w("x", 128, AX, c1 + 16)
    w("y", c0 - 48, -48, -16); w("x", -48, c0 - 32, c0)                                    # pocket of the first bend
    w("y", c1, Y2[1] + 32, 128); w("y", c0 - 16, Y2[0], -48, [(*NOOK_DOOR, G, F + 86)])
    w("y", c1 + 32, Y2[1] + 16, Y2[1] + 48); w("x", Y2[1] + 32, c1 + 16, c1 + 32)          # pocket of the second bend
    w("x", Y2[0] - 16, c0 - 16, L.BX); w("x", Y2[1], c1 + 32, L.BX)
    w("y", NOOK[0] - 16, NOOK[1] - 16, NOOK[3] + 16)
    w("x", NOOK[1] - 16, NOOK[0], c0 - 16); w("x", NOOK[3], NOOK[0], c0 - 16)
    for a, b, c, d in ((AX, 0, c1, 128), (c0, Y2[0], c1, 0), (c1, Y2[0], L.BX, Y2[1]), (NOOK[0], NOOK[1], c0 - 16, NOOK[3]),
                       (c0 - 32, -32, c0, 0), (c1, Y2[1], c1 + 32, Y2[1] + 32)):
        o.append(box(a, b, CEILING, c, d, -16, SC))
    # vault from the outfall to the server hall
    o += straight("x", MOUTH_X + 24, C1[0], 64) + bend(C1, math.pi / 2, 0)
    o += straight("y", CHAMBER[1], C1[1], XM) + straight("y", C2[1], CHAMBER[0], XM)
    o += bend(C2, math.pi, 1.5 * math.pi) + straight("x", C2[0], END - 6, YM)
    for y, s in ((CHAMBER[1], 1), (CHAMBER[0] - 6, -1)):              # an even lip; towards the vault it has a fixed brightness, its lightmap would be black
        o += rib("y", y, y + 6, XM, HW - 3, SPRING, lambda n, s=s: RIM if n[1] * s > .9 * math.hypot(*n) else SW)
    o += rib("x", L.BX - 4, L.BX + 2, YM, HW + 1, SPRING)                                      # joint at the wall of the building
    o += rib("x", END - 16, END, YM, 60, 33, lambda n: T("hazard", 0.25) if n[0] > .9 * math.hypot(*n) else CONC)
    # benches on both sides of the gutter in the straight parts
    x0, gx, gy = MOUTH_X, (XM - 16, XM + 16), (YM - 16, YM + 16)
    drain = L.BX - 24
    for a, b, c, d in ((x0, 0, C1[0], 48), (x0, 80, C1[0], 128), (c0, C2[1], gx[0], C1[1]), (gx[1], C2[1], c1, C1[1]),
                       (C2[0], Y2[0], drain, gy[0]), (C2[0], gy[1], drain, Y2[1]), (drain, Y2[0], L.BX, Y2[1]), (NOOK[0], NOOK[1], c0, NOOK[3])):
        o.append(box(a, b, G, c, d, F, SF, True))
    for a, b, c, d, way in ((x0, 48, C1[0], 80, "w"), (C1[0], C1[1], gx[1], 80, "w"), (gx[0], C2[1], gx[1], C1[1], "n"), (gx[0], gy[0], C2[0], C2[1], "n"), (C2[0], gy[0], drain, gy[1], "w")):
        o.append(box(a, b, G + 1, c, d, F - 3, {"t": FLOW + way, "*": "common/nodrawnonsolid"}, True))
    o.append(box(drain - 20, gy[0], F - 2, drain, gy[1], F, GRATE, True))                  # floor drain of the server hall
    # chamber: rungs under the manhole
    for z in range(F + 14, CEILING - 4, 14):
        o.append(box(c1 - 5, -106, z, c1 - 3, -84, z + 2, METAL_L, True))
        o += [box(c1 - 3, yy, z, c1, yy + 2, z + 2, METAL_L, True) for yy in (-106, -86)]      # held in the wall
    ring = lambda x, y, rad, n=12: [(round(x + rad * math.cos(k * 2 * math.pi / n)), round(y + rad * math.sin(k * 2 * math.pi / n))) for k in range(n)]
    o.append(prism(ring(c1 - 30, -96, 20, 16), CEILING - 2, CEILING, CONC, True))         # concrete frame with the iron cover in it
    o.append(prism(ring(c1 - 30, -96, 16, 16), CEILING - 3, CEILING - 2, METAL, True))
    m.add(o)
    lamp(m, -1700, 64, "light_warm", "1 0.94 0.84", 130)
    lamp(m, XM, sum(CHAMBER) // 2, "light_warm", "1 0.94 0.84", 170, "y")
    lamp(m, C2[0] + 20, YM, "light_warm", "1 0.94 0.84", 130)
    lamp(m, L.BX + 40, YM, "light_cold", "0.62 0.85 1", 130)


def underground():
    """Room the two culverts need below the terrain: x0, y0, x1, y1, z."""
    o = []
    for y, face, _, _ in ENDS:
        x, (a, b) = int(round(float(middle(y)))), sorted((y - face * 64, y - face * (64 + DEPTH)))
        o.append((x - 80, a, x + 80, b, int(bed(y)) - 24))
    return o


def culvert(m, x, y, face, opening):
    """The brook below the hill: walls, a lamp some way in, then darkness."""
    wt, w, y0, y1 = int(bed(y)), 60, y - face * 64, y - face * (64 + DEPTH)
    a, b, wall = *sorted((y0, y1)), {"e": SW, "w": SW, "*": CAULK}
    o = [box(x - w - 16, a, wt - 4, x - w, b, wt + opening, wall, True), box(x + w, a, wt - 4, x + w + 16, b, wt + opening, wall, True),
         box(x - w - 16, a, wt - 20, x + w + 16, b, wt - 4, {"t": SF, "*": CAULK}, True), box(x - w - 16, a, wt + opening, x + w + 16, b, wt + opening + 14, {"b": SC, "*": CAULK}, True)]
    p, q = y - face * 40, y1
    for s in (-1, 1):
        o.append(hull([(x + s * (w - u), yy, wt + opening - v) for yy in (p, q) for u, v in ((0, 0), (34, 0), (0, 26))], SW, True))
        for d in range(112, DEPTH, 112):                                                   # joints of the pieces it is made of
            r = (y0 - face * d, y0 - face * (d + 8))
            o.append(hull([(x + s * u, yy, wt + v) for yy in r for u, v in ((w, -4), (w - 4, -4), (w, opening - 26), (w - 4, opening - 27))], CONC, True))
            o.append(hull([(x + s * u, yy, wt + v) for yy in r for u, v in ((w, opening - 26), (w - 4, opening - 28), (26, opening), (25, opening - 4))], CONC, True))
    for d in range(112, DEPTH, 112):
        c, e = sorted((y0 - face * d, y0 - face * (d + 8)))
        o.append(box(x - 26, c, wt + opening - 4, x + 26, e, wt + opening, CONC, True))
    c, e = sorted((y1, y1 + face * 8))
    o.append(box(x - w, c, wt - 4, x + w, e, wt + opening, {side: P + "black" for side in ("n", "s")} | {"*": CAULK}, True))
    ly, lz = y0 - face * 160, wt + opening
    o.append(box(x - 5, ly - 12, lz - 4, x + 5, ly + 12, lz, {"b": T("light_warm", 0.25), "*": METAL}, True))
    m.add(o)
    m.ent("light", origin=(x, ly, lz - 14), light=80, spawnflags=3, _color="1 0.86 0.62")
    c, e = sorted((y - face * 36, y1))
    m.add(box(x - w, c, wt - 4, x + w, e, wt + DEEP, {"t": WATER, "*": "common/nodrawwater"}, True))


def portal(m, y, face, top, opening):
    """Masonry where the road crosses the brook; face: +1 looks north, -1 looks south."""
    x, zb = int(round(float(middle(y)))), int(bed(y)) - 60
    a, b = sorted((y + face * 8, y - face * 64))
    w, SW_ = 60, SC                                                   # up there the painted waterline would sit high above the water
    wt = int(bed(y))
    o = [box(x - 190, a, zb, x - w, b, top, SW_, True), box(x + w, a, zb, x + 190, b, top, SW_, True), box(x - w, a, wt + opening, x + w, b, top, SW_, True)]
    front = y + face * 8
    for s in (-1, 1):                                                                      # round the corners of the opening
        o.append(hull([(x + s * (w - u), yy, wt + opening - v) for yy in (front, y - face * 40) for u, v in ((0, 0), (34, 0), (0, 26))], SW_, True))
    o.append(box(x - 196, min(front, front + face * 6), top, x + 196, max(front, front + face * 6), top + 6, CONC, True))
    for k in range(-4, 5):                                                                 # trash rack
        o.append(box(x + 13 * k - 1, y - 2, wt - 6, x + 13 * k + 1, y, wt + opening, METAL, True))
    m.add(o)
    culvert(m, x, y, face, opening)
    return x, front, wt


def text(m, name, r, side):
    """Lettering a finger's breadth in front of a wall."""
    m.add(box(*r, {side: Tex(P + name, fit=(1, 1)), "*": "common/nodrawnonsolid"}, True))


def build(m, terrain):
    ys = [Y0 - 36, *range(Y0 + 64, Y1, 128), Y1 + 36]                                     # goes on in culvert()
    nw = "common/nodrawwater"
    east = lambda y: MOUTH_X if y == 64 else round(float(middle(y))) + WET              # at the outfall it ends where the gutter begins
    assert 64 in ys
    for a, b in zip(ys, ys[1:]):
        xa, xb = round(float(middle(a))), round(float(middle(b)))
        za, zb = round(float(bed(a))) + DEEP, round(float(bed(b))) + DEEP
        pts = [(x, y, z) for x, y, z in ((xa - WET, a, za), (east(a), a, za), (xb - WET, b, zb), (east(b), b, zb))]
        m.add(hull(pts + [(x, y, -200) for x, y, _ in pts], lambda n: WATER if n[2] > 0 else nw, True))
    outfall(m)
    tunnel(m)
    xs, fs, zs = portal(m, *ENDS[0])
    portal(m, *ENDS[1])
    # letters on the masonry: where the water goes
    text(m, "txt_wolfsgrund", (xs - 104, fs, zs + 82, xs + 104, fs + 1, zs + 134), "n")
    text(m, "txt_hall", (BX1 - 1, -153, F + 56, BX1, -109, F + 67), "w")
    text(m, "txt_brook", (BX1 - 1, -153, F + 40, BX1, -109, F + 51), "w")
    # stones in the bed and at the edge of the water
    rng, rel = np.random.default_rng(64), "models/mapobjects/wf_falkenstein/"
    y = Y0 + 70.
    while y < Y1 - 60:
        if abs(y - 64) > 150:
            s, k = rng.choice((-1, 1)), rng.uniform(.28, .62)
            x = float(middle(y)) + s * rng.uniform(30, 66)
            z = min(terrain.z_at(x + a * 45 * k, y + b * 45 * k) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))      # lowest ground below it
            m.ent("misc_model", origin=(round(x), round(y), round(z - 14 * k)), angle=int(rng.integers(360)), modelscale=round(k, 2), model=f"{rel}{rng.choice(('rock_a', 'rock_b'))}.md3")
        y += rng.uniform(45, 150)
    # the edge of the water: gravel stones half in it, tufts and a few bushes on the bank above. Clear of the path down to the outfall.
    rng = np.random.default_rng(1012)
    for s in (-1, 1):
        y = Y0 + 90.
        while y < Y1 - 80:
            if not -60 < y < 190:
                x = float(middle(y)) + s * WET
                while abs(x - float(middle(y))) > 40 and terrain.z_at(x, y) > float(bed(y)) + DEEP:      # where the ground comes out of the water
                    x -= s * 4
                kind = rng.choice(("rock_a", "rock_b", "grass_tuft", "bush_b"), p=(.27, .30, .35, .08))
                if kind[:4] == "rock":
                    k, x, sink = rng.uniform(.14, .38), x + s * rng.uniform(-10, 10), 9
                else:
                    k, x, sink = rng.uniform(.6, 1.1) * (1 if kind[0] == "g" else .6), x + s * rng.uniform(14, 44), 3
                if x < L.C[0] - 70:
                    z = min(terrain.z_at(x + a * 30 * k, y + b * 30 * k) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
                    m.ent("misc_model", origin=(round(x), round(y), round(z - sink * k)), angle=int(rng.integers(360)), modelscale=round(k, 2), model=f"{rel}{kind}.md3")
            y += rng.uniform(16, 52)
    nook(m)


def nook(m):
    """Somebody has moved in: a line out of the server hall ends at an old PC."""
    x0, y0, x1, y1 = NOOK
    rel, z = "models/mapobjects/wf_falkenstein/", F
    put = lambda n, x, y, zz=z, yaw=0, **k: m.ent("misc_model", origin=(x, y, zz), angle=yaw, model=f"{rel}{n}.md3", **k)
    m.add(box(x0 + 2, y0 + 30, z + 24, x0 + 34, y0 + 90, z + 27, T("wood_plank", 0.25), True))                 # board on two crates
    for y in (y0 + 32, y0 + 70):
        m.add(box(x0 + 6, y, z, x0 + 30, y + 18, z + 24, T("wood_plank", 0.25), True))
    put("retro_pc", x0 + 18, y0 + 56, z + 27)
    put("sleeping_bag", x1 - 66, y1 - 42)
    put("energy_can_mess", x0 + 44, y0 + 16)
    put("pizza_boxes", x1 - 40, y0 + 54)
    text(m, "txt_nook", (x0, y0 + 14, z + 58, x0 + 1, y0 + 98, z + 79), "e")
    m.ent("light", origin=(x0 + 52, y0 + 56, z + 52), light=90, spawnflags=3, _color="0.5 0.85 1")
    m.ent("light", origin=(x0 + 86, y0 + 60, CEILING - 14), light=60, spawnflags=3, _color="1 0.72 0.42")
    m.add(box(x0 + 80, y0 + 54, CEILING - 4, x0 + 92, y0 + 66, CEILING, {"b": T("light_warm", 0.25), "*": METAL}, True))
    # the network cable: along the foot of the vault into the building
    c, q = T("metal_dark", 0.25), [(BX0 + 4, NOOK_DOOR[0]), (BX0 + 4, C2[1])]
    q += [(round(C2[0] - 158 * math.cos(k * math.pi / 16)), round(C2[1] - 158 * math.sin(k * math.pi / 16))) for k in range(1, 9)] + [(END - 16, Y2[0] + 3)]
    for (ax, ay), (bx, by) in zip(q, q[1:]):
        n = math.hypot(bx - ax, by - ay)
        ux, uy = (by - ay) / n * 1.5, -(bx - ax) / n * 1.5
        pts = {(round(x + e * ux), round(y + e * uy), z) for x, y in ((ax, ay), (bx, by)) for e in (-1, 1) for z in (F, F + 3)}
        m.add(hull(list(pts), c, True))
    # and its only inhabitant, bobbing on the water
    x, y, h = XM, -56, F - 3
    m.ent("func_bobbing", [box(x - 4, y - 4, h, x + 4, y + 4, h + 8, "common/nodrawnonsolid"), box(x - 1, y - 1, h, x + 1, y + 1, h + 2, "common/origin")],
          model2=f"{rel}rubber_duck.md3", height=1, speed=3, spawnflags=0)


# --- pictures ------------------------------------------------------------------------
def textures():
    """Wet concrete from the CC0 photos of Poly Haven, with a waterline, lime and algae."""
    from photo import periodic, photo
    src, out = ROOT / "build/downloads/polyhaven/diff", ROOT / "src/textures/wf_falkenstein"
    N = 1024
    img = lambda n: np.asarray(Image.open(src / f"{n}.jpg").convert("RGB").resize((N, N), Image.LANCZOS), float)
    row = np.arange(N)[:, None]
    n1, n2 = periodic(N, N, 60, 5), periodic(N, N, 14, 9)
    n1, n2 = n1 / np.abs(n1).max(), n2 / np.abs(n2).max()
    a = img("concrete_wall_006")
    a = a / a.mean() * 104 * np.array([1.02, 1., .93])
    level = 960 - 230 - 60 * n1 - 26 * n2                                      # floor at 960, the damp reaches up to 230
    wet = np.clip((row - level) / 70, 0, 1) * np.where(row > 992, 0, 1)
    moss = img("mossy_rock"); moss = moss / moss.mean() * 62 * np.array([.92, 1.08, .7])
    grow = np.clip((row - (level + 120)) / 60, 0, 1) * np.clip(.55 + 1.6 * n2, 0, 1) * np.where(row > 992, 0, 1)
    a = a * (1 - .45 * wet[..., None])
    a = a * (1 - .75 * grow[..., None]) + moss * .75 * grow[..., None]
    lime = np.exp(-((row - level) / 9) ** 2) * np.clip(.4 + n2, 0, 1)
    a += 34 * lime[..., None]
    joint = np.zeros((N, N))
    for x in (0, 512):
        joint = np.maximum(joint, np.exp(-(((np.arange(N) - x + N // 2) % N - N // 2) / 3.) ** 2)[None])
    a *= 1 - .55 * joint[..., None]
    plain = img("concrete_wall_006"); plain = plain / plain.mean() * 92 * np.array([1.02, 1., .93]) * (1 - .3 * np.clip(.4 + n1, 0, 1)[..., None])
    Image.fromarray(np.clip(plain, 0, 255).astype(np.uint8)).save(out / "sewer_ceil.tga")
    iron = img("rusty_metal_02"); iron = iron / iron.mean() * 70
    Image.fromarray(np.clip(iron, 0, 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(out / "sewer_rust.tga")
    rust = np.zeros((N, N))
    rng = np.random.default_rng(3)
    for x in rng.integers(0, N, 7):                                            # rust and lime run down from the joints
        w, le = rng.uniform(5, 14), rng.uniform(200, 560)
        s = np.exp(-(((np.arange(N) - x + 20 * n1[500] + N // 2) % N - N // 2) / w) ** 2)[None] * np.clip(1 - (row - 192) / le, 0, 1) * (row >= 192)
        rust = np.maximum(rust, s)
    a = a * (1 - .5 * rust[..., None]) + np.array([92, 56, 30]) * .5 * rust[..., None]
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(out / "sewer_wall.tga")
    b = img("concrete_floor_worn_001")
    b = b / b.mean() * 74 * np.array([1., .99, .9])
    pud = np.clip(.5 + .7 * n1 + .25 * n2, 0, 1)
    b = b * (1 - .3 * pud[..., None])
    b = b * (1 - .25 * np.clip(n2, 0, 1)[..., None]) + moss * .25 * np.clip(n2, 0, 1)[..., None]
    Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).save(out / "sewer_floor.tga")
    Image.new("RGB", (16, 16), (3, 3, 3)).save(out / "black.tga")
    # water: dark, with ripples
    M = 512
    r = sum(periodic(M, M, s, 20 + s) * w for s, w in ((22, 1.), (9, .5), (4, .22)))
    gx, gy = (np.roll(r, -1, 1) - np.roll(r, 1, 1)), (np.roll(r, -1, 0) - np.roll(r, 1, 0))
    li = (gx + 1.4 * gy); li /= np.abs(li).max()
    c = np.array([34, 46, 47.]) * (1 + .5 * (r / np.abs(r).max())[..., None]) + 120 * np.clip(li, 0, 1)[..., None] ** 1.6
    al = np.clip(160 + 80 * np.clip(li, 0, 1), 0, 255)
    Image.fromarray(np.dstack([np.clip(c, 0, 255), al]).astype(np.uint8), "RGBA").save(out / "water.tga")
    # stencilled and brushed letters with holes
    noise = np.random.default_rng(1).random((128, 512))
    noise = np.asarray(Image.fromarray((noise * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), float)
    for name, t, col, f in (("txt_wolfsgrund", "WOLFSGRUND 4 km", (244, 236, 214), "arialbd.ttf"), ("txt_hall", "HALLE \u2192", (240, 196, 60), "arialbd.ttf"),
                            ("txt_brook", "\u2190 BACH", (236, 230, 210), "arialbd.ttf"), ("txt_nook", "PING 3 ms :)", (92, 190, 170), "segoepr.ttf")):
        im = Image.new("L", (512, 128))
        d = ImageDraw.Draw(im)
        s = 122
        while d.textlength(t, font=ImageFont.truetype(f, s)) > 490:
            s -= 1
        d.text((256, 64), t, font=ImageFont.truetype(f, s), fill=255, anchor="mm")
        if name in ("txt_hall", "txt_brook"):                                   # stencilled arrow, the one of the font is too thin
            im = Image.new("L", (512, 128))
            d = ImageDraw.Draw(im)
            f0, word, right = ImageFont.truetype(f, 104), t.strip("\u2190\u2192 "), name == "txt_hall"
            d.text((12 if right else 500, 64), word, font=f0, fill=255, anchor="lm" if right else "rm")
            e = [(360, 54), (424, 54), (424, 26), (496, 64), (424, 102), (424, 74), (360, 74)]
            d.polygon(e if right else [(512 - x, y) for x, y in e], fill=255)
        al = np.asarray(im, float) * (noise > 100)
        Image.fromarray(np.dstack([np.full((128, 512, 3), col), al]).astype(np.uint8), "RGBA").save(out / f"{name}.tga")


if __name__ == "__main__":
    textures()
