"""Photograph every fixed camera with nothing but the packed pk3 and look for the orange frame of a missing picture.
Usage: orangecheck.py file.pk3 [only this camera]"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image

from common import *

pk3 = Path(sys.argv[1])
cams = [c for c in json.load(open(ROOT / "tools/cameras.json"))[MAPNAME] if len(sys.argv) < 3 or c["name"] == sys.argv[2]]


def shoot(job):
    i, part = job
    H = BUILD / "home" / f"orange_{i}"
    for d in ("etmain", "legacy/screenshots"):
        (H / d).mkdir(parents=True, exist_ok=True)
    for f in [*(H / "etmain").glob("*.pk3"), *(H / "legacy/screenshots").glob("o_*.jpg")]:
        f.unlink()
    shutil.copy2(pk3, H / "etmain" / pk3.name)
    for f in ("etmain/etkey", "legacy/cgame_mp_x86.dll"):
        if (BUILD / "home/cmp_g_base" / f).exists():
            shutil.copy2(BUILD / "home/cmp_g_base" / f, H / f)
    cfg = ["wait 200", "team s", "wait 60", "cg_draw2D 0", "cg_drawGun 0"]
    for c in part:
        x, y, z, pitch, yaw = c["view"]
        cfg += [f"setviewpos {x} {y} {z} {pitch} {yaw} 0 1", "wait 30", f"screenshotJPEG o_{c['name']}", "wait 12"]
    (H / "legacy/c.cfg").write_text(lower_cfg("\n".join(cfg + ["wait 5", "quit"]) + "\n"))
    sets = (f"r_fullscreen=0 r_mode=-1 r_customwidth=960 r_customheight=540 s_initsound=0 com_maxfps=60 com_maxfpsUnfocused=60 "
            f"sv_cheats=1 g_gametype=2 net_port={28040 + i}").split()
    run_client([ETDIR / "etl.exe", *engine_args(H), *[q for a in sets for q in ("+set", *a.split("="))], "+devmap", MAPNAME, "+exec", "c.cfg"],
               H, f"orange_{i}.log", timeout=170)
    out = {}
    for c in part:
        f = H / "legacy/screenshots" / f"o_{c['name']}.jpg"
        if not f.exists():
            out[c["name"]] = None
            continue
        a = np.asarray(Image.open(f).convert("RGB"), int)
        orange = (a[..., 0] > 235) & (abs(a[..., 1] - 160) < 28) & (a[..., 2] < 40)
        # yellow paint is the same colour; the engine's picture is pure black inside its frame
        out[c["name"]] = int(orange.sum()) if ((a.max(2) < 6).sum() > orange.sum() * .3) else 0
    return out


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as ex:
        res = {k: v for r in ex.map(shoot, [(0, cams[::2]), (1, cams[1::2])][: min(2, len(cams))]) for k, v in r.items()}
    lost = [k for k, v in res.items() if v is None]
    bad = sorted(((v, k) for k, v in res.items() if v and v > 300), reverse=True)
    print(f"{pk3.name}: {len(res) - len(lost)} of {len(cams)} pictures, orange in {len(bad)}", bad[:12], "no picture:", lost[:8])
    sys.exit(bool(bad or lost))
