"""Sounds of the heavy doors (mono, 22050 Hz, 16 bit), mixed from CC0 recordings of opengameart.org, unpacked and converted in
build/downloads/doors/w: "Elevator_Door" by PagDev, "old elevator door" by sinny, "100 CC0 metal and wood SFX" by rubberduck,
"Door Open, Door Close Set" by qubodup. The engine builds the file names itself: sound/movers/doors/door<type>_<event>.wav.
Type 1 of the game has no files at all, such doors are silent."""
import wave

import numpy as np

from mapfmt import ROOT
from sound_wc import R, band, env

SRC, OUT = ROOT / "build" / "downloads" / "doors" / "w", ROOT / "src" / "sound" / "movers" / "doors"
VAULT, SECURITY, STEEL = 1081, 1082, 1083              # the key "type" of the doors


def rec(name, a=0., b=None, pitch=1.):
    """Part of a recording in seconds; a pitch below 1 is lower and longer."""
    with wave.open(str(SRC / f"{name}.wav")) as w:
        x = np.frombuffer(w.readframes(-1), "<i2").astype(float) / 32768
    x = x[int(a * R):None if b is None else int(b * R)]
    x = np.interp(np.arange(0, len(x) - 1, pitch), np.arange(len(x)), x)
    k = min(len(x) // 4, 200)
    x[-k:] *= np.linspace(1, 0, k)
    return x / np.abs(x).max()


def mix(length, *parts):
    """Parts are (start in seconds, level, samples)."""
    out = np.zeros(int(length * R))
    for at, g, x in parts:
        i = int(at * R)
        x = x[:len(out) - i]
        out[i:i + len(x)] += g * x
    return out


def room(x, wet, decay):
    """Short echo of a concrete room."""
    n = len(x)
    ir = band(int(.9 * R), 60, 3500, 11, 1.) * np.exp(-np.arange(int(.9 * R)) / R * decay)
    m = 2 * (n + len(ir))
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:n]
    return x / np.abs(x).max() + wet * y / np.abs(y).max()


def shape(x, *pts):
    return x * env(len(x), *pts)


def save(kind, event, x, peak):
    x = x / np.abs(x).max() * peak
    k = int(.03 * R)
    x[-k:] *= np.linspace(1, 0, k)
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / f"door{kind}_{event}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def main():
    for p in OUT.glob("door108?_*.wav"):
        p.unlink()
    thud = rec("metal_slam_01", pitch=.62)
    ring = rec("misc_06", pitch=.7)
    # vault: two bolts, then the leaf rolls 2.3 s; the end is a deep blow
    roll = rec("elevator_door", .9, 3.2, .92)
    low = band(int(2.6 * R), 30, 130, 3, 1.4)
    x = mix(2.7, (0, .55, rec("lock_open_01", 0, None, .7)), (.12, .7, rec("metal_close_01", pitch=.6)), (.34, .55, rec("metal_close_01", pitch=.55)),
            (.3, .85, shape(roll, (0, 0), (.35, .8), (1.7, 1), (2.05, .7), (2.4, 0))), (.3, .75, shape(low, (0, 0), (.3, 1), (1.8, 1), (2.15, 0))))
    save(VAULT, "open", room(x, .25, 6), .9); save(VAULT, "openq", room(x, .25, 6), .5)
    x = mix(1.6, (0, 1, thud), (.01, .5, ring), (0, .5, rec("old_elevator_door", 1.85, 2.9, .75)))
    save(VAULT, "endo", room(x, .4, 5), .95); save(VAULT, "endoq", room(x, .4, 5), .5)
    # security doors: click of the lock, short drive of .6 to .95 s, metal against metal
    run = rec("old_elevator_door", .4, 1.8, 1.25)
    drive = lambda p: mix(1.1, (0, .5, rec("metal_button_press2")), (.03, .9, shape(run, (0, 0), (.1, 1), (.65, .9), (.95, 0))),
                          (.03, .5, shape(rec("elevator_door", 1.4, 2.6, p), (0, 0), (.12, 1), (.6, .8), (.95, 0))))
    stop = mix(.9, (0, .8, rec("metal_slam_01", pitch=.8)), (0, .35, rec("metal_close_01", pitch=.8)))
    shut = mix(1., (0, 1, rec("metal_slam_01", pitch=.72)), (.05, .4, rec("lock_open_01", .4, None, .85)))
    for q, g in (("", .62), ("q", .28)):
        save(SECURITY, "open" + q, drive(1.1), g); save(SECURITY, "close" + q, drive(.98), g)
        save(SECURITY, "endo" + q, room(stop, .2, 9), g * .8); save(SECURITY, "endc" + q, room(shut, .25, 8), g * 1.1)
    save(SECURITY, "locked", mix(.7, (0, .8, rec("metal_button_press2")), (.12, .5, rec("metal_close_01", pitch=.9))), .5)
    # steel and fire doors: handle, heavy leaf in its hinges; the closer lets it fall into the lock
    creak = shape(rec("old_elevator_door", .3, 1.7, 1.1), (0, 0), (.2, 1), (.7, .6), (1.1, 0))
    swing = shape(band(int(1.1 * R), 40, 400, 8, 1.2), (0, 0), (.25, 1), (.9, 0), (1.1, 0))
    x = mix(1.2, (0, .9, rec("metal_open_01", pitch=.85)), (.12, .3, creak), (.1, .3, swing))
    y = mix(1.1, (0, .3, creak), (0, .35, swing))
    z = mix(1.1, (0, 1, rec("qubodup-DoorClose04", 0, .5, .85)), (.01, .6, rec("metal_slam_01", pitch=.85)), (.03, .4, rec("metal_close_01", pitch=.9)))
    for q, g in (("", .72), ("q", .32)):
        save(STEEL, "open" + q, x, g); save(STEEL, "close" + q, y, g * .6); save(STEEL, "endc" + q, room(z, .25, 8), g * 1.15)
    save(VAULT, "locked", mix(.9, (0, .7, rec("metal_button_press2", pitch=.8)), (.12, .6, rec("metal_close_01", pitch=.65))), .5)
    # the engine asks for eleven files per type and reports each one that is missing: silence for what never sounds
    for kind in (VAULT, SECURITY, STEEL):
        for event in ("open", "endo", "close", "endc", "loopo", "loopc", "locked", "openq", "endoq", "closeq", "endcq"):
            if not (OUT / f"door{kind}_{event}.wav").exists():
                save(kind, event, np.ones(int(.05 * R)), 0)


if __name__ == "__main__":
    main()
