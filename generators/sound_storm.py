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


def lowpass(x, f):
    q = np.fft.rfftfreq(len(x), 1 / R)
    return np.fft.irfft(np.fft.rfft(x) / (1 + (q / f) ** 4), len(x))


def near(roll, seed):
    """Close stroke: every bend of a crooked channel of lightning sends out its own pressure wave. The nearest
    ones arrive first and close together (the crack), the high ones later and dulled by the air (the tearing).
    Bursts of plain noise instead of this sounded like somebody typing (finding of the author)."""
    q, n = np.random.default_rng(seed), len(roll)
    t = np.arange(n) / R
    step = 4.0                                                     # metres per piece of the channel, about 2.4 km of it
    lean = np.cumsum(q.normal(0, .16, (600, 2)), 0) * .35
    lean -= np.linspace(0, 1, 600)[:, None] * lean[-1]             # crooked, but upwards on the whole
    way = np.cumsum(np.column_stack([lean, np.ones(600)]) * step, 0) + (90, 0, 0)
    d = np.linalg.norm(way, axis=1)
    beat = np.zeros(n)
    turn = np.abs(np.diff(lean, axis=0, prepend=0)).sum(1) + .03
    for at, a in ((0, 1), (.07, .55), (.16, .7)):                  # the return strokes through the same channel
        k = ((d - d.min()) / 340 + at + .004) * R
        np.add.at(beat, k.astype(int).clip(0, n - 1), a * turn * (d.min() / d) ** .9 * q.choice((1, .8, -.5), 600))
    m = int(.0026 * R)
    x = np.convolve(beat, np.sin(2 * np.pi * np.arange(m) / m) * np.hanning(m), "same")
    echo = q.normal(size=int(.7 * R)) * np.exp(-np.arange(int(.7 * R)) / R * 7)     # slopes and trees throw it back
    k = 1 << 19
    wet = np.fft.irfft(np.fft.rfft(x, k) * np.fft.rfft(echo, k), k)[:n]
    x = x / np.abs(x).max() + .55 * wet / np.abs(wet).max()
    cut, at = (3200, 1500, 650, 260), (0, .12, .45, 1.1, 9)         # the later, the duller
    y = sum(lowpass(x, f) * np.interp(t, (at[i] - .3 * (i > 0) * at[i], at[i], at[i + 1] * .7 if i < 3 else 8, at[i + 1]), (i == 0, 1, 1, 0)) for i, f in enumerate(cut))
    y *= np.exp(-t * 1.1) * np.clip(t / .002, 0, 1)
    return np.tanh(1.25 * (.95 * y / np.abs(y).max() + .75 * roll * np.clip(t / .5, .15, 1)))


for i in (1, 2):
    x = rumble(6.5, 24, 420, 700 + i, blows(9, 6.5), 1.5) * 1.3
    save(f"thunder_near_{i}.wav", near(x / np.abs(x).max(), 740 + i))
    save(f"thunder_mid_{i}.wav", .75 / .8 * rumble(7.5, 24, 260, 720 + i, blows(11, 7.5, .6), 1.1))
    save(f"thunder_far_{i}.wav", rumble(8.5, 22, 130, 730 + i, blows(9, 8.5, .35), .8))
