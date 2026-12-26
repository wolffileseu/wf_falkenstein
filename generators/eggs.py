"""Easter eggs in the two niches under the corner stairs on the ground floor (wish of the author).
South: the developer who never went home; his light compile has been standing at 99 % since 2003.
North: a secret LAN party camp with a red telephone that dials into the internet of 2003."""
import layout as L
import md3
from dctech import model
from gameplay import at, lb
from layout import Z
from mats import *
from props import REL, SOLID

Y1 = L.BL - 32


def light(m, x, y, z, v, color):
    m.ent("light", origin=at(x, y, z), light=v, spawnflags=3, _color=color)


def web(m, x0, x1, y, z, picture):
    """Cobweb hanging in a corner below the landing, as a thin sheet in front of the south wall."""
    m.add(lb(x0, y, z - 34, x1, y + 1, z, {"n": T(picture, fit=(1, 1)), "*": "common/caulk"}, True))


def developer(m):
    z = Z[0]
    x, y = 80, 51
    model(m, "desk", x, y, z, 90)
    md3.reskin("crt_monitor", "crt_compile", {"retro_screen": "crt_compile"})
    model(m, "crt_compile", x, y - 4, z + 30, 90)
    m.add(lb(x - 36, y - 17, z, x + 36, y + 17, z + 30, SOLID, True), lb(x - 10, y - 14, z + 30, x + 10, y + 6, z + 50, SOLID, True))
    model(m, "chair_office", x, y + 38, z, 270)
    model(m, "skeleton_dev", x, y + 38, z, 270)
    m.add(lb(x - 13, y + 8, z + 30, x + 13, y + 17, z + 31, {"t": T("keyboard", fit=(1, 1)), "*": METAL}, True))
    m.add(lb(x - 12, y + 26, z, x + 12, y + 51, z + 52, SOLID, True))
    model(m, "soda_cans", x - 25, y + 2, z + 30, 60)
    model(m, "pizza_boxes", x + 26, y - 1, z + 30, 20)
    model(m, "bin", 44, y + 62, z, 0)
    web(m, 32, 66, 32, z + 92, "cobweb_r"); web(m, 94, 128, 32, z + 92, "cobweb")
    light(m, x, y + 14, z + 48, 26, "0.5 1 0.6")
    light(m, x, 190, z + 78, 55, "0.8 0.9 1")


def camp(m):
    z = Z[0]
    model(m, "sleeping_bag", 49, Y1 - 46, z, 0)
    # wooden boxes as tables; they do not break
    model(m, "crate_wf", 104, Y1 - 16, z, 270, modelscale=0.58)
    m.add(lb(90, Y1 - 30, z, 118, Y1 - 2, z + 23, SOLID, True))
    model(m, "crt_monitor", 104, Y1 - 15, z + 23, 270)
    m.add(lb(94, Y1 - 25, z + 23, 114, Y1 - 5, z + 43, SOLID, True))
    model(m, "crate_wf", 116, Y1 - 78, z, 180, modelscale=0.42)
    m.add(lb(106, Y1 - 88, z, 126, Y1 - 68, z + 17, SOLID, True))
    md3.reskin("red_phone", "red_phone_ent", {"lancamp": "lancamp_inst"})
    m.ent("misc_gamemodel", origin=at(116, Y1 - 78, z + 17), angle=180, model=f"{REL}red_phone_ent.md3")
    m.ent("target_speaker", origin=at(112, Y1 - 78, z + 30), targetname="egg_phone_sound", scriptname="egg_phone_sound", noise="sound/player/default/blank.wav")
    m.ent("func_invisible_user", [lb(103, Y1 - 91, z + 2, 129, Y1 - 65, z + 36, "common/trigger")], targetname="egg_phone", scriptname="egg_phone",
          cursorhint="hint_activate", delay=9, spawnflags=4)
    model(m, "pizza_boxes", 82, Y1 - 44, z, 25)
    model(m, "soda_cans", 84, Y1 - 70, z, 100)
    model(m, "string_lights", 32, Y1 - 60, z + 86, 0)
    for k, c in enumerate(("1 0.35 0.3", "0.4 1 0.45", "1 0.75 0.3")):
        light(m, 44, Y1 - 28 - 32 * k, z + 70, 16, c)
    light(m, 100, Y1 - 36, z + 44, 18, "0.5 1 0.6")
    light(m, 80, Y1 - 90, z + 80, 50, "1 0.9 0.75")


def build(m, terrain):
    developer(m)
    camp(m)
