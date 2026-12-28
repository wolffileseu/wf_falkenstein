"""Cameras for a complete inspection: standing places spread over every floor, three directions each.
Usage: auditcams.py  -> build/audit/cameras.json, names a_<area>_<n>_<direction>"""
import json

import numpy as np

from navcheck import PLACES, ROOT, XS, YS, NY, Nav, parse
import layout as L
import sewer

STEP = {"in": 300, "roof": 430, "out": 640}
AREAS = [("m2", -2), ("m1", -1), ("eg", 0), ("p1", 1), ("p2", 2), ("roof", 3)]


def spread(p, d):
    """Farthest point selection until every place has a camera within d."""
    out, far = [0], np.linalg.norm(p - p[0], axis=1)
    while far.max() > d:
        i = int(far.argmax())
        out.append(i)
        far = np.minimum(far, np.linalg.norm(p - p[i], axis=1))
    return p[out]


def main():
    nav = Nav(parse(ROOT / "src/maps/wf_falkenstein.map"))
    d = nav.dist(PLACES["-2 spawn"])
    P = np.array([(XS[c // NY], YS[c % NY], z) for (c, z), r in zip(nav.nodes, d) if np.isfinite(r)])
    inside = (P[:, 0] > L.BX) & (P[:, 0] < L.BX + 1408) & (P[:, 1] > L.BY) & (P[:, 1] < L.BY + 2048)
    cams = []
    for name, lvl in AREAS:
        q = P[inside & (np.abs(P[:, 2] - L.Z[lvl]) < 6)]
        for i, p in enumerate(spread(q, STEP.get(name, STEP["in"]))):
            for k in range(3):
                cams.append(dict(name=f"a_{name}_{i:02}_{k}", view=[int(p[0]), int(p[1]), int(p[2]) + 60, 10, (40 * i + 120 * k) % 360]))
    yard = ~inside & (P[:, 0] > L.C[0]) & (P[:, 0] < L.C[2]) & (P[:, 1] > L.C[1]) & (P[:, 1] < L.C[3]) & (P[:, 2] > -20) & (P[:, 2] < 60)
    for i, p in enumerate(spread(P[yard], STEP["out"])):
        for k in range(3):
            cams.append(dict(name=f"a_yard_{i:02}_{k}", view=[int(p[0]), int(p[1]), int(p[2]) + 60, 8, (40 * i + 120 * k) % 360]))
    out = ROOT / "build/audit"
    out.mkdir(exist_ok=True)
    (out / "cameras.json").write_text(json.dumps(cams))
    print(len(cams), "cameras", {a: sum(c["name"].startswith(f"a_{a}_") for c in cams) for a in [n for n, _ in AREAS] + ["yard"]})


if __name__ == "__main__":
    main()
