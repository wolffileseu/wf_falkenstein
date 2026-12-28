"""Records what the client plays (dummy audio device) next to machines and away from them.

Prints the loudness per spot: near a machine it must be heard, at the quiet spots nearly not. Usage: soundtest.py

"soundtest.py switch" checks what the script turns on and off: engine of the truck and radio of the command post, and one clap of thunder."""
import os
import re
import struct

import numpy as np

from common import *

# name, viewpos, True = a machine must be heard here
SPOTS = [("rack aisle", (-1040, 1100, -54, 0, 180), True), ("crac", (-980, 1460, -54, 0, 90), True), ("ups", (-950, -300, -270, 0, 270), True),
         ("office ac", (60, 748, 378, 0, 0), True), ("vending", (30, 395, 378, 0, 0), True), ("roof ac", (-124, 980, 810, 0, 90), True),
         ("power panel", (-568, -130, -54, 0, 90), True),
         ("entrance hall", (0, 632, 162, 0, 0), False), ("rain in the yard", (700, 600, 66, 0, 0), True), ("rain in the wood", (-1900, -2600, 300, 0, 0), True), ("rain on the roof", (-700, 700, 810, 0, 0), True), ("ground floor above racks", (-450, 480, 162, 0, 0), False),
        
         ("yard at the building", (300, 900, 66, 0, 0), True), ("command post, not built", (-1100, 300, 162, 0, 0), False),
         ("washroom corridor", (-1150, 900, 378, 0, 0), False)]
os.environ["SDL_AUDIODRIVER"] = "dummy"
stage_assets()
SWITCH = "switch" in sys.argv
H = home("sound_switch" if SWITCH else "sound")
if not SWITCH:
    # no lightning during the measurement: its thunder rolls through the quiet spots by chance
    text = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
    assert "wait random 14000 38000" in text
    (H / "legacy" / "maps").mkdir(parents=True, exist_ok=True)
    (H / "legacy" / "maps" / f"{MAPNAME}.script").write_text(text.replace("wait random 14000 38000", "wait 900000"), newline="\n")
if SWITCH:
    # the same map with a script that starts the engine and the radio by the clock
    sys.path.insert(0, str(ROOT / "generators"))
    import truck
    x0, y0 = truck.nodes()[0][0]
    text = (ROOT / "src" / "maps" / f"{MAPNAME}.script").read_text()
    assert "wait random 14000 38000" in text
    text = text.replace("wait random 14000 38000", "wait 900000")          # no other thunder in between
    head = re.search(r"(?m)^truck_smoke\n\{\n\tspawn\n\t\{\n(?:\t\t.*\n)+", text)
    steps = ["wait 12000", 'wm_announce "SND engine"', "trigger truck_engine start", "wait 6000", 'wm_announce "SND idle"', "trigger truck_engine stop",
             "wait 11000", 'wm_announce "SND radio"', "enablespeaker cp_allied_sound", "wait 4500", 'wm_announce "SND thunder"', "togglespeaker thunder_near_1"]
    text = text[:head.end()] + "".join(f"\t\t{q}\n" for q in steps) + text[head.end():]
    (H / "legacy" / "maps").mkdir(parents=True, exist_ok=True)
    (H / "legacy" / "maps" / f"{MAPNAME}.script").write_text(text, newline="\n")
ARGS = [ETDIR / "etl.exe", *engine_args(H), "+set", "r_fullscreen", "0", "+set", "r_mode", "-1", "+set", "r_customwidth", "320", "+set", "r_customheight", "240",
        "+set", "s_initsound", "1", "+set", "s_volume", "0.8", "+set", "s_musicvolume", "0", "+set", "com_maxfps", "60", "+set", "g_gametype", "2", "+set", "net_port", "27990"]
# the engine records video only from demos: first walk the spots in a demo, then play it back
out = ["wait 200", "record soundtest", "wait 30"]
for _, v, _ in [] if SWITCH else SPOTS:
    out += ["setviewpos " + " ".join(map(str, v)) + " 0 1", "wait 200"]
if SWITCH:
    out += [f"setviewpos {round(x0 + 220)} {round(y0 + 120)} 66 0 180 0 1", "wait 2250", "setviewpos -1100 300 162 0 180 0 1", "wait 10", "viewpos", "wait 1600"]
(H / "legacy").mkdir(parents=True, exist_ok=True)
(H / "legacy" / "wfsnd.cfg").write_text(lower_cfg("\n".join(out + ["stoprecord", "wait 10", "quit"]) + "\n"))
for d, g in (("videos", "*.avi"), ("demos", "soundtest*")):
    for p in (H / "legacy" / d).glob(g):
        p.unlink()
rc, log = run_client([*ARGS, "+devmap", MAPNAME, "+exec", "wfsnd.cfg"], H, "sound.log", timeout=100)
stamps = [int(q) for q in re.findall(r"(?m)^\s*(\d+) (?:Recording to|Stopped demo)", log)]      # ms
(H / "legacy" / "wfplay.cfg").write_text("cl_aviFrameRate 20\nset nextdemo quit\nwait 5\nvideo soundtest\n")
rc2, log2 = run_client([*ARGS, "+demo", "soundtest", "+exec", "wfplay.cfg"], H, "sound2.log", timeout=100)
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
np.save(BUILD / "analysis" / "sound.npy", a)
bad = len(set(re.findall(r"sound file '([^']+)' does not exist", log)))
if SWITCH:
    ms = {k: int(q) for q, k in re.findall(r"(?m)^\s*(\d+) .*SND (\w+)", log)}
    ms["post"] = int(re.findall(r"(?m)^\s*(\d+) .*\(-1100 300", log)[0])

    def level(t0, t1):
        off = len(a) / rate * 1000 - stamps[-1]           # demo and video stop together
        p = a[int((t0 + off) * rate / 1000):int((t1 + off) * rate / 1000)]
        return 20 * np.log10(max(np.sqrt((p ** 2).mean()), .3) / 32768) if len(p) else -999
    print("  events", ms)
    parked, drive, idle = level(ms["engine"] - 4000, ms["engine"] - 500), level(ms["engine"] + 2500, ms["idle"] - 300), level(ms["idle"] + 2000, ms["idle"] + 3800)
    before, radio = level(ms["post"] + 700, ms["radio"] - 300), level(ms["radio"] + 700, ms["thunder"] - 200)
    thunder = level(ms["thunder"] + 200, ms["thunder"] + 2200)
    for name, db, good in (("truck parked", parked, parked > -999), ("engine driving", drive, drive > parked + 6), ("engine idling", idle, idle > parked + 3),
                           ("command post not built", before, before > -999), ("command post radio", radio, radio > before + 3), ("thunder", thunder, thunder > radio + 3)):
        bad += not good
        print(f"  {'ok   ' if good else 'WRONG'} {name:26} {db:6.1f} dB")
end = len(a) / rate * 1000
for i, (name, _, near) in enumerate([] if SWITCH else SPOTS):
    # every spot lasts equally long; counted from the end, where demo and video stop together
    step = (stamps[-1] - stamps[0]) * 200 / (30 + 200 * len(SPOTS))
    t0, t1 = end - step * (len(SPOTS) - i) + .4 * step, end - step * (len(SPOTS) - i - 1) - .15 * step
    p = a[max(0, int(t0 * rate / 1000)):max(0, int(t1 * rate / 1000))]
    # quietest third of short windows: the loops never stop, a voice or a door does
    w = [np.sqrt((p[k:k + 4410] ** 2).mean()) for k in range(0, len(p) - 4410, 4410)]
    db = 20 * np.log10(max(np.percentile(w, 30), .3) / 32768) if w else -999
    good = db > (-52 if "rain" in name or "yard" in name else -48) if near else -999 < db < -42
    bad += not good
    print(f"  {'ok   ' if good else 'WRONG'} {name:26} {db:6.1f} dB")
print("soundtest", "FAILED" if bad else "PASSED", "| exit", rc, rc2)
sys.exit(bool(bad))
