"""Writes wf_falkenstein.script, .objdata and .arena.

A tiny helper language keeps the script readable: every entity is a dict of
events, every event a list of commands."""
import layout as L
import storm
import vending
import washroom
from gameplay import STATUS_ROWS, SCREENS, BASE, NOC, OUT_N, OUT_S, SW, TOP
from mapfmt import ROOT
from dish import DISH_REST, DISH_SEND, DISH_YAW
from truck import MODEL, segments

MAPS, SCR = ROOT / "src/maps", ROOT / "src/scripts"
TITLE = "Operation: Uplink"
TEST = L.VERSION[0] == "a"                     # alpha builds name themselves in game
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
# 4 terminal intact, 5 tapes delivered, 6 round decided, 8 main gate gone, 7 locks of the vault that are off (bit 0 key card, bit 1 power)
E["game_manager"] = {
    "spawn": ["wm_axis_respawntime 20", "wm_allied_respawntime 10", "wm_number_of_objectives 8", "wm_set_round_timelimit 30",
              "wm_set_defending_team 0", "wm_setwinner 0",
              *[f"accum {i} set 0" for i in (1, 2, 3, 5, 6, 7, 8)], "accum 4 set 1",
              *[c for n in range(1, 9) for c in status(n, 0, 0)],
              "wm_set_main_objective 1 0", "wm_set_main_objective 1 1",
              "wait 500", auto(SW, AL), auto(OUT_S, AX), "setstate noc_wobj invisible", "setstate top_wobj invisible",
              "disablespeaker cp_allied_sound",
              *[f"setstate {t} invisible" for t in ("hof_toi", "hof_mcm", "truck_toi", "truck_load", "uplink_deliver")],
              *[f"setstate {n} invisible" for n in [f"st_{q}" for q in STATUS_ROWS] + ["lock_card", "lock_power", "hint_card", "hint_power"]],
              *(["wait 3000", say(f"wf_falkenstein version {L.VERSION}")] if TEST else [])],
    "trigger perimeter_open": ["accum 1 abort_if_equal 1", "accum 1 set 1", "trigger siren howl", *status(1, 1, 2),
                               "wm_set_main_objective 2 0", "wm_set_main_objective 2 1",
                               "alertentity outpost_n_spawns", "alertentity outpost_s_spawns",
                               "setstate outpost_n_wobj invisible", "setstate outpost_s_wobj invisible", auto(BASE, AX)],
    "trigger mantrap_open": ["setstate st_mantrap default", *status(2, 1, 2), "wm_set_main_objective 3 0", "wm_set_main_objective 3 1",
                             *[f"setstate {d} invisible" for d in ("mantrap_a", "mantrap_b", "sec_n", "sec_s", "tunnel_door", "pipe_block", "gate_c")],
                             say("The Mantrap is open! The service tunnel has been unlocked as well.")],
    "trigger noc_first": ["accum 2 abort_if_equal 1", "accum 2 set 1", "wm_axis_respawntime 15"],
    # the vault has two locks: the key card from the office and the security power (author's decision)
    "trigger card_in": ["accum 7 abort_if_bitset 0", "accum 7 bitset 0", *status(3, 1, 2), "setstate card_slot invisible",
                        "setstate lock_card default", "setstate hint_both invisible", "setstate hint_card invisible",
                        "trigger game_manager vault_open", "trigger game_manager power_next"],
    "trigger power_next": ["accum 7 abort_if_bitset 1", "setstate hint_power default", "wm_set_main_objective 6 0", "wm_set_main_objective 6 1",
                           "wait 2500", say("Vault lock 1 of 2 is open. Destroy the Power Distribution in the server hall to open lock 2!")],
    "trigger power_down": ["accum 7 bitset 1", "setstate lock_power default", "setstate hint_both invisible", "setstate hint_power invisible",
                           "trigger game_manager vault_open", "trigger game_manager card_next"],
    "trigger card_next": ["accum 7 abort_if_bitset 0", "setstate hint_card default", "wm_set_main_objective 3 0", "wm_set_main_objective 3 1", "wait 2500",
                          say("Vault lock 2 of 2 is open. Bring the Key Card from the office (1st floor) to open lock 1!")],
    # the terminal takes whatever an Ally carries: it must not swallow the key card or a plaque
    "trigger deliver_on": ["accum 3 abort_if_equal 0", "accum 4 abort_if_equal 0", "accum 5 abort_if_equal 1", "setstate uplink_deliver default"],
    "trigger vault_open": ["accum 7 abort_if_not_bitset 0", "accum 7 abort_if_not_bitset 1", "alertentity vault_door",
                           "wm_set_main_objective 4 0", "wm_set_main_objective 4 1", "wait 2000", say("Both locks are off: the Tape Vault door is open!")],
    "trigger noc_check_lock": ["accum 3 abort_if_equal 0", "trigger noc_flag lock"],
    "trigger tapes_stolen": ["trigger game_manager tapes_first"],
    "trigger tapes_first": ["setstate st_tapes default", "accum 3 abort_if_equal 1", "accum 3 set 1", "trigger game_manager deliver_on", "alertentity top_spawns", "setstate top_wobj default", auto(TOP, AX),
                            "trigger noc_flag lock"],
    "trigger tapes_delivered": ["accum 5 set 1", "setstate uplink_deliver invisible", *status(4, 1, 2), "wm_set_main_objective 5 0", "wm_set_main_objective 5 1",
                                "trigger uplink_clock start"],
    "trigger terminal_down": ["accum 6 abort_if_equal 1", "accum 4 set 0", "setstate st_uplink default", "trigger uplink_clock stop",
                              say("The Uplink Terminal has been destroyed! Allied engineers must rebuild it."), "trigger game_manager interrupted"],
    "trigger interrupted": ["accum 5 abort_if_equal 0", *status(5, 2, 1)],
    "trigger terminal_up": ["accum 6 abort_if_equal 1", "accum 4 set 1", "setstate st_uplink invisible", "trigger uplink_clock intact", say("The Uplink Terminal has been rebuilt."), "trigger game_manager deliver_on", "accum 5 abort_if_equal 0", *status(5, 0, 0),
                            "trigger uplink_clock start"],
    "trigger transmission_done": ["accum 5 abort_if_equal 0", "accum 4 abort_if_equal 0", "accum 6 abort_if_equal 1", "accum 6 set 1", "setstate st_uplink default", *status(5, 1, 2),
                                  say("Transmission complete! Project Wolffiles is safe."), "trigger game_manager finale"],
    # second half: Hall of Fame plaques -> truck -> tunnel
    # The terminal goes together with its trigger: dynamite that destroys a constructible whose trigger is gone stops the server
    # with "'trigger_objective_info' has a missing target". The model stays, and uplink_solid keeps it solid for players and bullets.
    "trigger finale": ["setstate uplink_terminal invisible", "setstate uplink_solid default", "trigger uplink_toi done", "alertentity hof_door", "trigger truck ready", "trigger game_manager gate_off",
                       *[f"setstate {t} default" for t in ("hof_toi", "hof_mcm", "truck_toi", "truck_load")],
                       "wm_set_main_objective 8 0", "wm_set_main_objective 8 1",
                       # the Axis must not spawn next to the plaques, nobody may stand on the truck's road
                       "alertentity top_spawns", "setstate top_wobj invisible", auto(BASE, AX),
                       "alertentity allied_se_spawns", "setstate allied_se_wobj invisible", "wait 2500",
                       say("The Hall of Fame is open! Carry the three plaques to the Truck in the yard.")],
    "trigger gate_gone": ["accum 8 set 1"],
    "trigger gate_off": ["accum 8 abort_if_equal 1", "accum 8 set 1", "setstate main_gate invisible", "setstate st_gate default", "trigger main_gate_toi done"],
    "trigger truck_escaped": [*status(8, 1, 2), "wm_setwinner 1", say("The Truck is through the tunnel. Next stop: the next village!"), "wait 1500", "wm_endround"],
}
def screen(n=None):
    """Show one state of the terminal screen (None: all off)."""
    return [f"setstate {q} {'default' if q == n else 'invisible'}" for q in SCREENS]


# The transmission runs only while the dish is up, and the dish is up only while an
# Ally stays near the terminal. uplink_clock accums: 0 seconds until "nobody near",
# 1 transmitted seconds, 2 tapes delivered, 3 dish (0 down, 1 turning, 2 aligned),
# 4 tapes are out of the vault, 5 terminal intact, 9 all sent
U = "uplink_clock"
PARTS = ("near_dec", "raise", "lower", "send")
E[U] = {
    "spawn": [*[f"accum {i} set 0" for i in (0, 1, 2, 3, 4, 9)], "accum 5 set 1", "wait 400", *screen("term_idle")],
    "trigger ally": ["accum 4 abort_if_equal 0", "accum 5 abort_if_equal 0", "accum 0 set 3"],
    "trigger tapes_out": ["accum 4 set 1"],
    "trigger tapes_home": ["accum 4 set 0"],
    "trigger tick": ["accum 9 abort_if_equal 1", *[f"trigger {U} {q}" for q in PARTS]],
    "trigger near_dec": ["accum 0 abort_if_less_than 1", "accum 0 inc -1"],
    "trigger raise": ["accum 0 abort_if_less_than 1", "accum 3 abort_if_not_equal 0", "accum 3 set 1", "trigger dish up"],
    "trigger aligned": ["accum 3 set 2", "setstate dish_beam default", "accum 1 abort_if_less_than 1", say("Signal locked. Transmission resumed.")],
    "trigger lower": ["accum 0 abort_if_greater_than 0", "accum 3 abort_if_not_equal 2", "accum 3 set 1", "setstate dish_beam invisible",
                      "trigger dish down", "accum 2 abort_if_equal 0", "accum 5 abort_if_equal 0", say("Signal lost! An Ally must stay at the Uplink Terminal.")],
    "trigger rested": ["accum 3 set 0"],
    "trigger send": ["accum 0 abort_if_less_than 1", "accum 3 abort_if_not_equal 2", "accum 2 abort_if_equal 0", "accum 5 abort_if_equal 0", "accum 1 inc 1",
                     *[f"accum 1 trigger_if_equal {t} {U} at_{t}" for t in (1, 10, 20, 30, 40, 45, 50, 55, 60)]],
    "trigger at_1": [say("Uplink established! Stay at the terminal: 60 seconds to go."), *screen("term_p0")],
    "trigger at_10": screen("term_p1"), "trigger at_20": screen("term_p2"),
    "trigger at_30": [*screen("term_p3"), say("Transmission: 30 seconds remaining.")],
    "trigger at_40": screen("term_p4"), "trigger at_45": [say("Transmission: 15 seconds remaining.")],
    "trigger at_50": [*screen("term_p5"), say("Transmission: 10 seconds remaining.")], "trigger at_55": [say("Transmission: 5 seconds remaining.")],
    "trigger at_60": ["accum 9 set 1", *screen("term_done"), "trigger game_manager transmission_done"],
    "trigger start": ["accum 1 set 0", "accum 2 set 1", "accum 4 set 1"],
    "trigger intact": ["accum 5 set 1"],
    "trigger stop": ["accum 0 set 0", "accum 1 set 0", "accum 5 set 0"],
}
# the original siren howls from the first breach until the end of the round
storm.script(E)
E["siren"] = {"trigger howl": ["alertentity siren_sound"]}
E["dish_ally"] = {"trigger run": [f"trigger {U} ally"]}
E["dish_tick"] = {"trigger run": [f"trigger {U} tick"]}
E["dish"] = {
    "spawn": ["wait 50", f"faceangles {-DISH_REST} {DISH_YAW} 0 50"],
    "trigger up": ["playsound sound/vehicles/misc/radar_start.wav volume 96", f"faceangles {-DISH_SEND} {DISH_YAW} 0 4000", f"trigger {U} aligned"],
    "trigger down": ["playsound sound/vehicles/misc/radar_start.wav volume 96", f"faceangles {-DISH_REST} {DISH_YAW} 0 4000", f"trigger {U} rested"],
}
E["dish_beam"] = {"spawn": ["wait 300", "setstate dish_beam invisible"]}
# --- surveillance: the big monitor in the Security Center goes through all cameras, two buttons on the desk choose one ---
import cctv
E.update(cctv.script())
# --- stage 1 ---
# a finished objective leaves the command map: its icon stays as long as the trigger exists, invisible is not enough
for n in ("main_gate", "rear_fence", "culvert", "sewer_grate", "card_reader", "power", "keycard", "tapes", "uplink"):
    E[f"{n}_toi"] = {"trigger done": ["remove"]}
E["main_gate"] = {"spawn": ["wait 200", "constructible_class 3"],
                  "death": [say("The Main Gate has been destroyed!"), "trigger game_manager gate_gone", "trigger main_gate_toi done", "setstate st_gate default", "trigger game_manager perimeter_open"]}
E["rear_fence"] = {"spawn": ["wait 200", "constructible_class 2", "setstate rear_wreck invisible"],
                   "death": [say("The Rear Turnstile has been blown up!"), "trigger rear_fence_toi done", "setstate rear_wreck default", "setstate st_fence default", "trigger game_manager perimeter_open"]}
E["pipe_block"] = {"spawn": []}
for _i, (_kind, _x, _y) in enumerate(washroom.WATER):
    E[f"wc_use{_i}"] = {f"activate {t}": [f"trigger wc_water{_i} run"] for t in ("axis", "allies")}
    E[f"wc_water{_i}"] = {"spawn": ["wait 50", "setstate wc_water%d invisible" % _i],
                          "trigger run": [f"setstate wc_water{_i} default", f"trigger wc_sound{_i} run", "wait 4000", f"setstate wc_water{_i} invisible"]}
    E[f"wc_sound{_i}"] = {"spawn": [], "trigger run": [f"playsound sound/wf_falkenstein/{_kind}.wav volume 127"]}
E.update(vending.script())
# easter egg: the red telephone in the LAN party camp dials into the internet
E["egg_phone"] = {f"activate {t}": ["trigger egg_phone_sound ring"] for t in ("axis", "allies")}
import eggs2
E.update(eggs2.script(say))
E["egg_phone_sound"] = {"spawn": [], "trigger ring": ["playsound sound/wf_falkenstein/modem.wav volume 127"]}
# the way in at the brook: dynamite only. The yard stays shut, this way ends at the power
E["culvert_grate"] = {"spawn": ["wait 200", "constructible_class 3", "setstate culvert_broken invisible"],
                      "death": [say("The Drainage Culvert has been blown open!"), "trigger culvert_toi done", "setstate culvert_broken default", "setstate st_culvert default"]}
# the way out of the sewer: a grate that the Allies blow up once; after that an Axis engineer can board up the hole again and again
E["sewer_grate"] = {"spawn": ["wait 200", "constructible_class 3", "setstate sewer_broken invisible", "wait 4000", "setstate sewer_gate_toi invisible"],
                    "death": [say("The Sewer Grate has been blown open!"), "trigger sewer_grate_toi done", "setstate sewer_broken default", "setstate sewer_gate_toi default"]}
E["sewer_gate"] = {"spawn": ["wait 200", "constructible_class 2", "constructible_chargebarreq 0.5", "constructible_duration 5000"],
                   "built final": [say("The Axis have boarded up the sewer!")], "death": [say("The Sewer Barricade has been blown up!")]}
# --- stage 2 ---
E["card_reader"] = {"spawn": ["wait 200", "constructible_class 3"], "built final": ["trigger card_reader_toi done", "trigger game_manager mantrap_open"]}
# --- stage 3: accum 0 holds the owner, 0 axis or nobody, 1 allies ---
E["noc_flag"] = {
    "spawn": ["accum 0 set 0", "wait 300", "setstate noc_flag_locked invisible"],
    "trigger allied_capture": ["accum 0 abort_if_equal 1", "accum 0 set 1", say("Allies have captured the Control Room!"), "setstate st_noc default",
                               "setstate noc_wobj default", auto(NOC, AL), "trigger game_manager noc_first", "trigger game_manager noc_check_lock"],
    "trigger axis_capture": ["accum 0 abort_if_equal 0", "accum 0 set 0", say("Axis have reclaimed the Control Room!"), "setstate st_noc invisible",
                             "setstate noc_wobj invisible", "setstate noc_flag_locked invisible", auto(SW, AL)],
    # The engine sets its own timer right after a capture and would forget a "remove" given in the same moment: two flags, and the Axis could retake it.
    # Checked again after the wait: the Axis can touch the flag in that half second, then it stays in play until the next Allied capture.
    # "remove" takes effect a tenth of a second later, and a touch in that time makes the engine forget it. So the Axis hide the locked flag again, see above.
    "trigger lock": ["accum 0 abort_if_equal 0", "wait 500", "accum 0 abort_if_equal 0", "setstate noc_flag_locked default", "remove"],
}
# --- stage 3b: key card from the office to the reader beside the vault door ---
E["keycard"] = {
    "spawn": [],
    "trigger stolen": ["setstate keycard_mcm invisible", "setstate keycard_toi invisible"],
    "trigger returned": ["setstate keycard_mcm default", "setstate keycard_toi default"],
    "trigger captured": ["setstate keycard_mcm invisible", "trigger keycard_toi done"],
}
E["card_slot"] = {"death": [say("The Key Card has opened lock 1 of the Tape Vault!"), "trigger game_manager card_in"]}
# --- stage 4 ---
E["tapes"] = {
    "spawn": [],
    "trigger stolen": ["setstate tapes_mcm invisible", "trigger uplink_clock tapes_out", "trigger game_manager tapes_stolen"],
    "trigger returned": ["setstate tapes_mcm default", "setstate st_tapes invisible", "trigger uplink_clock tapes_home"],
    "trigger captured": ["setstate tapes_mcm invisible", "trigger tapes_toi done"],
}
# --- stage 5 ---
E["uplink_deliver"] = {"death": ["trigger game_manager tapes_delivered"]}
E["uplink_terminal"] = {
    "spawn": ["wait 200", "constructible_class 3", "setstate uplink_wreck invisible", "setstate uplink_solid invisible", "wait 200", "setstate uplink_smoke invisible"],
    "built final": ["setstate uplink_model default", *screen("term_idle"), "setstate uplink_wreck invisible", "setstate uplink_smoke invisible", "trigger game_manager terminal_up"],
    "death": ["setstate uplink_model invisible", "setstate uplink_deliver invisible", "setstate uplink_wreck default", "setstate uplink_smoke default", *screen(), "trigger game_manager terminal_down"],
}
# --- secondary: power distribution ---
E["power"] = {"spawn": ["wait 200", "constructible_class 3", "setstate power_wreck invisible", "wait 200", "setstate power_smoke invisible"],
              "death": ["disablespeaker power_hum", "trigger power_toi done", "setstate power_model invisible", "setstate power_wreck default", "setstate power_smoke default", "setstate gate_a invisible", "setstate gate_b invisible", "setstate gate_c invisible", *status(6, 1, 2),
                        "setstate st_power default", say("The Power Distribution has been destroyed! The basement gates are open."),
                        "trigger game_manager perimeter_open", "trigger game_manager power_down"]}
# --- command post, for the Allies only ---
for team, t, n, own in ((AL, "allied", 7, "Allied"),):
    good = lambda a: status(n, a, 3 - a if a else 0) if team == AL else status(n, 3 - a if a else 0, a)
    E[f"cp_{t}"] = {
        "spawn": ["wait 400", "constructible_class 2", *charge(team, 1), f"sethqstatus {team} 0", f"setstate cp_{t}_model invisible"],
        "buildstart final": [f"setstate cp_{t}_model underconstruction", "setstate cp_clip invisible", "setstate cp_neutral invisible"],
        "built final": [f"setstate cp_{t}_model default", "setstate cp_clip invisible", "setstate cp_neutral invisible", *charge(team, 0.75),
                        f"sethqstatus {team} 1", f"enablespeaker cp_{t}_sound", say(f"{own} Command Post constructed. Charge speed increased!"),
                        'wm_teamvoiceannounce 0 "axis_hq_compost_constructed_allies"', 'wm_teamvoiceannounce 1 "allies_hq_compost_constructed"', *good(1)],
        "decayed final": [f"setstate cp_{t}_model invisible", "setstate cp_clip default", "setstate cp_neutral default"],
        "death": [f"setstate cp_{t}_model invisible", "setstate cp_clip default", "setstate cp_neutral default", *charge(team, 1),
                  f"sethqstatus {team} 0", f"disablespeaker cp_{t}_sound", say(f"The {own} Command Post has been destroyed!"),
                  'wm_teamvoiceannounce 1 "allies_hq_compost_damaged"', *good(0)],
    }

# --- second finale: truck ---
# truck accum 0 loaded plaques, 3 finished segments, 4 empty timer ticks
# accum 1 bits: 0 driving a segment, 1 nobody near, 2 out of order, 3 wreck shown, 4 scratch: must not drive
SEG = segments()
for i in (1, 2, 3):
    E[f"plaque_{i}"] = {"spawn": [], "trigger stolen": [], "trigger returned": [],
                        "trigger captured": [f"setstate plaque_{i}_bed default"]}
    E[f"plaque_{i}_bed"] = {"spawn": ["wait 500", "attachtotag truck tag_wback", f"setstate plaque_{i}_bed invisible"]}
E["truck_load"] = {"death": ["trigger truck loaded"]}
E["truck"] = {
    "spawn": ["accum 0 set 0", "accum 1 set 0", "accum 3 set 0", "accum 4 set 0", "accum 5 set 0", "accum 1 bitset 1", "wait 50", "faceangles 0 270 0 50"],
    "trigger loaded": ["accum 0 inc 1", "accum 0 trigger_if_equal 1 truck loaded_1", "accum 0 trigger_if_equal 2 truck loaded_2",
                       "accum 0 trigger_if_equal 3 truck loaded_3"],
    "trigger loaded_1": [say("The first plaque is on the Truck. Two to go!")],
    "trigger loaded_2": [say("The second plaque is on the Truck. One to go!")],
    "trigger loaded_3": ["setstate truck_load invisible", "setstate hof_toi invisible", "setstate hof_mcm invisible", say("All plaques are on the Truck! Escort it to the tunnel in the southeast.")],
    # sets bit 4 when the truck has to stay where it is
    "trigger check": ["accum 1 bitreset 4", "trigger truck check_load", "trigger truck check_people", "trigger truck check_damage", "trigger truck check_end"],
    "trigger check_load": ["accum 0 abort_if_greater_than 2", "accum 1 bitset 4"],
    "trigger check_people": ["accum 1 abort_if_not_bitset 1", "accum 1 bitset 4"],
    "trigger check_damage": ["accum 1 abort_if_not_bitset 2", "accum 1 bitset 4"],
    "trigger check_end": [f"accum 3 abort_if_not_equal {SEG}", "accum 1 bitset 4"],
    # called every 0.1 s while an Allied player is close
    "trigger go": ["accum 4 set 0", "accum 1 bitreset 1", "accum 1 abort_if_bitset 0", "trigger truck check", "accum 1 abort_if_bitset 4",
                   "accum 1 bitset 0", "trigger truck_engine start", "trigger truck_wheels_b roll", "trigger truck_wheels_f roll", "trigger truck next"],
    "trigger halt": ["accum 4 inc 1", "accum 4 abort_if_less_than 4", "accum 1 bitset 1", "trigger truck wreck"],
    "trigger next": [f"accum 3 trigger_if_equal {i} truck seg_{i}" for i in range(SEG)],
    **{f"trigger seg_{i}": [f"followspline 0 wftr_{i} 110 wait length 240", f"accum 3 set {i + 1}", "trigger truck arrived"] for i in range(SEG)},
    "trigger arrived": [f"accum 3 trigger_if_equal {SEG} truck escaped", "trigger truck wreck", "trigger truck check", "trigger truck stop_if_needed", "trigger truck next"],
    "trigger stop_if_needed": ["accum 1 abort_if_not_bitset 4", "accum 1 bitreset 0", "trigger truck_engine stop", "trigger truck_wheels_b stop",
                               "trigger truck_wheels_f stop", "resetscript"],
    "trigger escaped": ["trigger truck_wheels_b stop", "trigger truck_wheels_f stop", "trigger game_manager truck_escaped", "wait 60000"],
    # accum 5: 1 from the finale on; before that the truck cannot be put out of action
    "trigger ready": ["accum 5 set 1"],
    "death": ["accum 1 bitset 2", "accum 5 trigger_if_equal 0 truck_engine undo"],
    "trigger wreck": ["accum 5 abort_if_equal 0", "accum 1 abort_if_not_bitset 2", "accum 1 abort_if_bitset 3", "accum 1 bitset 3", say("The Truck has been damaged!"), "setstate truck_smoke default",
                      "kill truck_repair", f"changemodel {MODEL}blitzbody_damaged.md3"],
    "rebirth": ["accum 1 bitreset 2", "accum 1 bitreset 3", f"changemodel {MODEL}blitzbody.md3", "setstate truck_smoke invisible"],
}
for w, tag in (("b", "tag_wback"), ("f", "tag_wfront")):
    E[f"truck_wheels_{w}"] = {"spawn": ["wait 500", f"attachtotag truck {tag}"], "trigger roll": ["setrotation 130 0 0"], "trigger stop": ["stoprotation"]}
for n in ("truck_escort", "truck_toi"):
    E[n] = {"spawn": ["wait 500", "attachtotag truck tag_wback"]}
E["truck_repair"] = {"spawn": ["constructible_class 2", "constructible_health 390", "constructible_constructxpbonus 10", "constructible_destructxpbonus 10"],
                     "built final": ["alertentity truck", say("The Truck has been repaired!")]}
E["truck_go"] = {"trigger run": ["trigger truck go"]}
E["truck_halt"] = {"trigger run": ["trigger truck halt"]}
E["truck_smoke"] = {"spawn": ["wait 300", "attachtotag truck tag_wfront", "setstate truck_smoke invisible"]}
snd = "sound/vehicles/truck/truck_"
E["truck_engine"] = {"spawn": ["wait 200", "attachtotag truck tag_wfront"],
                     "trigger undo": ["wait 200", "alertentity truck"],
                     "trigger start": ["stopsound", f"playsound {snd}revup.wav volume 96", "wait 950", f"playsound {snd}move.wav looping"],
                     "trigger stop": ["stopsound", f"playsound {snd}revdown.wav volume 96", "wait 950", f"playsound {snd}idle.wav looping"]}

AXIS = [("Primary", "Hold the perimeter: Main Gate, Rear Turnstile and the Drainage Culvert at the brook, where the sewer to the Power Distribution begins."),
        ("Primary", "Stop the Allies from bypassing the Mantrap Card Reader on the ground floor."),
        ("Primary", "Keep the Key Card in the office on the first floor: it opens the first lock of the Tape Vault. Hold the Control Room as well, it is the forward spawn of the Allies."),
        ("Primary", "Keep the Master Tapes inside the Tape Vault in the server hall."),
        ("Primary", "Interrupt the uplink: destroy the terminal on the roof with dynamite before the transmission completes."),
        ("Primary", "Protect the Power Distribution. As long as it works, the Tape Vault stays locked and the basement gates stay shut."),
        ("Secondary", "Keep the Allies from building the Command Post on the ground floor, or blow it up."),
        ("Primary", "Keep the Hall of Fame plaques in the building and stop the Truck before it reaches the tunnel in the southeast.")]
ALLIED = [("Primary", "Break through the perimeter: dynamite the Main Gate, or blow the Rear Turnstile. Engineers can also dynamite the Drainage Culvert at the brook: the sewer leads to the Power Distribution."),
          ("Primary", "Bypass the Mantrap Card Reader on the ground floor."),
          ("Primary", "Take the Key Card from the office on the first floor to the reader at the Tape Vault: it opens the first lock. The Control Room on the same floor becomes your forward spawn."),
          ("Primary", "Steal the Master Tapes from the Tape Vault in the server hall."),
          ("Primary", "Deliver the Master Tapes to the Uplink Terminal on the roof and stay close to it: the dish only transmits while an Ally is near. 60 seconds are needed."),
          ("Primary", "Dynamite the Power Distribution in the server hall. It opens the second lock of the Tape Vault and the basement gates."),
          ("Secondary", "Build the Command Post on the ground floor: your charge bars fill faster. Keep the Axis from blowing it up."),
          ("Primary", "Carry three Hall of Fame plaques to the Truck in the yard and escort it through the tunnel to the next village.")]
DESC = {
    "axis": "You are the in-house security crew of the Falkenstein datacenter. Hold the building until the relief arrives and keep the Master Tapes off the air.",
    "allied": "Break into the Falkenstein datacenter, steal the Master Tapes of 'Project Wolffiles' and send them out through the rooftop uplink before the racks are seized.",
    "neutral": "Two private security teams fight over the archive of 'Project Wolffiles'. The Allies must steal the Master Tapes and transmit them from the roof. The Axis defend their workplace.",
}
# ET: Legacy draws titles of up to 20 characters larger, too wide for the frame: blanks at the end fill them up to 21.
# note on the loading screen; * starts a new line, about 24 characters fit into one
BRIEFING = ("Two security teams fight over the archive of 'Project Wolffiles'. The Axis defend their workplace.**ALLIES:*1. Break into the compound*2. Open the mantrap*3. Take the Control Room*"
            "4. Tape Vault: Key Card and Power Distribution*5. Send the Master Tapes from the roof*6. Escort the truck to the tunnel**AXIS:*Stop them for 30 minutes")


# every event that must turn a row of the site board in the control room red
BOARD = [("main_gate", "death", "gate"), ("game_manager", "trigger gate_off", "gate"), ("rear_fence", "death", "fence"), ("culvert_grate", "death", "culvert"), ("game_manager", "trigger mantrap_open", "mantrap"),
         ("power", "death", "power"), ("game_manager", "trigger tapes_first", "tapes"), ("game_manager", "trigger terminal_down", "uplink"), ("game_manager", "trigger transmission_done", "uplink")]
# every event that makes good what a row reports: back to green
BOARD_OK = [("game_manager", "trigger terminal_up", "uplink"), ("noc_flag", "trigger axis_capture", "noc"), ("tapes", "trigger returned", "tapes")]


def write():
    wrong = [q for q in BOARD if f"setstate st_{q[2]} default" not in E[q[0]][q[1]]]
    if wrong or {q[2] for q in BOARD} | {"noc"} != set(STATUS_ROWS):
        raise SystemExit(f"site board: rows without an alarm {wrong}")
    wrong = [q for q in BOARD_OK if f"setstate st_{q[2]} invisible" not in E[q[0]][q[1]]]
    if wrong:
        raise SystemExit(f"site board: rows that stay red {wrong}")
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
    kv = [("map", "wf_falkenstein"), ("longname", (TITLE + (f" [{L.VERSION}]" if TEST else "")).ljust(21)), ("type", "wolfmp wolfsw"), ("timelimit", 30), ("axisRespawnTime", 20), ("alliedRespawnTime", 10),
          ("lmsbriefing", DESC["neutral"]), ("briefing", BRIEFING),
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
