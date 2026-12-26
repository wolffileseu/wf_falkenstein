"""Thunderstorm over the valley: lightning above the rim of the mountains, a flash over the land, thunder after the time the sound needs."""
import layout as L
from mapfmt import CAULK, Tex, box

GAP = 32                                   # between the fog and the sky brushes; the bolts hang in it, clear of the fog
W, LOW = 1900, 2080
#        side, middle along the wall, picture, mirrored
BOLTS = [("n", -1900, 1, 1), ("n", 2300, 2, -1), ("w", 1500, 3, 1), ("w", -2600, 1, -1), ("e", 900, 2, 1), ("s", 600, 3, -1)]
# speakers of the speaker script (generators/ambience.py), heard everywhere
THUNDER = ("near_1", "near_2", "mid_1", "mid_2", "far_1", "far_2")


def build(m, terrain):
    h, top = L.PLAY + L.RIM, L.SKY_TOP - GAP
    for i, (side, u, pic, flip) in enumerate(BOLTS, 1):
        a, b = u - W // 2, u + W // 2
        c = h - GAP // 2
        r, face = {"n": ((a, c, LOW, b, c + 2, top), "s"), "s": ((a, -c - 2, LOW, b, -c, top), "n"),
                   "e": ((c, a, LOW, c + 2, b, top), "w"), "w": ((-c - 2, a, LOW, -c, b, top), "e")}[side]
        m.ent("func_static", [box(*r, {face: Tex(f"wf_falkenstein/bolt_{pic}", fit=(flip, 1)), "*": "common/nodraw"})], targetname=f"bolt_{i}", scriptname=f"bolt_{i}")
    # as on Radar: a light with direction reaches the whole land outside; nobody deep in the building sees its entity
    for k, (style, ang) in enumerate((("pampga", "-50 60 0"), ("nakea", "-40 215 0")), 1):
        m.ent("dlight", origin=(-1900 if k == 1 else 1900, -2600 if k == 1 else 2600, 2600), targetname=f"flash_{k}", angles=ang, stylestring=style, _color="1 1 1", spawnflags=6)      # brighter letters than p burn out the floors behind the windows
    m.ent("script_mover", [box(0, 0, 2300, 8, 8, 2308, CAULK)], targetname="storm", scriptname="storm")


def script(E):
    def stroke(i, flash, wait, sound, again=False):
        a = [f"setstate bolt_{i} default", f"alertentity flash_{flash}", "wait 100", f"setstate bolt_{i} invisible", "wait 60", f"setstate bolt_{i} default", "wait 140", f"setstate bolt_{i} invisible"]
        if again:
            a += ["wait 180", f"setstate bolt_{i} default", "wait 90", f"setstate bolt_{i} invisible"]
        return a + [f"wait {wait}", f"togglespeaker thunder_{sound}", "trigger storm next"]
    n = len(BOLTS)
    E["storm"] = {"spawn": ["wait 400", *[f"setstate bolt_{i} invisible" for i in range(1, n + 1)], "accum 0 set 0", "trigger storm next"],
                  "trigger next": ["wait random 14000 38000", f"accum 0 random {n}", *[f"accum 0 trigger_if_equal {k} storm strike{k + 1}" for k in range(n)]],
                  "trigger strike1": stroke(1, 1, 250, "near_1", True), "trigger strike2": stroke(2, 2, 1500, "mid_1"),
                  "trigger strike3": stroke(3, 1, 2600, "far_1"), "trigger strike4": stroke(4, 1, 400, "near_2", True),
                  "trigger strike5": stroke(5, 2, 1900, "mid_2", True), "trigger strike6": stroke(6, 2, 3200, "far_2")}
