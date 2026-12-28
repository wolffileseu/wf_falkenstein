"""Vending machines that work: the use key drops a can (it rolls away) or a bag of crisps; using that gives a little health.
Every machine sells three times in a row, its two kinds in turn, and refills what was taken. Building coordinates.

Healing works like at the cabinets: a trigger_heal around the ware, there for a moment only, so it gives one portion.
(target_give with an item_health does nothing: the game wants the player to have touched the item.)"""
import layout as L
from layout import Z

ORG, TRIGGER = "common/origin", "common/trigger"
# (kind, x, y, level) of the machines set up in props.py, all facing west
MACHINES = [("can", 1358, 830, 1), ("bag", 1358, 788, 1)]
MODEL = {"can": "vending_cola", "bag": "vending_snack"}
FRONT = 16                                    # half the depth of a machine
SPOTS = {"can": ((46, 0), (64, 14), (68, -10)), "bag": ((14, 0), (30, 14), (34, -10))}      # where each piece comes to rest: before the machine, sideways
REST = 1.5                                    # height of its centre above the floor
HEAL = 20                                     # one portion; everybody close by gets it
REFILL = 15000                                # ms until a piece that was taken is for sale again


def build(m, terrain):
    from gameplay import at, lb
    here = {(e.keys["model"].split("/")[-1][:-4], *(round(float(q)) for q in e.keys["origin"].split())) for e in m.ents if "vending_" in e.keys.get("model", "")}
    want = {(MODEL[kind], L.BX + x, L.BY + y, Z[lv]) for kind, x, y, lv in MACHINES}
    assert want == {q for q in here if q[0] in MODEL.values()}, ("machines without function or the other way round", want ^ here)
    for i, (kind, x, y, lv) in enumerate(MACHINES):
        z, f = Z[lv], x - FRONT
        m.ent("func_invisible_user", [lb(f - 14, y - 17, z + 14, f, y + 17, z + 64, TRIGGER)], targetname=f"vm_use{i}", scriptname=f"vm_use{i}", cursorhint="hint_activate", delay=1, spawnflags=4)
        o = (f + 6, y, z + 12)
        for c, p in (("in", o), ("lip", (f - 3, y, z + 11)), ("floor", (f - 8, y, z + REST))):
            m.ent("path_corner_2", origin=at(*p), targetname=f"vm_{c}{i}")
        for k, (dx, dy) in enumerate(SPOTS[kind]):
            name, ex, ey = f"vm_drop{i}{k}", f - dx, y + dy
            m.ent("script_mover", [lb(o[0] - 2, y - 2, o[2] - 2, o[0] + 2, y + 2, o[2] + 2, ORG), lb(o[0] - 2, y - 3, o[2] - 2, o[0] + 2, y + 3, o[2] + 2, "common/nodraw")],
                  targetname=name, scriptname=name, model2=f"models/mapobjects/wf_falkenstein/drop_{kind}_{k % 2}.md3")
            m.ent("path_corner_2", origin=at(ex, ey, z + REST), targetname=f"vm_end{i}{k}")
            m.ent("func_invisible_user", [lb(ex - 8, ey - 8, z, ex + 8, ey + 8, z + 10, TRIGGER)], targetname=f"vm_take{i}{k}", scriptname=f"vm_take{i}{k}", cursorhint="hint_health", delay=1, spawnflags=4)
        far = f - max(dx for dx, _ in SPOTS[kind])
        m.ent("trigger_heal", [lb(far - 60, y - 60, z, f, y + 60, z + 72, TRIGGER)], targetname=f"vm_heal{i}", scriptname=f"vm_heal{i}", healrate=HEAL)
        m.ent("target_speaker", origin=at(f - 10, y, z + 12), targetname=f"vm_sound{i}", scriptname=f"vm_sound{i}", noise="sound/player/default/blank.wav")


def script():
    """Script blocks of all machines. Of a piece: accum 0 is 0 in the machine, 1 on its way, 2 on the floor; accum 1 is 1 when it is its turn."""
    e = {}
    for i, (kind, *_) in enumerate(MACHINES):
        n = len(SPOTS[kind])
        ware = [f"vm_drop{i}{k}" for k in range(n)]
        roll = [f"faceangles {-110 * q % 360} 0 0 150" for q in range(1, 6)] + ["faceangles 100 0 0 260"] if kind == "can" else ["faceangles 0 14 0 200"]
        e[f"vm_use{i}"] = {f"activate {t}": [f"trigger {d} buy" for d in ware] for t in ("axis", "allies")}
        e[f"vm_heal{i}"] = {"spawn": ["wait 100", f"setstate vm_heal{i} invisible"], "trigger once": [f"setstate vm_heal{i} default", "wait 500", f"setstate vm_heal{i} invisible"]}
        e[f"vm_sound{i}"] = {"spawn": [], **{f"trigger {s}": [f"playsound sound/wf_falkenstein/{s}.wav volume 110"] for s in (f"vend_{kind}", f"take_{kind}")}}
        for k, d in enumerate(ware):
            take = f"vm_take{i}{k}"
            e[take] = {"spawn": ["wait 100", f"setstate {take} invisible"], **{f"activate {t}": [f"trigger {d} taken"] for t in ("axis", "allies")}}
            e[d] = {
                "spawn": ["accum 0 set 0", f"accum 1 set {int(k == 0)}", "wait 50", f"setstate {d} invisible"],
                "trigger turn": ["accum 1 set 1"],
                "trigger buy": ["accum 1 abort_if_not_equal 1", "accum 0 abort_if_not_equal 0", "accum 0 set 1", "accum 1 set 0", f"trigger vm_sound{i} vend_{kind}", "wait 900", f"setstate {d} default",
                                f"gotomarker vm_lip{i} 60 wait", f"gotomarker vm_floor{i} 90 wait", f"trigger {ware[(k + 1) % n]} turn", f"gotomarker vm_end{i}{k} 46", *roll, "wait 100", "accum 0 set 2", f"setstate {take} default"],
                "trigger taken": ["accum 0 abort_if_not_equal 2", "accum 0 set 1", f"setstate {d} invisible", f"setstate {take} invisible", f"trigger vm_sound{i} take_{kind}", f"trigger vm_heal{i} once",
                                  f"gotomarker vm_in{i} 400 wait", "faceangles 0 0 0 50", f"wait {REFILL}", "accum 0 set 0"],
            }
    return e
