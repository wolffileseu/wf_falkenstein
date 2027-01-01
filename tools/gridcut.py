"""By Pinn (github.com/pinickitty/wf_falkenstein). Cuts the light grid down to the part where something can be lit.

q3map2 fills the whole box of the world with grid points, up to the sky far above the mountains. The engine lights players,
weapons and misc_gamemodels from the 8 points around their origin and takes the box from the bounds of model 0 (rounded to the
cells), nothing else that matters does: the renderer culls with the bounds of the nodes, collision with planes, the server only
parts its entity lists at the middle of x and y, the command map has its own keys. So the points outside are dropped and the
bounds of model 0 are drawn in to match; the points that stay keep their place and their value.
Above the box the engine does not stop: it takes the top layer and still mixes in the one that would come next, so a shell
high in the sky gets a wrong colour from whatever lies behind the grid in the memory. Hence one layer more than the lid of the
spectators needs; what flies higher still has that fault.
Runs on the finished BSP, after lower.py. Usage: gridcut.py file.bsp"""
import re
import struct
import sys

import numpy as np

from common import ROOT, SHIFT

sys.path.insert(0, str(ROOT / "generators"))
import layout as L

ENTS, MODELS, GRID = 0, 7, 15
UNSEEN = re.compile(r"light|dlight|corona|target_|func_timer|info_(?!train)")       # never drawn, or drawn without the grid


def cut(path):
    raw = open(path, "rb").read()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    ents = [dict(re.findall(r'"([^"]*)" "([^"]*)"', b)) for b in re.findall(r"\{[^{}]*\}", lumps[ENTS].decode("latin-1"))]
    dz = SHIFT if "lowered" in ents[0] else 0
    cell = np.array([float(v) for v in ents[0].get("gridsize", "64 64 128").split()])
    box = np.frombuffer(lumps[MODELS], "<f4", 6).reshape(2, 3).astype(float)
    old = np.array([np.ceil(box[0] / cell), np.floor(box[1] / cell)]).astype(int)
    size = old[1] - old[0] + 1
    if len(lumps[GRID]) != size.prod() * 8:
        raise SystemExit("light grid does not match the bounds of the world")
    # players and spectators, every entity that is drawn, the way of the truck
    at = np.array([[float(v) for v in e["origin"].split()] for e in ents if "origin" in e and not UNSEEN.match(e["classname"])])
    r = L.PLAY + 150                                                         # clip walls of terrain.py
    lo = np.minimum(at.min(0), (-r, -r, min(L.Z.values()) + dz))
    hi = np.maximum(at.max(0), (r, r, L.FLY_TOP + dz + 64))
    new = np.array([np.maximum(np.floor(lo / cell), old[0]), np.minimum(np.ceil(hi / cell), old[1])]).astype(int)
    new[1, 2] = min(new[1, 2] + 1, old[1, 2])                                # see above
    grid = np.frombuffer(lumps[GRID], "u1").reshape(size[2], size[1], size[0], 8)
    a, b = new[0] - old[0], new[1] - old[0] + 1
    grid = grid[a[2]:b[2], a[1]:b[1], a[0]:b[0]]
    lumps[GRID] = grid.tobytes()
    lumps[MODELS] = (new * cell).astype("<f4").tobytes() + lumps[MODELS][24:]
    head, body, pos = raw[:8], b"", 8 + 8 * 17
    table = b""
    for q in lumps:
        table += struct.pack("<ii", pos + len(body), len(q))
        body += q + b"\0" * (-len(q) % 4)
    open(path, "wb").write(head + table + body)
    print(f"light grid: {size} -> {new[1] - new[0] + 1} points, {size.prod() * 8 / 1e6:.2f} -> {len(lumps[GRID]) / 1e6:.2f} MB, from {new[0] * cell} to {new[1] * cell}")


if __name__ == "__main__":
    cut(sys.argv[1])
