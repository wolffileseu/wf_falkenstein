"""Spawns, objectives, doors and every other scripted entity."""
import math

import layout as L
import sewer
import md3
import washroom
import building
from building import AXIS_ROOM, GATE_A, GATE_B, GATE_C, HOF2, OBJ2, SPAWN_P2, VAULT, ladder  # noqa: F401
from compound import TOWER_Z
from geom import offset, wall
from mapfmt import hull, CAULK, Tex, box, tex_size
from mats import *

BX, BY, Z = L.BX, L.BY, L.Z
D = L.DOOR_H
TRIG, CWEAP, CLIP, ORG = "common/trigger", "common/clipweap", "common/clip", "common/origin"

SW, NW, NE, SE = "Southwest Staging Area", "Northwest Road", "Northeast Road", "Southeast Road"
NOC, OUT_N, OUT_S, BASE, TOP = "Control Room", "North Outpost", "South Outpost", "Security Center", "Top Floor"

AXD = dict(allowteams="axis,cvops")


def lb(x0, y0, z0, x1, y1, z1, tex, detail=False):
    """Box in building coordinates (z absolute)."""
    return box(BX + x0, BY + y0, z0, BX + x1, BY + y1, z1, tex, detail)


def at(x, y, z):
    return (round(BX + x), round(BY + y), round(z))


def spawn_group(m, team, desc, name, pts, active=True, flag_z=None):
    """team: 1 axis, 2 allies. pts: (x, y, z, yaw) with z = floor height. flag_z keeps the flag on the picture with the other
    flags (commandmap.LAYERS); the game spawns a player at the point closest to the flag, so it must stay nearest to its own points."""
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    m.ent("team_WOLF_objective", origin=(round(cx), round(cy), round(pts[0][2]) + 72 if flag_z is None else flag_z), description=desc, spawnflags=team,
          targetname=f"{name}_wobj", scriptname=f"{name}_wobj")
    for x, y, z, yaw in pts:
        m.ent("team_CTF_redspawn" if team == 1 else "team_CTF_bluespawn", origin=(round(x), round(y), round(z) + 32), angle=yaw,
              spawnflags=3 if active else 1, targetname=f"{name}_spawns", scriptname=f"{name}_spawns")


def spawns(m, t):
    for key, desc, yaw, n in (("SW", SW, 45, 4), ("NW", NW, 315, 4), ("NE", NE, 225, 4), ("SE", SE, 135, 4)):
        sx, sy = L.SPAWN[key]
        pts = []
        for i in range(n):
            for j in range(4 if key == "SW" else 3):
                x, y = sx + (i - 1.5) * 72, sy + (j - 1.5) * 72
                pts.append((x, y, t.z_at(x, y) + 4, yaw))
        spawn_group(m, 2, desc, f"allied_{key.lower()}", pts)
    for (cx, cy), desc, name, dx, yaw in ((L.OUTPOST_NW, OUT_N, "outpost_n", 1, 315), (L.OUTPOST_SE, OUT_S, "outpost_s", -1, 135)):
        pts = [(cx + dx * (170 + 64 * (i % 4)), cy + (-32 if i < 4 else 32), 0, yaw) for i in range(8)]
        spawn_group(m, 1, desc, name, pts)
    pts = [(*at(560 + 80 * i, 430 + 80 * j, 0)[:2], Z[-2], 270) for j in range(4) for i in range(4)]
    spawn_group(m, 1, BASE, "base", pts, flag_z=0)
    pts = []
    for x, y in SPAWN_P2:
        pts.append((BX + x, BY + y, Z[2], 0 if x > 1100 else (90 if y > 1000 else 270)))
    spawn_group(m, 1, TOP, "top", pts, active=False, flag_z=480)
    # Allied forward spawn along the south side of the NOC
    pts = [(*at(700 + 64 * i, 1300 + 64 * j, 0)[:2], Z[1], 90) for j in range(2) for i in range(6)]
    spawn_group(m, 2, NOC, "noc", pts, active=False)


def toi(m, name, target, brush, short, track, axis, allied, flags, **k):
    m.ent("trigger_objective_info", [brush], targetname=name, scriptname=name, target=target, shortname=short, track=track,
          infoAxis=axis, infoAllied=allied, spawnflags=flags, **k)


def slide(m, name, brushes, yaw, axis_only=True, **k):
    keys = dict(targetname=name, scriptname=name, angle=yaw, speed=130, wait=2, lip=4, type=1)
    if axis_only:
        keys.update(AXD)
    keys.update(k)
    m.ent("func_door", brushes, **keys)


def culvert(m):
    """The Allied engineer cuts the grate out of the outfall in three steps and shores it with timber. He can
    work from both sides. The shoring is not solid: the engine kills whoever stands inside a finished construction."""
    b, x, F, H = L.BREACH_W, sewer.MOUTH_X + 32, sewer.F, sewer.CEILING - sewer.F
    wood, iron, mid = T("wood_soft", 0.25), T("metal_soft", 0.25), sum(L.BREACH_W) // 2
    # the bars in three groups follow the vault; one body keeps everybody out until the last group is gone
    n = 9
    ys = [b[0] + 5 + round((b[1] - b[0] - 10) * (i + 1) / (n + 1)) for i in range(n)]
    for g in range(3):
        name = "culvert_grate" if g == 2 else f"culvert_bars_{g + 1}"
        o = [box(x - 2, y - 2, sewer.G, x + 2, y + 2, F + int(sewer.height(y - mid)) + 1, iron) for y in ys[3 * g:3 * g + 3]]
        for zz in (12, 44, 76):
            hw = 62 if zz < sewer.SPRING else int(math.sqrt(sewer.HW ** 2 - (zz + 5 - sewer.SPRING) ** 2))
            lo, hi = (mid - hw if g == 0 else ys[3 * g] - 7), (mid + hw if g == 2 else ys[3 * g + 2] + 5)
            lo, hi = max(lo, mid - hw), min(hi, mid + hw)
            o.append(box(x - 3, lo, F + zz, x + 3, hi, F + zz + 5, iron))
        m.ent("func_static", o, targetname=name, scriptname=name)
        # the cut bars lie in the shallow water beside the opening
        if g < 2:
            px, py, zc = x - 96, b[0] - 44 - 14 * g, round(float(sewer.bed(b[0] - 50))) + 9
            cut = [box(px - 5 + 9 * (q % 2), py - 50 + 7 * q, zc + 3 * g, px - 1 + 9 * (q % 2), py + 40 + 5 * q, zc + 3 * g + 4, iron) for q in range(2)]
            m.ent("func_static", cut, targetname=f"culvert_cut_{g + 1}", scriptname=f"culvert_cut_{g + 1}")
    m.ent("func_static", [box(x - 1, b[0], sewer.G, x + 1, b[1], F + H, CLIP)], targetname="culvert_grate", scriptname="culvert_grate")

    # shoring like in a mine: steel arches on sole plates, timber lagging behind them
    k = 12
    arc = lambda rad: [(mid + rad * math.cos(math.pi * i / k), F + sewer.SPRING + rad * math.sin(math.pi * i / k)) for i in range(k + 1)]

    def frame(xx):
        o, p, q = [], arc(52), arc(58)
        for i in range(k):
            o.append(hull([(u, round(y), round(z)) for u in (xx, xx + 8) for y, z in (p[i], p[i + 1], q[i], q[i + 1])], iron))
        for s in (-1, 1):
            y0, y1 = sorted((mid + s * 52, mid + s * 58))
            o += [box(xx, y0, F + 3, xx + 8, y1, F + sewer.SPRING, iron), box(xx - 4, y0 - 2, F, xx + 12, y1 + 2, F + 3, wood)]
        return o

    one = lambda: frame(x + 14)
    two = lambda: one() + frame(x + 78)
    p, q = arc(58), arc(61)
    three = two() + [hull([(u, round(y), round(z)) for u in (x + 8, x + 94) for y, z in (p[i], p[i + 1], q[i], q[i + 1])], wood) for i in range(1, k - 1, 2)]
    m.ent("func_brushmodel", one(), targetname="culvert_stage_1")
    m.ent("func_brushmodel", two(), targetname="culvert_stage_2")
    m.ent("func_constructible", three, targetname="culvert_props", scriptname="culvert_props", spawnflags=10, constages="culvert_stage_1;culvert_stage_2;")
    # the other end: a grate, whole at the start. The Allies blow it, bent bars remain; Axis engineers board it up, the Allies blast the boards away
    gx, gy, rust = sewer.END - 28, sewer.YM, sewer.RUST
    top = lambda v: F + 40 + math.sqrt(max(50 ** 2 - v * v, 0))
    bar = lambda a, b, r=1: hull([(round(q[0]) + dx, round(q[1]) + dy, round(q[2]) + dz) for q in (a, b) for dx, dy, dz in
                                    ((-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0), (0, 0, -r), (0, 0, r))], rust, True)
    o = [bar((gx, gy + v, F), (gx, gy + v, top(v) + 4)) for v in range(-48, 49, 12)] + [bar((gx + 2, gy - 61, F + z), (gx + 2, gy + 61, F + z)) for z in (12, 44)]
    o += [bar((gx + 2, gy - 48, F + 74), (gx + 2, gy + 48, F + 74)), box(gx - 3, gy - 5, F + 38, gx + 4, gy + 5, F + 51, METAL)]        # lock
    m.ent("func_explosive", o, targetname="sewer_grate", scriptname="sewer_grate", spawnflags=4, type="metal", mass=120, dmg=5)
    near = box(gx - 110, gy - 64, F, gx + 94, gy + 64, F + H, TRIG)
    toi(m, "sewer_grate_toi", "sewer_grate", near, "Sewer Grate", "the Sewer Grate",
        "Keep the Allies from blowing up the grate at the end of the sewer.", "Blow up the Sewer Grate with a satchel charge or dynamite.", 1, objflags=4, customimage="gfx/wf_falkenstein/cm_culvert")
    o = []
    for v, bend, cut in ((-46, 0, 1), (-35, 3, .62), (35, -2, 1), (46, 0, 1)):                                     # beside the passage some bars still stand
        h = top(v) + 4
        o.append(bar((gx, gy + v, F), (gx + bend, gy + v, F + (h - F) * cut)))
    for v, n, dx, dy in ((-24, 11, 5, -3), (-12, 8, -6, 2), (0, 12, 7, 3), (12, 7, 4, -4), (24, 13, -5, 5)):       # stumps, bent by the blow
        o.append(bar((gx, gy + v, top(v) + 5), (gx + dx, gy + v + dy, max(top(v) - n, F + 80))))
        o.append(box(gx - 1, gy + v - 1, F, gx + 1, gy + v + 1, F + 2 + n % 3, rust, True))
    for z, e, g in ((12, 33, 31), (44, 31, 36), (74, 36, 31)):
        o += [bar((gx, gy - 60, F + z), (gx + 2, gy - e, F + z + 1)), bar((gx, gy + 60, F + z), (gx - 3, gy + g, F + z - 2))]
    lean = lambda x, t: (x, gy - 44 - 14 * t, F + 1 + 50 * t)                                                       # the piece that was torn out leans at the wall
    o += [bar(lean(gx - 24 - 11 * k, .02 * k), lean(gx - 25 - 11 * k, 1 - .07 * k)) for k in range(5)] + [bar(lean(gx - 20, t), lean(gx - 72, t - .04)) for t in (.24, .74)]
    m.ent("func_static", o, targetname="sewer_broken", scriptname="sewer_broken")
    wood, o, px = T("wood_plank", 0.25), [], sewer.END - 22
    for k, (z, h, l, r, tilt) in enumerate(((1, 12, 57, 59, 0), (14, 11, 60, 56, 1), (26, 13, 55, 60, -1), (41, 11, 60, 58, 2), (54, 12, 54, 56, -2), (68, 10, 47, 50, 1), (80, 9, 36, 33, 0))):
        bx = px + k % 2
        o.append(hull([(xx, gy + y, F + z + zz + t) for xx in (bx, bx + 2) for y, t in ((-l, 0), (r, tilt)) for zz in (0, h)], wood))
    for v, d in ((-27, 3), (25, -2)):                                                                              # uprights on the side of the hall
        o.append(hull([(xx, gy + v + dy + e, zz) for xx in (px + 3, px + 5) for dy in (-5, 5) for zz, e in ((F, 0), (F + 84, d))], wood))
    m.ent("func_constructible", o, targetname="sewer_gate", scriptname="sewer_gate", spawnflags=4)
    toi(m, "sewer_gate_toi", "sewer_gate", box(gx - 110, gy - 64, F, gx + 94, gy + 64, F + H, TRIG), "Sewer Barricade", "the Sewer Barricade",
        "Engineers can board up the broken grate of the sewer.", "Blow up the Sewer Barricade with a satchel charge or dynamite.", 1, objflags=4, customimage="gfx/wf_falkenstein/cm_culvert")
    # timber on trestles on the roof of the outfall, one layer less after every step
    tx, ty, tz = x + 26, (b[0] + b[1]) // 2, 4
    m.add(*[box(tx - 20, ty + d - 3, tz, tx + 20, ty + d + 3, tz + 12, WOOD, True) for d in (-34, 34)])
    for g in range(3):
        o = [box(tx - 18 + 13 * k, ty - 52 + 3 * ((g + k) % 3), tz + 12 + 9 * g, tx - 8 + 13 * k, ty + 48 + 3 * ((g + k) % 3), tz + 20 + 9 * g, WOOD) for k in range(3)]
        m.ent("func_static", o, targetname=f"culvert_wood_{3 - g}", scriptname=f"culvert_wood_{3 - g}")
    toi(m, "culvert_toi", "culvert_props", box(x - 110, b[0] - 24, F - 24, x + 176, b[1] + 24, F + H, TRIG), "Drainage Culvert", "the Drainage Culvert",
        "The Allies can cut open the Drainage Culvert at the brook. The sewer behind it ends next to the Power Distribution.", "Cut open the Drainage Culvert at the brook: the sewer leads to the Power Distribution.", 2, objflags=4, customimage="gfx/wf_falkenstein/cm_culvert")


def perimeter(m):
    g, y = L.GATE, L.C[1]
    # main gate: two leaves of steel frame with sheet metal, blown up as one
    leaf = []
    for a, b in ((g[0], 0), (0, g[1])):
        leaf += [box(a, y - 3, 6, b, y + 3, 200, {"n": T("gate", fit=(1, 1)), "s": T("gate", fit=(1, 1)), "*": METAL_L})]
    m.add(box(g[0], y - 14, -8, g[1], y + 14, 1, CONC, True))                                # threshold, no grass under the leaves
    m.ent("func_explosive", leaf, targetname="main_gate", scriptname="main_gate", spawnflags=4, type="metal", mass=300, dmg=10)
    toi(m, "main_gate_toi", "main_gate", box(g[0] - 32, y - 96, 0, g[1] + 32, y + 96, 128, TRIG), "Main Gate", "the Main Gate",
        "Keep the Allies from dynamiting the Main Gate.", "Dynamite the Main Gate.", 17, objflags=1,
        customalliesimage="gfx/wf_falkenstein/cm_gate_blow", customaxisimage="gfx/wf_falkenstein/cm_gate")
    b, y = L.BREACH_N, L.C[3]
    c = ((b[0] + b[1]) // 2, y, 0)
    md3.moved("turnstile", "turnstile_n", (0, 0, 0), 90)         # the model of a func_explosive cannot be turned by its entity
    m.ent("func_explosive", [box(b[0] + 12, y - 28, 0, b[1] - 12, y + 28, 120, "common/clipweap_metal"),
                             box(c[0] - 2, y - 2, -2, c[0] + 2, y + 2, 2, "common/origin")],
          model2="models/mapobjects/wf_falkenstein/turnstile_n.md3",
          targetname="rear_fence", scriptname="rear_fence", spawnflags=4, type="metal", mass=100, dmg=5)
    gm(m, "turnstile_wreck", "rear_wreck", c, 90)
    toi(m, "rear_fence_toi", "rear_fence", box(b[0], y - 80, 0, b[1], y + 80, 96, TRIG), "Rear Turnstile", "the Rear Turnstile",
        "Keep the Allies from blowing up the Rear Turnstile.", "Blow up the Rear Turnstile with a satchel charge or dynamite.", 1, objflags=1,
        customalliesimage="gfx/wf_falkenstein/cm_turnstile_blow", customaxisimage="gfx/wf_falkenstein/cm_turnstile")
    culvert(m)


def rotating(m, name, hx, hy, z, axis, length, team=None, kind="door_steel"):
    """Swing door; (hx, hy) is the hinge in building coordinates, length signed."""
    # the handle belongs on the side away from the hinge, seen from both sides
    # the fire door carries lettering: its mirrored face needs the mirrored picture
    t, u = (Tex(P + kind + ("_mirror" if s < 0 and kind == "door_fire" else ""), fit=(s, 1)) for s in ((1, -1) if length > 0 else (-1, 1)))
    if axis == "x":
        a, b = sorted((hx, hx + length))
        leaf = lb(a, hy - 3, z + 1, b, hy + 3, z + D, {"n": u, "s": t, "*": METAL})
    else:
        a, b = sorted((hy, hy + length))
        leaf = lb(hx - 3, a, z + 1, hx + 3, b, z + D, {"e": t, "w": u, "*": METAL})
    k = {"team": team} if team else {}
    if length < 0:
        k["spawnflags"] = 16                       # REVERSE: both leaves of a pair swing to the same side
    m.ent("func_door_rotating", [leaf, lb(hx - 2, hy - 2, z + 40, hx + 2, hy + 2, z + 60, ORG)], type=4 if kind == "door_wood" else 1,
          speed=100, **k)


def doors(m):
    z = Z[0]
    # brown door marks of sketch 04
    y1, y0 = L.BAND[1] + 8, L.BAND[0] - 8
    for n, y in (("n", y1), ("s", y0)):
        rotating(m, "lobby", 1163, y, z, "x", 60, f"lobby_{n}", "door_steel_win"); rotating(m, "lobby", 1283, y, z, "x", -60, f"lobby_{n}", "door_steel_win")
    rotating(m, "hall", L.HALL_X + 8, 988, z, "y", 64, "hall", "door_fire"); rotating(m, "hall", L.HALL_X + 8, 1116, z, "y", -64, "hall", "door_fire")
    rotating(m, "n1", L.WING_X + 8, 1386, z, "y", -93, None, "door_fire")
    rotating(m, "n2", 896, 1271, z, "y", 95)
    rotating(m, "n3", 82, 1540, z, "x", 86)
    rotating(m, "s1", L.WING_X + 8, 562, z, "y", 97, "wing_s", "door_fire"); rotating(m, "s1", L.WING_X + 8, 757, z, "y", -98, "wing_s", "door_fire")
    rotating(m, "s2", 880, 648, z, "y", 66, "s2"); rotating(m, "s2", 880, 781, z, "y", -67, "s2")
    rotating(m, "s3", 111, 468, z, "x", 108)
    for n, y in washroom.DOORS.items():
        rotating(m, n, washroom.X1 + 4, y, Z[1], "y", 63)
    # security doors (mantrap and wing doors), sliding into the wall
    g = Tex(P + DOOR_G, fit=(1, 1))
    s = Tex(P + DOOR_M, fit=(1, 1))
    for name, x0, y0_, z0, x1, y1_, z1, kind in building.DOORS:
        t = g if kind.startswith("glass") else s
        slide(m, name, [lb(x0, y0_, z0, x1, y1_, z1, {"e": t, "w": t, "*": METAL_L})], 90 if kind.endswith("n") else 270)
    # basement gates and the doors of the security centre
    for name, r, yaw in (("gate_a", GATE_A, 270), ("gate_b", GATE_B, -1), ("gate_c", GATE_C, 180)):
        horizontal = r[2] - r[0] > r[3] - r[1]
        c = (r[0], r[1] + 4, r[2], r[3] - 4) if horizontal else (r[0] + 4, r[1], r[2] - 4, r[3])
        t = Tex(P + "door_security", fit=(1, 1))
        if yaw >= 0:
            slide(m, name, [lb(c[0], c[1], Z[-1], c[2], c[3], Z[-1] + D, {"n": t, "s": t, "e": t, "w": t, "*": METAL_L})], yaw)
            continue
        # no room beside the opening (hot aisle and museum behind the walls): it lifts into the lintel. One piece on purpose:
        # of two doors in a team the game can only take away the first, the other would stay shut after the blast
        h = building.GATE_B_H
        slide(m, name, [lb(c[0], c[1], Z[-1], c[2], c[3], Z[-1] + h, {"n": t, "s": t, "e": t, "w": t, "*": METAL_L})], yaw, lip=1)
    ya, yb = building.HOT_EXIT
    hx = building.HOT[0] - building.RACK_D // 2
    slide(m, "hot_door", [lb(hx - 4, ya, Z[-1], hx + 4, yb, Z[-1] + D, {"e": t, "w": t, "*": METAL_L})], 270)
    z = Z[-2]
    for name, a, yaw in (("base_door_1", (468, 440, 476, 536), 90), ("base_door_2", (640, 332, 736, 340), 0), ("base_door_3", (1000, 332, 1096, 340), 0)):
        slide(m, name, [lb(a[0], a[1], z, a[2], a[3], z + D, {"n": s, "s": s, "e": s, "w": s, "*": METAL_L})], yaw)
    slide(m, "tunnel_door", [lb(64, 12, z, 192, 20, z + 128, {"n": s, "s": s, "*": METAL_L})], 0, _cs=1)           # closed, it holds back the red light of the tunnel
    v = Tex(P + "door_security", fit=(1, 1))
    slide(m, "vault_door", [lb(1040, VAULT[1] + 3, Z[-1], 1136, VAULT[1] + 13, Z[-1] + D, {"n": v, "s": v, "*": METAL_L})], 0,
          axis_only=False, key=-1, wait=-1, speed=40)
    vault_locks(m)


# what a player in front of the locked vault still has to do, switched by game_manager
VAULT_HINTS = {"both": "The Tape Vault has two locks:\\n1. Bring the Key Card from the office (1st floor)\\n2. Dynamite the Power Distribution (server hall)",
               "power": "Lock 1 is open. Still missing:\\nDynamite the Power Distribution (server hall)",
               "card": "Lock 2 is open. Still missing:\\nBring the Key Card from the office (1st floor)"}


def vault_locks(m):
    """Board above the vault door with one lamp per lock, and a private hint for Allies standing in front of it."""
    y, z = VAULT[1], Z[-1] + D + 6
    m.add(lb(1032, y - 4, z, 1144, y, z + 56, {"s": T("vault_locks", fit=(1, 1)), "*": METAL}, True))
    for name, q in (("card", z + 21), ("power", z + 4)):
        m.ent("func_static", [lb(1112, y - 5, q, 1141, y - 4, q + 14, {"s": T("lock_open", fit=(1, 1)), "*": METAL})], targetname=f"lock_{name}", scriptname=f"lock_{name}")
    for i, (name, text) in enumerate(VAULT_HINTS.items()):
        m.ent("trigger_multiple", [lb(1024, y - 72, Z[-1], 1152, y - 4, Z[-1] + 80, TRIG)], targetname=f"hint_{name}", scriptname=f"hint_{name}",
              target=f"hint_text_{name}", spawnflags=2, wait=6)
        m.ent("target_print", origin=at(1040 + 32 * i, y - 40, Z[-1] + 100), targetname=f"hint_text_{name}", message=text, spawnflags=4)


CARD = (500, 140)                              # south office on +1, at the west wall


def key_card(m):
    """The card stands on a desk below its board; the reader hangs beside the vault door."""
    import props                                 # needs this module itself
    (x, y), z = CARD, Z[1]
    props.put(m, "desk", 497, y, z, 0)
    props.mdl(m, "bench_lamp", 491, y - 24, z + 30, 0)
    m.add(lb(480, y - 32, z + 60, 482, y + 32, z + 92, {"e": T("key_board", fit=(1, 1)), "*": METAL}, True))
    m.ent("light", origin=at(506, y - 14, z + 62), light=60, spawnflags=3, _color="1 0.92 0.78")
    m.ent("team_CTF_redflag", origin=at(x, y, z + 31), angle=0, scriptname="keycard", message="the Key Card", count=1, model="models/mapobjects/wf_falkenstein/keycard.md3")
    m.ent("misc_commandmap_marker", origin=at(x, y, z + 60), targetname="keycard_mcm", scriptname="keycard_mcm")
    toi(m, "keycard_toi", "keycard_mcm", lb(481, y - 90, z, x + 140, y + 90, z + 100, TRIG), "Key Card", "the Key Card",
        "Keep the Allies from stealing the Key Card.", "Steal the Key Card and take it to the reader at the Tape Vault.", 19, objflags=2, customimage="gfx/wf_falkenstein/cm_keycard")
    y, z = VAULT[1], Z[-1]
    m.add(lb(1152, y - 4, z + 36, 1172, y, z + 68, {"s": T("card_slot", fit=(1, 1)), "*": METAL}, True))
    m.ent("trigger_flagonly_multiple", [lb(1030, y - 76, z + 2, 1190, y - 5, z + 80, TRIG)], targetname="card_slot", scriptname="card_slot", spawnflags=1)


def rain_pipe(m):
    """Clip around the climbable rain pipe on the north face, removed with the mantrap."""
    m.ent("func_static", [lb(L.BW - 80, L.BL, 48, L.BW - 8, L.BL + 36, 240, CLIP)], targetname="pipe_block", scriptname="pipe_block")


def windows(m):
    """Breakable glass; the two machine-gun windows on +2 stay open."""
    t = T("glass", 0.5)
    for axis, a, th, u0, u1, z0, z1, _ in building.WINDOWS:
        n = max(1, round((u1 - u0) / 74))
        mg = axis == "y" and z0 > Z[2] and (u0 > 1500 or u0 < 400)
        outer = "e" if axis == "y" else "s"
        mk = (lambda u, v, za, zb, d0, d1, tex, det=True: lb(a + d0, u, za, a + d1, v, zb, tex, det)) if axis == "y" else \
             (lambda u, v, za, zb, d0, d1, tex, det=True: lb(u, a + d0, za, v, a + d1, zb, tex, det))
        # white casing standing out of the cladding
        d0, d1 = (th, th + 3) if axis == "y" else (-3, 0)
        ins = (lambda k: (-k, th - 4)) if axis == "y" else (lambda k: (4, th + k))       # reaches k into the room
        frame = [mk(u0 - 5, u1 + 5, z1, z1 + 5, d0, d1, FRAME), mk(u0 - 5, u1 + 5, z0 - 5, z0, d0, d1, FRAME),
                 mk(u0 - 5, u0, z0, z1, d0, d1, FRAME), mk(u1, u1 + 5, z0, z1, d0, d1, FRAME),
                 mk(u0, u1, z0, z0 + 3, *ins(2), FRAME), mk(u0, u1, z1 - 3, z1, *ins(1), FRAME)]           # window board and lining, no bare reveal in the room
        # panes with coloured panels between them; the machine-gun windows keep only the outer panels
        w, pw = u1 - u0, 14
        k = n - 1
        pane = (w - k * pw) / n
        for i in range(n):
            a0 = round(u0 + i * (pane + pw))
            a1 = round(u0 + i * (pane + pw) + pane)
            if not mg or i == 0:
                frame.append(mk(a0, a0 + 3, z0 + 3, z1 - 3, *(ins(0) if i == 0 else (8, th - 8)), FRAME))
            if not mg or i == n - 1:
                frame.append(mk(a1 - 3, a1, z0 + 3, z1 - 3, *(ins(0) if i == n - 1 else (8, th - 8)), FRAME))
            if mg:
                continue
            m.ent("func_explosive", [mk(a0 + 3, a1 - 3, z0 + 3, z1 - 3, 15, 17, t, False)], type="glass", health=10, mass=50)
            if i < k:
                a2 = round(u0 + (i + 1) * (pane + pw))
                frame.append(mk(a1, a2, z0 + 3, z1 - 3, 5, th - 5, {outer: INFILL[(i + PANEL.index(z0) if z0 in PANEL else i) % 3], "*": METAL_L}))
        m.add(frame)


PANEL = [Z[lv] + 40 for lv in (0, 1, 2)]       # every storey starts with another colour


def cabinets(m, x, y, z, yaw, name, health=True, ammo=True):
    """Stock cabinets side by side, facing yaw."""
    along = (0, 1) if yaw in (0, 180) else (1, 0)
    front = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[yaw]
    todo = [c for c, on in (("health", health), ("supply", ammo)) if on]
    for i, c in enumerate(todo):
        o = (i - (len(todo) - 1) / 2) * 60
        px, py = round(x + along[0] * o), round(y + along[1] * o)
        m.ent(f"misc_cabinet_{c}", origin=(px, py, z), angle=yaw, targetname=f"{name}_{c}", scriptname=f"{name}_{c}")
        cx, cy = px + front[0] * 28, py + front[1] * 28
        b = box(cx - 26, cy - 26, z + 4, cx + 26, cy + 26, z + 80, TRIG)
        if c == "health":
            m.ent("trigger_heal", [b], target=f"{name}_{c}", targetname=f"{name}_{c}_trig", scriptname=f"{name}_{c}_trig", healtotal=400)
        else:
            m.ent("trigger_ammo", [b], target=f"{name}_{c}", targetname=f"{name}_{c}_trig", scriptname=f"{name}_{c}_trig", ammototal=20, ammorate=1)
        m.add(box(px - 12, py - 12, z, px + 12, py + 12, z + 72, CLIP, True))
    m.ent("misc_commandmap_marker", origin=(x, y, z + 48), targetname=f"{name}_mcm", scriptname=f"{name}_mcm")
    cx, cy = x + front[0] * 40, y + front[1] * 40
    toi(m, f"{name}_toi", f"{name}_mcm", box(cx - 60, cy - 60, z + 4, cx + 60, cy + 60, z + 96, TRIG), "Cabinets", "the Supply Cabinets",
        "Supply cabinets.", "Supply cabinets.", 35, customimage="gfx/limbo/cm_healthammo")


def mg(m, x, y, floor, yaw, harc=50):
    """Gun without tripod resting on a 40 high sill or rail; (x, y) is its pivot.
    The engine lifts the gun 24 above the entity origin and lets players use it
    only when it is less than 40 above their own origin (floor + 24)."""
    m.ent("misc_mg42", origin=(x, y, floor + 28), angle=yaw, harc=harc, varc=45, spawnflags=2)
    m.add([box(x - 3, y - 3, floor + 40, x + 3, y + 3, floor + 45, METAL, True), box(x - 1, y - 1, floor + 45, x + 1, y + 1, floor + 52, METAL, True)])      # pintle


BODY = "common/clipweap_metal"


def inside(m):
    z = Z[0]
    # card reader next to the mantrap, on the lobby side
    x = L.CORE_X + 16
    reader = T("reader", fit=(1, 1))
    m.add(lb(x, 1034, z + 30, x + 5, 1070, z + 78, {"e": reader, "*": METAL}, True))
    m.ent("func_constructible", [lb(x + 5, 1040, z + 30, x + 8, 1064, z + 78, {"e": T("reader_hacked", fit=(1, 1)), "*": METAL}),
                                 lb(x, 1064, z, x + 3, 1067, z + 40, METAL), lb(x, 1056, z, x + 16, 1080, z + 22, {"e": T("bypass_box", fit=(1, 1)), "*": METAL_L})],
          targetname="card_reader", scriptname="card_reader", spawnflags=10)
    toi(m, "card_reader_toi", "card_reader", lb(x, 990, z, x + 96, 1114, z + 80, TRIG), "Card Reader", "the Mantrap Card Reader",
        "Stop the Allies from bypassing the Mantrap Card Reader.", "Bypass the Mantrap Card Reader.", 2, objflags=4, customimage="gfx/wf_falkenstein/cm_reader")
    # NOC flag
    fx, fy = 930, 1500
    m.ent("team_WOLF_checkpoint", origin=at(fx, fy, Z[1]), targetname="noc_flag", scriptname="noc_flag", target="noc_spawns", spawnflags=1, objflags=4, angle=90)
    m.ent("misc_gamemodel", origin=at(fx, fy, Z[1]), targetname="noc_flag_locked", scriptname="noc_flag_locked", angle=90, start=255, frames=211, fps=15, spawnflags=2,
          model="models/multiplayer/flagpole/flagpole.md3")          # the flag of the game itself, raised for the Allies
    # master tapes in the vault
    vx, vy, vz = 1080, 1850, Z[-1]
    # pickup range is 36 units from player to item origin, so the plinth stays slim
    m.add(lb(vx - 40, vy - 10, vz, vx + 40, vy + 10, vz + 40, {"t": METAL_L, "*": METAL}, True))
    m.ent("team_CTF_redflag", origin=at(vx, vy, vz + 41), angle=270, scriptname="tapes", message="the Master Tapes", count=1,
          model="models/mapobjects/wf_falkenstein/master_tapes.md3")
    m.ent("misc_commandmap_marker", origin=at(vx, vy, vz - 12), targetname="tapes_mcm", scriptname="tapes_mcm")
    toi(m, "tapes_toi", "tapes_mcm", lb(vx - 100, vy - 100, vz, vx + 100, vy + 60, vz + 100, TRIG), "Master Tapes", "the Master Tapes",
        "Keep the Allies from stealing the Master Tapes.", "Steal the Master Tapes and take them to the Uplink Terminal on the roof.", 19, objflags=2,
        customimage="gfx/wf_falkenstein/cm_tapes")
    # objective 2: power distribution of the security systems; brushes only give the models a body
    m.ent("func_explosive", [lb(632, 326, vz, 792, 352, vz + 88, BODY)], targetname="power", scriptname="power", spawnflags=4, type="metal", mass=250, dmg=20)
    gm(m, "power_panel", "power_model", at(712, 341, vz), 270)
    m.ent("func_static", [lb(632, 330, vz, 792, 352, vz + 88, BODY)], targetname="power_wreck", scriptname="power_wreck")
    gm(m, "power_panel_wreck", "power_wreck", at(712, 341, vz), 270)
    m.ent("target_smoke", origin=at(712, 336, vz + 80), targetname="power_smoke", scriptname="power_smoke", spawnflags=5, end_size=40)
    for x in (642, 782):
        m.add(lb(x - 5, 336, vz + 102, x + 5, 346, vz + L.CLEAR, METAL_L, True))
    # cable ducts fill the corners next to the cabinet
    m.add(lb(608, 316, vz, 630, 352, vz + L.CLEAR, METAL_L, True), lb(794, 316, vz, 816, 352, vz + L.CLEAR, METAL_L, True))
    toi(m, "power_toi", "power", lb(610, 226, vz, 814, 348, vz + 90, TRIG), "Power Distribution", "the Power Distribution",
        "Protect the Power Distribution. It keeps the Tape Vault locked.", "Dynamite the Power Distribution to unlock the Tape Vault and the basement gates.", 17, objflags=1,
        customalliesimage="gfx/wf_falkenstein/cm_power_blow", customaxisimage="gfx/wf_falkenstein/cm_power")


STATUS_ROWS = ("gate", "fence", "culvert", "mantrap", "noc", "power", "tapes", "uplink")      # alarm lamps on the board in the NOC
SCREENS = ["term_idle"] + [f"term_p{i}" for i in range(6)] + ["term_done"]


def gm(m, model, name, origin, yaw):
    """Model that the script can show and hide."""
    m.ent("misc_gamemodel", origin=origin, angle=yaw, targetname=name, scriptname=name, model=f"models/mapobjects/wf_falkenstein/{model}.md3")


def uplink(m):
    z = Z[3]
    s = T("terminal", fit=(1, 1))
    x0, x1, y0 = 664, 744, 896
    o = at((x0 + x1) // 2, y0 + 13, z)
    m.ent("func_constructible", [lb(x0, y0, z, x1, y0 + 26, z + 36, BODY), lb(x0, y0, z + 36, x1, y0 + 14, z + 96, BODY)],
          targetname="uplink_terminal", scriptname="uplink_terminal", spawnflags=9)
    gm(m, "uplink_terminal", "uplink_model", o, 90)
    m.ent("func_static", [lb(x0, y0 + 14, z + 40, x1, y0 + 15, z + 84, {"n": s, "*": METAL})], targetname="term_idle", scriptname="term_idle")
    # burnt-out remains until engineers rebuild it
    m.ent("func_static", [lb(x0, y0, z, x1, y0 + 26, z + 34, BODY)], targetname="uplink_wreck", scriptname="uplink_wreck")
    gm(m, "uplink_terminal_wreck", "uplink_wreck", o, 90)
    m.ent("target_smoke", origin=at((x0 + x1) // 2, y0 + 10, z + 66), targetname="uplink_smoke", scriptname="uplink_smoke", spawnflags=5, end_size=40)
    # one plate per state of the screen, switched by the script
    for n in SCREENS[1:]:
        m.ent("func_static", [lb(x0, y0 + 14, z + 40, x1, y0 + 15, z + 84, {"n": T(n, fit=(1, 1)), "*": METAL})], targetname=n, scriptname=n)
    m.add(lb(x0 - 16, y0 - 8, z, x1 + 16, y0 + 72, z + 1, HAZARD, True))
    toi(m, "uplink_toi", "uplink_terminal", lb(x0 - 72, y0 - 72, z, x1 + 72, y0 + 120, z + 96, TRIG), "Uplink Terminal", "the Uplink Terminal",
        "Dynamite the Uplink Terminal to interrupt the transmission.", "Deliver the Master Tapes to the Uplink Terminal and keep it running.", 18, objflags=2,
        customimage="gfx/wf_falkenstein/cm_uplink")
    m.ent("trigger_flagonly_multiple", [lb(x0 - 32, y0 + 28, z + 2, x1 + 32, y0 + 96, z + 90, TRIG)], targetname="uplink_deliver", scriptname="uplink_deliver", spawnflags=1)
    m.ent("script_mover", [lb(700, 1000, z - 14, 708, 1008, z - 6, CAULK)], targetname="uplink_clock", scriptname="uplink_clock")


CP = (52, 660)                                # back to the west wall


def command_post(m):
    """Only the Allies can build it, the Axis can blow it up again."""
    z = Z[0]
    x, y = CP
    r = "models/mapobjects/radios_sd/compost"
    for name, mdl in (("cp_neutral", "neutralclosed"), ("cp_allied_model", "alliedopened")):
        m.ent("misc_gamemodel", origin=at(x, y, z), angle=90, modelscale=1.5, targetname=name, scriptname=name, model=f"{r}{mdl}.md3", skin=f"{r}{mdl}.skin")
    b = lambda: [lb(32, y - 44, z, x + 24, y + 44, z + 72, "common/clipweap_metal")]
    m.ent("func_static", b(), targetname="cp_clip", scriptname="cp_clip")
    m.ent("func_constructible", b(), targetname="cp_built", scriptname="cp_allied", spawnflags=8)
    toi(m, "cp_toi", "cp_built", lb(x - 40, y - 90, z, x + 110, y + 90, z + 90, TRIG), "Command Post", "the Command Post",
        "Stop the Allies from constructing the Command Post.", "Construct the Command Post for faster charge bars.", 64, objflags=48, score=5)      # icons of the game


def cameras(m):
    def cam(pos, look, i=None, target=None):
        if target:
            m.ent("info_limbo_camera", origin=pos, target=target)
        else:
            m.ent("info_null", origin=look, targetname=f"cam_{i}")
            m.ent("info_limbo_camera", origin=pos, target=f"cam_{i}", objective=i)
    for n, (dx, dy) in (("allied_sw", (-300, -200)), ("allied_nw", (-250, 250)), ("allied_ne", (250, 250)), ("allied_se", (250, -250))):
        e = next(e for e in m.ents if e.keys.get("targetname") == f"{n}_wobj")
        x, y, z = (int(q) for q in e.keys["origin"].split())
        cam((x + dx, y + dy, z + 260), None, target=f"{n}_wobj")
    cam((-1000, 1500, 200), None, target="outpost_n_wobj")
    cam((700, -400, 200), None, target="outpost_s_wobj")
    cam(at(1300, 400, Z[-2] + 170), None, target="base_wobj")
    cam(at(1330, 80, Z[2] + 150), None, target="top_wobj")
    cam(at(1330, 1960, Z[1] + 160), None, target="noc_wobj")
    cam((-420, -1600, 260), (0, -1152, 90), 1)
    cam(at(1350, 1200, Z[0] + 150), at(1064, 1050, Z[0] + 50), 2)
    cam(at(800, 330, Z[1] + 130), at(CARD[0], CARD[1], Z[1] + 50), 3)
    cam(at(900, 1650, Z[-1] + 150), at(1080, 1850, Z[-1] + 40), 4)
    cam(at(1000, 1300, Z[3] + 220), at(704, 900, Z[3] + 60), 5)
    cam(at(712, 130, Z[-1] + 120), at(712, 330, Z[-1] + 40), 6)
    cam(at(420, 800, Z[0] + 150), at(CP[0], CP[1], Z[0] + 40), 7)


def build(m, terrain):
    m.ent("script_multiplayer", origin=at(200, 1700, Z[1] + 100), scriptname="game_manager")
    m.ent("info_player_intermission", origin=(1100, -1500, 420), angles="8 135 0")
    m.ent("info_player_deathmatch", origin=(0, -900, 60), angle=90)
    spawns(m, terrain)
    perimeter(m)
    doors(m)
    rain_pipe(m)
    windows(m)
    inside(m)
    key_card(m)
    uplink(m)
    command_post(m)
    # cabinets: two at the rear wall of +2 as drawn, one group per spawn
    sx, sy = L.SPAWN["SW"]
    cabinets(m, round(sx - 60), round(sy + 330), round(terrain.z_at(sx - 60, sy + 330)), 270, "cab_allied")
    cabinets(m, *at(1354, 860, Z[-2]), 180, "cab_base")
    cabinets(m, *at(700, 2002, Z[1]), 270, "cab_noc")
    cabinets(m, *at(44, 1620, Z[2]), 0, "cab_top_n", health=False)
    cabinets(m, *at(44, 480, Z[2]), 0, "cab_top_s", health=False)
    # machine guns: two windows on +2 (sketch 05) and the watchtower
    for y in (1745, 306):
        mg(m, *at(1386, y, Z[2]), 0)
    # one gun on each open side of the watchtower, the fourth side is the ladder
    tx, ty = L.TOWER
    for dx, dy, yaw in ((1, 0, 0), (0, 1, 90), (0, -1, 270)):
        mg(m, tx + dx * 98, ty + dy * 98, TOWER_Z, yaw, 60)
    cameras(m)


# --- access rules for tools/navcheck.py ------------------------------------------
PERIM = ("main_gate", "rear_fence", "culvert_grate")
MANTRAP = ("pipe_block", "mantrap_a", "mantrap_b", "sec_n", "sec_s", "tunnel_door")
GATES = ("gate_a", "gate_b", "gate_c")
BASEDOORS = ("base_door_1", "base_door_2", "base_door_3", "hot_door")
V = ("vault_door",)
GO, NO = True, False
_out = "gate (outside)"
NAV_RULES = [
    ("round start, allies", ("sewer_grate",) + PERIM + MANTRAP + GATES + BASEDOORS + V, _out, {"yard entrance": NO, "culvert outside": GO, "rear outside": GO, "outbuilding": NO, "tower top": NO}),
    ("gate blown", PERIM[1:] + MANTRAP + GATES + BASEDOORS + V, _out,
     {"yard entrance": GO, "lobby": GO, "EG N1": GO, "EG S1": GO, "core": NO, "command post": NO, "+1 NOC": NO, "-1 stairs": NO, "-2 plant": NO, "roof": NO}),
    ("rear fence blown", (PERIM[0], PERIM[2]) + MANTRAP, _out, {"yard entrance": GO}),
    ("culvert cleared, grate shut", ("sewer_grate",) + PERIM[:2] + MANTRAP + GATES + BASEDOORS + V, _out, {"sewer": GO, "-1 Obj2": NO, "-1 gate A": NO}),
    ("culvert cleared, boarded up", ("sewer_gate",) + PERIM[:2] + MANTRAP + GATES + BASEDOORS + V, _out, {"sewer": GO, "-1 Obj2": NO, "-1 gate A": NO}),
    ("culvert cleared", PERIM[:2] + MANTRAP + GATES + BASEDOORS + V, _out, {"yard entrance": NO, "-1 Obj2": GO, "-1 gate A": GO, "-1 stairs": NO, "-2 spawn": NO, "-1 Obj1 vault": NO, "core": NO}),
    ("culvert cleared, power gone", PERIM[:2] + MANTRAP + BASEDOORS + V, _out, {"-1 stairs": GO, "core": GO, "-1 Obj1 vault": NO}),
    ("mantrap bypassed", PERIM[1:] + GATES[:2] + BASEDOORS + V, _out,
     {"core": GO, "command post": GO, "+1 NOC": GO, "-1 Obj2": GO, "roof": GO, "uplink": GO, "-2 plant": GO, "-2 battery room": GO, "-2 spawn": NO, "-1 hot aisle": NO, "-1 Obj1 vault": NO}),
    ("vault open, gates closed", GATES[:2] + BASEDOORS, _out, {"-1 Obj1 vault": GO, "-2 spawn": NO}),
    ("axis at round start", PERIM + V, "-2 spawn", {"yard entrance": GO, "+1 NOC": GO, "roof": GO, "uplink": GO, "-1 Obj2": GO, "-1 gate B": GO, "-1 hot aisle": GO, "tower top": GO, "-1 Obj1 vault": NO, _out: NO}),
]
