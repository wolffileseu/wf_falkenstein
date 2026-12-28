"""Film a walk through the map: finds the way with the navcheck grid, drives a real client
along it frame by frame and encodes the pictures with Blender's ffmpeg.
Usage: video.py [--only regex] [--speed 330] [--jobs 4] -> build/video/wf_falkenstein.mp4"""
import argparse
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d
from scipy.sparse.csgraph import dijkstra

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1] / "generators"))
from common import *
import layout as L
import navcheck as N
from navcheck import b

ap = argparse.ArgumentParser()
ap.add_argument("--only", default=".")
ap.add_argument("--speed", type=float, default=330)
ap.add_argument("--jobs", type=int, default=4)
ap.add_argument("--kbit", type=int, default=2200)
ap.add_argument("--name", default="wf_falkenstein")
a = ap.parse_args()
FPS, EYE, W, H = 24, 60, 1280, 720
PT = lambda x, y, z=0: (x, y, z)
sw = L.SPAWN["SW"]
# title, speed factor, stops
ROUTE = [
    ("Spawn der Alliierten - Weg zum Haupttor", 2.2, [PT(sw[0], sw[1], None), PT(0, -1290, None)]),
    ("Fluchtweg des LKW - Tunnel nach Wolfsgrund", 2.6, [PT(0, -1330, None), PT(*L.SPAWN["SE"], None)]),
    ("Hof", 1.3, [PT(0, -1040), PT(560, -720), PT(1000, -100), PT(1050, 640), PT(900, 1180), PT(880, 1700), PT(420, 1700), PT(480, 1150), PT(480, 632)]),
    ("Erdgeschoss - Eingang, Schleuse, Treppenhaus", 1, [PT(480, 632), b(1200, 1050, 0), b(680, 1050, 0), b(450, 1050, 0), b(200, 1390, 0), b(420, 1660, 0), b(810, 1600, 0), b(1200, 1600, 0)]),
    ("Erdgeschoss Süd - Command Post", 1, [b(1200, 1050, 0), b(1200, 500, 0), b(800, 500, 0), b(420, 350, 0), b(250, 650, 0)]),
    ("1. Stock - Kontrollraum", 1, [b(1040, 1050, 1), b(1200, 1050, 1), b(930, 1640, 1), b(680, 1640, 1)]),
    ("1. Stock Süd - Kantine, Pausenraum", 1, [b(1200, 1050, 1), b(1100, 600, 1), b(1100, 200, 1), b(680, 200, 1), b(200, 1050, 1)]),
    ("2. Stock - Hall of Fame", 1, [b(300, 1860, 2), b(1200, 1600, 2), b(1200, 1050, 2), b(930, 1050, 2)]),
    ("Dach - Satellitenschüssel und Uplink", 1, [b(800, 1960, 2), b(800, 1900, 3), b(700, 1500, 3), b(704, 960, 3)]),
    ("Ebene -1 - Serverlabyrinth", 1.1, [b(300, 1184, 0), b(260, 1080, -1), b(260, 1700, -1), b(740, 1870, -1), b(580, 1330, -1), b(740, 1000, -1), b(140, 730, -1), b(500, 600, -1), b(640, 420, -1), b(240, 420, -1), b(500, 150, -1), b(712, 290, -1)]),
    ("Ebene -1 - Weg zum Bandtresor", 1.1, [b(640, 420, -1), b(1190, 700, -1), b(1190, 1200, -1), b(1088, 1545, -1)]),
    ("Bandtresor", 0.6, [b(1088, 1640, -1), b(1088, 1740, -1)]),
    ("NEU: Achsen-Spawn - Warmgang - direkt vor den Tresor", 0.8, [b(900, 650, -2), b(1200, 420, -2), b(1334, 700, -1), b(1334, 1530, -1), b(1088, 1540, -1)]),
    ("NEU: Technikraum mit CO2-Löschanlage und USV", 0.8, [b(440, 264, -2), b(250, 300, -2), b(150, 460, -2), b(248, 540, -2)]),
    ("NEU: Batterieraum der USV", 0.7, [b(248, 540, -2), b(248, 930, -2), b(108, 930, -2), b(108, 620, -2)]),
    ("Ebene -2 - Gang, Technikraum, Tunnel", 1.1, [b(1050, 420, -2), b(800, 256, -2), b(250, 300, -2), b(128, 100, -2), PT(-620, -860)]),
]
# second film: only what changed. "fly" = free eye path (x, y, height above the terrain)
ROUTE += [
    ("a06: Hochsitz im Baum - Sniper-Platz", 0.75, ["fly", (1330, 2420, 60), (1500, 2610, 60), (1505, 2655, 70), (1510, 2655, 230), (1560, 2650, 236), (1572, 2628, 236), (1572, 2620, 236)]),
    ("a06: Pfad zum Drehkreuz - NATO-Zaun", 1, ["fly", (330, 2900, 60), (270, 2500, 60), (256, 2230, 60)]),
    ("a06: Industriefassade", 1.1, [PT(256, 1950), PT(900, 1840), PT(1000, 1180), PT(760, 632), b(1200, 1050, 0)]),
    ("a06: Wachraum und Flure im Erdgeschoss", 1, [b(1200, 1050, 0), b(1200, 1560, 0), b(960, 1600, 0), b(810, 1450, 0), b(610, 1600, 0), b(420, 1660, 0)]),
    ("a06: Wareneingang", 1, [b(1200, 1000, 0), b(1200, 300, 0)]),
    ("a06: Toiletten - Damen und Herren", 0.8, [b(1200, 1050, 1), b(380, 1170, 1), b(180, 1200, 1), b(200, 1340, 1), b(200, 1200, 1), b(360, 1180, 1), b(360, 1470, 1), b(180, 1480, 1), b(200, 1620, 1), b(216, 1744, 1), b(136, 1744, 1)]),
    ("a06: 2. Stock - Wachquartier", 1.1, [b(300, 1860, 2), b(700, 1660, 2), b(1240, 1560, 2), b(1240, 480, 2), b(700, 440, 2), b(200, 700, 2), b(200, 1100, 2)]),
    ("a06: Dach - Klimageräte und Solaranlage", 1, [b(800, 1900, 3), b(1090, 1500, 3), b(1100, 1000, 3), b(1090, 330, 3), b(800, 200, 3)]),
    ("a06: Serverräume - Deckenkassetten und Kabelwege", 1, [b(260, 1300, -1), b(260, 1700, -1), b(740, 1870, -1), b(744, 1000, -1)]),
    ("a06: Achsen-Spawn", 1, [b(1180, 700, -2), b(900, 740, -2), b(690, 400, -2), b(690, 262, -2)]),
    ("a06: Ersatzteillager", 0.75, [b(690, 262, -2), b(715, 110, -2), b(1040, 120, -2)]),
    ("a06: USV und Batterieraum", 0.75, [b(460, 262, -2), b(280, 200, -2), b(248, 540, -2), b(248, 900, -2)]),
]
# third film: the second way in. The grate is cut open before the camera starts.
ROUTE += [
    ("NEU: Bach vor dem Westzaun", 1, ["fly", (-2150, 1650, 130), (-2090, 1250, 90), (-2040, 800, 70), (-2030, 420, 66), (-2090, 200, 66), (-2060, 90, 62)]),
    ("NEU: Einstieg in die Kanalisation", .75, [PT(-2060, 64, -130), PT(-1700, 64, -120), PT(-1532, 36, -120), PT(-1504, -112, -120), PT(-1620, -116, -120)]),
    ("NEU: Unter dem Hof bis zur Stromverteilung", .9, [PT(-1600, -116, -120), PT(-1500, -150, -120), PT(-1476, -236, -120), PT(-1300, -264, -120), b(500, 150, -1), b(712, 290, -1)]),
    ("NEU: Hier fließt der Bach weiter nach Wolfsgrund", .9, ["fly", (-2120, -250, 90), (-2070, -600, 76), (-2030, -950, 66), (-2020, -1190, 62)]),
]
ROUTE = [r for r in ROUTE if re.search(a.only, r[0])]

ents = N.parse(ROOT / "src/maps/wf_falkenstein.map")
nav = N.Nav(ents)
from terrain import Terrain  # noqa: E402
valley = Terrain()


def road_way(p, q):
    """Way along the roads of the valley, which the navigation grid does not cover."""
    from scipy.sparse import coo_matrix
    pr = valley.tree.query_pairs(110, output_type="ndarray")
    w = np.linalg.norm(valley.pts[pr[:, 0]] - valley.pts[pr[:, 1]], axis=1)
    g = coo_matrix((w ** 1.3, (pr[:, 0], pr[:, 1])), shape=(len(valley.pts),) * 2).tocsr()
    i, j = valley.tree.query(p[:2])[1], valley.tree.query(q[:2])[1]
    d, prev = dijkstra(g, directed=False, indices=i, return_predecessors=True)
    if not np.isfinite(d[j]):
        sys.exit(f"no road from {p} to {q}")
    leg = [j]
    while leg[-1] != i:
        leg.append(prev[leg[-1]])
    xy = resample(np.c_[valley.pts[leg[::-1]], np.zeros(len(leg))], 32)[:, :2]
    return np.array([(x, y, valley.z_at(x, y)) for x, y in xy])


def way(stops):
    """Eye positions along the shortest way through the stops."""
    pts = []
    for p, q in zip(stops, stops[1:]):
        i, j = nav.find(p), nav.find(q)
        d, prev = dijkstra(nav.g, indices=i, return_predecessors=True)
        if not np.isfinite(d[j]):
            sys.exit(f"no way from {p} to {q}")
        leg = [j]
        while leg[-1] != i:
            leg.append(prev[leg[-1]])
        leg = leg[::-1]
        pts += [(N.XS[nav.nodes[k][0] // N.NY], N.YS[nav.nodes[k][0] % N.NY], nav.nodes[k][1]) for k in leg[1 if pts else 0:]]
    return np.array(pts, float)


def resample(p, step):
    s = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-3))]
    u = np.arange(0, s[-1], step)
    return np.stack([np.interp(u, s, p[:, k]) for k in range(3)], 1)


doors = []
for k, brs in ents:
    if k["classname"] in ("func_door", "func_door_rotating"):
        for br in brs[:1]:
            hi = [max((d for n, d, _ in br if n[q] > .99), default=0) for q in range(3)]
            lo = [-max((d for n, d, _ in br if n[q] < -.99), default=0) for q in range(3)]
            doors.append((np.array(lo), np.array(hi), k["classname"]))


def frames(title, factor, stops):
    if stops[0] == "fly":
        base = np.array([(x, y, valley.z_at(x, y) - EYE + h) for x, y, h in stops[1:]])
        k = stops[1:].index(max(stops[1:], key=lambda q: q[2]))
        if stops[k + 1][2] > 200:                          # the platform is level, the ground below is not
            top = max(base[i, 2] for i in range(len(base)) if stops[i + 1][2] > 200)
            for i in range(len(base)):
                if stops[i + 1][2] > 200:
                    base[i, 2] = top
        p = resample(base, 8)
    else:
        p = None
    p = p if p is not None else resample(road_way(*stops) if stops[0][2] is None else way(stops), 8)
    q = np.stack([gaussian_filter1d(p[:, k], 5 if k < 2 else 4, mode="nearest") for k in range(3)], 1)
    n = len(q)
    ahead = np.minimum(np.arange(n) + 16, n - 1)
    d = q[ahead] - q
    for i in range(n - 1, -1, -1):                     # the last steps and ladders keep the direction
        if np.hypot(*d[i, :2]) < 40 and i + 1 < n:
            d[i] = d[i + 1]
        elif np.hypot(*d[i, :2]) < 40:
            d[i] = q[-1] - q[max(0, n - 20)]
    yaw = gaussian_filter1d(np.unwrap(np.arctan2(d[:, 1], d[:, 0])), 7, mode="nearest")
    pitch = gaussian_filter1d(-np.arctan2(d[:, 2], np.maximum(np.hypot(d[:, 0], d[:, 1]), 60)) * 0.6, 7, mode="nearest")
    out, u, held = [], 0.0, set()
    while u < n - 1:
        i = int(u); f = u - i
        P = q[i] * (1 - f) + q[i + 1] * f
        v = (*P, np.degrees(pitch[i] * (1 - f) + pitch[i + 1] * f), np.degrees(yaw[i] * (1 - f) + yaw[i + 1] * f))
        act = False
        near = q[min(i + 9, n - 1)]
        for k, (lo, hi, cn) in enumerate(doors):
            if k not in held and (near[:2] > lo[:2] - 20).all() and (near[:2] < hi[:2] + 20).all() and lo[2] - 20 < near[2] < hi[2]:
                held.add(k)
                for h, (l2, h2, _) in enumerate(doors):    # the other leaf of the pair
                    if (l2 < hi + 12).all() and (h2 > lo - 12).all():
                        held.add(h)
                out.append((*v, title, cn == "func_door_rotating"))
                out += [(*v, title, False)] * 13
        out.append((*v, title, act))
        u += a.speed * factor / FPS / 8
    out += [out[-1][:6] + (False,)] * 8
    return out


segs = [frames(*r) for r in ROUTE]
total = sum(map(len, segs))
print(f"{len(segs)} parts, {total} frames, {total / FPS:.0f} s")
# contiguous parts for every client, about the same number of frames
jobs = [[] for _ in range(min(a.jobs, len(segs)))]
start = 0
for s in segs:
    k = min(len(jobs) - 1, int((start + len(s) / 2) / total * len(jobs)))
    jobs[k].append((start, s)); start += len(s)
OUT = BUILD / "video"
shutil.rmtree(OUT / "frames", ignore_errors=True)
(OUT / "frames").mkdir(parents=True)
stage_assets()


def film(job):
    idx, parts = job
    if not parts:
        return 0, 0
    home_ = home(f"video{idx}")
    d = home_ / "legacy"
    shutil.rmtree(d / "screenshots", ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    pre = ["wait 200", "team b 2 8", "wait 800", "god", "cg_draw2D 0", "cg_drawGun 0", "cg_drawCrosshair 0", "cg_fov 100", "r_gamma 1.15", "cg_atmosphericEffects 1"]
    lines = []
    if any("NEU: " in seg[0][5] and "Kanal" in seg[0][5] or "Unter dem Hof" in seg[0][5] for _, seg in parts):
        pre += ["setviewpos -1962 64 -72 8 0 0 1", "wait 30", "weaponbank 5", "wait 60", "+attack", "wait 1100", "-attack", "wait 60", "weaponbank 1"]
    for s0, seg in parts:
        c = lambda v: f"setviewpos {v[0]:.1f} {v[1]:.1f} {v[2] + EYE:.1f} {v[3]:.1f} {v[4]:.1f} 0 1"
        lines += [c(seg[0]), "wait 6"] * 6 + ["wait 40"]
        for i, v in enumerate(seg):
            lines += [c(v), "wait 3", f"screenshotJPEG f{s0 + i:05d}"] if not v[6] else [c(v), "+activate", "wait 4", "-activate", f"screenshotJPEG f{s0 + i:05d}"]
    step = 1500                                        # the command buffer holds 128 KB
    blocks = [lines[i:i + step] for i in range(0, len(lines), step)]
    for i, bl in enumerate(blocks):
        (d / f"wfv{i}.cfg").write_text(lower_cfg("\n".join((pre if i == 0 else []) + bl + ["quit" if i == len(blocks) - 1 else f"exec wfv{i + 1}.cfg"]) + "\n"))
    rc, _ = run_client([ETDIR / "etl.exe", *engine_args(home_), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", str(W), "+set", "r_customheight", str(H),
                        "+set", "s_initsound", "0", "+set", "com_maxfps", "60", "+set", "sv_fps", "40", "+set", "g_gametype", "2", "+set", "net_port", str(27980 + idx),
                        "+set", "g_doWarmup", "0", "+set", "g_warmup", "5", "+set", "r_picmip", "0", "+set", "r_lodbias", "-2",
                        "+devmap", MAPNAME, "+exec", "wfv0.cfg"], home_, f"video_client{idx}.log", timeout=560)
    f = list((d / "screenshots").glob("f*.jpg"))
    for p in f:
        shutil.move(str(p), OUT / "frames" / p.name)
    return len(f), rc


with ThreadPoolExecutor(len(jobs)) as ex:
    print("clients (frames, exit):", list(ex.map(film, enumerate(jobs))))

font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 26)
flat = [v for s in segs for v in s]


def label(i):
    p = OUT / "frames" / f"f{i:05d}.jpg"
    if not p.exists():                                 # repeat the picture before
        return i
    im = Image.open(p).convert("RGB")
    dr = ImageDraw.Draw(im, "RGBA")
    w = dr.textlength(flat[i][5], font=font)
    dr.rectangle((20, H - 62, 48 + w, H - 20), fill=(0, 0, 0, 150))
    dr.text((34, H - 56), flat[i][5], font=font, fill=(255, 255, 255, 255))
    im.save(p, quality=93)


with ThreadPoolExecutor(6) as ex:
    missing = [i for i in ex.map(label, range(total)) if i is not None]
for i in missing:
    q = next((OUT / "frames" / f"f{k:05d}.jpg" for k in range(i - 1, -1, -1) if (OUT / "frames" / f"f{k:05d}.jpg").exists()), None)
    if q:
        shutil.copy2(q, OUT / "frames" / f"f{i:05d}.jpg")
print(len(missing), "frames missing")
(OUT / "encode.py").write_text(f'''import bpy, os
s = bpy.context.scene
d = {str(OUT / "frames")!r}
fs = sorted(os.listdir(d))
s.sequence_editor_create()
st = s.sequence_editor.sequences.new_image("v", os.path.join(d, fs[0]), 1, 1)
for f in fs[1:]:
    st.elements.append(f)
r = s.render
r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = {W}, {H}, 100, {FPS}
s.view_settings.view_transform = "Standard"
s.frame_start, s.frame_end = 1, len(fs)
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor = "MPEG4", "H264", "NONE"
r.ffmpeg.video_bitrate, r.ffmpeg.maxrate, r.ffmpeg.gopsize = {a.kbit}, {a.kbit * 2}, 48
r.filepath = {str(OUT / (a.name + ".mp4"))!r}
bpy.ops.render.render(animation=True)
''')
rc, _ = run_logged([TOOLS / "blender" / "blender.exe", "-b", "-P", OUT / "encode.py"], "video_encode.log", timeout=500, cwd=ROOT)
f = OUT / (a.name + ".mp4")
print("encode rc", rc, f"{f.stat().st_size / 1e6:.1f} MB" if f.exists() else "NO FILE")
