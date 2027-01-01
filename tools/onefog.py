"""One fog number for all surfaces in fog. Runs after cells.py, before farcull.py. Usage: onefog.py in.bsp out.bsp

The valley is filled by several fog brushes. The engine draws surfaces in one call only if shader, lightmap and fog number are equal,
so every brush was one more call, and the fog pass doubles each. Without a visible side and with the same shader the brushes give the
same fog everywhere (RB_CalcFogTexCoords only reads the shader then), so all surfaces can name the same brush: same picture."""
import struct
import sys
from pathlib import Path

import numpy as np

FOGS, SURFACES = 12, 13


def unite(src, dst):
    raw = bytearray(Path(src).read_bytes())
    o, n = struct.unpack_from("<ii", raw, 8 + 8 * FOGS)
    fogs = {(bytes(raw[o + i:o + i + 64]).split(b"\0")[0], struct.unpack_from("<i", raw, o + i + 68)[0]) for i in range(0, n, 72)}
    if len(fogs) > 1 or any(side != -1 for _, side in fogs):
        raise SystemExit(f"onefog: the fog brushes differ or have a visible side, not united: {sorted(fogs)}")
    o, n = struct.unpack_from("<ii", raw, 8 + 8 * SURFACES)
    surf = np.frombuffer(raw, "<i4", n // 4, o).reshape(-1, 26)                # writes through to raw
    inside = surf[:, 1] >= 0
    before = len(np.unique(surf[inside, 1]))
    surf[inside, 1] = 0
    Path(dst).write_bytes(raw)
    print(f"onefog: {inside.sum()} surfaces in {before} fog brushes -> one")


if __name__ == "__main__":
    unite(sys.argv[1], sys.argv[2])
