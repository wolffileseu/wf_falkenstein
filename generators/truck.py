"""Second finale (author's request): three Hall of Fame plaques go into a truck,
the truck leaves through the south-east tunnel towards the next village.

The route is a quadratic B-spline: segment i runs between the midpoints of the
way points i and i+1, the way point itself is the control point. That keeps the
curve smooth without tuning a single control by hand."""
import math

import numpy as np

import layout as L
import sound_doors
import md3
import terrain as terr
from building import HOF2
from lighting import mast
from gameplay import CLIP, D, ORG, TRIG, P, Tex, Z, at, lb, slide, toi
from mapfmt import CAULK, box, hull
from mats import *

YARD = [(760, 820), (760, 500), (750, 180), (640, -140), (420, -440), (170, -720), (20, -1010), (0, -1330), (90, -1640)]
HULL = "common/clipweap"     # stops players and lets explosions reach the truck
STEP = 380                 # distance of the way points on the road
MODEL = "models/mapobjects/blitz_sd/"
PLAQUES = ("silver", "gold", "bronze")          # south to north in the hall, and across the truck bed
PLAQUE_DIR = "models/mapobjects/wf_falkenstein/"


def waypoints():
    se = terr.resample(L.ROADS["se"])[::-1]                           # gate junction -> corner
    se = se[np.hypot(se[:, 0] - YARD[-1][0], se[:, 1] - YARD[-1][1]).argmin():]
    sy = L.SPAWN["SE"][1]
    tail = np.array([(x, sy) for x in range(int(L.SPAWN["SE"][0]) + 48, L.PORTAL_X + 1700, 48)])
    road = np.vstack([se, tail])
    out, last = [np.array(p, float) for p in YARD], np.array(YARD[-1], float)
    for p in road:
        if np.hypot(*(p - last)) >= STEP:
            out.append(p)
            last = p
    return out


def nodes():
    w = waypoints()
    mid = [(a + b) / 2 for a, b in zip(w, w[1:])]
    return mid, w[1:-1]                                            # segment i: mid[i] -> mid[i+1], control w[i+1]


def segments():
    """Segments driven by the truck, out into the open behind the tunnel; the remaining ones only give it a heading."""
    mid, _ = nodes()
    return next(i for i, p in enumerate(mid) if p[0] > L.PORTAL_X + L.PORTAL_LEN - 150)


def road_z(t, p):
    """Road height; in the tunnel the terrain below the floor does not count."""
    return t.spawn_z["SE"] if L.SPAWN["SE"][0] < p[0] < L.PORTAL_X + L.PORTAL_LEN else t.z_at(*p)


def spline(t):
    """Main and control points with heights. The control heights are fitted so that
    the curve between two main points follows the road surface."""
    mid, ctl = nodes()
    P = [np.array([*p, road_z(t, p)]) for p in mid]
    C = []
    s = np.linspace(0.1, 0.9, 17)
    for a, c, b in zip(P, ctl, P[1:]):
        xy = [(1 - q) ** 2 * a[:2] + 2 * q * (1 - q) * c + q * q * b[:2] for q in s]
        w = 2 * s * (1 - s)
        rest = np.array([road_z(t, p) for p in xy]) - (1 - s) ** 2 * a[2] - s * s * b[2]
        C.append(np.array([*c, (w * rest).sum() / (w * w).sum()]))
    return P, C


def build(m, t):
    mid, ctl = spline(t)
    g = lambda p: (round(p[0]), round(p[1]), round(p[2]) + 1)
    for i, p in enumerate(mid):
        k = dict(target=f"wftr_{i + 1}", control=f"wftc_{i}") if i + 1 < len(mid) else {}
        m.ent("info_train_spline_main", origin=g(p), targetname=f"wftr_{i}", **k)
        if k:
            m.ent("info_train_spline_control", origin=g(ctl[i]), targetname=f"wftc_{i}")
    x, y, z = g(mid[0])

    def rel(o, x0, y0, z0, x1, y1, z1, tex):
        return box(o[0] + x0, o[1] + y0, o[2] + z0, o[0] + x1, o[1] + y1, o[2] + z1, tex)
    o = (x, y, z)
    for dy in (-110, 110):                                     # the cab is a dark model lit by the light grid where it is parked
        m.ent("light", origin=(x + 230, y + dy, z + 130), light=85, spawnflags=3, _color="1 0.86 0.66")
    org = lambda c: rel(c, -2, -2, -2, 2, 2, 2, ORG)
    # body: modelled along +x, the script turns it into the parking direction
    m.ent("script_mover", [rel(o, 0, -58, 20, 170, 58, 52, HULL), rel(o, 0, -58, 52, 170, -54, 74, HULL), rel(o, 0, 54, 52, 170, 58, 74, HULL),
                           rel(o, 170, -56, 20, 281, 56, 106, HULL), org(o)],
          targetname="truck", scriptname="truck", spawnflags=62, health=390, description="Truck", model2=MODEL + "blitzbody.md3")
    for n, mdl, dx in (("truck_wheels_b", "blitzwheelsb", 69), ("truck_wheels_f", "blitzwheelsf", 240)):
        m.ent("misc_gamemodel", origin=(x + dx, y, z + 21), targetname=n, scriptname=n, model=f"{MODEL}{mdl}.md3")
    # loaded plaques lie on the bed, readable for the escort behind the truck
    for i, c in enumerate(PLAQUES):
        md3.moved(f"plaque_{c}", f"plaque_{c}_bed", (-52, (i - 1) * 36, 36), 180, flat=True)
        n = f"plaque_{i + 1}_bed"
        m.ent("misc_gamemodel", origin=(x + 69, y, z + 21), targetname=n, scriptname=n, model=f"{PLAQUE_DIR}plaque_{c}_bed.md3")
    b = (x + 69, y, z + 21)
    m.ent("trigger_multiple", [rel(b, -290, -290, -60, 290, 290, 140, TRIG), org(b)], targetname="truck_escort", scriptname="truck_escort",
          target="truck_go", spawnflags=2, wait=0.1)
    m.ent("target_script_trigger", origin=(x, y + 60, z + 60), targetname="truck_go", scriptname="truck_go", target="run")
    m.ent("target_script_trigger", origin=(x, y + 80, z + 60), targetname="truck_halt", scriptname="truck_halt", target="run")
    m.ent("func_timer", origin=(x, y + 100, z + 60), target="truck_halt", spawnflags=1, wait=0.1)
    m.ent("target_smoke", origin=(x + 240, y, z + 60), targetname="truck_smoke", scriptname="truck_smoke", spawnflags=5, end_size=30)
    m.ent("target_speaker", origin=(x + 240, y, z + 40), targetname="truck_engine", scriptname="truck_engine", noise="sound/player/default/blank.wav")
    toi(m, "truck_toi", "truck_repair", rel(b, -230, -230, -60, 230, 230, 120, TRIG), "Truck", "the Truck",
        "Stop the Truck. Dynamite and satchel charges damage it.", "Repair the Truck and escort it to the tunnel in the southeast.", 14, objflags=16,
        customimage="gfx/limbo/cm_truck", override="The Truck has been repaired")
    m.ents[-1].brushes.append(org(b))
    # carries the repair state only; parked far above the map
    m.ent("func_constructible", [box(x, y, 2300, x + 16, y + 16, 2316, CLIP)], targetname="truck_repair", scriptname="truck_repair", spawnflags=553, health=50)
    m.ent("trigger_flagonly_multiple", [box(x - 90, y - 60, z, x + 90, y + 130, z + 110, TRIG)], targetname="truck_load", scriptname="truck_load", spawnflags=1)
    hall(m)
    m.ent("info_null", origin=(x, y - 100, z + 40), targetname="cam_8")
    m.ent("info_limbo_camera", origin=(x + 420, y - 520, z + 240), target="cam_8", objective=8)


def hall(m):
    a, b, c, d = HOF2
    z = Z[2]
    v = Tex(P + "door_security", fit=(1, 1))
    slide(m, "hof_door", [lb(a + 5, 1002, z, a + 15, 1106, z + D, {"e": v, "w": v, "*": METAL_L})], 90, axis_only=False, key=-1, wait=-1, speed=44, type=sound_doors.VAULT)
    px = c - 46                               # items need 18 units of free space around them
    for i, y in enumerate((860, 1050, 1240)):
        m.add(lb(px - 10, y - 32, z, c - 24, y + 32, z + 40, {"t": METAL_L, "*": METAL}, True), lb(px - 13, y - 35, z, c - 24, y + 35, z + 4, METAL_L, True), lb(px - 11, y - 33, z + 35, c - 24, y + 33, z + 38, METAL_L, True))
        m.ent("team_CTF_redflag", origin=at(px, y, z + 41), angle=180, scriptname=f"plaque_{i + 1}", message="a Hall of Fame Plaque", count=1, model=f"{PLAQUE_DIR}plaque_{PLAQUES[i]}.md3")
    # one icon for all three: the game has room for 18 objectives
    m.ent("misc_commandmap_marker", origin=at(px, 1050, z + 60), targetname="hof_mcm", scriptname="hof_mcm")
    toi(m, "hof_toi", "hof_mcm", lb(px - 160, 770, z, px + 30, 1330, z + 100, TRIG), "Hall of Fame", "the Hall of Fame",
        "Keep the three Hall of Fame plaques in the building.", "Carry the three Hall of Fame plaques to the Truck in the yard.", 19, objflags=2,
        customimage="gfx/wf_falkenstein/cm_plaque_gold")


def beyond(m, t, e, cy, z):
    """What one sees through the tube: the road runs down the gorge, far below lies the next village (picture of map 2 at night)."""
    hw, x = 170, L.PORTAL_X + 2150
    for s in (-1, 1):                                             # frame of the far mouth
        a, b = sorted((cy + s * hw, cy + s * (hw + 24)))
        m.add(box(e, a, z - 40, e + 8, b, z + 272, METAL_L, True))
    m.add(box(e, cy - hw, z + 248, e + 8, cy + hw, z + 272, METAL_L, True))
    w, h, z0 = 1060, 662, z - 285
    for i, y in enumerate((cy, cy - w)):                          # two halves, the left one lies in the north
        m.add(box(x, y, z0, x + 8, y + w, z0 + h, {"w": T(f"village_night_{i + 1}", fit=(1, 1)), "*": CAULK}, True))
    mast(m, e + 260, cy - 172, round(t.z_at(e + 260, cy - 172)) - 8, 0, 1, 900, 300)
    rng, placed = np.random.default_rng(11), []
    for want, names, d0, scale in ((46, ("tree_spruce_a", "tree_spruce_b", "tree_spruce_c"), 235, (.8, 1.25)), (12, ("bush_a", "bush_b"), 190, (.9, 1.3)), (7, ("rock_a", "rock_b"), 200, (.8, 1.4))):
        n = 0
        while n < want:
            dx = rng.uniform(90, 1420)
            dy = (d0 + abs(rng.normal(0, 260)) + 0.4 * dx * (dx > 260)) * rng.choice((-1, 1))
            p = e + dx, cy + dy
            near = [t.z_at(p[0] + a, p[1] + b) for a in (-20, 20) for b in (-20, 20)]
            if max(near) - min(near) > 52 or any(math.dist(p, q) < 95 for q in placed) or math.dist(p, (e + 260, cy - 172)) < 90 or dx > 260 and abs(dy) < 180 + 0.38 * dx:
                continue                                          # too steep, too close, or in front of the village
            placed.append(p)
            m.ent("misc_model", origin=(round(p[0]), round(p[1]), round(min(near)) - 3), angle=int(rng.integers(360)), modelscale=round(rng.uniform(*scale), 2),
                  model=f"{PLAQUE_DIR}{names[rng.integers(len(names))]}.md3")
            n += 1


def portal(m, t):
    """Road tunnel to the next village in the south-east corner."""
    x, cy, z = L.PORTAL_X, round(L.SPAWN["SE"][1]), round(t.spawn_z["SE"])
    e, hw, h = x + L.PORTAL_LEN, 170, 248
    m.add(box(x, cy - 420, z - 60, e, cy - hw, z + 350, CONC, True), box(x, cy + hw, z - 60, e, cy + 420, z + 350, CONC, True),
          box(x, cy - hw, z + h, e, cy + hw, z + 350, CONC, True), box(x - 8, cy - hw - 24, z - 20, x, cy - hw, z + h + 24, METAL_L, True),
          box(x - 8, cy + hw, z - 20, x, cy + hw + 24, z + h + 24, METAL_L, True), box(x - 8, cy - hw, z + h, x, cy + hw, z + h + 24, HAZARD, True),
          box(x + 500, cy - hw, z - 20, x + 508, cy + hw, z + h, CLIP, True))
    m.add(box(x, cy - 440, z + 350, x + 8, cy + 440, L.SKY_TOP, CLIP, True))
    # hillside over the tunnel tube
    up = z + 1500                                                 # the skyline of the ridge that the road cuts through
    m.add(hull([(a, b, c) for a, b, c in [(x, cy - 420, z + 350), (x, cy + 420, z + 350), (e, cy - 420, z + 350), (e, cy + 420, z + 350),
                                          (e, cy - 420, up), (e, cy + 420, up)]], T("rock", 1.5), True))
    for dx in (120, 330):
        m.add(box(x + dx - 30, cy - 8, z + h - 6, x + dx + 30, cy + 8, z + h, {"b": T("light_tunnel", fit=(1, 1)), "*": METAL_L}, True))
        m.ent("light", origin=(x + dx, cy, z + h - 30), light=150 if dx < 200 else 100, spawnflags=3, _color="1 0.84 0.58")
    beyond(m, t, e, cy, z)
    for n, dx, dy, k in (("grass_tuft", -118, -226, 1.1),):                              # bushes would stick to the bare wall here
        bx, by = x + dx, cy + dy                                # soften the edges of the rock beside the mouth
        m.ent("misc_model", origin=(bx, by, round(min(t.z_at(bx + a, by + b) for a in (-12, 12) for b in (-12, 12))) - 3), angle=dx * 7 % 360, modelscale=k, model=f"{PLAQUE_DIR}{n}.md3")
    # town exit sign by the author: this village crossed out, the next one ahead (the names are part of the picture)
    sx, sy = x - 330, cy + 215
    sz = round(t.z_at(sx, sy))
    m.ent("misc_model", origin=(sx, sy, sz - 6), angle=270, modelscale=1.6, model="models/mapobjects/wf_falkenstein/town_sign.md3")
    m.add(box(sx - 4, sy - 4, sz - 20, sx + 8, sy + 4, sz + 140, CLIP, True))
