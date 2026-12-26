"""Synthesised thunder (mono, 22050 Hz, 16 bit): two close strokes with a crack, two in the valley, two far away."""
import numpy as np

from sound_wc import R, band, env, save

rng = np.random.default_rng(77)


def rumble(sec, lo, hi, seed, blows, decay):
    """Rolling thunder: low noise whose loudness follows a number of overlapping blows and their echoes."""
    n = int(sec * R)
    t = np.arange(n) / R
    g = sum(a * np.exp(-np.clip(t - at, 0, None) * decay) * np.clip((t - at) / .06, 0, 1) for at, a in blows)
    x = band(n, lo, hi, seed, 1.2) * g
    return x * env(n, (0, 1), (sec - 1.5, 1), (sec, 0))


def blows(k, sec, first=1.0):
    at = np.sort(rng.uniform(.15, sec * .6, k))
    return [(0, first)] + [(a, rng.uniform(.3, .85) * np.exp(-a * .28)) for a in at]


for i in (1, 2):
    x = rumble(6.5, 24, 420, 700 + i, blows(9, 6.5), 1.5) * 1.3
    n = len(x)
    crack = band(n, 500, 7500, 710 + i, .4) * sum(a * np.exp(-np.clip(np.arange(n) / R - at, 0, None) * 26) * (np.arange(n) / R >= at) for at, a in ((0, 1), (.05, .7), (.11, .9), (.19, .45), (.3, .25)))
    save(f"thunder_near_{i}.wav", np.tanh((x / np.abs(x).max() + .8 * crack / np.abs(crack).max()) * 1.4))
    save(f"thunder_mid_{i}.wav", .75 / .8 * rumble(7.5, 24, 260, 720 + i, blows(11, 7.5, .6), 1.1))
    save(f"thunder_far_{i}.wav", rumble(8.5, 22, 130, 730 + i, blows(9, 8.5, .35), .8))
