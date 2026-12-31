"""Main building, all levels. Built in local coordinates, then moved to (BX, BY)."""
import layout as L
import sewer
from geom import flight, offset, slab, subtract, wall
from mapfmt import CAULK, Tex, box, hull, prism
from mats import *

W, H = L.BW, L.BL
O, I = L.OW, L.IW
X0, X1, Y0, Y1 = O, W - O, O, H - O          # interior bounds: 32..1376, 32..2016
D = L.DOOR_H
BY0, BY1 = L.BAND
Z = L.Z

# Openings are (u0, u1, z0, z1); windows are collected so glass can be added.
WINDOWS = []          # (axis, at, thick, u0, u1, z0, z1, breakable)
DOORS = []            # (name, x0, y0, z0, x1, y1, z1, kind) consumed by gameplay.py


def win(axis, at, u0, u1, lvl, sill=40, top=136, breakable=True):
    WINDOWS.append((axis, at, O, u0, u1, Z[lvl] + sill, Z[lvl] + top, breakable))
    return (u0, u1, Z[lvl] + sill, Z[lvl] + top)


def shell():
    """Outer walls from -2 up to the parapet."""
    out = []
    lo, hi = Z[-2] - 16, Z[3] + 40
    east = [(920, 1176, Z[0], Z[0] + 144),                                    # entrance (sketch 04)
            win("y", W - O, 1519, 1755, 0), win("y", W - O, 152, 329, 0),      # sketch 04
            win("y", W - O, 1628, 1863, 2), win("y", W - O, 876, 1116, 2), win("y", W - O, 166, 447, 2),  # sketch 05
            win("y", W - O, 1628, 1863, 1), win("y", W - O, 920, 1112, 1), win("y", W - O, 166, 447, 1)]   # sketch 02
    south = [win("x", 0, 317, 474, 2), win("x", 0, 1104, 1275, 2),             # sketch 05
             win("x", 0, 1040, 1232, 1)]                                       # sketch 02
    west = [(1000, 1096, Z[1], Z[1] + D)]                                      # fire exit on +1
    west_basement = [(*sewer.DOOR, Z[-1], sewer.CEILING)]                      # from the sewer
    south_basement = [(64, 192, Z[-2], Z[-2] + 128)]                           # service tunnel

    def side(axis, at, u0, u1, ops, out_key, in_key, below=()):
        res = []
        # below ground: concrete both sides; above: facade outside, paint inside
        res += wall(axis, at, O, u0, u1, lo, -16, {out_key: CAULK, in_key: CONC, "*": CONC}, below)
        res += wall(axis, at, O, u0, u1, -16, Z[0] - 16, {out_key: PLINTH, in_key: CONC, "*": PLINTH})
        res += wall(axis, at, O, u0, u1, Z[0] - 16, Z[3] - 16, {out_key: SIDING, in_key: WALL, "*": EXT_TRIM}, ops)
        res += wall(axis, at, O, u0, u1, Z[3] - 16, hi, {out_key: EXT_TRIM, in_key: EXT_TRIM, "t": EXT_TRIM, "*": EXT_TRIM})
        return res
    out += side("y", 0, 0, H, west, "w", "e", west_basement)
    out += side("y", W - O, 0, H, east, "e", "w")
    out += side("x", 0, O, W - O, south, "s", "n", south_basement)
    out += side("x", H - O, O, W - O, [], "n", "s")
    # metal coping on the parapet and rain pipes at the corners
    for a, b, c, d in ((-6, -6, W + 6, 0), (-6, H, W + 6, H + 6), (-6, 0, 0, H), (W, 0, W + 6, H)):
        out.append(box(a, b, hi - 10, c, d, hi + 2, METAL_L, True))
    for x, y in ((W, 40), (W, H - 48), (32, -8), (W - 48, -8), (-8, 40), (-8, H - 48), (32, H), (W - 48, H)):
        out.append(box(x, y, Z[0] - 90, x + 8, y + 8, hi - 10, METAL_L, True))
        for z in (Z[0] + 40, Z[1] + 40, Z[2] + 40):
            out.append(box(x - 1, y - 1, z, x + 9, y + 9, z + 4, METAL, True))
    # north and west face have no windows: posts and bands of sheet metal part the large surface
    trim = T("metal_soft", 0.25)
    for u in range(340, H - 100, 340):
        if not 900 < u < 1150:
            out.append(box(-2, u, Z[0] - 16, 0, u + 8, Z[3] - 16, trim, True))
    for u in range(330, W - 100, 330):
        out.append(box(u, H, Z[0] - 16, u + 8, H + 2, Z[3] - 16, trim, True))
    for z in (Z[1] - 20, Z[2] - 20):
        out += [box(-3, 60, z, 0, 920, z + 8, trim, True), box(-3, 1132, z, 0, H - 60, z + 8, trim, True), box(60, H, z, W - 70, H + 3, z + 8, trim, True)]
    # ladder to the roof beside the rain pipe; the locked cover "pipe_block" (gameplay.py) keeps it closed until the mantrap is open
    out += ladder("y", H, PIPE_X, 0, hi + 8, face=1)
    return out


def corner_stairs(z_from, levels):
    """Dog-leg stairs in both rear corners (sketch 04 arrows, sketch 05 two flights)."""
    out = []
    n = L.STEPS // 2
    for south in (False, True):
        for k in range(levels):
            z = z_from + k * L.FH
            solid = z if k == 0 else None
            # outer lane climbs west, landing at the west wall, inner lane climbs back east
            oy = (Y1 - 104, Y1) if not south else (Y0, Y0 + 104)
            iy = (Y1 - 216, Y1 - 112) if not south else (Y0 + 112, Y0 + 216)
            for i in range(n):
                zt = z + (i + 1) * 12
                x1 = 272 - i * 16
                out.append(box(x1 - 16, oy[0], solid if solid is not None else zt - 24, x1, oy[1], zt,
                               {"t": STEP, "*": CONC}, True))
                zt2 = z + 108 + (i + 1) * 12
                xa = 128 + i * 16
                out.append(box(xa, iy[0], zt2 - 24, xa + 16, iy[1], zt2, {"t": STEP, "*": CONC}, True))
            ya, yb = (Y1 - 216, Y1) if not south else (Y0, Y0 + 216)
            out.append(box(X0, ya, z + 92, 128, yb, z + 108, {"t": STEP, "*": CONC}, True))
            if k == 0:                       # lining: the light of the camps below must not bleed into the wall above the landing
                top, wy, fine = z + 92 + L.FH, (Y1 - 1, Y1) if not south else (Y0, Y0 + 1), T("int_wall_fine")       # small luxels: nothing seeps in from below
                out.append(box(X0, ya, z + 108, X0 + 1, yb, top, {"*": fine}, True))
                out.append(box(X0 + 1, wy[0], z + 108, 128, wy[1], top, {"*": fine}, True))
                for i in range(n):           # and beside the steps in front of it
                    x1 = 272 - i * 16
                    zb, zt, face = z + (i + 1) * 12, z + (i + 1) * 12 + L.FH - 24, wy[0] if not south else wy[1]     # up to the next flight
                    back = wy[1] if not south else wy[0]
                    if i:
                        out.append(box(x1 - 16, wy[0], zb, x1, wy[1], min(zt, z + L.FH - 16), {"*": fine}, True))
                    else:                    # runs out without an edge
                        out.append(hull([(x, y, h) for x, y in ((x1 - 16, face), (x1 - 16, back), (x1, back)) for h in (zb, z + L.FH - 16)], fine, True))
            # divider between the lanes
            dy = (Y1 - 112, Y1 - 104) if not south else (Y0 + 104, Y0 + 112)
            out.append(box(128, dy[0], z, 272, dy[1], z + 216 + (40 if k == levels - 1 else 0),
                           {"*": CONC}, True))
    return out


STAIR_N = (X0, Y1 - 216, 272, Y1)
STAIR_S = (X0, Y0, 272, Y0 + 216)
CENTRAL = (728, 972, 1016, 1132)
DOWN = (72, 1136, 256, 1232)                 # upper flight to -1
HATCH = (760, Y1 - 80, 840, Y1 - 8)           # roof hatch above the ladder


def rail(x0, y0, x1, y1, z, h=40):
    """Railing: solid low panel with a bar on top."""
    return [box(x0, y0, z, x1, y1, z + h - 6, GRATE, True), box(x0, y0, z + h - 6, x1, y1, z + h, YELLOW, True)]


def skirt(axis, at, thick, u0, u1, z, ops=(), holes=(), sides=(0, 1), tex=T("skirting", 0.25)):
    """Skirting board on the given sides of a wall, left out at its openings and above holes in the floor."""
    o = []
    for s in sides:
        c0, c1 = (at - 1, at) if s == 0 else (at + thick, at + thick + 1)
        strip = (u0, c0, u1, c1) if axis == "x" else (c0, u0, c1, u1)
        cut = [(a - 1, c0, b + 1, c1) if axis == "x" else (c0, a - 1, c1, b + 1) for a, b in ops] + list(holes)
        o += [box(a, b, z, c, d, z + 6, tex, True) for a, b, c, d in subtract(strip, cut) if c - a >= 1 and d - b >= 1]
    return o


def shell_skirt(z, holes=(), west=(), east=()):
    return skirt("x", Y0, 0, X0, X1, z, (), holes, (1,)) + skirt("x", Y1, 0, X0, X1, z, (), holes, (0,)) \
        + skirt("y", X0, 0, Y0, Y1, z, west, holes, (1,)) + skirt("y", X1, 0, Y0, Y1, z, east, holes, (0,))


def lining(axis, at, thick, a, b, z):
    """Steel lining of an opening without a door: two posts and the lintel, one unit in front of the wall on both sides."""
    t, c0, c1, o = T("lining", 0.25), at - 1, at + thick + 1, []
    for u0, u1, z0, z1 in ((a, a + 2, z, z + D), (b - 2, b, z, z + D), (a + 2, b - 2, z + D - 2, z + D)):
        o.append(box(u0, c0, z0, u1, c1, z1, t, True) if axis == "x" else box(c0, u0, z0, c1, u1, z1, t, True))
    return o


def level_eg():
    END = T("int_wall_fine")                                   # walls with a free end: small luxels, or the narrow end is lit from inside the wall and turns black
    z, t = Z[0], Z[0] + L.CLEAR
    o = []
    o += slab(X0, Y0, X1, Y1, z - 16, z, {"t": FLOOR_T, "b": CEIL_C, "*": CONC}, [DOWN])
    def w(ax, at, u0, u1, ops=(), tex=WALL):
        o.extend(wall(ax, at, I, u0, u1, z, t, tex, [(a, b, z, z + D) for a, b in ops]) + skirt(ax, at, I, u0, u1, z, ops, [DOWN]))
        if at != L.CORE_X:                                     # the openings in the core are doors
            for a, b in ops:
                o.extend(lining(ax, at, I, a, b, z))
    o += shell_skirt(z, [DOWN], east=[(920, 1176)])
    # core band
    # the stairs to -1 fill the north-west corner of the hall, so the passage to the
    # north rooms sits next to the stairwell instead of at the outer wall
    w("x", BY1, X0, X1, [(1163, 1283), (344, 464)])
    w("x", BY0 - I, 32 + 128, X1, [(1163, 1283)])
    w("y", L.CORE_X, BY0, BY1, [(888, 952), (1152, 1216)], WALL_W)
    w("y", L.HALL_X, BY0, BY1, [(988, 1116)])
    # north wing
    w("y", WING := L.WING_X, BY1 + I, Y1, [(1292, 1386)])
    w("y", 726, BY1 + I, 1824, tex=END)
    w("y", 888, BY1 + I, Y1, [(1271, 1367)])
    w("y", L.CORE_X, BY1 + I, Y1, [(1800, 1928)])
    w("x", 1532, X0, WING, [(82, 169)])
    w("x", STAIR_N[1] - I, X0, 400, tex=END)
    # south wing
    w("y", WING, Y0, BY0 - I, [(562, 757)])
    w("y", 710, 157, BY0 - I, tex=END)
    w("y", 872, Y0, BY0 - I, [(648, 781)])
    w("y", L.CORE_X, Y0, BY0 - I, [(64, 192)])
    w("x", 460, X0, WING, [(111, 220)])
    w("x", STAIR_S[3], X0, 400, tex=END)
    # central stairs
    o += flight(CENTRAL[0], CENTRAL[2], CENTRAL[1], CENTRAL[3], z, L.STEPS, STEP, CONC, solid_to=z)
    # massive core behind the top step, no slit towards the mantrap wall
    o.append(box(CENTRAL[2], CENTRAL[1], z, L.CORE_X, CENTRAL[3], t, WALL))
    # block in the rear hall (sketch 04): a pillar from floor to ceiling
    o.append(box(272, 940, z, 336, 1052, t, WALL_W))
    # walled stairwell to -1, open to the east only
    o += [box(X0, DOWN[1] - 16, z, DOWN[2], DOWN[1], t, WALL), box(X0, DOWN[1], z, DOWN[0], BY1, t, WALL)]
    # steel angle where the painted walls of the hall end and the bare concrete of the shaft begins, and around the edge of the floor
    zt0, zt1 = z - 18, z + 3
    o += [box(DOWN[0], BY1 - 2, zt0, DOWN[2], BY1, zt1, METAL, True), box(DOWN[0], DOWN[1], zt0, DOWN[2], DOWN[1] + 2, zt1, METAL, True),
          box(DOWN[0], DOWN[1] + 2, zt0, DOWN[0] + 2, BY1 - 2, zt1, METAL, True), box(DOWN[2], DOWN[1], z, DOWN[2] + 4, BY1, z + 1, HAZARD, True)]
    # central stairs: steel stringers over the ends of the steps and a handrail that meets the railing on +1
    soft = T("metal_soft", 0.25)
    c0, c1 = CENTRAL[0], CENTRAL[2]
    at = lambda u: z + (u - c0) * 3 // 4
    for y0, y1, r0, r1 in ((CENTRAL[1] - 3, CENTRAL[1], CENTRAL[1] + 1, CENTRAL[1] + 4), (CENTRAL[3], CENTRAL[3] + 3, CENTRAL[3] - 4, CENTRAL[3] - 1)):
        top = c0 + 240                                         # from here on the stringer ends at the ceiling
        o.append(hull([(u, y, at(u) + q) for u in (c0 + 8, top) for y in (y0, y1) for q in (-6, 16)], soft, True))
        o.append(hull([(u, y, q) for u in (top, c1) for y in (y0, y1) for q in (min(at(u) - 6, z + L.CLEAR - 2), z + L.CLEAR)], soft, True))
        o.append(hull([(u, y, at(u) + q) for u in (c0 + 8, c1) for y in (r0, r1) for q in (46, 50)], soft, True))      # on the steps, clear of the edge of the floor above
        for u in range(c0 + 20, c1, 56):
            o.append(box(u, r0, at(u) + 1, u + 3, r1, at(u) + 47, soft, True))
    DOORS.extend([("mantrap_a", L.CORE_X + 4, 888, z, L.CORE_X + 12, 952, z + D, "glass_n"),
              ("mantrap_b", L.CORE_X + 4, 1152, z, L.CORE_X + 12, 1216, z + D, "glass_s"),
              ("sec_n", L.CORE_X + 4, 1800, z, L.CORE_X + 12, 1928, z + D, "metal_s"),
              ("sec_s", L.CORE_X + 4, 64, z, L.CORE_X + 12, 192, z + D, "metal_n")])
    return o


def entrance():
    """Outside stairs up to the entrance on the east face."""
    z = Z[0]
    o = [box(W, 904, 0, W + 96, 1192, z, {"t": YARD, "*": PLINTH})]
    for i in range(7):
        o.append(box(W + 96 + i * 16, 920, 0, W + 112 + i * 16, 1176, z - 12 * (i + 1), {"t": STEP, "*": CONC}, True))
    for y in (904, 1176):
        o.append(hull([(W + 96, y, 0), (W + 96, y + 16, 0), (W + 224, y, 0), (W + 224, y + 16, 0),
                       (W + 96, y, z + 32), (W + 96, y + 16, z + 32), (W + 224, y, 32), (W + 224, y + 16, 32)], PLINTH, True))
        o.append(box(W, y, z, W + 96, y + 16, z + 32, PLINTH, True))
    # canopy
    o.append(box(W, 888, z + 152, W + 144, 1208, z + 168, {"t": ROOF, "b": METAL_L, "*": METAL}, True))
    for y in (904, 1176):
        o.append(box(W + 120, y + 1, 24, W + 136, y + 15, z + 152, METAL, True))
    return o


def level_p1():
    z, t = Z[1], Z[1] + L.CLEAR
    o = slab(X0, Y0, X1, Y1, z - 16, z, {"t": FLOOR_L, "b": CEIL, "*": WALL}, [STAIR_N, STAIR_S, CENTRAL])
    holes = [STAIR_N, STAIR_S, CENTRAL]
    w = lambda ax, at, u0, u1, ops=(), tex=WALL: o.extend(wall(ax, at, I, u0, u1, z, t, tex, [(a, b, z, z + D) for a, b in ops]) + skirt(ax, at, I, u0, u1, z, ops, holes))
    o += shell_skirt(z, holes, west=[(1000, 1096)])
    # NOC takes the whole north half (sketch: not drawn, build brief allows +1)
    w("x", BY1, 480, X1, [(1100, 1228), (560, 656)])
    w("y", 464, BY1, Y1, [(1400, 1528), (1840, 1936)])
    yy, d = BY1 + I, FRAME                       # cable duct in the corners and below the ceiling, where light of the offices seeps in
    o += [box(X1 - 5, yy, z, X1, yy + 5, t, d, True), box(480, yy, z, 485, yy + 5, t, d, True), box(485, yy, t - 5, X1 - 5, yy + 4, t, d, True)]
    w("x", BY0 - I, 480, X1, [(1100, 1228)])
    w("y", 464, Y0, BY0, [(600, 696)])
    w("x", STAIR_N[1] - I, X0, 336)
    w("x", STAIR_S[3], X0, 336)
    import washroom
    o += washroom.walls()
    # offices | canteen | break room
    w("y", 864, Y0, BY0 - I, [(560, 656), (150, 246)])
    w("x", 464, 880, X1, [(1000, 1096)])
    w("x", 384, 480, 864, [(640, 736)])
    o += rail(CENTRAL[0] - 8, CENTRAL[1] - 8, CENTRAL[2], CENTRAL[1], z) + rail(CENTRAL[0] - 8, CENTRAL[3], CENTRAL[2], CENTRAL[3] + 8, z)
    o += rail(CENTRAL[0] - 8, CENTRAL[1], CENTRAL[0], CENTRAL[3], z)
    return o


PIPE_X = L.BW - 80                            # middle of the ladder beside the rain pipe


def fire_escape():
    """Exterior platform on the west face with a ladder to the roof."""
    z = Z[1]
    o = [box(-112, 932, z - 8, 0, 1120, z, {"t": GRATE, "b": GRATE, "*": METAL}, True)]
    o += rail(-112, 932, -104, 1120, z) + rail(-104, 932, 0, 940, z) + rail(-104, 1112, 0, 1120, z)
    for y in (948, 1104):
        o.append(hull([(-104, y, z - 8), (-104, y + 8, z - 8), (-92, y, z - 8), (-92, y + 8, z - 8),
                       (0, y, z - 112), (0, y + 8, z - 112), (0, y, z - 96), (0, y + 8, z - 96)], METAL, True))
    o += ladder("x", -12, 1048 - 80, z, Z[3] + 48, face=-1)         # beside the door, inside the railing
    return o


def ladder(axis, at, c, z0, z1, face):
    """Ladder with two flat rails, thick rungs and brackets to the wall. 'at' is the wall-side plane, face the free side."""
    o = []
    # depth of the parts, seen from the wall: brackets, rails, rungs
    side = lambda a, b: (at + a, at + b) if face > 0 else (at + 12 - b, at + 12 - a)

    def part(d, u0, u1, za, zb, tex):
        a, b = side(*d)
        o.append(box(a, u0, za, b, u1, zb, tex, True) if axis == "x" else box(u0, a, za, u1, b, zb, tex, True))
    for u in (c - 20, c + 16):
        part((4, 10), u, u + 4, z0, z1, METAL_L)
        for z in [*range(z0 + 24, z1 - 24, 96), z1 - 20]:
            part((0, 4), u - 1, u + 5, z, z + 6, METAL)
    for z in range(z0 + 8, z1, 16):
        part((5, 9), c - 16, c + 16, z, z + 4, YELLOW)
    if axis == "x":
        o.append(box(at, c - 20, z0, at + 12, c + 20, z1, "common/ladder", True))
    else:
        o.append(box(c - 20, at, z0, c + 20, at + 12, z1, "common/ladder", True))
    return o


HOF2 = (493, 618, 1090, 1481)                 # hall of fame on +2 (sketch 05)
SPAWN_P2 = [(588, 1562), (640, 540), (678, 1562), (747, 540), (777, 1562), (877, 540), (867, 1562), (948, 540),
            (976, 1562), (1024, 540), (1150, 1370), (1150, 1218), (1150, 1075), (1150, 941), (1150, 830), (1150, 720)]


def level_p2():
    z, t = Z[2], Z[2] + L.CLEAR
    o = slab(X0, Y0, X1, Y1, z - 16, z, {"t": FLOOR_L, "b": CEIL, "*": WALL}, [STAIR_N, STAIR_S])
    o += shell_skirt(z, [STAIR_N, STAIR_S])
    a, b, c, d = HOF2
    ops = [(1002, 1106, z, z + D)]
    o += wall("y", a, 24, b, d, z, t, WALL_W, ops) + wall("y", c - 24, 24, b, d, z, t, WALL_W)
    o += wall("x", b, 24, a + 24, c - 24, z, t, WALL_W) + wall("x", d - 24, 24, a + 24, c - 24, z, t, WALL_W)
    o += skirt("y", a, 24, b, d, z, [(1002, 1106)]) + skirt("y", c - 24, 24, b, d, z) + skirt("x", b, 24, a, c, z) + skirt("x", d - 24, 24, a, c, z)
    # stair enclosures: walls towards the room, open to the east (sketch 05)
    o += wall("x", STAIR_N[1] - 8, 8, X0, 272, z, z + 48, WALL, detail=True) + wall("x", STAIR_S[3], 8, X0, 272, z, z + 48, WALL, detail=True)
    o += rail(272, Y1 - 104, 280, Y1, z) + rail(272, Y0, 280, Y0 + 104, z)
    o += ladder("y", Y1 - 12, 800, z, Z[3] + 8, face=-1)
    return o


PYR = (384, 240, 1024, 880)


def roof():
    z = Z[3]
    o = slab(X0, Y0, X1, Y1, z - 16, z, {"t": ROOF, "b": CEIL, "*": METAL}, [HATCH])
    o += wall("y", HATCH[0] - 8, 8, HATCH[1] - 8, HATCH[3], z, z + 16, YELLOW, detail=True)
    o += wall("y", HATCH[2], 8, HATCH[1] - 8, HATCH[3], z, z + 16, YELLOW, detail=True)
    o += wall("x", HATCH[1] - 8, 8, HATCH[0], HATCH[2], z, z + 16, YELLOW, detail=True)
    # tiled pyramid at the gate end (sketch 02), slightly concave like the drawing
    cx, cy = (PYR[0] + PYR[2]) // 2, (PYR[1] + PYR[3]) // 2
    prof = [(0, 320), (64, 256), (176, 168)]             # the satellite dish stands on top, see dish.py
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        pts = [(cx + sx * r, cy + sy * r, z + zz) for zz, r in ((z0, r0), (z1, r1)) for sx in (-1, 1) for sy in (-1, 1)]
        o.append(hull(pts, PYRAMID, True))
    return o


# --- basement -1: rack labyrinth (sketch 03) -----------------------------------
# Solid blocks; whatever is left over is aisle. Coordinates from the sketch scale
# (1.106, 1.195) units per pixel, aisles widened to at least 112 units.
RACKS = [
    ("nw_wall", 32, 1240, 176, 2016), ("n_wall", 176, 1936, 800, 2016),
    ("w3", 800, 656, 856, 2016), ("sw_wall", 32, 544, 88, 912), ("s_mid", 32, 480, 968, 544),
    ("sw_block_s", 32, 32, 176, 88), ("sw_block_n", 32, 216, 176, 480), ("s_wall", 176, 32, 1376, 96),
    ("e_wall_n", 1304, 1592, 1376, 2016), ("e_wall_s", 1248, 368, 1376, 424), ("n_vault", 856, 1920, 1304, 2016),
    ("island_w", 296, 208, 592, 368), ("island_e", 832, 224, 1248, 368), ("island_e2", 1248, 320, 1376, 368),
]
# Hollow blocks: hall of fame, axis assembly room, museum inside the double rack, vault, obj 2.
HOF1 = (480, 1088, 688, 1568)
AXIS_ROOM = (200, 656, 800, 808)
MUSEUM = (968, 544, 1136, 1480)
VAULT = (856, 1592, 1304, 1920)
OBJ2 = (592, 208, 832, 368)
GAP = (608, 672)                              # service gap through the rack wall s_mid
GATE_A = (1096, 96, 1112, 208)                # by the stairs to -2
# Hot aisle behind the east racks: stairs from the axis spawn room on -2, exit in front of the vault.
HOT = (1292, 424, 1376, 1592)
HOT_STAIR = 400                               # y of the first step on -2, 18 steps of 16
HOT_HOLE = (1292, 456, 1376, 688)
STAIR_DOWN = (1120, 96, 1376, 320)            # opening of the stairs to -2
HOT_EXIT = (1496, 1576)
GATE_B_H = 108                                # low enough to disappear completely in the lintel and the slab above
GATE_B = (1136, 936, 1248, 952)               # right aisle half way (sketch 03)
GATE_C = (176, 248, 296, 264)                 # keeps those who come out of the sewer in the south aisle


RACK_H = 88                    # height of the racks (2.2 m), panels above
RACK_D = 44                    # real depth of a rack (1.1 m)
RACK_FACES = []                # (side, x or y of the face, from, to, front or rear) for racks.py


def rack_block(x0, y0, x1, y1, z, t):
    """Structural body of a block of racks; racks.py puts the modelled fronts on it."""
    RACK_FACES.extend([("n", y1, x0, x1, "front"), ("s", y0, x0, x1, "rear"), ("e", x1, y0, y1, "rear"), ("w", x0, y0, y1, "front")])
    return [box(x0, y0, z, x1, y1, z + RACK_H, METAL), box(x0, y0, z + RACK_H, x1, y1, t, BULK)]


def room(x0, y0, x1, y1, z, t, inner, kind, ops=None, th=16):
    """Room with its own walls behind rows of racks. A side with a doorway is as thick as
    a rack is deep: one walks between two racks, then through the wall of the room."""
    ops = ops or {}
    o = []
    d = {q: RACK_D if q in ops else th for q in "wesn"}
    side_tex = Tex(P + "rack_side", fit=(1, 1))
    for side in "wesn":
        c, a, b = {"w": (x0, y0, y1), "e": (x1, y0, y1), "s": (y0, x0, x1), "n": (y1, x0, x1)}[side]
        cuts = ops.get(side, [])
        last = a
        for u, v in [(q[0], q[1]) for q in cuts] + [(b, b)]:
            RACK_FACES.append((side, c, last, u, kind))
            last = v
        inside = {"w": "e", "e": "w", "s": "n", "n": "s"}[side]
        # rack body outside, wall of the room inside
        w = 8 if side in ops else 0
        for depth0, depth1, texs in ((0, d[side] - w, None), (d[side] - w, d[side], inner)) if w else ((0, th, None),):
            for lo, hi in ((z, z + RACK_H), (z + RACK_H, t)):
                if texs is None:
                    tx = {side: METAL if lo == z else BULK, inside: inner, "*": side_tex if lo == z else BULK}
                else:
                    tx = {"*": inner} if lo == z or side in "sn" else {"s": BULK, "n": BULK, "*": inner}      # its ends show between the panels outside
                op = [(q, r, max(lo, e), min(hi, f)) for q, r, e, f in cuts if max(lo, e) < min(hi, f)]
                if side in "we":
                    at = x0 + depth0 if side == "w" else x1 - depth1
                    o += wall("y", at, depth1 - depth0, y0, y1, lo, hi, tx, op)
                else:
                    at = y0 + depth0 if side == "s" else y1 - depth1
                    o += wall("x", at, depth1 - depth0, x0 + d["w"], x1 - d["e"], lo, hi, tx, op)
    return o


def level_m1():
    z, t = Z[-1], Z[-1] + L.CLEAR
    stair2 = STAIR_DOWN
    o = slab(X0, Y0, X1, Y1, z - 16, z, {"t": FLOOR_R, "b": CEIL_C, "*": CONC}, [stair2, HOT_HOLE])
    for n, a, b, c, d in RACKS:
        if n == "s_mid":
            o += rack_block(a, b, GAP[0], d, z, t) + rack_block(GAP[1], b, c, d, z, t)
            o.append(box(GAP[0], b, z + 104, GAP[1], d, t, BULK))
        else:
            o += rack_block(a, b, c, d, z, t)
    o.append(box(32, 88, sewer.CEILING, 176, 216, t, BULK))                    # above the way out of the sewer
    for q in (("n", 88, 32, 176, "front"), ("s", 216, 32, 176, "rear")):
        RACK_FACES.remove(q)                                                   # no racks in the passage
    for (a, c), s in (((176, 177), "e"), ((295, 296), "w")):                   # beside gate C there is no room for a rack
        o.append(box(a, 216 if s == "e" else 208, z, c, 248, z + RACK_H, {s: Tex(P + "rack_side", fit=(1, 1)), "*": METAL}, True))
    # stair shaft from EG: dog-leg, arrives heading east (sketch 03 arrow)
    o += wall("x", 1016, 16, X0, 336, z, t, CONC) + wall("x", 1232, 8, X0, 256, z, t, CONC)
    n = L.STEPS // 2
    for i in range(n):
        zt = Z[0] - 12 * (i + 1)
        o.append(box(256 - 16 * (i + 1), 1136, z, 256 - 16 * i, 1232, zt, {"t": STEP, "*": CONC}, True))
        zt2 = z + 108 - 12 * (i + 1)
        if zt2 > z:
            o.append(box(112 + 16 * i, 1032, z, 128 + 16 * i, 1128, zt2, {"t": STEP, "*": CONC}, True))
    o.append(box(X0, 1032, z + 92, 112, 1232, z + 108, {"t": STEP, "*": CONC}, True))
    o.append(box(112, 1128, z, 256, 1136, Z[0] - 16, CONC, True))
    # rack mass south of the shaft and around the hall of fame (U shape, open east)
    o += rack_block(32, 912, 688, 1016, z, t) + rack_block(336, 1016, 688, 1088, z, t)
    o += rack_block(336, 1088, 480, 1568, z, t) + rack_block(336, 1568, 688, 1824, z, t)
    o += room(*HOF1, z, t, WALL_W, "front", {"e": [(1424, 1504, z, z + D)]})
    o += room(*AXIS_ROOM, z, t, CONC, "rear", {"s": [(320, 416, z, z + D), (600, 696, z, z + D)]})
    o += room(*MUSEUM, z, t, CONC, "front", {"e": [(700, 764, z, z + 96)]})
    o += room(*VAULT, z, t, WALL_W, "front", {"s": [(1040, 1136, z, z + D)]})
    o += room(*OBJ2, z, t, CONC, "rear", {"s": [(664, 760, z, z + D)]})
    # one row of racks between the cold aisle and the hot aisle, with the exit
    for a, b in ((HOT[1], HOT_EXIT[0]), (HOT_EXIT[1], HOT[3])):
        o += [box(HOT[0] - RACK_D, a, z, HOT[0], b, z + RACK_H, METAL), box(HOT[0] - RACK_D, a, z + RACK_H, HOT[0], b, t, BULK)]
    RACK_FACES.extend([("w", HOT[0] - RACK_D, HOT[1], HOT_EXIT[0] - 4, "front"), ("e", HOT[0], HOT_HOLE[3] + 8, HOT_EXIT[0] - 4, "rear")])
    o.append(box(HOT[0] - RACK_D, HOT_EXIT[0], z + D, HOT[0], HOT_EXIT[1], t, HAZARD))
    for i in range(18):
        y = HOT_STAIR + 16 * i
        o.append(box(HOT[0], y, Z[-2], HOT[2], y + 16, Z[-2] + 12 * (i + 1), {"t": STEP, "*": CONC}, True))
    # gate portals
    for (a, b, c, d), h in ((GATE_A, D), (GATE_B, GATE_B_H), (GATE_C, D)):
        o.append(box(a, b, z + h, c, d, t, HAZARD))
    o.append(box(GATE_A[0], GATE_A[3], z, GATE_A[2], 224, t, BULK))        # post between gate A and the racks
    # stairs to -2: east-bound flight, landing, return flight below the rack island
    z2 = Z[-2]
    for i in range(n):
        zt = z - 12 * (i + 1)
        o.append(box(1120 + 16 * i, 96, zt - 24, 1136 + 16 * i, 208, zt, {"t": STEP, "*": CONC}, True))
        zt2 = z - 108 - 12 * (i + 1)
        if zt2 > z2:
            o.append(box(1248 - 16 * i, 216, z2, 1264 - 16 * i, 320, zt2, {"t": STEP, "*": CONC}, True))
    o.append(box(1264, 96, z - 124, 1376, 320, z - 108, {"t": STEP, "*": CONC}, True))
    o.append(box(1120, 208, z2, 1264, 216, z + 40, CONC, True))
    o.append(box(1104, 200, z2, 1120, 216, z - 16, CONC, True))        # corner post: closes the gap to the space below the flight
    o.append(box(1120, 320, z2, X1, 328, z - 16, CONC, True))
    o += rail(1112, 224, 1120, 320, z)
    # the rack island continues above the return flight
    o += [box(1112, 216, z, 1264, 224, t, CONC), box(1120, 216, z - 16, 1264, 224, z, CONC)]
    return o


# --- basement -2 (free design): axis spawn, plant room ---------------------------
BATTERY_DOOR = (200, 296)


def level_m2():
    z, t = Z[-2], Z[-2] + L.CLEAR
    o = [box(X0, Y0, z - 16, X1, 1000, z, {"t": FLOOR_C, "*": CONC})]
    w = lambda ax, at, u0, u1, ops=(), tex=CONC, th=I: o.extend(wall(ax, at, th, u0, u1, z, t, tex, [(a, b, z, z + D) for a, b in ops]))
    w("x", 976, X0, X1)
    w("y", 464, Y0, 976, [(208, 320), (440, 536)])            # plant room | corridor, spawn
    w("x", 560, X0, 464, [BATTERY_DOOR])                      # plant room | battery room of the UPS
    w("x", 328, 480, X1, [(640, 736), (1000, 1096)])           # corridor | spawn room
    w("x", 184, 480, 1120, [(760, 856)])                      # corridor | store
    w("y", 1104, Y0, 184)
    w("x", 80, 1120, X1)
    o.append(box(1120, Y0, z, X1, 80, t, CONC))
    # spawn room subdivision: armoury, break corner
    w("y", 736, 760, 976, [(820, 916)])
    w("y", 1120, 704, 976, [(760, 856)])
    return o


def build(m):
    parts = shell() + corner_stairs(Z[0], 2) + level_eg() + entrance() + level_p1() + fire_escape() + level_p2() \
        + roof() + level_m1() + level_m2()
    m.add(offset(parts, L.BX, L.BY))
