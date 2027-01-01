"""Pictures instead of models.

Trees where no player can get: two crossed pictures of the real tree, 4 triangles instead of 40 to 240.

The pictures are drawn here from the models themselves. They do not turn with the eye (autosprite): W:ET 2.60b would have to move
the corners of every one of them in every frame. The barbed wire on the fence turns into two crossed
pictures as well, from 10 times its radius on. Run this file again after a tree or the wire has changed: writes tree_cards.tga, nato_card.tga."""
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
REL = "models/mapobjects/wf_falkenstein/"
DIR = ROOT / "src" / REL
W, H, FINE = 256, 512, 3
# model -> columns of the picture for its two cards
SLOTS = {"tree_spruce_a": (0, 1), "tree_spruce_b": (2, 3), "tree_spruce_c": (4, 4), "tree_birch": (5, 6), "tree_dead": (7, 7)}


def read(name):
    """[(texture, corners, normals, uv, triangles)] of a model."""
    d, out = (DIR / f"{name}.md3").read_bytes(), []
    n, o = struct.unpack_from("<i", d, 84)[0], struct.unpack_from("<i", d, 100)[0]
    for _ in range(n):
        nv, nt, ot, os_, ost, ov, end = struct.unpack_from("<7i", d, o + 80)
        tex = d[o + os_:o + os_ + 64].split(b"\0")[0].decode().split("/")[-1].split(".")[0]
        raw = np.frombuffer(d, np.dtype([("p", "<3i2"), ("n", "u1", 2)]), nv, o + ov)
        lat, lng = raw["n"][:, 0] * 2 * math.pi / 255, raw["n"][:, 1] * 2 * math.pi / 255
        nrm = np.stack([np.cos(lng) * np.sin(lat), np.sin(lng) * np.sin(lat), np.cos(lat)], 1)
        out.append((tex, raw["p"] / 64.0, nrm, np.frombuffer(d, "<2f4", nv, o + ost).astype(float), np.frombuffer(d, "<3i4", nt, o + ot)))
        o += end
    return out


def frame(name):
    """Half width and height range of the picture."""
    p = np.concatenate([s[1] for s in read(name)])
    return float(np.abs(p[:, :2]).max()) * 1.02, -16.0, float(p[:, 2].max()) * 1.01


def draw(name, yaw):
    """The tree seen from the side."""
    r, lo, hi = frame(name)
    a = math.radians(yaw)
    return picture(name, np.array([-math.sin(a), math.cos(a), 0]), np.array([0, 0, 1.0]), np.array([math.cos(a), math.sin(a), 0]), r, lo, hi, W, H)


def picture(name, right, up, to, r, lo, hi, W, H, FINE=FINE):
    """The model without perspective; to: towards the eye, r: half width, lo and hi: lower and upper end."""
    w, h = W * FINE, H * FINE
    img, deep = np.zeros((h, w, 4)), np.full((h, w), -1e9)
    for tex, p, nrm, uv, tri in read(name):
        t = np.asarray(Image.open(DIR / f"{tex}.tga").convert("RGBA"), float)
        x, y, z = (p @ right + r) / (2 * r) * w, (hi - p @ up) / (hi - lo) * h, p @ to
        light = 0.62 + 0.38 * np.clip(nrm @ (to * 0.55 + [0, 0, 0.83]), 0, 1)
        for q in tri:
            X, Y = x[q], y[q]
            det = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
            x0, x1, y0, y1 = max(int(X.min()), 0), min(int(X.max()) + 2, w), max(int(Y.min()), 0), min(int(Y.max()) + 2, h)
            if abs(det) < 1e-6 or x0 >= x1 or y0 >= y1:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            b = ((gx - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (gy - Y[0])) / det
            c = ((X[1] - X[0]) * (gy - Y[0]) - (gx - X[0]) * (Y[1] - Y[0])) / det
            k = np.stack([1 - b - c, b, c], -1)
            u, v, d, s = k @ uv[q, 0], k @ uv[q, 1], k @ z[q], k @ light[q]
            c4 = t[(v * t.shape[0]).astype(int) % t.shape[0], (u * t.shape[1]).astype(int) % t.shape[1]]
            on = (k.min(-1) >= 0) & (c4[..., 3] >= 128) & (d > deep[y0:y1, x0:x1])
            deep[y0:y1, x0:x1][on] = d[on]
            img[y0:y1, x0:x1][on] = np.dstack([c4[..., :3] * s[..., None], np.full(s.shape, 255.0)])[on]
    a = img[..., 3].reshape(H, FINE, W, FINE).mean((1, 3))
    rgb = (img[..., :3] * (img[..., 3:] / 255)).reshape(H, FINE, W, FINE, 3).sum((1, 3)) / np.maximum(a[..., None] / 255 * FINE ** 2, 1e-6)
    return rgb, a


def main():
    from scipy.ndimage import distance_transform_edt
    out = np.zeros((H, W * 8, 4))
    for name, slots in SLOTS.items():
        for k, s in enumerate(slots[:1] if slots[0] == slots[1] else slots):
            rgb, a = draw(name, 90 * k)
            near = distance_transform_edt(a < 60, return_distances=False, return_indices=True)      # colour runs on below the clear parts, no dark seams
            out[:, s * W:(s + 1) * W] = np.dstack([rgb[tuple(near)], np.clip(a * 1.5, 0, 255)])        # thin twigs survive the smaller pictures
            out[:, [s * W, (s + 1) * W - 1], 3] = 0
    Image.fromarray(np.clip(out, 0, 255).astype("u1"), "RGBA").save(DIR / "tree_cards.tga", compression="tga_rle")
    # the coil lies along y: seen from the side and from above
    rows = []
    for up, to in (((0, 0, 1.0), (1.0, 0, 0)), ((-1.0, 0, 0), (0, 0, 1.0))):
        rgb, a = picture("nato_coil", np.array([0, 1.0, 0]), np.array(up), np.array(to), 64, -20, 20, 512, 128, 4)
        near = distance_transform_edt(a < 40, return_distances=False, return_indices=True)
        rows.append(np.dstack([rgb[tuple(near)], np.clip(a * 2.2, 0, 255)]))
    Image.fromarray(np.clip(np.vstack(rows), 0, 255).astype("u1"), "RGBA").save(DIR / "nato_card.tga", compression="tga_rle")


def models():
    """Writes <tree>_card.md3: two upright rectangles."""
    for name, slots in SLOTS.items():
        r, lo, hi = frame(name)
        xyz, st, tri = b"", b"", b""
        for k, s in enumerate(slots):
            a = math.radians(90 * k)
            rx, ry = -math.sin(a), math.cos(a)
            for i, (u, z) in enumerate(((-1, lo), (1, lo), (1, hi), (-1, hi))):
                n = np.array([u * rx * .6, u * ry * .6, .8])
                lat, lng = math.acos(n[2]), math.atan2(n[1], n[0])
                xyz += struct.pack("<3hBB", *(max(-32767, min(32767, round(q * 64))) for q in (u * r * rx, u * r * ry, z)), round(lat * 255 / 2 / math.pi) & 255, round(lng * 255 / 2 / math.pi) & 255)
                st += struct.pack("<2f", (s + (.004 if u < 0 else .996)) / 8, .998 if z == lo else .002)
            tri += struct.pack("<6i", *(4 * k + i for i in (0, 2, 1, 0, 3, 2)))
        (DIR / f"{name}_card.md3").write_bytes(file(f"{name}_card", "tree_cards", xyz, st, tri, (-r, -r, lo, r, r, hi)))


def file(name, shader, xyz, st, tri, box):
    """One surface of two rectangles."""
    sh = struct.pack("<64si", f"{REL}{shader}.tga".encode(), 0)
    o = [108, 108 + len(tri), 108 + len(tri) + 68, 108 + len(tri) + 68 + len(st)]
    body = struct.pack("<4s64s10i", b"IDP3", shader.encode(), 0, 1, 1, 8, 4, *o, o[3] + len(xyz)) + tri + sh + st + xyz
    fr = struct.pack("<10f16s", *box, 0, 0, 0, math.sqrt(sum(max(abs(box[k]), abs(box[k + 3])) ** 2 for k in range(3))), b"wf")
    return struct.pack("<4si64s9i", b"IDP3", 15, f"{REL}{name}.md3".encode(), 0, 1, 0, 1, 0, 108, 108 + len(fr), 108 + len(fr), 108 + len(fr) + len(body)) + fr + body


def coil(name):
    """The barbed wire as a file for the distance."""
    xyz, st, tri = b"", b"", b""
    for k in range(2):
        for i, (y, q) in enumerate(((-64, -20), (64, -20), (64, 20), (-64, 20))):
            p, n = ((0, y, q), (0, 0)) if k == 0 else ((-q, y, 0), (0, 0))                   # normal up: light from the lamps on both sides
            xyz += struct.pack("<3hBB", *(v * 64 for v in p), *n)
            st += struct.pack("<2f", 0.0 if y < 0 else 1.0, (k + (.99 if q < 0 else .01)) / 2)
        tri += struct.pack("<6i", *(4 * k + i for i in (0, 2, 1, 0, 3, 2)))
    return file(name, "nato_card_inst", xyz, st, tri, (-20, -64, -20, 20, 64, 20))


if __name__ == "__main__":
    main()
    models()
