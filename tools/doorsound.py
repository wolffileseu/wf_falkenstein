"""Are the heavy doors heard: steel door, security door, vault? Loudness before and after opening. Usage: doorsound.py"""
import os
import re
import struct
import sys

import numpy as np

from common import *

sys.path.insert(0, str(ROOT / "generators"))
import layout as L
import building as B

G, V = B.GATE_A, B.VAULT
SPOTS = [("steel", (L.BX + L.WING_X - 44, L.BY + 1330, L.Z[0] + 60, 5, 0)), ("security", (L.BX + G[0] - 44, L.BY + (G[1] + G[3]) / 2, L.Z[-1] + 60, 5, 0)),
         ("vault", (L.BX + 1088, L.BY + V[1] - 60, L.Z[-1] + 60, 5, 90))]
os.environ["SDL_AUDIODRIVER"] = "dummy"
stage_assets()
H = home("sound_doors")
ARGS = [ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "640", "+set", "r_customheight", "480",
        "+set", "s_initsound", "1", "+set", "s_volume", "0.8", "+set", "s_musicvolume", "0", "+set", "com_maxfps", "60", "+set", "g_gametype", "2", "+set", "g_doWarmup", "0", "+set", "net_port", "27989"]
out = ["wait 200", "team r 2 8", "wait 900", "god", "record soundtest", "wait 30"]
for n, v in SPOTS:
    out += ["setviewpos " + " ".join(map(str, v)) + " 0 1", "wait 90", "viewpos", "wait 90", "+activate", "wait 10", "-activate", "wait 60", f"screenshotJPEG door_{n}", f"wait {900 if n == 'vault' else 420}"]
(H / "legacy" / "maps").mkdir(parents=True, exist_ok=True)
text = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
assert "wait random 14000 38000" in text                       # thunder would spoil the comparison
(H / "legacy" / "maps" / f"{MAPNAME}.script").write_text(text.replace("wait random 14000 38000", 'wait 33000\n\t\twm_announce "VAULT OPENS"\n\t\talertentity vault_door\n\t\twait 900000'), newline="\n")
(H / "legacy" / "wfsnd.cfg").write_text(lower_cfg("\n".join(out + ["stoprecord", "wait 10", "quit"]) + "\n"))
for d, g in (("videos", "*.avi"), ("demos", "soundtest*")):
    for p in (H / "legacy" / d).glob(g):
        p.unlink()
rc, log = run_client([*ARGS, "+devmap", MAPNAME, "+exec", "wfsnd.cfg"], H, "doors.log", timeout=110)
stamps = [int(q) for q in re.findall(r"(?m)^\s*(\d+) (?:Recording to|Stopped demo)", log)]      # ms
(H / "legacy" / "wfplay.cfg").write_text("cl_aviFrameRate 20\nset nextdemo quit\nwait 5\nvideo soundtest\n")
rc2, log2 = run_client([*ARGS, "+demo", "soundtest", "+exec", "wfplay.cfg"], H, "doors2.log", timeout=110)
log += log2
for l in log.splitlines():
    if any(w in l.lower() for w in ("speaker", "sound file", "ambience", "s_startsound", "sound init", "video")) and "playing demo" not in l.lower():
        print("  log:", l[:140])


def pcm(p):
    b, i, parts = p.read_bytes(), 0, []
    i = b.find(b"movi") + 4
    while i + 8 <= len(b) and b[i:i + 4] not in (b"idx1", b"JUNK"):
        n = struct.unpack("<I", b[i + 4:i + 8])[0]
        if b[i + 2:i + 4] == b"wb":
            parts.append(b[i + 8:i + 8 + n])
        i += 8 + n + (n & 1)
    return np.frombuffer(b"".join(parts), "<i2").astype(float)


f = sorted((H / "legacy" / "videos").glob("*.avi"))
a = pcm(f[0]) if f else np.zeros(0)
rate = 2 * 44100
print(f"recorded {len(a) / rate:.1f} s of {(stamps[-1] - stamps[0]) / 1000:.1f} s")
np.save(BUILD / "analysis" / "doors.npy", a)
ev = [int(q) for q in re.findall(r"(?m)^\s*(\d+) .*\(-?\d+ -?\d+ -?\d+\)", log)]
print("  viewpos at", ev, "stamps", stamps)
bad = 0
off = len(a) / rate * 1000 - stamps[-1]


def level(t0, t1):
    p = a[max(0, int((t0 + off) * rate / 1000)):max(0, int((t1 + off) * rate / 1000))]
    return 20 * np.log10(max(np.sqrt((p ** 2).mean()), .3) / 32768) if len(p) else -999


for (n, _), t in zip(SPOTS, ev):
    if n == "vault":                                       # nobody opens it by hand
        m = re.search(r"(?m)^\s*(\d+) .*VAULT OPENS", log)
        t = int(m[1]) - 1300 if m else t
    before, after = level(t + 100, t + 550), level(t + 1450, t + (4000 if n == "vault" else 2700))
    good = after > before + 6 and after > -40
    bad += not good
    print(f"  {'ok   ' if good else 'WRONG'} {n:10} before {before:6.1f} dB, after {after:6.1f} dB")
print("doorsound", "FAILED" if bad or len(ev) != len(SPOTS) else "PASSED", "| exit", rc, rc2)
sys.exit(1 if bad else 0)
