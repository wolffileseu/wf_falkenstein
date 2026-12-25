"""The landmark: a steerable satellite dish on the plinth on the roof. It looks
down until the Allies come close to the terminal with the tapes in play, then it
rises and transmits as long as one of them stays (logic: uplink_clock in mapscript.py)."""
import layout as L
from building import PYR
from gameplay import CLIP, ORG, TRIG, Z, at, lb
from mats import *

REL = "models/mapobjects/wf_falkenstein/"
AXIS = 240                        # height of the tilting axis above the plinth
DISH_REST, DISH_SEND = -40, 50     # elevation in degrees
DISH_YAW = 90                      # towards the terminal and the roof entrances
AREA = (330, 850, 1080, 1360)      # an Ally has to stay in here (local x, y)


def build(m, terrain):
    x, y = (PYR[0] + PYR[2]) // 2, (PYR[1] + PYR[3]) // 2
    z = Z[3] + 176
    m.ent("misc_gamemodel", origin=at(x, y, z), angle=DISH_YAW, targetname="dish_base", scriptname="dish_base", model=REL + "dish_base.md3")
    m.add(lb(x - 50, y - 90, z, x + 50, y + 20, z + 230, "common/clipweap_metal", True))
    a = z + AXIS
    m.ent("script_mover", [lb(x - 8, y - 8, a - 8, x + 8, y + 8, a + 8, "common/clipweap"), lb(x - 2, y - 2, a - 2, x + 2, y + 2, a + 2, ORG)],
          targetname="dish", scriptname="dish", model2=REL + "dish_reflector.md3")
    m.ent("misc_gamemodel", origin=at(x, y, a), angle=DISH_YAW, targetname="dish_beam", scriptname="dish_beam", model=REL + "dish_beam.md3")
    b = AREA
    m.ent("trigger_multiple", [lb(b[0], b[1], Z[3], b[2], b[3], Z[3] + 160, TRIG)], target="dish_ally", spawnflags=2, wait=0.5)
    m.ent("target_script_trigger", origin=at(x, y - 40, a), targetname="dish_ally", scriptname="dish_ally", target="run")
    m.ent("target_script_trigger", origin=at(x, y + 40, a), targetname="dish_tick", scriptname="dish_tick", target="run")
    m.ent("func_timer", origin=at(x, y, a + 40), target="dish_tick", spawnflags=1, wait=1)
