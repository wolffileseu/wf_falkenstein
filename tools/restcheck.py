"""Does every model rest on something? Usage: restcheck.py [map file]

  floating   touches neither a brush nor another model
  above      stands over the floor with a gap (1 to 30 units below its lowest point)
  half       only a small part of its feet has something below it (over an edge)
  chairs     a chair at a desk or table that does not face it"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from navcheck import ROOT, bounds, parse  # noqa: I001 (puts generators/ on the path)
import layout as L

SKIP = ("tree_", "bush", "grass", "rock", "water_", "lamp_glow", "cable_", "village", "tester_smoke")
HANG = ("whiteboard", "fire_panel", "string_lights", "ac_", "smoke", "sign", "mirror", "dispenser", "dryer", "logo", "siren", "holder", "waste_bin_wall", "sticky", "co2_nozzle", "co2_warning",
        "wire", "nato", "urinal", "basin", "exit", "entry", "power_panel", "dish_beam", "dish_reflector", "plaque", "coil", "part_")


def md3(path, cache={}):
    """All triangles of the first frame, (n, 3, 3)."""
    if path not in cache:
        d = (ROOT / "src" / path).read_bytes()
        ns, _ = struct.unpack_from("<ii", d, 84)
        o, out = struct.unpack_from("<i", d, 100)[0], []
        for _ in range(ns):
            nf, nsh, nv, nt = struct.unpack_from("<4i", d, o + 72)
            ot, _, _, ov, oe = struct.unpack_from("<5i", d, o + 88)
            t = np.frombuffer(d, "<i4", nt * 3, o + ot).reshape(-1, 3)
            v = np.frombuffer(d, "<i2", nv * 4, o + ov).reshape(-1, 4)[:, :3] / 64.
            out.append(v[t])
            o += oe
        cache[path] = np.concatenate(out)
    return cache[path]


def main():
    ents = parse(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src/maps/wf_falkenstein.map")
    B = []
    for k, bs in ents:
        if k.get("classname", "").startswith("trigger") or k.get("classname") == "func_invisible_user":
            continue
        for b in bs:
            if b and not all(f[2].startswith("common/") and "caulk" not in f[2] for f in b):
                q = bounds(b)
                if q is not None:
                    B.append((np.array([f[0] for f in b]), np.array([f[1] for f in b]), *q))
    lo, hi = np.array([b[2] for b in B]), np.array([b[3] for b in B])
    M = []
    for k, _ in ents:
        if k.get("classname") not in ("misc_model", "misc_gamemodel", "team_CTF_redflag") or not k.get("model", "").startswith("models/mapobjects/wf_falkenstein/"):
            continue
        name = Path(k["model"]).stem.replace("_inst", "")
        if any(name.startswith(s) for s in SKIP) or not (ROOT / "src" / k["model"]).exists():
            continue
        ang = [float(q) for q in k["angles"].split()] if "angles" in k else [0, float(k.get("angle", 0)), 0]
        if ang[0] or ang[2]:
            continue
        a, s = np.radians(ang[1]), float(k.get("modelscale", 1))
        R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        t = md3(k["model"]) * s @ R.T + np.array([float(q) for q in k["origin"].split()])
        M.append((name, k, t, t.min((0, 1)), t.max((0, 1)), ang[1]))
    mlo, mhi = np.array([m[3] for m in M]), np.array([m[4] for m in M])

    def in_brush(p, near):
        return any(((B[i][0] @ p - B[i][1]) < .02).all() for i in near)

    def drop(p, i, near, others, depth=32):
        """Distance down to the next surface."""
        best = depth
        for j in near:                                          # brushes: walk the ray through the planes
            n, d = B[j][0], B[j][1]
            r, z = d - n[:, 0] * p[0] - n[:, 1] * p[1], n[:, 2]
            if (r[np.abs(z) < 1e-6] < 0).any():
                continue
            up, dn = z > 1e-6, z < -1e-6
            top = (r[up] / z[up]).min() if up.any() else 1e9
            bot = (r[dn] / z[dn]).max() if dn.any() else -1e9
            if top > bot and bot < p[2]:
                best = min(best, max(p[2] - top, 0))
        for j in others:
            t = M[j][2]
            a, b, c = t[:, 0], t[:, 1], t[:, 2]
            den = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
            ok = np.abs(den) > 1e-6
            a, b, c, den = a[ok], b[ok], c[ok], den[ok]
            u = ((p[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (p[1] - a[:, 1])) / den
            v = ((b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) - (p[0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / den
            hit = (u >= -.02) & (v >= -.02) & (u + v <= 1.02)
            if hit.any():
                g = p[2] - (a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2]))[hit]
                g = g[g > -1.5]
                if len(g):
                    best = min(best, max(g.min(), 0))
        return best

    found = defaultdict(list)
    say = lambda kind, m, t: found[kind].append(f"{m[0]:22} at {float(m[1]['origin'].split()[0]) - L.BX:6.0f} {float(m[1]['origin'].split()[1]) - L.BY:6.0f} {m[1]['origin'].split()[2]:>5}  {t}")
    for i, m in enumerate(M):
        near = np.nonzero(((lo < m[4] + 33) & (hi > m[3] - 33)).all(1))[0]
        others = [j for j in np.nonzero(((mlo < m[4] + 2) & (mhi > m[3] - (2, 2, 33))).all(1))[0] if j != i]
        v = np.unique(m[2].reshape(-1, 3).round(1), axis=0)
        feet = v[v[:, 2] < m[3][2] + .6]
        feet = feet[np.linspace(0, len(feet) - 1, min(len(feet), 16)).astype(int)]
        g = np.array([drop(p, i, near, others) for p in feet])
        if g.min() <= 1:
            if (g <= 2).mean() < .4 and not any(m[0].startswith(h) or h in m[0] for h in HANG):
                say("half", m, f"{(g <= 2).mean():.0%} of the feet rest")
            continue
        ext = v[np.unique(np.concatenate([np.argsort(v[:, c])[s] for c in range(3) for s in (slice(0, 10), slice(-10, None))]))]
        touch = any(in_brush(p + q, near) for p in ext for q in np.concatenate([np.eye(3), -np.eye(3)]) * 1.5)
        hang = any(h in m[0] for h in HANG)
        if touch and hang:
            continue
        say("above" if g.min() < 30 else "floating", m, f"{g.min():.1f} over the next surface" + (", touches a wall" if touch else ""))
    tab = [m for m in M if m[0].startswith(("desk", "table_meeting", "workbench"))]
    for m in M:
        if m[0].startswith("chair"):
            c = (m[3] + m[4])[:2] / 2
            d = [np.linalg.norm(np.maximum(np.maximum(t[3][:2] - c, c - t[4][:2]), 0)) if abs(t[3][2] - m[3][2]) < 6 else 1e9 for t in tab]
            if not d or min(d) > 40:
                continue
            t = tab[int(np.argmin(d))]
            to = np.clip(c, t[3][:2], t[4][:2]) - c
            if np.linalg.norm(to) < 1:
                say("chairs", m, "stands inside the table")
                continue
            a = np.radians(m[5])
            off = np.degrees(np.arccos(np.clip(to @ (np.cos(a), np.sin(a)) / np.linalg.norm(to), -1, 1)))
            if off > 60:
                say("chairs", m, f"looks {off:.0f} degrees past {t[0]}")
    n = 0
    for kind in ("floating", "above", "half", "chairs"):
        print(f"{kind}: {len(found[kind]) or 'ok'}")
        print("".join(f"  {q}\n" for q in found[kind]), end="")
        n += len(found[kind])
    print(f"restcheck: {len(M)} models, {n} findings")


if __name__ == "__main__":
    main()
