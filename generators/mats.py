"""Semantic material names -> shader names (all under textures/wf_falkenstein)."""
from mapfmt import CAULK, Tex

P = "wf_falkenstein/"


def T(name, scale=0.5, fit=None, shift=(0, 0), rot=False):
    return Tex(P + name, scale, fit, shift, rot)


EXT = T("ext_concrete")            # facade panels, 128 units per repeat
SIDING = T("ext_siding", 0.25)      # horizontal metal cladding of the main building
FRAME = T("frame_white", 0.25)
INFILL = [T("panel_red", 0.25), T("panel_blue", 0.25), T("panel_cream", 0.25)]
PLINTH = T("ext_plinth")
EXT_TRIM = T("ext_trim", 0.25)
WALL = T("int_wall")               # painted wall with skirting (216 high)
WALL_W = T("int_white")
CONC = T("int_concrete")
FLOOR_T = T("floor_tile", 0.25)
FLOOR_L = T("floor_lino")
FLOOR_R = T("floor_raised", 0.25)  # raised floor of the server hall
FLOOR_C = T("floor_concrete")
CARPET = T("floor_carpet", 0.25)
CEIL = T("ceil_panel", 0.25)
CEIL_C = T("ceil_concrete")
STEP = T("stair_step", 0.25)
METAL = T("metal_dark", 0.25)
METAL_L = T("metal_light", 0.25)
GRATE = T("metal_grate", 0.25)
YELLOW = T("metal_yellow", 0.25)
HAZARD = T("hazard", 0.25)
ROOF = T("roof_felt")
PYRAMID = T("pyramid_tile", 0.5)
ASPHALT = T("asphalt")
YARD = T("yard_concrete")
# 512 px = 144 units (rack height), bottom edge on the -1 floor (z = -120)
_R = dict(scale=144 / 512, shift=(0, 512 * 120 / 144 - 341.333))
RACK_S = T("rack_side", **_R)
BULK = T("rack_bulkhead", 0.5)
DOOR_M = "door_metal"
DOOR_W = "door_wood"
DOOR_G = "door_glass"
GLASS = "glass"
WOOD = T("wood_plank", 0.25)
