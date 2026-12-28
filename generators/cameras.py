"""Writes tools/cameras.json: at least two fixed views per area and level."""
import json

import layout as L
from mapfmt import ROOT
from terrain import Terrain

E = 60
T = Terrain()
out = []


def b(name, x, y, lvl, yaw, pitch=8, dz=E, **k):
    out.append(dict(name=name, view=[L.BX + x, L.BY + y, L.Z[lvl] + dz, pitch, yaw], **k))


def w(name, x, y, z, yaw, pitch=8, **k):
    if name.startswith("out_"):          # never below ground
        z = max(z, T.z_at(x, y) + 64)
    out.append(dict(name=name, view=[round(x), round(y), round(z), pitch, yaw], **k))


sw, nw, ne, se = (L.SPAWN[k] for k in ("SW", "NW", "NE", "SE"))
w("out_sw_spawn", sw[0] - 350, sw[1] - 250, 260, 40, 12)
w("out_sw_road", -2300, -2150, 200, 50, -2)
w("out_nw_spawn", nw[0] - 250, nw[1] + 250, 560, 310, 10)
w("out_ne_spawn", ne[0] + 250, ne[1] + 250, 640, 225, 12)
w("out_se_tunnel", 4250, -4500, 520, -6, 0)
w("out_se_mouth", 4860, -4560, 500, 0, 0)
w("out_rim_w", -4000, 0, 700, 180, -8)
w("out_se_sign", 4500, -4400, 530, 28, 2)
w("yard_truck", 1050, 80, 90, 135, 4)
w("out_se_spawn", se[0] + 250, se[1] - 250, 640, 135, 10)
w("out_east_road", 4100, 2500, 560, 270, 5)
w("out_north_road", 1500, 2800, 240, 215, 0)
w("out_ne_junction", 2450, 2700, 420, 230, 2)
w("out_gate", -100, -1900, 110, 80, -8)
w("out_gate_near", 0, -1420, 70, 100, -12)
w("out_sketch02", -700, -2150, 900, 62, 20)
w("yard_east", 1250, -1000, 90, 130, -8)
w("yard_entrance", 700, 650, 90, 180, -12)
w("yard_tower", 700, 1100, 80, 55, -12)
w("yard_shed", 100, -1000, 90, 150, -2)
w("yard_west", -1600, -900, 100, 75, -8)
w("yard_north", 1000, 1950, 90, 215, -6)
w("tower_top", 1072, 1664, 350, 225, 14)
w("shed_in", -1240, -660, 70, 330, 12)
w("tunnel", -1150, -760, -270, 90, 4)
# the author's own viewpoints of the a02 defect list
for n, x, y, z, pitch, yaw in (("a37_lamp", -4104, -3985, 183, 0, -133), ("a39_reader", -149, 636, 160, 25, 157), ("a40_floor", -906, -582, 64, 18, 161),
                               ("a41_floor", -906, -800, 64, 18, 161), ("a44_ladder", 873, 1745, 64, -5, -37), ("a45_mg", 1040, 1630, 352, 5, 40),
                               ("a01_slit", -253, 795, 160, -25, -89), ("a46_gap", -1117, 788, 100, 36, 42), ("a50_hall", -1229, 917, 160, 16, -53),
                               ("a50_stairs", -860, 740, 160, 14, 160), ("a52_cp", -1100, 100, 160, 14, 160), ("a56_window", -60, 60, 376, 0, -40),
                               ("a60_noc", -638, 1382, 376, 8, 146), ("a60_cabinets", -520, 1400, 376, 10, 130), ("a63_corner", -363, 146, -55, 0, 131),
                               ("a69_mg", 45, 1461, 592, 6, -73), ("a72_terminal", -576, 580, 800, 8, 270),
                               ("cctv_near", -24, 460, -270, 0, 90), ("cctv_room", -60, 260, -270, 0, 85), ("cctv_gate_cam", -160, -700, 200, -8, 75), ("cctv_roof_cam", -150, 760, 830, -8, 60)):
    out.append(dict(name=n, view=[x, y, z, pitch, yaw]))
# registration hut and finger posts
for n, *v in (("gate_hut", 60, -1500, 70, 1.8, 32.2),
               ("gate_hut_near", 180, -1330, 64, 1.5, 1.5),
               ("sign_sw", -4175, -4489, 148, -6.0, 10.7),
               ("sign_ne", 4463, 4564, 476, -5.9, -139.7),
               ("sign_south", -633, -1771, 78, -4.4, -29.9),
               ("sign_culvert", -2818, -652, 260, -8.9, -122.6)):
    out.append(dict(name=n, view=v))
b("eg_lobby", 1350, 900, 0, 125)
b("eg_lobby_out", 1070, 1100, 0, 340)
b("eg_mantrap", 1060, 1210, 0, 215)
b("eg_core", 1020, 900, 0, 150)
b("eg_hall", 620, 890, 0, 160)
b("eg_hall_stairs", 420, 1210, 0, 200, 20)
b("eg_wing_n_e", 1090, 1980, 0, 290)
b("eg_wing_n_2", 1030, 1270, 0, 100)
b("eg_wing_n_3", 860, 1990, 0, 255)
b("eg_corner_n", 480, 1560, 0, 125)
b("eg_rear_n", 480, 1270, 0, 160)
b("eg_wing_s_e", 1080, 60, 0, 60)
b("eg_wing_s_3", 700, 60, 0, 100)
b("eg_corner_s", 480, 440, 0, 235)
b("m1_arrival", 240, 1080, -1, 20)
b("m1_aisle_w", 260, 1300, -1, 90)
b("m1_aisle_top", 200, 1880, -1, 0)
b("m1_aisle_hof", 750, 1800, -1, 262)
b("m1_hof", 510, 1130, -1, 60)
b("m1_aisle_6", 130, 600, -1, 0)
b("m1_aisle_7", 910, 580, -1, 85)
b("m1_vault_door", 900, 1530, -1, 20)
b("m1_vault", 880, 1880, -1, 330)
b("m1_gate_b", 1200, 1440, -1, 270)
b("m1_aisle_10", 1200, 420, -1, 180)
b("m1_obj2", 712, 120, -1, 90, 4)
b("m1_gate_a", 860, 150, -1, 0)
b("m2_spawn", 1350, 360, -2, 150)
b("m2_corridor", 1100, 264, -2, 180)
b("m2_plant", 60, 540, -2, 315)
b("p1_landing", 1350, 900, 1, 150)
b("p1_noc", 1350, 1290, 1, 140)
b("p1_noc_w", 500, 1990, 1, 320)
b("p1_corridor", 250, 300, 1, 90)
b("p1_canteen", 900, 500, 1, 40)
b("p1_break", 900, 440, 1, 320)
b("p1_noc_desks", 1000, 1560, 1, 70)
b("p1_office", 500, 420, 1, 50)
b("p2_east", 1340, 60, 2, 110)
b("p2_north", 1340, 1980, 2, 200)
b("p2_west", 60, 300, 2, 75)
b("p2_hof", 560, 1050, 2, 0)
b("p2_hof_pc", 735, 1050, 2, 0, 22, 62)
b("p2_hof_racks", 620, 900, 2, 300)
b("p2_hof_racks_n", 990, 1210, 2, 115)
b("p2_hof_gold", 975, 1050, 2, 0, 2)
import floorplans                                       # every floor plan from the front
for n, (k, x, y, side) in floorplans.SIGNS.items():
    dx, dy, yaw = {"n": (0, 1, 270), "s": (0, -1, 90), "e": (1, 0, 180), "w": (-1, 0, 0)}[side]
    b(f"plan_{n}", x + 84 * dx + 14 * dy, y + 84 * dy + 14 * dx, k, yaw)
b("p2_hof_plaques", 930, 900, 2, 40, 4)
b("m1_tapes", 1080, 1770, -1, 90, 20)
b("m1_power", 712, 200, -1, 90, 6)
b("roof_dish", 704, 1420, 3, 270, -8)
b("roof_dish_side", 1330, 900, 3, 210, -8)
b("roof_terminal", 740, 1000, 3, 250, 12)
b("m1_vault", 1090, 1650, -1, 95, 8)
b("m1_axisdoor", 470, 600, -1, 140, 4)
b("eg_lobby_logo", 1220, 1180, 0, 270, -4)
w("facade_s", -450, -1050, 80, 80, -18)
w("facade_e", 1000, 1000, 80, 185, -18)
w("yard_forklift", 960, 160, 66, 30, 4)
w("forest_sw", L.SPAWN["SW"][0] + 330, L.SPAWN["SW"][1] + 330, T.spawn_z["SW"] + 230, 225, 6)
w("camp_nw", L.SPAWN["NW"][0], L.SPAWN["NW"][1] - 100, T.spawn_z["NW"] + 70, 90, 0)
w("yard_siren", -1500, -800, 60, 235, -20)
w("yard_dish", 700, -1000, 80, 128, -14)
b("m1_shaft", 1210, 118, -1, 40, 16)
b("p2_ladder", 700, 1600, 2, 70)
b("roof_n", 1340, 1980, 3, 230)
b("roof_s", 60, 1300, 3, 310, -10)
b("roof_view", 200, 200, 3, 225, 14)
b("n6_store_w", 1000, 120, -2, 185, 10)
b("n6_store_bench", 800, 150, -2, 300, 18)
b("n6_battery", 60, 600, -2, 50, 10)
b("n6_plant", 440, 540, -2, 225, 8)
w("n6_path_turnstile", 200, 2760, 280, 275, 12)
w("n6_turnstile", 330, 2230, 70, 250, 2)
w("n6_path_culvert", -2650, -660, 260, 30, 12)
w("n6_fence_se", 900, -1300, 80, 160, 0)
w("n6_fence_in", 1250, -200, 66, 100, 0)
b("n6_solar", 900, 420, 3, 215, 12)
b("n6_eg_guard", 1340, 1270, 0, 110)
b("n6_eg_goods", 1330, 830, 0, 245)
b("n6_eg_n4", 640, 1300, 0, 100)
b("n6_eg_store", 240, 1530, 0, 45)
b("n6_eg_meet", 470, 1270, 0, 150)
w("n6_pipe", 250, 1760, 66, 235, -22)
b("n6_office_ac", 700, 330, 1, 285, 0)
w("n6_facade_ne", 620, 2000, 80, 215, -14)
w("n6_facade_window", 420, 1220, 300, 180, 0)
b("n6_hot_exit", 1100, 1540, -1, 355)
w("n6_stand", 1330, 2420, 400, 45, 0)
w("n6_stand_view", 1580, 2660, 540, 262, 8)
w("n6_stand_s", -500, -2700, 800, 90, 8)
w("n6_stand_w", -2860, 780, 935, 0, 10)
b("n6_p2_n", 1300, 1640, 2, 160)
b("n6_p2_s", 1050, 460, 2, 210)
b("n6_p2_w", 300, 700, 2, 110)
b("n6_m2_ready", 1080, 560, -2, 140)
b("n6_eg_hall", 360, 910, 0, 40)
b("n6_roof_ac", 1050, 1380, 3, 40)
b("n6_roof_ac_w", 430, 1700, 3, 235)
b("n6_cold", 744, 1060, -1, 92, -14)
b("n6_wc_women", 235, 1150, 1, 118, 10)
b("n6_wc_men", 225, 1440, 1, 112, 10)
b("n6_wc_corridor", 420, 1100, 1, 118, 4)
b("n6_wc_sinks", 130, 1240, 1, 35, 8)
# brook and sewer
w("s_brook_n", -2120, 1500, 60, 280, 14)
w("s_bank_lamp", -2008, 301, -64, 141, -12)          # places where trees, stones and a lamp hung in the air in 1.0.8
w("s_hill_road", -3871, 126, 352, 180, -40)
w("s_hill_east", -3500, 90, 420, 0, 0)
w("s_hill_brook", -2060, 64, -30, 180, -20)
w("s_brook_portal_n", -2010, 2050, 10, 92, 4)
w("s_brook_s", -2100, -560, 30, 285, 12)
w("s_wolfsgrund", -2030, -1130, -70, 262, 0)
w("s_mouth", -2170, 200, 0, 325, 14)
w("s_mouth_near", -2050, 64, -66, 0, 4)
w("s_mouth_path", -2500, -250, 170, 32, 14)
w("s_fence_yard", -1500, -300, 70, 160, 4)
w("s_leg1", -1860, 64, -60, 0, 4)
w("s_bend1", -1700, 50, -60, 352, 4)
w("s_leg2", -1510, -10, -60, 266, 6)
w("s_bend2", -1490, -140, -60, 285, 4)
w("s_duck", -1524, -6, -76, 300, 30)
w("s_nook", -1560, -116, -60, 192, 12)
w("s_leg3", -1420, -264, -60, 0, 4)
w("s_leg3_back", -1160, -264, -60, 180, 4)
w("s_chamber", -1540, -96, -60, 335, 0)
b("s_exit", 330, 150, -1, 180, 6)
w("d_landing_n", L.BX + 120, L.BY + 1900, 264, 140, 28)       # findings of Dennis: landings above the camps, furniture, van
w("d_landing_s", L.BX + 120, L.BY + 150, 264, 220, 28)
b("k_office", 760, 330, 1, 215, 8)
b("k_card", 590, 160, 1, 190, 8)
w("s_grate", -1190, -264, -60, 0, 6)
w("s_grate_hall", -1040, -264, -60, 180, 6)
b("k_reader", 1120, 1490, -1, 75, 4)
b("d_guard", 1160, 1560, 0, 250, 6)
b("d_guard_board", 1240, 1560, 0, 150, 4)
b("d_meeting", 400, 1420, 0, 165, 8)
b("d_goods", 1220, 180, 0, 110, 6)
w("d_van", 1030, 1240, 60, 0, 8)
b("s_gate_c", 236, 170, -1, 90, 4)
b("s_gate_c_n", 236, 420, -1, 270, 4)
w("s_top", -2000, 300, 1100, 0, 89)
w("top_all", 0, 0, 2540, 90, 89, fov=140)

if __name__ == "__main__":
    p = ROOT / "tools" / "cameras.json"
    d = json.loads(p.read_text())
    d["wf_falkenstein"] = out
    p.write_text("{\n" + ",\n".join(f' "{k}": [\n' + ",\n".join("  " + json.dumps(c) for c in v) + "\n ]" for k, v in d.items()) + "\n}\n", newline="\n")
    print(len(out), "cameras")
