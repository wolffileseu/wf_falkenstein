"""Sounds of the later easter eggs (mono, 22050 Hz, 16 bit). The cat is real: "Cat Purr & Meow" by Kerzoven, CC0,
https://opengameart.org/content/cat-purr-meow, unpacked in build/downloads/cat. The rest is synthesised."""
import wave

import numpy as np

from mapfmt import ROOT
from sound_vend import burst, coin, ring
from sound_wc import R, band, env, save

SRC = ROOT / "build" / "downloads" / "cat"


def recording(name):
    with wave.open(str(SRC / f"{name}.wav")) as w:
        assert w.getparams()[:3] == (1, 2, 2 * R)
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
    s = np.fft.rfft(x)                                              # half the rate, nothing above the new limit
    n = len(x) // 2
    return np.fft.irfft(s[:n // 2 + 1], n)


def chip(notes, step, duty=.25, g=.5):
    """Square wave melody of an old games machine; notes in half tones above A4, None = pause."""
    n = int(step * R)
    out = []
    for q in notes:
        t = np.arange(n) / R
        out.append(np.zeros(n) if q is None else np.where((440 * 2 ** (q / 12) * t) % 1 < duty, 1., -1.) * np.exp(-t * 7) * g)
    return np.concatenate(out)


def pad(x, n):
    return np.concatenate([x, np.zeros(max(0, n - len(x)))])[:n]


def main():
    save("ambience/cat_purr_loop.wav", recording("cat_purrsleepy_loop"))
    save("cat_meow_1.wav", recording("cat_softmew")); save("cat_meow_2.wav", recording("cat_mewpurr2"))
    # hiss of the startled cat: her own cry pitched up, over breath noise with a sharp start
    n = int(.9 * R)
    t = np.arange(n) / R
    rng = np.random.default_rng(9)
    f = np.fft.rfft(rng.standard_normal(n))
    q = np.fft.rfftfreq(n, 1 / R)
    breath = np.fft.irfft(f * np.exp(-((q - 5200) / 2300) ** 2) + .5 * f * np.exp(-((q - 2600) / 700) ** 2), n)
    breath *= np.minimum(t / .03, 1) * np.exp(-t * 3.2) * (1 + .3 * np.sin(2 * np.pi * 27 * t))
    cry = recording("cat_mewfood")
    cry = np.interp(np.arange(0, len(cry), 1.45), np.arange(len(cry)), cry)
    save("cat_hiss.wav", pad(breath / np.abs(breath).max() * .7, int(1.6 * R)) + .8 * pad(np.concatenate([np.zeros(int(.08 * R)), cry]), int(1.6 * R)))
    # red button: click, then a siren that goes up and down
    n = int(3.2 * R); t = np.arange(n) / R
    f = 620 + 260 * np.sin(2 * np.pi * (t - .25) / .9 - np.pi / 2)
    horn = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / R)) + .25 * np.sin(4 * np.pi * np.cumsum(f) / R)
    save("egg_alarm.wav", horn * env(n, (0, 0), (.22, 0), (.3, 1), (2.8, 1), (3.15, 0), (3.2, 0)) * .6 + burst(n, .02, 300, 5000, 70, .9, 1) + band(n, 200, 3000, 2) * .03)
    # games machine: coin, start melody
    m = chip([0, 4, 7, 12, None, 7, 12, 16, None, 12, 16, 19, 24, 24, None, None], .095)
    n = int(2.6 * R)
    save("arcade.wav", coin(n) * .6 + pad(np.concatenate([np.zeros(int(.75 * R)), m]), n))
    # printer: the feed tries again and again, then the paper crunches and it beeps; seamless
    n = int(6 * R); t = np.arange(n) / R
    step = (np.sin(2 * np.pi * 27 * t) > 0) * band(n, 700, 5200, 3) * .55 + np.sin(2 * np.pi * 108 * t) * .16
    feed = sum(env(n, (0, 0), (a, 0), (a + .03, 1), (a + d, 1), (a + d + .04, 0), (6, 0)) for a, d in ((.2, .7), (1.15, .7), (2.1, 1.0)))
    rng = np.random.default_rng(5)
    crackle = band(n, 1500, 9000, 6) * (rng.random(n) ** 10) * 2.4 * env(n, (0, 0), (2.6, 0), (2.8, 1), (3.5, .5), (3.7, 0), (6, 0))
    beep = np.sin(2 * np.pi * 2350 * t) * sum(env(n, (0, 0), (a, 0), (a + .005, .3), (a + .13, .3), (a + .135, 0), (6, 0)) for a in (4.1, 4.4, 4.7))
    save("ambience/printer_jam_loop.wav", step * feed + crackle + beep + burst(n, 3.62, 80, 900, 30, .7, 7) + band(n, 60, 900, 8, .8) * .05)
    # gnomes: pottery breaks with a little chime; the last one gets a fanfare
    n = int(1.6 * R)
    shards = sum(burst(n, a, 900, 9000, 38, g, 20 + k) + ring(n, a, (2300 + 330 * k, 3900 + 210 * k, 6100), 30, g * .5, k) for k, (a, g) in enumerate(((.01, 1.), (.07, .5), (.13, .6), (.22, .35), (.31, .2))))
    chime = sum(ring(n, .35 + .12 * k, (f, 2 * f, 3 * f), 5, .45, 30 + k) for k, f in enumerate((1047, 1319, 1568)))
    save("gnome_break.wav", shards + chime)
    m = chip([3, 3, 3, 7, 10, 7, 10, 15, 15, 15, None, None], .13, .5, .4)
    save("gnome_all.wav", pad(shards, len(m)) + m)


if __name__ == "__main__":
    main()
