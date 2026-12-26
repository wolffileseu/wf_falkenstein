"""Film camera flights for the trailer picture by picture. Usage: shoot.py [take ...]   -> build/promo/takes/<take>/00000.jpg

The game gets a fixed time step, so every picture is exactly 8 ms of game time later than the one before, however long it takes to draw.
Several of them ("sub" in takes.json, default 4) make one frame of the film with the shutter open."""
import json
import re
import sys
import time
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from common import *

W, H = 2560, 1440
LEAD = 24                                  # pictures the server needs before the camera follows, thrown away
# Two frames of 4 ms per picture ("wait" counts twice per frame). Server and snapshots at 125 per second match that, otherwise the camera jerks.
TAKES = json.loads((ROOT / "promo" / "takes.json").read_text())


def blend(folder, sub):
    """Average every sub pictures in linear light: motion blur of a real camera."""
    from concurrent.futures import ThreadPoolExecutor
    from PIL import Image
    f = sorted(folder.glob("[0-9]*.jpg"))

    def one(i):
        a = sum((np.asarray(Image.open(q).convert("RGB"), np.float32) / 255) ** 2.2 for q in f[i:i + sub]) / len(f[i:i + sub])
        Image.fromarray((a ** (1 / 2.2) * 255 + .5).astype(np.uint8)).save(folder / f"m{i // sub:04d}.jpg", quality=97, subsampling=0)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, range(0, len(f), sub)))
    for q in f:
        q.unlink()


def path(keys, n):
    """Smooth way through the key positions [x, y, z, pitch, yaw], starting and ending softly."""
    k = np.array(keys, float)
    k[:, 4] = np.degrees(np.unwrap(np.radians(k[:, 4])))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(k[:, :3], axis=0), axis=1) + 1)]
    u = np.linspace(0, 1, n)
    u = .6 * u + .4 * u * u * (3 - 2 * u)
    return CubicSpline(s / s[-1], k, bc_type="natural")(u) if len(k) > 2 else k[0] + (k[1] - k[0]) * u[:, None]


def bomb():
    """Arm dynamite at the main gate; the filming starts shortly before it goes off."""
    sec = lambda q: f"wait {round(q * 250)}"               # the engine counts "wait" twice per frame of 8 ms
    p = "-40 -1225 66"
    out = ["g_engineerChargeTime 1500", "map_restart 0", "wait 700", "fixedtime 8", sec(14), "god", "exec promo.cfg"]
    out += [f"setviewpos {p} 50 90 0 1", sec(.5), "weaponbank 6", sec(1.2), "+attack", sec(.4), "-attack", sec(2), "weaponbank 5", sec(1.2), "+attack"]
    out += [f"setviewpos {p} 45 75 0 1", sec(3), f"setviewpos {p} 45 60 0 1", sec(3), "-attack", "setviewpos -40 -2000 60 0 90 0 1", sec(FUSE)]
    return out


FUSE = 27.7
PRE = {"bomb": bomb}


def shoot(name, port=27995):
    t = TAKES[name]
    sub = t.get("sub", 4)
    n = round(t["seconds"] * 60) * sub
    home_ = home(f"promo_{name}")
    d = home_ / "legacy"
    d.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(d / "screenshots", ignore_errors=True)
    shutil.copy2(ROOT / "promo" / "promo.cfg", d)
    script = d / "maps" / f"{MAPNAME}.script"
    script.unlink(missing_ok=True)
    if "bolts" in t:                                       # lightning again and again, only where the camera looks
        script.parent.mkdir(exist_ok=True)
        text = (ROOT / "src" / "maps" / script.name).read_text()
        for i in range(1, 7):
            text = re.sub(rf"accum 0 trigger_if_equal {i - 1} storm strike{i}\b", f"accum 0 trigger_if_equal {i - 1} storm strike{t['bolts'][i % len(t['bolts'])]}", text)
        text = re.sub(r"(togglespeaker thunder_\w+)", "wait 50", text.replace("wait random 14000 38000", "wait random 500 900"))
        script.write_text(re.sub(r"\bwait (250|400|1500|1900|2600|3200)\n(\t*wait 50\n)", r"wait 100\n\2", text), newline="\n")
    p = path(t["keys"], n)
    p = np.concatenate([p, np.repeat(p[-1:], LEAD, 0)])
    view = lambda v: "setviewpos " + " ".join(f"{q:.2f}" for q in v) + " 0 1"
    lines = ["exec promo.cfg", "wait 200", "team b 2 8", "wait 700", "god", "exec promo.cfg", f"cg_fov {t.get('fov', 90)}"]
    lines += PRE[t["pre"]]() if "pre" in t else []
    lines += ([] if "pre" in t else ["noclip"]) + [view(p[0]), "wait 60", "fixedtime 4", "wait 200"]      # a walking camera would touch the ground and bounce
    if "pre" in t:
        lines[-3:] = [view(p[0]), "fixedtime 4", "wait 8"]
    for i, v in enumerate(p):
        lines += [view(v), "wait 4", f"screenshotJPEG {i:05d}"]
    blocks = [lines[i:i + 1500] for i in range(0, len(lines), 1500)]
    for i, b in enumerate(blocks):
        (d / f"take{i}.cfg").write_text("\n".join(b + (["fixedtime 0", "wait 5", "quit"] if i == len(blocks) - 1 else [f"exec take{i + 1}.cfg"])) + "\n")
    o = {"r_fullscreen": 0, "r_mode": -1, "r_customwidth": W, "r_customheight": H, "r_ext_multisample": 8, "r_ext_texture_filter_anisotropic": 16, "r_picmip": 0, "r_subdivisions": 1,
         "r_screenshotJpegQuality": 96, "r_swapInterval": 0, "s_initsound": 0, "com_maxfps": 250, "sv_fps": 125, "snaps": 125, "rate": 99999, "sv_floodprotect": 0, "g_gametype": 2, "g_doWarmup": 0, "net_port": port}
    begin = time.time()
    rc, _ = run_client([ETDIR / "etl.exe", *engine_args(home_), *[x for k, v in o.items() for x in ("+set", k, str(v))], "+devmap", MAPNAME, "+exec", "take0.cfg"], home_, f"promo_{name}.log", timeout=900)
    out = BUILD / "promo" / "takes" / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    f = sorted((d / "screenshots").glob("[0-9]*.jpg"))[LEAD:]
    for q in f:
        shutil.move(str(q), out / q.name)
    blend(out, sub)
    print(f"{name}: {len(f)} of {n} pictures, exit {rc}, {time.time() - begin:.0f} s", flush=True)
    return len(f) == n


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    stage_assets()
    with ThreadPoolExecutor(2) as ex:                                          # two games side by side
        ok = list(ex.map(shoot, sys.argv[1:] or TAKES, range(27960, 27999)))
    sys.exit(0 if all(ok) else 1)
