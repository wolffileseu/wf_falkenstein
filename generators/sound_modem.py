"""Synthesised sound of the red telephone (mono, 22050 Hz, 16 bit): handset, dial tone, dialling, a modem answers."""
import numpy as np

from sound_wc import R, band, env, save


def tone(sec, *f):
    t = np.arange(int(sec * R)) / R
    return sum(np.sin(2 * np.pi * q * t) for q in f) / len(f)


def fade(x, d=0.006):
    k = int(d * R)
    w = np.ones(len(x)); w[:k] = np.linspace(0, 1, k); w[-k:] = np.linspace(1, 0, k)
    return x * w


def fsk(sec, rate, a, b, seed):
    bits = np.repeat(np.random.default_rng(seed).integers(0, 2, int(sec * rate) + 1), int(R / rate))[:int(sec * R)]
    return np.sin(2 * np.pi * np.cumsum(np.where(bits, a, b)) / R)


def main():
    gap = lambda s: np.zeros(int(s * R))
    click = band(900, 600, 6000, 21) * np.exp(-np.arange(900) / 160)
    keys = [(697, 1209), (770, 1336), (852, 1477), (941, 1336), (697, 1477), (770, 1209), (852, 1336)]
    parts = [click, gap(0.12), fade(tone(0.9, 350, 440)) * 0.5]
    for k in keys:
        parts += [fade(tone(0.075, *k)) * 0.7, gap(0.045)]
    parts += [gap(0.35), fade(tone(0.7, 440, 480)) * 0.45, gap(0.5), click * 0.6,
              fade(tone(0.55, 2100)) * 0.5, gap(0.06), fade(tone(0.35, 1300)) * 0.5, fade(tone(0.3, 2225)) * 0.5,
              fade(fsk(0.6, 300, 1270, 1070, 1)) * 0.5, fade(fsk(0.55, 600, 2225, 2025, 2)) * 0.5]
    n = int(1.7 * R)
    hiss = band(n, 500, 3300, 22, 0.1) * 0.9 * env(n, (0, 0.3), (0.25, 1), (1.5, 0.8), (1.7, 0)) + np.pad(tone(1.7, 1800, 600), (0, max(0, n - int(1.7 * R))))[:n] * 0.15
    parts += [hiss, gap(0.1), click * 0.7]
    x = np.concatenate(parts)
    # narrow band of a telephone line
    s, f = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / R)
    save("modem.wav", np.fft.irfft(s * (1 / (1 + (250 / np.maximum(f, 1)) ** 4)) * (1 / (1 + (f / 3600) ** 6)), len(x)))
    print(f"modem.wav {len(x) / R:.1f} s")


if __name__ == "__main__":
    main()
