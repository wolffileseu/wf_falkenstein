"""Synthesised sounds of the vending machines (mono, 22050 Hz, 16 bit): coin, motor, can or bag falling, opening, eating."""
import numpy as np

from sound_wc import R, band, bubbles, env, save


def ring(n, at, freqs, decay, g, seed=0):
    """A struck piece of metal."""
    x = np.zeros(n); a = int(at * R); t = np.arange(n - a) / R
    rng = np.random.default_rng(seed)
    x[a:] = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * decay * (1 + k * .3)) for k, f in enumerate(freqs)) * g / len(freqs)
    return x


def burst(n, at, lo, hi, decay, g, seed):
    x = np.zeros(n); a = int(at * R); k = n - a
    x[a:] = band(k, lo, hi, seed) * np.exp(-np.arange(k) / R * decay) * g
    return x


def coin(n):
    return ring(n, .02, (3150, 4700, 6900), 22, .7) + ring(n, .13, (2900, 4400, 6300), 26, .5, 1) + ring(n, .24, (3300, 5100), 30, .35, 2) + burst(n, .3, 200, 2500, 60, .5, 3)


def motor(n, a, b):
    t = np.arange(n) / R
    return (np.sign(np.sin(2 * np.pi * 96 * t)) * .12 + np.sin(2 * np.pi * 192 * t) * .15 + band(n, 300, 2500, 5) * .1) * env(n, (0, 0), (a, 0), (a + .04, 1), (b, 1), (b + .05, 0), (n / R, 0))


def main():
    n = int(2.6 * R)
    t = np.arange(n) / R
    thud = burst(n, .92, 60, 900, 24, 1.0, 6) + ring(n, .92, (410, 730, 1240), 16, .6, 3)
    floor = sum(burst(n, a, 300, 5000, 45, g, 7 + k) + ring(n, a, (1450, 2350, 3600), 28, g * .8, k) for k, (a, g) in enumerate(((1.06, .8), (1.17, .4), (1.25, .2))))
    roll = band(n, 500, 3200, 9) * (.6 + .4 * np.sin(2 * np.pi * 5.5 * t)) * env(n, (0, 0), (1.15, 0), (1.25, .28), (2.0, .16), (2.35, 0), (2.6, 0))
    save("vend_can.wav", coin(n) * .7 + motor(n, .42, .85) + thud + floor + roll)
    n = int(1.7 * R)
    crackle = band(n, 1800, 9000, 11) * (np.random.default_rng(12).random(n) ** 14) * 3
    save("vend_bag.wav", coin(n) * .7 + motor(n, .42, .88) + burst(n, .94, 80, 700, 30, .8, 13) + crackle * env(n, (0, 0), (.9, 0), (.94, .9), (1.25, .2), (1.5, 0), (1.7, 0)))
    n = int(1.9 * R)
    hiss = band(n, 2500, 10000, 14, .1) * env(n, (0, 0), (.05, 0), (.06, 1), (.16, .3), (.55, .05), (.8, 0), (1.9, 0))
    gulp = sum(np.sin(2 * np.pi * (150 + 130 * np.clip(np.arange(n) / R - a, 0, .12) / .12) * np.arange(n) / R) * np.where((np.arange(n) / R > a) & (np.arange(n) / R < a + .13), np.sin(np.pi * np.clip((np.arange(n) / R - a) / .13, 0, 1)), 0) for a in (.75, 1.1, 1.45))
    save("take_can.wav", hiss + ring(n, .05, (1900, 3300), 45, .6, 5) + bubbles(n, 90, 15, 2000, 5000) * .1 * env(n, (0, 0), (.1, 1), (.8, 0), (1.9, 0)) + gulp * .7)
    n = int(1.6 * R)
    crackle = band(n, 1500, 9000, 16) * (np.random.default_rng(17).random(n) ** 12) * 3
    crunch = sum(burst(n, a, 700, 6000, 28, .9, 18 + k) for k, a in enumerate((.6, .85, 1.12, 1.35)))
    save("take_bag.wav", crackle * env(n, (0, 0), (.02, 1), (.4, .8), (.5, 0), (1.6, 0)) + crunch)


if __name__ == "__main__":
    main()
