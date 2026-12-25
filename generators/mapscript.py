"""Writes wf_falkenstein.script, .objdata and .arena.

A tiny helper language keeps the script readable: every entity is a dict of
events, every event a list of commands."""
from gameplay import BASE, NOC, OUT_N, OUT_S, SW, TOP
from mapfmt import ROOT

MAPS, SCR = ROOT / "src/maps", ROOT / "src/scripts"
TITLE = "Operation: Uplink - Datacenter Raid"
AX, AL = 0, 1


def status(n, allied, axis):
    return [f"wm_objective_status {n} 1 {allied}", f"wm_objective_status {n} 0 {axis}"]


def say(t):
    return f'wm_announce "{t}"'


def charge(team, f):
    return [f"setchargetimefactor {team} {c} {f}" for c in ("soldier", "lieutenant", "medic", "engineer", "covertops")]


def auto(name, team):
    return f'setautospawn "{name}" {team}'


E = {}
# game_manager accums: 1 perimeter open, 2 NOC taken once, 3 tapes taken once,
# 4 terminal intact, 5 tapes delivered, 6 round decided
E["game_manager"] = {
    "spawn": ["wm_axis_respawntime 20", "wm_allied_respawntime 10", "wm_number_of_objectives 8", "wm_set_round_timelimit 30",
              "wm_set_defending_team 0", "wm_setwinner 0",
              *[f"accum {i} set 0" for i in (1, 2, 3, 5, 6)], "accum 4 set 1",
              *[c for n in range(1, 9) for c in status(n, 0, 0)],
              "wm_set_main_objective 1 0", "wm_set_main_objective 1 1",
              "wait 500", auto(SW, AL), auto(OUT_S, AX), "setstate noc_wobj invisible", "setstate top_wobj invisible",
              "disablespeaker cp_allied_sound", "disablespeaker cp_axis_sound"],
    "trigger perimeter_open": ["accum 1 abort_if_equal 1", "accum 1 set 1", *status(1, 1, 2),
                               "wm_set_main_objective 2 0", "wm_set_main_objective 2 1",
                               "alertentity outpost_n_spawns", "alertentity outpost_s_spawns",
                               "setstate outpost_n_wobj invisible", "setstate outpost_s_wobj invisible", auto(BASE, AX)],
    "trigger mantrap_open": [*status(2, 1, 2), "wm_set_main_objective 3 0", "wm_set_main_objective 3 1",
                             *[f"setstate {d} invisible" for d in ("mantrap_a", "mantrap_b", "sec_n", "sec_s", "tunnel_door")],
                             say("The Mantrap is open! The service tunnel has been unlocked as well.")],
    "trigger noc_first": ["accum 2 abort_if_equal 1", "accum 2 set 1", "alertentity vault_door", "wm_axis_respawntime 15",
                          "wm_set_main_objective 4 0", "wm_set_main_objective 4 1", "wait 2000", say("The NOC has released the Tape Vault door!")],
    "trigger noc_check_lock": ["accum 3 abort_if_equal 0", "trigger noc_flag lock"],
    "trigger tapes_stolen": ["trigger game_manager tapes_first"],
    "trigger tapes_first": ["accum 3 abort_if_equal 1", "accum 3 set 1", "alertentity top_spawns", "setstate top_wobj default", auto(TOP, AX),
                            "trigger noc_flag lock"],
    "trigger tapes_delivered": ["accum 5 set 1", *status(4, 1, 2), "wm_set_main_objective 5 0", "wm_set_main_objective 5 1",
                                "trigger uplink_clock start"],
    "trigger terminal_down": ["accum 4 set 0", "trigger uplink_clock stop",
                              say("The Uplink Terminal has been destroyed! Allied engineers must rebuild it."), "trigger game_manager interrupted"],
    "trigger interrupted": ["accum 5 abort_if_equal 0", *status(5, 2, 1)],
    "trigger terminal_up": ["accum 4 set 1", say("The Uplink Terminal has been rebuilt."), "accum 5 abort_if_equal 0", *status(5, 0, 0),
                            "trigger uplink_clock start"],
    "trigger transmission_done": ["accum 5 abort_if_equal 0", "accum 4 abort_if_equal 0", "accum 6 abort_if_equal 1", "accum 6 set 1", *status(5, 1, 2),
                                  "wm_setwinner 1", say("Transmission complete! Project Wolffiles is safe."), "wait 1500", "wm_endround"],
}
E["uplink_clock"] = {
    "spawn": ["wait 50"],
    "trigger start": [say("Uplink established! Transmission completes in 60 seconds."), "wait 30000", say("Transmission: 30 seconds remaining."), "wait 15000",
                      say("Transmission: 15 seconds remaining."), "wait 5000", say("Transmission: 10 seconds remaining."), "wait 5000",
                      say("Transmission: 5 seconds remaining."), "wait 5000", "trigger game_manager transmission_done"],
    # The wait keeps this event alive long enough to replace the running countdown.
    "trigger stop": ["wait 100"],
}
# --- stage 1 ---
E["main_gate"] = {"spawn": ["wait 200", "constructible_class 3"],
                  "death": [say("The Main Gate has been destroyed!"), "trigger game_manager perimeter_open"]}
E["rear_fence"] = {"spawn": ["wait 200", "constructible_class 2"],
                   "death": [say("The Rear Fence has been breached!"), "trigger game_manager perimeter_open"]}
E["culvert_props"] = {
    "spawn": ["wait 200", "constructible_class 2"],
    "built final": ["setstate culvert_grate invisible", "setstate culvert_crates invisible", say("The Drainage Culvert has been cleared!"),
                    "trigger game_manager perimeter_open"],
}
# --- stage 2 ---
E["card_reader"] = {"spawn": ["wait 200", "constructible_class 3"], "built final": ["trigger game_manager mantrap_open"]}
# --- stage 3: accum 0 holds the owner, 0 axis or nobody, 1 allies ---
E["noc_flag"] = {
    "spawn": ["accum 0 set 0", "wait 300", "setstate noc_flag_locked invisible"],
    "trigger allied_capture": ["accum 0 abort_if_equal 1", "accum 0 set 1", say("Allies have captured the NOC!"), *status(3, 1, 2),
                               "setstate noc_wobj default", auto(NOC, AL), "trigger game_manager noc_first", "trigger game_manager noc_check_lock"],
    "trigger axis_capture": ["accum 0 abort_if_equal 0", "accum 0 set 0", say("Axis have reclaimed the NOC!"), *status(3, 2, 1),
                             "setstate noc_wobj invisible", auto(SW, AL)],
    "trigger lock": ["accum 0 abort_if_equal 0", "setstate noc_flag_locked default", "remove"],
}
# --- stage 4 ---
E["tapes"] = {
    "spawn": [],
    "trigger stolen": ["setstate tapes_mcm invisible", "trigger game_manager tapes_stolen"],
    "trigger returned": ["setstate tapes_mcm default"],
    "trigger captured": ["setstate tapes_mcm invisible"],
}
# --- stage 5 ---
E["uplink_deliver"] = {"death": ["trigger game_manager tapes_delivered"]}
E["uplink_terminal"] = {
    "spawn": ["wait 200", "constructible_class 3"],
    "built final": ["setstate uplink_deliver default", "trigger game_manager terminal_up"],
    "death": ["setstate uplink_deliver invisible", "trigger game_manager terminal_down"],
}
# --- secondary: power distribution ---
E["power"] = {"spawn": ["wait 200", "constructible_class 3"],
              "death": ["setstate gate_a invisible", "setstate gate_b invisible", *status(6, 1, 2),
                        say("The Power Distribution has been destroyed! Both basement gates are open.")]}
# --- command post ---
for team, t, n, own, foe in ((AL, "allied", 7, "Allied", "Axis"), (AX, "axis", 8, "Axis", "Allies")):
    good = lambda a: status(n, a, 3 - a if a else 0) if team == AL else status(n, 3 - a if a else 0, a)
    E[f"cp_{t}"] = {
        "spawn": ["wait 400", "constructible_class 2", *charge(team, 1), f"sethqstatus {team} 0", f"setstate cp_{t}_model invisible"],
        "buildstart final": [f"setstate cp_{t}_model underconstruction", "setstate cp_clip invisible", "setstate cp_neutral invisible"],
        "built final": [f"setstate cp_{t}_model default", "setstate cp_clip invisible", "setstate cp_neutral invisible", *charge(team, 0.75),
                        f"sethqstatus {team} 1", f"enablespeaker cp_{t}_sound", say(f"{own} Command Post constructed. Charge speed increased!"), *good(1)],
        "decayed final": [f"setstate cp_{t}_model invisible", "setstate cp_clip default", "setstate cp_neutral default"],
        "death": [f"setstate cp_{t}_model invisible", "setstate cp_clip default", "setstate cp_neutral default", *charge(team, 1),
                  f"sethqstatus {team} 0", f"disablespeaker cp_{t}_sound", say(f"The {own} Command Post has been destroyed!"), *good(0)],
    }

AXIS = [("Primary", "Hold the perimeter: Main Gate, Rear Fence and Drainage Culvert."),
        ("Primary", "Stop the Allies from bypassing the Mantrap Card Reader on the ground floor."),
        ("Primary", "Hold the NOC on the first floor. You can reclaim it until the Master Tapes have been taken."),
        ("Primary", "Keep the Master Tapes inside the Tape Vault in the server hall."),
        ("Primary", "Interrupt the uplink: destroy the terminal on the roof with dynamite before the transmission completes."),
        ("Secondary", "Protect the Power Distribution that feeds the basement gates."),
        ("Secondary", "Keep the Allies from building a Command Post on the ground floor."),
        ("Secondary", "Build a Command Post on the ground floor.")]
ALLIED = [("Primary", "Break through the perimeter: dynamite the Main Gate, blow the Rear Fence or clear the Drainage Culvert."),
          ("Primary", "Bypass the Mantrap Card Reader on the ground floor."),
          ("Primary", "Capture the NOC on the first floor. It becomes your forward spawn and unlocks the Tape Vault."),
          ("Primary", "Steal the Master Tapes from the Tape Vault in the server hall."),
          ("Primary", "Deliver the Master Tapes to the Uplink Terminal on the roof and protect the transmission for 60 seconds."),
          ("Secondary", "Dynamite the Power Distribution to open both basement gates for a shorter way to the vault."),
          ("Secondary", "Build a Command Post on the ground floor."),
          ("Secondary", "Keep the Axis from building a Command Post on the ground floor.")]
DESC = {
    "axis": "You are the in-house security crew of the Falkenstein datacenter. Hold the building until the relief arrives and keep the Master Tapes off the air.",
    "allied": "Break into the Falkenstein datacenter, steal the Master Tapes of 'Project Wolffiles' and send them out through the rooftop uplink before the racks are seized.",
    "neutral": "Two private security teams fight over the archive of 'Project Wolffiles'. The Allies must steal the Master Tapes and transmit them from the roof. The Axis defend their workplace.",
}


def write():
    MAPS.mkdir(parents=True, exist_ok=True)
    o = ["// wf_falkenstein - " + TITLE, "// generated by generators/mapscript.py - do not edit", ""]
    for name, events in E.items():
        o += [name, "{"]
        for ev, cmds in events.items():
            o += ["\t" + ev, "\t{"] + ["\t\t" + c for c in cmds] + ["\t}", ""]
        o[-1:] = ["}", ""]
    w = lambda p, t: p.write_text(t, encoding="latin-1", newline="\n")
    w(MAPS / "wf_falkenstein.script", "\n".join(o))
    d = ["// scenario information"] + [f'wm_mapdescription {k} "{v}"' for k, v in DESC.items()] + [""]
    for team, objs in (("axis", AXIS), ("allied", ALLIED)):
        d += [f'wm_objective_{team}_desc {i + 1} "{k} Objective:**{t}"' for i, (k, t) in enumerate(objs)] + [""]
    w(MAPS / "wf_falkenstein.objdata", "\n".join(d))
    kv = [("map", "wf_falkenstein"), ("longname", TITLE), ("type", "wolfmp wolfsw"), ("timelimit", 30), ("axisRespawnTime", 20), ("alliedRespawnTime", 10),
          ("lmsbriefing", DESC["neutral"]), ("briefing", DESC["neutral"]),
          ("axiswintext", "The night shift held its ground. The racks keep humming, the tapes stay on their shelf, and the coffee machine has survived."),
          ("alliedwintext", "The last byte is out. The archive of Project Wolffiles is safe on the recovery server, and the community keeps its maps."),
          ("mapposition_x", 470), ("mapposition_y", 470)]
    w(SCR / "wf_falkenstein.arena", "{\n" + "\n".join(f"\t{k}\t{v}" if isinstance(v, int) else f'\t{k}\t"{v}"' for k, v in kv) + "\n}\n")
    bad = [t for t in "\n".join(o).splitlines() if len(t) > 250]
    if bad:
        raise SystemExit(f"script line too long: {bad}")
    print(f"script: {len(E)} entities, {sum(len(v) for v in E.values())} events")


if __name__ == "__main__":
    write()
