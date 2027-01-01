"""Assemble src/maps/wf_falkenstein.map from the generator modules."""
import importlib.util
import sys

import building
import commandmap
import compound
import layout as L
import storm
from mapfmt import ROOT, Map
from terrain import Terrain

m = Map(message="Operation: Uplink", _blocksize="1024", gridsize="128 128 128", _ambient="6", _mingridlight="44", _color="0.75 0.85 1",
        atmosphere="T=RAIN,B=8 14,C=0.8,G=0.5 2,BV=50 50,GV=200 200,W=1 2,D=2000",
        mapcoordsmins=f"{-L.PLAY - 256} {L.PLAY + 256}", mapcoordsmaxs=f"{L.PLAY + 256} {-L.PLAY - 256}", **commandmap.layer_keys())
terrain = Terrain()
terrain.build(m, compound.HOLES)
building.build(m)
compound.build(m)
for name in ("props", "lighting", "gameplay", "dish", "truck", "cctv", "sounds", "racks", "dctech", "spares", "rooms", "guardroom", "testers", "washroom", "vending", "eggs", "eggs2", "gallery", "floorplans", "sewer", "climate", "storm", "vis", "nature", "hut", "waysigns", "wires", "fitout"):
    if importlib.util.find_spec(name):
        importlib.import_module(name).build(m, terrain)
importlib.import_module("truck").portal(m, terrain)
# fog volumes around the building: mist in the valley, clear rooms
from mapfmt import box
from terrain import HALF
x0, y0, x1, y1 = L.BX, L.BY, L.BX + L.BW, L.BY + L.BL
# A gap to the sky brushes keeps the sky itself out of the fog, otherwise it hides clouds and lightning.
h, f, top = HALF - storm.GAP, "wf_falkenstein/fog", L.Z[3] + 40
# the brook lies deeper than the yard; the sewer below the yard stays clear
fx = L.C[0] - 40
fogs = [(a, b, z, c, d, top) for a, b, c, d, z in ((-h, -h, fx, y0, -190), (fx, -h, h, y0, -64), (-h, y1, h, h, -190), (-h, y0, fx, y1, -190), (fx, y0, x0, y1, -20), (x1, y0, h, y1, -64))]
fogs.append((-h, -h, top, h, h, L.SKY_TOP - storm.GAP))
for q in fogs:
    m.add(box(*q, f, True))
importlib.import_module("instances").build(m)
m.save(ROOT / "src" / "maps" / "wf_falkenstein.map")
importlib.import_module("handmade").append(ROOT / "src" / "maps" / "wf_falkenstein.map")
importlib.import_module("ambience").build()
