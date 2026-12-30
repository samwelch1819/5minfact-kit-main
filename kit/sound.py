"""Sound effects, all synthesized (no samples). Each function returns a mono signal at SR, peak 1.
The noise comes from one seeded generator, so the same calls in the same order give the same sound.
"""
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(5)
tt = lambda d: np.arange(int(d * SR)) / SR
nrm = lambda y: y / (np.abs(y).max() + 1e-9)
bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], 'bandpass', fs=SR, output='sos'), x)
hp = lambda x, f: sosfilt(butter(2, f, 'highpass', fs=SR, output='sos'), x)
lp = lambda x, f: sosfilt(butter(2, f, 'lowpass', fs=SR, output='sos'), x)
noise = lambda d: rng.standard_normal(int(d * SR))


def boom(d=0.8):
    t = tt(d); y = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(36 + 70 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.25))
    ck = hp(noise(0.03), 1500) * np.exp(-tt(0.03) / 0.006); y[:len(ck)] += 0.6 * ck
    return nrm(y)


def crack(d=0.09):
    return nrm(hp(noise(d), 1800) * np.exp(-tt(d) / 0.012))


def slide(f0, f1, d, saw=False, vib=0.0, tau=None):
    t = tt(d); u = t / d
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u * (1 + vib * np.sin(2 * np.pi * 7 * t))) / SR
    y = sum(np.sin(k * ph) / k for k in range(1, 8)) if saw else np.sin(ph)
    return nrm(y * (np.exp(-t / tau) if tau else np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5) * np.minimum(1, t / 0.005))


def ding(f, d=0.9):
    t = tt(d); return nrm(np.sin(2 * np.pi * f * t) * np.exp(-t / 0.3) + 0.3 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.1))


def thock():
    t = tt(0.22); return nrm(bp(noise(0.22), 250, 1800) * np.exp(-t / 0.03) + np.sin(2 * np.pi * 110 * t) * np.exp(-t / 0.06))


def beep(f=1000.0, d=0.09):
    t = tt(d); return np.sign(np.sin(2 * np.pi * f * t)) * 0.6 * np.minimum(1, t / 0.004) * np.minimum(1, (d - t) / 0.01)


def hiss(d, lo, hi, trem=0.0):
    t = tt(d); return nrm(bp(noise(d), lo, hi) * np.sin(np.pi * t / d) ** 0.7 * (1 + trem * np.sin(2 * np.pi * 12 * t)))


def clicks(d, r0, r1):
    y = np.zeros(int(d * SR)); t = 0.0
    while t < d - 0.01:
        j = int(t * SR); y[j:j + 90] += rng.standard_normal(90) * np.exp(-np.arange(90) / 14.0)
        t += 1.0 / (r0 + (r1 - r0) * t / d)
    return nrm(hp(y, 1200))


def clank():
    t = tt(0.3); y = sum(np.sin(2 * np.pi * f * t + k) * np.exp(-t / ta) for k, (f, ta) in enumerate(((1700, 0.06), (2900, 0.045), (4300, 0.03))))
    return nrm(y + 0.8 * np.pad(crack(0.05), (0, len(t) - int(0.05 * SR))))


def twang():
    t = tt(0.7); f = 170 * (1 - 0.06 * t / 0.7); ph = 2 * np.pi * np.cumsum(f) / SR
    return nrm(sum(np.sin(k * ph) * np.exp(-t / (0.32 / k)) / k for k in range(1, 7)))


def boing(d=0.55):
    t = tt(d); f = 230 * (1 + 0.6 * np.exp(-t / 0.2) * np.sin(2 * np.pi * 12 * t)) + 220 * t
    ph = 2 * np.pi * np.cumsum(f) / SR
    return nrm((np.sin(ph) + 0.4 * np.sin(2 * ph)) * np.exp(-t / 0.25) * np.minimum(1, t / 0.004))


def rumble(d):
    t = tt(d); return nrm(bp(noise(d), 35, 130) * (1 + 0.5 * np.sin(2 * np.pi * 9 * t)) * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.2))


pop = lambda: slide(700, 1000, 0.05, tau=0.02)            # a label popping in
eyepop = lambda: slide(900, 1500, 0.05, tau=0.02)
whoosh = lambda d=0.3: hiss(d, 400, 3000)


# holds the sharpest hits under the ceiling after AAC encoding: pass it to ffmpeg as -af when the sound is muxed
LIMIT = 'alimiter=limit=0.76:attack=1:release=30:level=false'
