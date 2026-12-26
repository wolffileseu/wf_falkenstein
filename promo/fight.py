"""Film moments of the recorded bot match (battle.py) picture by picture. Usage: fight.py [--look] [--third] [take ...]   -> build/promo/takes/<take>/m0000.jpg

"at" and "seconds" in fights.json are seconds of the recording. Optional: "third" camera behind the player, "cam" key positions of a free camera
[x, y, z, pitch, yaw], "fov", "slow" 2 = half speed. --look only makes a contact sheet with a picture every 0.4 s."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shoot import *

ALL = json.loads((ROOT / "promo" / "fights.json").read_text())
DEMO = BUILD / "promo" / "battle.dm_84"
SUB = 4                                               # pictures per frame of the film
POS = lambda v: "freecamsetpos " + " ".join(f"{q:.2f}" for q in v) + " 0"
SKIP = 100                                            # ms per frame while passing over the parts in between


def run(name, lines, w, h, port, limit):
    H = home(f"promo_{name}")
    d = H / "legacy"
    (d / "demos").mkdir(parents=True, exist_ok=True)
    shutil.copy2(DEMO, d / "demos" / "battle.dm_84")
    shutil.rmtree(d / "screenshots", ignore_errors=True)
    shutil.copy2(ROOT / "promo" / "promo.cfg", d)
    blocks = [lines[i:i + 1200] for i in range(0, len(lines), 1200)]
    for i, b in enumerate(blocks):
        (d / f"take{i}.cfg").write_text("\n".join(b + (["quit"] if i == len(blocks) - 1 else [f"exec take{i + 1}.cfg"])) + "\n")
    o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": w, "r_customheight": h, "r_ext_multisample": 8, "r_ext_texture_filter_anisotropic": 16, "r_picmip": 0, "r_subdivisions": 1,
         "r_screenshotJpegQuality": 96, "r_swapInterval": 0, "s_initsound": 0, "com_maxfps": 1000, "net_port": port}
    rc, _ = run_logged([ETDIR / "etl.exe", *engine_args(H), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+demo", "battle", "+exec", "take0.cfg"], f"promo_{name}.log", timeout=limit, cwd=ETDIR)
    return rc, sorted((d / "screenshots").glob("*.jpg"))


def start(third):
    return ["exec promo.cfg", "cg_drawSpectatorNames 0", "demo_infoWindow 0", "cg_drawGun 1", f"cg_thirdPerson {int(third)}", "cg_thirdPersonRange 110", "cg_thirdPersonAngle 8"]


def jump(now, to):
    """Pass over (to - now) ms; the engine counts "wait" twice per frame."""
    n, r = divmod(to - now, SKIP)
    return [f"fixedtime {SKIP}", f"wait {2 * n}"] + ([f"fixedtime {r}", "wait 2"] if r else [])


def look(names, third):
    L, now, step = start(third), 0, 400
    for k in sorted(names, key=lambda q: ALL[q]["at"] + ("cam" in ALL[q]) * .001):
        t = ALL[k]
        if t["at"] * 1000 < now:
            sys.exit(f"{k} overlaps with the take before it, look at it on its own")
        a = round(t["at"] * 1000)
        n = round(t["seconds"] * 1000 / step)
        cam = path(t["cam"], n) if "cam" in t else None
        L += jump(now, a - 40) + [f"cg_fov {t.get('fov', 90)}"] + (["cg_drawGun 0", "freecam", POS(cam[0])] if cam is not None else []) + ["fixedtime 40", "wait 2"]
        for i in range(n):
            L += ([POS(cam[i])] if cam is not None else []) + [f"wait 2\nscreenshotJPEG {k}_{i:02d}", f"wait {2 * step // 40 - 2}"]
        L += ["freecam", "cg_drawGun 1"] if cam is not None else []
        now = a + n * step
    from PIL import Image, ImageDraw
    rc, f = run(f"look_{names[0]}", L, 640, 360, 27981 + third, 170)
    by = {p.stem: p for p in f}
    cols = max(round(ALL[k]["seconds"] * 1000 / step) for k in names)
    s = Image.new("RGB", (cols * 200, len(names) * 113))
    for r, k in enumerate(names):
        for i in range(cols):
            if f"{k}_{i:02d}" in by:
                q = Image.open(by[f"{k}_{i:02d}"]).convert("RGB").resize((200, 112))
                ImageDraw.Draw(q).text((3, 2), f"{k} {i * step / 1000:.1f}", fill="yellow")
                s.paste(q, (i * 200, r * 113))
    out = BUILD / "promo" / f"look_{names[0]}.jpg"
    s.save(out, quality=88)
    print("exit", rc, len(f), "pictures", out.name)


def film(name, port):
    t = ALL[name]
    begin = time.time()
    slow = t.get("slow", 1)
    n = round(t["seconds"] * 60 * slow) * SUB
    ms = 4 // slow
    L = start(t.get("third", False)) + [f"cg_fov {t.get('fov', 90)}"] + jump(0, round(t["at"] * 1000) - 40)
    cam = path(t["cam"], n) if "cam" in t else None
    L += (["cg_drawGun 0", "freecam", POS(cam[0])] if cam is not None else []) + [f"fixedtime {ms}", "wait 20"]
    for i in range(n):
        L += ([POS(cam[i])] if cam is not None else []) + [f"screenshotJPEG {i:05d}", "wait 2"]
    rc, f = run(name, L, W, H, port, 1500)
    out = BUILD / "promo" / "takes" / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for q in f:
        shutil.move(str(q), out / q.name)
    blend(out, SUB)
    print(f"{name}: {len(f)} of {n} pictures, exit {rc}, {time.time() - begin:.0f} s", flush=True)
    return len(f) == n


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    names = [a for a in sys.argv[1:] if a[0] != "-"] or list(ALL)
    stage_assets()
    if "--look" in sys.argv:
        look(names, "--third" in sys.argv)
    else:
        with ThreadPoolExecutor(2) as ex:
            sys.exit(0 if all(list(ex.map(film, names, range(27960, 27999)))) else 1)
