"""Master dimensions. Every number that comes from a sketch lives here.

World axes: x east, y north, z up. The yard is z = 0. Building-local
coordinates have their origin in the south-west outer corner (see BX, BY).
The floor plans are used unrotated (north up): sketch 02 shows the entrance on
the long east side and the gate in front of the narrow south side, which also
matches the windows in sketches 04 and 05.
"""
VERSION = "1.0.10"           # shown in file name, map title and at match start

# --- terrain -----------------------------------------------------------------
PLAY = 5120              # playable half size (terrain data covers 10240)
RIM = 2048               # scenery ring around it
GRID = 64
HEIGHT_SCALE = 0.30      # author's heights are read as a shape, not to scale
HEIGHT_BASE = 1230.0
SKY_TOP = 5888                            # high enough for lightning above the rim of the mountains (up to 3100)
FLY_TOP = 1400                            # invisible lid for spectators, 650 above the roof
Z_BOTTOM = -512

# --- compound (sketch 01) ------------------------------------------------------
C = (-1792, -1152, 1408, 2048)            # x0, y0, x1, y1 of the fence line
STRIP = 384                               # floodlit safety strip (blue area)
STRIP_WATER = False                       # reserved: turn the strip into a moat
GATE = (-160, 160)                         # x range in the south fence
BREACH_N = (192, 320)                     # x range, rear fence segment
BREACH_W = (0, 128)                      # y range of the outfall in front of the west fence (sewer.py); the fence itself is closed
TOWER = (1072, 1664)                      # centre, rear corner
OUTPOST_NW = (-1536, 1808)
OUTPOST_SE = (1152, -864)
NEXT_VILLAGE = "WOLFSGRUND"               # setting of map 2; also painted on the model town_sign
PORTAL_LEN = 620                         # longer than the truck, it disappears completely
PORTAL_X = 4930                          # tunnel mouth in the south-east corner
SHED = (-1280, -944, -512, -624)         # outbuilding south of the main building

# Sketch 01 pixels (image displayed at 1608 x 2296) -> world, piecewise linear so
# that the compound outline lands exactly on C and the corners on the play area.
_SX = ((0, -PLAY), (580, C[0]), (955, C[2]), (1608, PLAY))
_SY = ((0, PLAY), (888, C[3]), (1240, C[1]), (2250, -PLAY))


def _pl(v, table):
    for (a, fa), (b, fb) in zip(table, table[1:]):
        if v <= b or b == table[-1][0]:
            return fa + (v - a) * (fb - fa) / (b - a)


def sketch(px, py, lim=4560):
    x, y = _pl(px, _SX), _pl(py, _SY)
    return max(-lim, min(lim, x)), max(-lim, min(lim, y))


SPAWN = {"SW": sketch(190, 2110), "NW": sketch(105, 100), "NE": sketch(1520, 90), "SE": sketch(1420, 2130)}
ROADS = {
    "nw": [(105, 100), (150, 215), (215, 265), (270, 350), (300, 450), (305, 560), (285, 680), (215, 790), (165, 900),
           (155, 990), (190, 1080), (270, 1150), (370, 1190), (430, 1240), (470, 1320), (505, 1400), (525, 1480)],
    "north": [(185, 1075), (212, 1000), (290, 915), (365, 830), (455, 745), (590, 680), (750, 635), (900, 605), (1050, 600), (1105, 600)],
    "ne": [(1520, 90), (1440, 130), (1360, 210), (1270, 330), (1200, 440), (1150, 540), (1110, 640), (1110, 760), (1108, 880),
           (1105, 1000), (1095, 1110), (1070, 1220), (1000, 1300), (900, 1335), (800, 1350)],
    "east": [(1520, 90), (1500, 260), (1490, 600), (1480, 1000), (1465, 1400), (1450, 1800), (1430, 2080), (1420, 2130)],
    "sw": [(190, 2110), (120, 2050), (105, 1960), (130, 1860), (180, 1760), (270, 1640), (380, 1555), (525, 1480), (650, 1430),
           (735, 1385), (780, 1330), (781, 1235)],
    "se": [(1420, 2130), (1330, 2110), (1230, 2040), (1150, 1930), (1080, 1800), (1010, 1660), (930, 1550), (840, 1465), (735, 1385)],
    # rounded corner behind the gate for the truck, between "sw" and "se"
    "link": [(790.6, 1262.4), (791.5, 1285.3), (795.3, 1324.8), (802.2, 1365.2), (812.4, 1408.0), (826.8, 1445.7), (846.2, 1470.4), (868.2, 1488.9)],
}
# trodden paths through the grass from the nearest road to the two quiet ways in, outer ends
PATHS = {"turnstile": (256, 2070), "culvert": (-2010, 64)}
PATH_HALF = 62
ROAD_HALF = 136          # carriageway half width
VERGE = 120              # green verge next to it

# --- building -----------------------------------------------------------------
BX, BY = -1280, -416     # world position of the local origin
BW, BL = 1408, 2048      # outer footprint
OW = 32                  # outer wall
IW = 16                  # inner wall
FH = 216                 # floor to floor
SLAB = 16
CLEAR = FH - SLAB
Z = {-2: -336, -1: -120, 0: 96, 1: 312, 2: 528, 3: 744}   # floor heights
RISE, RUN = 12, 16       # stair step
STEPS = FH // RISE

# Core band (sketch 04): between the two long inner walls.
BAND = (875, 1230)       # y range
CORE_X = 1048            # wall between lobby and core
HALL_X = 639             # wall between core and rear hall
WING_X = 505             # west face of the wing wall
DOOR_H = 112
