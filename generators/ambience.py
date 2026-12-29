"""Looped sounds at the machines: writes src/sound/maps/<map>.sps from the models in the generated map.

Speaker scripts cost no entities. The ranges are short on purpose: a machine is heard next to it, not through the building."""
import math
import re
import struct
import sys
from pathlib import Path

import sewer
import storm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
from common import lower_z


ROOT = Path(__file__).resolve().parent.parent
MAP = ROOT / "src" / "maps" / "wf_falkenstein.map"
RAW = ROOT / "build" / "raw" / "wf_falkenstein.bsp"
OUT = ROOT / "src" / "sound" / "maps" / "wf_falkenstein.sps"
REL = "sound/wf_falkenstein/ambience/"
OUT_REL = "sound/wf_falkenstein/outside/"
# model pattern -> loop, volume (127 = as recorded), range (fades evenly, silent at 1.06 x range), one speaker stands for all machines within this distance, targetname
RULES = [
    (r"rack_slim_(servers|servers2|door|glass)", "rack_fans_01_loop", 70, 240, 225, None),
    (r"rack_slim_(rear|rear2)", "rack_fans_02_loop", 80, 240, 225, None),
    (r"rack_slim_storage", "server_hdd_fans_loop", 60, 170, 260, None),
    (r"rack_slim_network", "server_hall_loop", 50, 170, 320, None),
    (r"rack_slim_tapes", "server_room_real_loop", 90, 200, 220, None),
    (r"crac_unit", "air_conditioner_loop", 110, 280, 40, None),
    (r"ac_indoor", "air_conditioner_loop", 130, 200, 40, None),
    (r"ac_outdoor|ac_unit|roof_ac", "../outside/rooftop_hvac_loop", 110, 300, 40, None),
    (r"ups_cabinet", "electrical_atmos_loop", 100, 230, 130, None),
    (r"transformer|solar_inverter", "../outside/electrical_hum_loop", 255, 380, 40, None),
    (r"siren_mast", "../outside/distant_speaker_hum_loop", 255, 420, 40, None),
    (r"power_panel", "electrical_atmos_loop", 220, 260, 40, "power_hum"),       # silenced by the script when it is blown up
    (r"crt_monitor|retro_pc|uplink_terminal", "computer_server_room_loop", 45, 170, 260, None),
    (r"cat", "cat_purr_loop", 110, 150, 40, "cat_purr"),
    (r"printer", "printer_jam_loop", 80, 230, 40, None),
    (r"vending_(cola|snack)", "air_conditioner_loop", 90, 170, 90, None),
]
LIMIT = 250                       # the engine takes 256


import layout as L


def models():
    for block in re.split(r"(?m)^// entity \d+\s*$|^\}\s*$\n(?=\{|//)", MAP.read_text()):
        k = dict(re.findall(r'(?m)^"([^"]+)" "([^"]*)"$', block))
        if k.get("targetname") == "egg_cat_1":                  # the cat is a mover, its place follows from its brushes
            import eggs2
            yield "cat", (L.BX + eggs2.CAT[0], L.BY + eggs2.CAT[1], L.Z[1] + eggs2.CAT[2] + 8)
        if k.get("model", "").endswith(".md3") and "origin" in k:
            yield Path(k["model"]).stem, tuple(map(float, k["origin"].split()))


def speakers():
    todo, out = list(models()), []
    for pattern, loop, volume, reach, spread, name in RULES:
        spots = [p for n, p in todo if re.fullmatch(f"(?:{pattern})(?:_inst)?", n)]
        while spots:
            # the spot with the most machines around it speaks for them
            best = max(spots, key=lambda p: sum(math.dist(p, q) < spread for q in spots))
            near = [q for q in spots if math.dist(best, q) < spread]
            c = [sum(q[i] for q in near) / len(near) for i in range(3)]
            at = min(near, key=lambda q: math.dist(c, q))
            out.append((loop, at, volume, reach, name))
            spots = [q for q in spots if math.dist(at, q) >= spread]
    return out


def outside():
    """Rain, and three zones that blend into each other: at the building, on the way there, dark forest.
    Inside only what comes through the outer walls is left."""
    import layout as L
    from terrain import Terrain
    t, out = Terrain(), []
    x0, y0, x1, y1 = L.BX, L.BY, L.BX + L.BW, L.BY + L.BL
    ring = [(x, y) for x in (x0 - 420, x1 + 420) for y in range(y0 - 200, y1 + 300, 600)] + \
           [(x, y) for y in (y0 - 420, y1 + 420) for x in range(x0 + 350, x1, 700)]
    points = [*ring, *(p for r in t.roads.values() for p in r)]

    def wall(x, y):
        return math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))

    def place(loop, volume, reach, spread, near, far, up=160):
        spots = []
        for x, y in points:
            if near <= wall(x, y) < far and x < L.PORTAL_X - 300 and all(math.dist((x, y), q) > spread for q in spots):
                spots.append((x, y))
                out.append((loop, (x, y, float(t.z_at(x, y)) + up), volume, round(min(reach, wall(x, y) + 80)), None))
    place("sound/world/rain_hard", 220, 1000, 760, 380, 1e9)
    place(OUT_REL + "datacenter_exterior_loop", 255, 700, 900, 380, 700)
    place(OUT_REL + "forest_approach_loop", 255, 1100, 1000, 900, 2000)
    place(OUT_REL + "forest_dark_loop", 220, 1300, 1100, 2000, 1e9, 260)
    for y in range(sewer.Y0 + 200, sewer.Y1, 560):
        out.append((OUT_REL + "brook_loop", (float(sewer.middle(y)), y, float(sewer.bed(y)) + 40), 190, 520, None))
    for x, y in ((-1700, 64), (-1504, -60), (-1330, -264)):   # the gutter; the last one is the drain
        out.append((OUT_REL + "brook_loop", (x, y, sewer.F + 20), 110 if y > -200 else 170, 300, None))
    for x in (x0 + 240, x0 + 704, x1 - 240):              # on the roof, out of reach for the top floor
        for y in range(y0 + 250, y1, 516):
            out.append(("sound/world/rain_hard", (x, y, L.Z[3] + 200), 255, 330, None))
    return out


def radios():
    """The set of the command post: silent until a team has built it (enablespeaker in the map script)."""
    return [(f"sound/world/radio_{n}", (-1228, 244, 156), 90, 420, f"cp_{t}_sound") for n, t in (("allies", "allied"),)]


def height(z):
    """Standing machines have their origin at the floor or in the middle: speak from chest height."""
    return z + 40 if round(z) in (-336, -120, 0, 96, 312, 528, 744) else z


def solid_test():
    """Is a point inside a wall? The engine never plays a loop from there. Asks the compiled map, tools/build.py calls again after the bsp stage."""
    if not RAW.exists():
        return lambda p: False
    b = RAW.read_bytes()
    lump = lambda i, fmt, size: [struct.unpack_from(fmt, b, o) for o0, n in [struct.unpack_from("<2i", b, 8 + 8 * i)] for o in range(o0, o0 + n, size)]
    planes, nodes, leafs = lump(2, "<4f", 16), lump(3, "<3i", 36), lump(4, "<i", 48)

    def inside(p):
        n = 0
        while n >= 0:
            q = planes[nodes[n][0]]
            n = nodes[n][1 if p[0] * q[0] + p[1] * q[1] + p[2] * q[2] >= q[3] else 2]
        return leafs[-n - 1][0] < 0
    return inside


def free(p, inside, name):
    """The same place, or the nearest one beside it outside all walls."""
    if not inside(p):
        return p
    for r in range(4, 100, 4):
        for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
            q = (p[0] + dx * (1 + 4 / r), p[1] + dy * (1 + 4 / r), p[2])
            if not inside((p[0] + dx, p[1] + dy, p[2])) and not inside(q):
                print("speaker out of the wall:", name.split("/")[-1], p, "->", q)
                return q
    raise SystemExit(f"speaker in solid: {name} {p}")


def build():
    s = [((REL + q[0]).replace("ambience/../", ""), (*q[1][:2], height(q[1][2])), *q[2:]) for q in speakers()] + outside()
    s += radios()
    assert 0 < len(s) <= LIMIT, len(s)
    walls = solid_test()
    s = [(q[0], free(q[1], walls, q[0]), *q[2:]) for q in s]
    text = "speakerScript\n{\n"
    for loop, (x, y, z), volume, reach, name in s:
        text += f'\tspeakerDef {{\n\t\tnoise "{loop}.wav"\n\t\torigin {x:.2f} {y:.2f} {lower_z(z):.2f}\n'
        text += f'\t\ttargetname "{name}"\n' if name else ""
        text += f'\t\tlooped "{'off' if name and name.startswith('cp_') else 'on'}"\n\t\tbroadcast "no"\n\t\tvolume {volume}\n\t\trange {reach}\n\t}}\n\n'
    for n in storm.THUNDER:
        text += f'\tspeakerDef {{\n\t\tnoise "sound/wf_falkenstein/thunder_{n}.wav"\n\t\torigin 0.00 0.00 {lower_z(2400):.2f}\n\t\ttargetname "thunder_{n}"\n'
        text += f'\t\tlooped "no"\n\t\tbroadcast "global"\n\t\tvolume {200 if n.startswith("near") else 150}\n\t}}\n\n'
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text + "}\n", newline="\n")
    print(len(s), "speakers", {k: sum(q[0] == k for q in s) for k in sorted({q[0] for q in s})})


if __name__ == "__main__":
    build()
