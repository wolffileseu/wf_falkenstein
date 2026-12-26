"""Synthesised water sounds (mono, 22050 Hz, 16 bit): running tap, toilet flush, urinal flush."""
import wave

import numpy as np

from mapfmt import ROOT

R = 22050
OUT = ROOT / "src" / "sound" / "wf_falkenstein"


def band(n, lo, hi, seed, tilt=0.5):
    f = np.fft.rfftfreq(n, 1 / R)
    s = np.fft.rfft(np.random.default_rng(seed).normal(size=n))
    s *= (f > lo) * (f < hi) * (np.maximum(f, 30) / 1000) ** -tilt
    x = np.fft.irfft(s, n)
    return x / np.abs(x).max()


def bubbles(n, rate, seed, f0=300, f1=1100):
    """Short rising sine drops, the gurgle of water."""
    rng, x = np.random.default_rng(seed), np.zeros(n)
    for _ in range(int(rate * n / R)):
        d = int(rng.uniform(0.02, 0.07) * R)
        a = rng.integers(0, n - d)
        t = np.arange(d) / R
        f = rng.uniform(f0, f1)
        x[a:a + d] += np.sin(2 * np.pi * (f * t + f * 4 * t * t)) * np.exp(-t * 60) * rng.uniform(0.2, 1)
    return x / np.abs(x).max()


def env(n, *pts):
    return np.interp(np.arange(n) / R, *zip(*pts))


def save(name, x):
    x = x / np.abs(x).max() * 0.8
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = int(4.2 * R)
    tap = band(n, 500, 9000, 1, 0.35) * 0.8 + bubbles(n, 60, 2, 500, 1600) * 0.35
    save("tap.wav", tap * env(n, (0, 0), (0.12, 1), (3.7, 0.9), (4.0, 0.12), (4.2, 0)))
    n = int(6.5 * R)
    rush = band(n, 120, 5000, 3, 0.8) * env(n, (0, 0), (0.08, 0.5), (0.5, 1), (2.6, 0.9), (3.6, 0.15), (6.5, 0))
    gurgle = (bubbles(n, 55, 4, 110, 420) + band(n, 60, 300, 5, 0.6) * 0.5) * env(n, (0, 0), (1.8, 0.1), (3.0, 1), (3.9, 0.6), (4.4, 0), (6.5, 0))
    refill = band(n, 1500, 7000, 6, 0.2) * env(n, (0, 0), (2.5, 0.05), (4.0, 0.22), (6.0, 0.16), (6.5, 0))
    click = np.zeros(n)
    click[:300] = band(300, 800, 6000, 7) * np.exp(-np.arange(300) / 60)
    save("flush.wav", rush + gurgle * 0.7 + refill + click * 0.5)
    n = int(3 * R)
    save("urinal.wav", (band(n, 400, 7000, 8, 0.4) + bubbles(n, 40, 9, 250, 800) * 0.4) * env(n, (0, 0), (0.1, 1), (1.9, 0.8), (3, 0)))


if __name__ == "__main__":
    main()
