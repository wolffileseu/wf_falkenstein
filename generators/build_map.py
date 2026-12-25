"""Assemble src/maps/wf_falkenstein.map from the generator modules."""
import importlib.util
import sys

import building
import compound
import layout as L
from mapfmt import ROOT, Map
from terrain import Terrain

m = Map(message="Operation: Uplink - Datacenter Raid", _blocksize="1024", gridsize="128 128 128", _ambient="9", _color="0.75 0.85 1",
        atmosphere="T=RAIN,B=5 10,C=0.5,G=0.5 2,BV=50 50,GV=200 200,W=1 2,D=2000",
        mapcoordsmins=f"{-L.PLAY - 256} {L.PLAY + 256}", mapcoordsmaxs=f"{L.PLAY + 256} {-L.PLAY - 256}")
terrain = Terrain()
terrain.build(m, compound.HOLES)
building.build(m)
compound.build(m)
for name in ("props", "lighting", "gameplay", "dish", "truck", "cctv", "sounds", "racks", "nature"):
    if importlib.util.find_spec(name):
        importlib.import_module(name).build(m, terrain)
importlib.import_module("truck").portal(m, terrain)
m.save(ROOT / "src" / "maps" / "wf_falkenstein.map")
