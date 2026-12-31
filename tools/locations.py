"""Names of the places for chat, voice chat and the fireteam list: "(Server Hall West)" instead of "(D,5)".

ET: Legacy reads maps/<map>_loc.dat: one line "x y z name" per point, a player gets the name of the nearest point he
could see, "@" repeats the name before. The quotation marks around a name are for ETPro, which stops at a bare one with spaces. At most 1024 points and 32 kB. Points are taken from the positions where a player
can really stand (navcheck). Usage: locations.py          writes the file and checks every standing position."""
import sys

import numpy as np
from scipy.spatial import cKDTree

from navcheck import *
import building as B
import terrain
import washroom

OUT = ROOT / "src/maps/wf_falkenstein_loc.dat"
EYE = 24                                                # the origin of a player is 24 above the floor
W, H = L.BW, L.BL
# (name, x0, y0, x1, y1) building-local, the first match counts
ROOMS = {
    -2: [("Service Tunnel", -9999, -9999, 9999, 32), ("Plant Room", 0, 0, 472, 568), ("UPS Room", 0, 568, 472, 984), ("Spare Parts Store", 472, 0, 1112, 192),
         ("Basement Stairs", 1112, 0, W, 330), ("Basement Corridor", 472, 192, W, 336), ("Hot Aisle Stairs", 1284, 392, W, 700), ("Axis Spawn", 472, 336, W, 984)],
    -1: [("Tape Vault", *B.VAULT), ("Power Distribution", *B.OBJ2), ("Basement Hall of Fame", *B.HOF1), ("Assembly Room", *B.AXIS_ROOM), ("Museum", *B.MUSEUM),
         ("Hot Aisle", 1284, 424, W, 1592), ("Vault Entrance", 856, 1480, W, 1592), ("Basement Stairs", 1112, 96, W, 330), ("Server Hall Stairs", 0, 912, 272, 1240),
         ("Server Hall South", 0, 0, W, 544), ("Server Hall East", 828, 544, W, H), ("Server Hall West", 0, 544, 828, H)],
    0: [("Lobby", L.CORE_X + 8, 868, W, 1238), ("Mantrap", L.HALL_X + 8, 868, L.CORE_X + 8, 1238), ("Rear Hall", 0, 868, L.HALL_X + 8, 1238),
        ("North Stairs", 0, H - 232, 400, H), ("South Stairs", 0, 0, 400, 256), ("Command Post", 0, 456, L.WING_X + 8, 868),
        ("South Wing Rear", 0, 0, L.WING_X + 8, 456), ("North Wing Rear", 0, 1238, L.WING_X + 8, H), ("North Wing Lobby Side", L.CORE_X + 8, 1238, W, H), ("South Wing Lobby Side", L.CORE_X + 8, 0, W, 868),
        ("North Wing", 0, 1238, W, H), ("South Wing", 0, 0, W, 868)],
    1: [("Fire Escape", -200, 900, 0, 1160), ("Main Stairs", 716, 960, 1030, 1144), ("Control Room", 472, 1238, W, H), ("North Stairs", 0, H - 232, 344, H), ("South Stairs", 0, 0, 344, 256),
        ("Washrooms", 0, min(washroom.MEN), 290, max(washroom.MEN)), ("Washrooms", 0, min(washroom.WOMEN), 290, max(washroom.WOMEN)), ("Canteen", 872, 472, W, 868), ("Break Room", 872, 0, W, 472), ("Offices", 472, 0, 872, 868),
        ("First Floor Hall", 472, 868, W, 1238), ("First Floor Corridor", 0, 0, 472, H)],
    2: [("Hall of Fame", *B.HOF2), ("Testers' Office", 32, 888, 296, 1224), ("North Stairs", 0, H - 232, 280, H), ("South Stairs", 0, 0, 280, 256),
        ("Top Floor North", 0, B.HOF2[3], W, H), ("Top Floor South", 0, 0, W, B.HOF2[1]), ("Top Floor East", B.HOF2[2], 0, W, H), ("Top Floor West", 0, 0, B.HOF2[0], H)],
    3: [("Uplink Terminal", 540, 880, 880, 1080), ("Satellite Dish", 340, 200, 1070, 930), ("Roof South", 0, 0, W, 880), ("Roof North", 0, 880, W, H)],
}
# world coordinates, inside the fence and close to it
YARD = [("Main Gate", -460, -1500, 460, -860), ("Main Entrance", 128, 420, 440, 850), ("Truck", 600, 180, 900, 760), ("Outbuilding", *(v + (-16, -16, 16, 90)[i] for i, v in enumerate(L.SHED))),
        ("Rear Turnstile", 60, 1840, 460, 2400), ("Drainage Culvert", -2200, -110, -1840, 240), ("Watchtower", L.TOWER[0] - 200, L.TOWER[1] - 200, L.TOWER[0] + 200, L.TOWER[1] + 200),
        ("North Outpost", -1792, 1600, -1080, 2048), ("South Outpost", 760, -1152, 1408, -640), ("CO2 Tank", -1500, -290, -1290, -90),
        ("Yard North", -1792, 1632, 1408, 2048), ("Yard South", -1792, -1152, 1408, -416), ("Yard West", -1792, -1152, -1280, 2048), ("Yard East", 128, -1152, 1408, 2048)]


# distance between two points; big open areas need few, small spots inside them many
WIDE = {"Yard": 300, "Roof": 230, "Service": 200, "Satellite": 150, "Uplink": 100, "Truck": 110, "Main": 110, "Testers'": 120, "Basement": 150, "CO2": 90, "Outbuilding": 150, "Watchtower": 130, "South": 160,
        "Hot": 100, "Power": 90, "Assembly": 110, "Mantrap": 130}


def match(table, x, y):
    return next((n for n, a, b, c, d in table if a <= x <= c and b <= y <= d), None)


def zone(x, y, z):
    """Name for a standing position (feet, world)."""
    lx, ly = x - L.BX, y - L.BY
    inside = 0 <= lx <= W and 0 <= ly <= H
    if inside or (z > 290 and -120 <= lx < 0 and 900 < ly < 1160):
        lv = max((k for k in L.Z if L.Z[k] <= z + 60), default=-2)
        return match(ROOMS[lv], lx, ly)
    if z > 600 and -160 < lx < W + 160 and -160 < ly < H + 160:           # edge of the roof
        return match(ROOMS[3], min(max(lx, 0), W), min(max(ly, 0), H))
    if z > 60 and -40 < lx < W + 40 and -40 < ly < H + 40:                 # window sills
        return None
    if -160 < z < -70 and y > L.SHED[3] + 200:
        return "Sewer" if x > L.C[0] - 100 else "Brook"
    if z < -70:
        return "Service Tunnel"
    return match(YARD, x, y)


ROAD_NAMES = {"nw": "Northwest Road", "north": "North Road", "ne": "Northeast Road", "east": "East Road", "sw": "Southwest Road", "se": "Southeast Road", "link": "Main Gate Road"}


def country(x, y):
    if x > L.PORTAL_X - 700 and y < -4000:
        return "Tunnel to Wolfsgrund"
    for k, (a, b) in L.SPAWN.items():
        if k == "SW" and np.hypot(x - a, y - b) < 800:
            return "Southwest Staging Area"
    d, k = min((terrain_road(p, x, y), k) for k, p in ROADS.items())
    if d < 420:
        return ROAD_NAMES[k]
    ns, ew = ("North" if y > 1600 else "South" if y < -1000 else ""), ("east" if x > 900 else "west" if x < -900 else "")
    return (ns + ew).capitalize() + " Woods"


ROADS = {k: np.concatenate([np.linspace(L.sketch(*a), L.sketch(*b), 12) for a, b in zip(p, p[1:])]) for k, p in L.ROADS.items()}
terrain_road = lambda p, x, y: float(np.hypot(p[:, 0] - x, p[:, 1] - y).min())


def thin(pts, gap):
    """Few points that cover all: none closer together than the gap."""
    keep, tree = [], []
    cells = {}
    for p in pts:
        c = tuple((p // gap).astype(int))
        near = [q for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) for q in cells.get((c[0] + i, c[1] + j, c[2] + k), ())]
        if all(np.linalg.norm(p - q) >= gap for q in near):
            cells.setdefault(c, []).append(p)
            keep.append(p)
    return keep


def main():
    nav = Nav(parse(ROOT / "src/maps/wf_falkenstein.map"))
    d = nav.dist(PLACES["gate (outside)"])
    by, unknown = {}, []
    for k, (cell, z) in enumerate(nav.nodes):
        if np.isfinite(d[k]):
            i, j = divmod(cell, NY)
            x, y = XS[i], YS[j]
            n = zone(x, y, z)
            if n is None:
                if (z < 60 or z > 600) and L.C[0] < x < L.C[2] and L.C[1] < y < L.C[3]:
                    unknown.append((x, y, z))
                continue
            by.setdefault(n, []).append((x, y, z + EYE))
    print(f"{sum(map(len, by.values()))} positions in {len(by)} places, {len(unknown)} without a name {unknown[:3]}")
    names = {n for t in ROOMS.values() for n, *_ in t} | {n for n, *_ in YARD}
    print("never reached:", sorted(names - set(by)))
    out, every, label = {}, [], []
    for n, p in by.items():
        p = np.array(p, float)
        order = np.argsort(np.hypot(*(p[:, :2] - p[:, :2].mean(0)).T), kind="stable")
        out[n] = thin(p[order], WIDE.get(n.split()[0], 160))
        every.append(p)
        label += [n] * len(p)
    t = terrain.Terrain()
    for x in np.arange(-L.PLAY + 300, L.PLAY, 700):
        for y in np.arange(-L.PLAY + 300, L.PLAY, 700):
            if not (L.C[0] - 250 < x < L.C[2] + 250 and L.C[1] - 250 < y < L.C[3] + 250):
                out.setdefault(country(x, y), []).append(np.array([x, y, float(t.z_at(x, y)) + EYE]))
    pts, who, lines = [], [], ["// Places of wf_falkenstein by wahke, made by tools/locations.py"]
    for n in sorted(out):
        for i, p in enumerate(out[n]):
            lines.append(f"{p[0]:.0f} {p[1]:.0f} {lower_z(p[2]):.0f} " + (f'"{n}"' if i == 0 else "@"))
            pts.append(p); who.append(n)
    every, label, who = np.concatenate(every), np.array(label), np.array(who)
    got = who[cKDTree(np.array(pts)).query(every)[1]]
    text = "\n".join(lines) + "\n"
    print(f"{len(pts)} points, {len(text)} bytes, right name on {(got == label).mean():.1%} of all positions")
    for n in sorted(set(label)):
        m = label == n
        r = (got[m] == n).mean()
        if r < .9:
            v, c = np.unique(got[m][got[m] != n], return_counts=True)
            print(f"  {n}: {r:.0%}, otherwise {v[c.argmax()]}")
    if len(pts) > 1000 or len(text) > 30000:
        raise SystemExit("too many points for the game")
    OUT.write_text(text, encoding="ascii", newline="\n")
    np.savez(BUILD / "loc.npz", every=every, label=label, pts=np.array(pts), who=who)


if __name__ == "__main__":
    main()
