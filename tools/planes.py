"""By Pinn (github.com/pinickitty/wf_falkenstein). Takes the planes out of the finished BSP that nothing uses any more.
q3map2 writes every plane it has ever made, also those of faces and portals that are gone; here nearly every second one. The
game keeps each plane three times (once for collision, twice for drawing), 20 bytes each. Nodes and brush sides keep exactly
the plane they had, only its number changes; so collision, visibility and picture stay the same.
Usage: planes.py file.bsp"""
import struct
import sys

import numpy as np

PLANES, NODES, SIDES = 2, 3, 9


def trim(path):
    raw = open(path, "rb").read()
    lumps = [raw[o:o + n] for o, n in (struct.unpack_from("<ii", raw, 8 + 8 * i) for i in range(17))]
    planes = np.frombuffer(lumps[PLANES], "<f4").reshape(-1, 4)
    nodes, sides = np.frombuffer(lumps[NODES], "<i4").reshape(-1, 9).copy(), np.frombuffer(lumps[SIDES], "<i4").reshape(-1, 2).copy()
    on_nodes, on_sides = planes[nodes[:, 0]], planes[sides[:, 0]]
    used, new = np.unique(np.concatenate([nodes[:, 0], sides[:, 0]]), return_inverse=True)
    nodes[:, 0], sides[:, 0] = new[:len(nodes)], new[len(nodes):]
    left = planes[used]
    if not (np.array_equal(left[nodes[:, 0]], on_nodes) and np.array_equal(left[sides[:, 0]], on_sides)):
        raise SystemExit("planes: numbers are wrong, nothing written")
    lumps[PLANES], lumps[NODES], lumps[SIDES] = left.tobytes(), nodes.tobytes(), sides.tobytes()
    table, body, at = b"", b"", 8 + 8 * 17
    for q in lumps:
        table += struct.pack("<ii", at + len(body), len(q))
        body += q + b"\0" * (-len(q) % 4)
    open(path, "wb").write(raw[:8] + table + body)
    print(f"planes: {len(planes)} -> {len(left)}, {(len(planes) - len(left)) * 60 / 1e6:.2f} MB less in the memory of the game")


if __name__ == "__main__":
    trim(sys.argv[1])
