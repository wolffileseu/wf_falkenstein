"""Easter eggs of 1.0.9: lost property of the original maps, five garden gnomes to find, the cat on the warm rack,
the red button, the games machine in the break room and the printer that is always jammed. Building coordinates."""
import layout as L
import md3
from dctech import model
from eggs import light
from gameplay import at, lb
from layout import Z
from mapfmt import box
from mats import *
from props import REL, SOLID
import sewer

TRIGGER = "common/trigger"
SOUND = "sound/player/default/blank.wav"
# world x, y, floor, direction it looks: behind the hut at the gate, in the niche of the sewer, mod gallery on -1, guard room, roof
GNOMES = [(338, -1238, 0, 90), (sewer.NOOK[0] + 15, sewer.NOOK[1] + 14, sewer.F, 45), (L.BX + 516, L.BY + 1120, Z[-1], 45),
          (L.BX + 1078, L.BY + 1262, Z[0], 30), (L.BX + 1284, L.BY + 44, Z[3], 90)]
CAT = (497, 1350, 44)                        # building x, y and height of the rack
CATS, HIDDEN = 3, 40000                      # lives of the cat, ms until it dares to come back
QUIET = 90000                                # ms until the red button works again


def use(m, name, box, delay=1.0):
    """Something that answers to the use key: the trigger, and a speaker in its middle that carries the script."""
    x0, y0, z0, x1, y1, z1 = box
    m.ent("func_invisible_user", [lb(*box, TRIGGER)], targetname=name, scriptname=name, cursorhint="hint_activate", delay=delay, spawnflags=4)
    m.ent("target_speaker", origin=at((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), targetname=f"{name}_sound", scriptname=f"{name}_sound", noise=SOUND)


def lost_and_found(m):
    """Rear hall of the ground floor, shelf along the north wall."""
    z, y1 = Z[0], 1230
    x0, x1, y0 = 472, 628, y1 - 24
    for h in (6, 38, 70):
        m.add(lb(x0, y0, z + h, x1, y1, z + h + 2, {"t": WOOD, "b": WOOD, "*": METAL_L}, True))
    for x in (x0, x1 - 3):
        for y in (y0, y1 - 3):
            m.add(lb(x, y, z, x + 3, y + 3, z + 96, METAL, True))
    m.add(lb(x0, y0, z, x1, y1, z + 96, SOLID, True))
    for n, x, h, yaw in (("lost_gold", 502, 8, 270), ("lost_rail", 545, 8, 262), ("lost_shell", 576, 8, 280), ("carton_open", 606, 8, 280),
                         ("lost_radar", 494, 40, 274), ("lost_oasis", 528, 40, 270), ("lost_fuel", 560, 40, 262), ("part_chassis_empty", 602, 40, 270),
                         ("carton_open", 500, 72, 265), ("part_psu_stack", 546, 72, 270), ("carton_open", 596, 72, 277)):
        model(m, n, x, y0 + 12, z + h, yaw)
    model(m, "lost_sign", (x0 + x1) // 2, y1, z + 112, 270)
    light(m, (x0 + x1) // 2, y0 - 50, z + 104, 70, "1 0.93 0.8")


def gnomes(m):
    for i, (x, y, z, yaw) in enumerate(GNOMES):
        n = f"egg_gnome{i}"
        md3.moved("gnome", f"gnome_{i}", (0, 0, 0), yaw)            # the model of a func_explosive cannot be turned by its entity
        m.ent("func_explosive", [box(x - 5, y - 5, z, x + 5, y + 5, z + 16, SOLID), box(x - 1, y - 1, z - 1, x + 1, y + 1, z + 1, "common/origin")],
              model2=f"{REL}gnome_{i}.md3", type="brick", health=5, mass=30, target=n)
        m.ent("target_script_trigger", origin=(x, y, z + 28), targetname=n, scriptname=n, target="run")      # shot parts know no "death"
        m.ent("target_speaker", origin=(x, y, z + 24), targetname=f"{n}_sound", scriptname=f"{n}_sound", noise=SOUND)


def cat(m):
    """Low rack inside the door of the control room; it is warm up there."""
    z, (x, y, h) = Z[1], CAT
    m.add(lb(480, y - 13, z + 2, 514, y + 13, z + h, {"e": T("half_rack", fit=(1, 1)), "*": T("rack_side", 0.25)}, True),
          lb(482, y - 11, z, 512, y + 11, z + 2, METAL, True), lb(480, y - 13, z + h, 514, y + 13, z + h + 1, METAL, True))
    md3.reskin("cat", "cat_ent", {"cat": "cat_ent"})
    md3.moved("cat_ent", "cat_ent", (0, 0, 0), 10)
    c = z + h + 1
    for i in range(1, CATS + 1):                              # one body per life, the later ones start hidden (spawnflag 1) and are switched on by the script
        m.ent("func_explosive", [lb(x - 11, y - 9, c, x + 11, y + 9, c + 9, "common/clipweap"), lb(x - 1, y - 1, c - 1, x + 1, y + 1, c + 1, "common/origin")],
              targetname=f"egg_cat_{i}", model2=f"{REL}cat_ent.md3", type="fabric", health=5, mass=1, target="egg_cat_hit", spawnflags=int(i > 1))
    # Revenge: whoever hit her dies a moment later. No map can write a name, but every mod names the dead to everybody.
    p = at(x, y, c + 40)
    m.ent("target_script_trigger", origin=p, targetname="egg_cat_hit", scriptname="egg_cat_hit", target="run")
    m.ent("target_print", origin=p, targetname="egg_cat_hit", message="^1YOU ^7are an animal killer!", spawnflags=4)      # only for the culprit
    m.ent("target_delay", origin=p, targetname="egg_cat_hit", target="egg_cat_revenge", wait=0.8)
    m.ent("target_kill", origin=p, targetname="egg_cat_revenge", target="egg_cat_nobody", spawnflags=1)
    use(m, "egg_cat", (482, y - 12, z + h + 1, 512, y + 12, z + h + 14))
    light(m, x + 36, y, z + 92, 42, "1 0.94 0.85")


def button(m):
    """Landing on +1, on the wall between the stairs and the control room."""
    z, x, y = Z[1], 780, 1230
    m.add(lb(x - 16, y - 2, z + 36, x + 16, y, z + 84, {"s": T("button_plate", fit=(1, 1)), "*": METAL}, True))
    model(m, "red_button", x, y - 2, z + 50, 270)
    use(m, "egg_button", (x - 12, y - 14, z + 38, x + 12, y - 1, z + 62))
    m.ent("dlight", origin=at(x, y - 70, z + 110), targetname="egg_flash", stylestring="amamamaamamamaamamamaamamama", _color="1 0.08 0.04", spawnflags=6)


def arcade(m):
    z, x, y = Z[1], 950, 49
    model(m, "arcade", x, y, z, 90)
    m.add(lb(x - 14, y - 17, z, x + 14, y + 16, z + 74, SOLID, True))
    use(m, "egg_arcade", (x - 14, y + 2, z + 26, x + 14, y + 19, z + 62), 4)
    light(m, x, y + 34, z + 58, 34, "0.6 0.7 1")


def printer(m):
    z, x, y = Z[1], 556, 416
    model(m, "printer", x, y, z, 90)
    m.add(lb(x - 17, y - 15, z, x + 17, y + 14, z + 45, SOLID, True))
    model(m, "printer_paper", x + 4, y + 48, z, 90)
    use(m, "egg_printer", (x - 16, y - 4, z + 24, x + 16, y + 17, z + 50), 2)


def build(m, terrain):
    x, y, z, _ = GNOMES[0]
    assert abs(terrain.z_at(x, y)) < 1, terrain.z_at(x, y)
    for f in (lost_and_found, gnomes, cat, button, arcade, printer):
        f(m)


def script(say):
    play = lambda f, v=127: f"playsound sound/wf_falkenstein/{f}.wav volume {v}"
    both = lambda *a: {f"activate {t}": list(a) for t in ("axis", "allies")}
    n = len(GNOMES)
    e = {}
    for i in range(n):
        e[f"egg_gnome{i}"] = {"trigger run": [f"trigger egg_gnome{i}_sound broken"]}
        # the first speaker counts for all
        e[f"egg_gnome{i}_sound"] = {"spawn": ["accum 0 set 0"] if i == 0 else [], "trigger broken": [play("gnome_break"), "trigger egg_gnome0_sound count"]}
    e["egg_gnome0_sound"]["trigger count"] = ["accum 0 inc 1", *[f"accum 0 trigger_if_equal {k} egg_gnome0_sound found{k}" for k in range(1, n + 1)]]
    for k in range(1, n):
        e["egg_gnome0_sound"][f"trigger found{k}"] = [say(f"Garden gnome {k} of {n} found.")]
    e["egg_gnome0_sound"][f"trigger found{n}"] = [say("All garden gnomes found! The valley is safe."), *[f"trigger egg_gnome{i}_sound party" for i in range(n)]]
    for i in range(n):
        e[f"egg_gnome{i}_sound"]["trigger party"] = [play("gnome_all")]
    e["egg_cat"] = both("trigger egg_cat_sound meow")
    e["egg_cat_sound"] = {"spawn": ["accum 0 set 0"], "trigger meow": ["accum 0 inc 1", "accum 0 trigger_if_equal 1 egg_cat_sound one", "accum 0 trigger_if_equal 2 egg_cat_sound two"],
                          "trigger one": [play("cat_meow_1")], "trigger two": ["accum 0 set 0", play("cat_meow_2")]}
    text = ("The server cat takes revenge on an animal killer!", "The server cat strikes again! She has one life left.", "The server cat has had enough and moved out. Shame on you!")
    e["egg_cat_hit"] = {"trigger run": ["trigger egg_cat_sound shot"]}
    e["egg_cat_sound"]["spawn"].append("accum 1 set 0")
    e["egg_cat_sound"]["trigger shot"] = ["accum 1 inc 1", "disablespeaker cat_purr", "setstate egg_cat invisible", play("cat_hiss"), *[f"accum 1 trigger_if_equal {i} egg_cat_sound shot{i}" for i in range(1, CATS + 1)]]
    for i in range(1, CATS + 1):
        e["egg_cat_sound"][f"trigger shot{i}"] = [say(text[i - 1])] + ([f"wait {HIDDEN}", f"alertentity egg_cat_{i + 1}", "setstate egg_cat default", "enablespeaker cat_purr", play("cat_meow_2")] if i < CATS else [])
    e["egg_button"] = both("trigger egg_button_sound push")
    e["egg_button_sound"] = {"spawn": ["accum 0 set 0"],
                             "trigger push": ["accum 0 abort_if_equal 1", "accum 0 set 1", play("egg_alarm"), "alertentity egg_flash", "wait 3300", say("All backups deleted. Just kidding!"), f"wait {QUIET}", "accum 0 set 0"]}
    e["egg_arcade"] = both("trigger egg_arcade_sound play")
    e["egg_arcade_sound"] = {"spawn": [], "trigger play": [play("arcade", 110)]}
    e["egg_printer"] = both("trigger egg_printer_sound kick")
    e["egg_printer_sound"] = {"spawn": [], "trigger kick": [play("take_bag", 100)]}
    return e
