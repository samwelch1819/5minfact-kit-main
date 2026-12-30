#!/usr/bin/env python3
"""Sound for the 2D onion Short: effects placed on the picture's own events, plus a light music bed.
Everything is synthesized with numpy/scipy: no samples, no downloads. Keep this file next to onion2d.py.

  python3 onion_sound.py                     writes audio/sfx.wav, audio/music.wav, audio/mix.wav, audio/events.json
  python3 onion_sound.py --plan plan.json    same shot lengths as onion2d.py --plan
  python3 onion_sound.py --voice voice.wav   puts a narration on top and lowers the bed while it speaks
  python3 onion_sound.py --bed -40           music bed level in dB (default -43, or -34 under a voice)
"""
import json, os, argparse
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, stft, istft
import onion2d as pic

SR, FPS = 48000, pic.FPS
ap = argparse.ArgumentParser()
ap.add_argument('--plan'); ap.add_argument('--voice'); ap.add_argument('--bed', type=float); ap.add_argument('--out', default=os.path.join(pic.HERE, 'audio'))
A = ap.parse_args()
n = dict(pic.DUR)                                   # n[k] = length of shot k in frames
if A.plan:
    n.update({int(k): int(v) for k, v in json.load(open(A.plan)).get('dur', {}).items()})
START, acc = {}, 0
for k in sorted(n):
    START[k] = acc / FPS; acc += n[k]
TOTAL = acc / FPS
N = int(TOTAL * SR) + SR // 10
rng = np.random.default_rng(11)
os.makedirs(A.out, exist_ok=True)


# ------------------------------------------------------------------ building blocks
def tt(dur):
    return np.arange(int(dur * SR)) / SR


def norm(y):
    return y / (np.abs(y).max() + 1e-9)


def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)


def lp(x, f, order=4):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)


def hp(x, f, order=4):
    return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)


def swept(dur, f0, f1, bw=0.5, curve=1.0):
    """Noise whose band centre glides from f0 to f1 (bw = relative bandwidth)."""
    m = int(dur * SR)
    f, t, X = stft(rng.standard_normal(m), SR, nperseg=1024, noverlap=768)
    u = (np.arange(X.shape[1]) / max(1, X.shape[1] - 1)) ** curve
    fc = f0 * (f1 / f0) ** u
    mask = np.exp(-0.5 * ((np.log(f[:, None] + 1) - np.log(fc[None, :] + 1)) / bw) ** 2)
    _, y = istft(X * mask, SR, nperseg=1024, noverlap=768)
    return norm(np.resize(y, m))


def bell(m, a=0.5):
    u = np.linspace(0, 1, m)
    return np.sin(np.pi * u ** a) ** 2


def slow(m, f):
    """Slow random wobble in -1..1, for hiss and water that should not sound static."""
    return norm(lp(rng.standard_normal(m), f, 2))


def glide(f0, f1, dur, tau=None, vib=0.0, vibf=6.0, harm=0.0, att=0.004):
    """A tone that slides from f0 to f1: the base of every drip, pop and chirp here."""
    t = tt(dur); u = t / max(dur, 1e-6)
    fi = f0 * (f1 / f0) ** u * (1 + vib * np.sin(2 * np.pi * vibf * t))
    ph = 2 * np.pi * np.cumsum(fi) / SR
    env = np.minimum(1, t / att) * (np.exp(-t / tau) if tau else np.sin(np.pi * u) ** 0.6)
    return norm((np.sin(ph) + harm * np.sin(2 * ph)) * env)


def bloop(f=600):
    return glide(f, f * 1.9, 0.07, tau=0.028)


def plip(f=1100):
    return glide(f, f * 1.8, 0.06, tau=0.022)


def plop(f=500):
    return glide(f, f * 0.5, 0.10, tau=0.04)


def pop(f=900):
    return glide(f, f * 1.35, 0.045, tau=0.016)


def tick(f=3200, down=False):
    return glide(f, f * (0.55 if down else 1.25), 0.035, tau=0.012)


def crack(dur=0.07):
    t = tt(dur)
    return norm(hp(rng.standard_normal(len(t)), 1800) * np.exp(-t / 0.009))


def thud(f=65, dur=0.4, tau=0.10):
    t = tt(dur)
    ph = 2 * np.pi * np.cumsum(f * (1 + np.exp(-t / 0.02))) / SR
    return norm(np.sin(ph) * np.exp(-t / tau) + 0.5 * lp(rng.standard_normal(len(t)), 220) * np.exp(-t / 0.04))


def chop():
    t = tt(0.25)
    return norm(bp(rng.standard_normal(len(t)), 220, 1700, 2) * np.exp(-t / 0.03) + np.sin(2 * np.pi * 105 * t) * np.exp(-t / 0.06))


def ding(f, dur=1.1):
    t = tt(dur)
    return norm(np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.12) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.05))


def clank(parts, taus, dur=0.6):
    t = tt(dur)
    y = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / ta) / (1 + 0.25 * i) for i, (f, ta) in enumerate(zip(parts, taus)))
    return norm(y + 0.8 * crack(dur)[:len(t)])


def wind(dur):
    t = tt(dur)
    y = bp(rng.standard_normal(len(t)), 160, 1100, 2)
    return norm(y) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.9 * t + 1.0) * np.sin(2 * np.pi * 2.3 * t))


def whoosh(dur=0.36, up=True):
    f0, f1 = (300, 2400) if up else (2400, 300)
    return swept(dur, f0, f1, 0.6) * bell(int(dur * SR), 0.6)


def hiss(dur, lo=2600, hi=9000):
    m = int(dur * SR)
    return norm(bp(rng.standard_normal(m), lo, hi, 2) * (0.8 + 0.2 * slow(m, 9)))


def sizzle(dur, rate=900):
    """Frying crackle: dense random clicks over a little hiss."""
    m = int(dur * SR)
    imp = (rng.random(m) < rate / SR) * rng.uniform(0.3, 1.0, m) * rng.choice((-1, 1), m)
    y = norm(bp(imp, 2800, 10000, 2)) + 0.25 * hiss(dur, 3500, 10000)
    return norm(y * (0.7 + 0.3 * slow(m, 25)))


def zap(f0, f1, dur):
    """A buzzing tone that runs up or down: the nerve signal."""
    t = tt(dur); u = t / dur
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR
    y = sum(np.sin(k * ph) / k for k in range(1, 6)) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 48 * t)))
    return norm(lp(y, 5000) * np.sin(np.pi * u) ** 0.5)


def birds():
    out = np.zeros(int(0.5 * SR)); t = 0.0
    for _ in range(int(rng.integers(2, 5))):
        f = rng.uniform(2900, 4300); d = rng.uniform(0.05, 0.085)
        c = glide(f, f * rng.choice((1.35, 0.72, 1.5)), d, vib=0.04, vibf=38)
        i = int(t * SR); c = c[:len(out) - i]; out[i:i + len(c)] += c
        t += d + rng.uniform(0.035, 0.07)
        if t > 0.40:
            break
    return norm(out)


def crunch():
    out = np.zeros(int(0.16 * SR)); L = int(0.02 * SR)
    for j in range(4):
        b = bp(rng.standard_normal(L + 400), 900, 5200, 2)[400:] * np.exp(-np.arange(L) / (L * 0.3)) * (1 - 0.18 * j)
        i = int(j * 0.03 * SR); out[i:i + L] += b
    return norm(out)


def pff(dur=0.4):
    t = tt(dur)
    return norm(hp(rng.standard_normal(len(t)), 1800) * np.minimum(1, t / 0.008) * np.exp(-t / 0.09))


def squeak():
    return norm(np.concatenate([glide(1900, 2900, 0.08, vib=0.03, vibf=30, harm=0.3), glide(2900, 2100, 0.11, vib=0.03, vibf=30, harm=0.3)]))


def sniff():
    m = int(0.12 * SR)
    return norm(bp(rng.standard_normal(m + 400), 1300, 4200, 2)[400:] * bell(m, 0.45))


def stab(freqs, dur=0.32, tau=0.085):
    t = tt(dur)
    return norm(sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) for f in freqs) * np.exp(-t / tau) * np.minimum(1, t / 0.003))


def chomp():
    a = thud(150, 0.14, 0.035); c = crack(0.03)
    a[:len(c)] += 0.5 * c
    return norm(a)


def burst(p=1.0):
    y = glide(430 * p, 170 * p, 0.10, tau=0.04)
    q = bp(rng.standard_normal(len(y) + 400), 500, 3200, 2)[400:] * np.exp(-np.arange(len(y)) / SR / 0.028)
    return norm(y + 0.45 * norm(q))


def shimmer(dur):
    t = tt(dur)
    y = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) for f in (880, 882.2, 1318.5, 1321, 1760, 1763.5))
    return norm(y) * bell(len(t), 0.6)


def hum(dur, f=110.0):
    t = tt(dur)
    y = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t)) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.7 * t))
    return norm(y) * np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3)


def lock():
    out = np.zeros(int(0.3 * SR)); y = clank((1500, 2700, 4100), (0.05, 0.04, 0.03), 0.15); th = thud(95, 0.25, 0.05)
    out[:len(y)] += y; out[:len(th)] += 0.7 * th
    return norm(out)


def tone(f, dur, tau=None, att=0.01):
    t = tt(dur)
    y = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return y * np.minimum(1, t / att) * (np.exp(-t / tau) if tau else np.minimum(1, (dur - t) / 0.35))


def put(stem, sig, t, db, fade=0.004):
    sig = np.asarray(sig, np.float64).copy()
    f = int(fade * SR)
    if len(sig) > 2 * f:
        sig[:f] *= np.linspace(0, 1, f); sig[-f:] *= np.linspace(1, 0, f)
    i = int(t * SR)
    if i < 0:
        sig = sig[-i:]; i = 0
    if i >= len(stem):
        return
    sig = sig[:len(stem) - i]
    stem[i:i + len(sig)] += sig * 10 ** (db / 20)


sfx = np.zeros(N); LOG = []


def ev(name, sig, k, i, db, fade=0.004, cue=True):
    """Place a sound at frame i of shot k: the same frame numbers the picture uses in onion2d.py."""
    t = START[k] + i / FPS
    put(sfx, sig, t, db, fade)
    if cue:
        LOG.append({'t': round(t, 3), 'shot': k, 'frame': round(float(i), 1), 'sound': name, 'dB': db})


def first(k, test):
    return next((q for q in range(n[k]) if test(q)), None)


# ------------------------------------------------------------------ effects, shot by shot
# 1  kitchen: three knife strokes, then he sniffs as the tears start
for j, i in enumerate((34 / 6, 34 / 2, 34 * 5 / 6)):
    ev('knife on board', chop(), 1, i, -11 - 0.5 * j); ev('slice', crack(0.05), 1, i - 0.6, -24, cue=False)
ev('sniff', sniff(), 1, 44, -25); ev('sniff', sniff(), 1, 53, -26)
# 2  the see-through onion: a soft scan tone and sealed bubbles
ev('whoosh', whoosh(), 2, -5, -25, cue=False)
d = n[2] / FPS
ev('scan tone', shimmer(d - 0.3), 2, 4, -31, 0.2)
for t in np.sort(rng.uniform(0.3, d - 0.3, 12)):
    ev('bubble', bloop(rng.uniform(500, 1100)), 2, t * FPS, -31, cue=False)
ev('label pop', pop(), 2, 14, -24, cue=False)
# 3  the blade comes down and each row of cells bursts as it passes
ev('whoosh', whoosh(), 3, -5, -25, cue=False)
ev('blade', swept(62 / FPS, 2600, 700, 0.45) * bell(int(62 / FPS * SR), 0.8), 3, 6, -21)
for r in range(9):
    i = first(3, lambda q: -150 + 1650 * pic.sm((q - 6) / 62) >= 330 + r * 140 - 30)
    if i is not None:
        ev('cell row bursts', burst(rng.uniform(0.85, 1.2)), 3, i + 1, -17)
# 4  the two enzymes drift out into the juice
d = n[4] / FPS
for t in np.sort(rng.uniform(0.1, d - 0.2, 14)):
    ev('bubble', bloop(rng.uniform(320, 760)), 4, t * FPS, -29, cue=False)
ev('enzyme 1 in', glide(260, 420, 0.32, vib=0.02, harm=0.3), 4, 6, -23); ev('enzyme 2 in', glide(340, 560, 0.32, vib=0.02, harm=0.3), 4, 16, -23)
ev('label pop', pop(820), 4, 40, -23, cue=False); ev('label pop', pop(1040), 4, 56, -23, cue=False)
# 5  the blue enzyme bites each molecule and a droplet of acid drops out
ev('whoosh', whoosh(0.3), 5, -4, -27, cue=False)
for c in range(3):
    t0 = 4 + 26 * c
    if t0 + 22 < n[5]:
        ev('enzyme bites', chomp(), 5, t0 + 20, -13); ev('droplet out', plip(900), 5, t0 + 21.5, -20, cue=False)
    if t0 + 40 < n[5]:
        ev('droplet lands', plop(480), 5, t0 + 39, -21)
# 6  droplets go into the green enzyme, gas comes out and keeps rising
for j in range(12):
    if 9 * j + 21 < n[6] - 2:
        ev('droplet in', plip(rng.uniform(950, 1250)), 6, 9 * j + 21, -25, cue=False)
gd = (n[6] - 14) / FPS; m = int(gd * SR)
g = hiss(gd) * np.linspace(0.35, 1.0, m) ** 1.2
g[-int(0.12 * SR):] *= np.linspace(1, 0, int(0.12 * SR))
ev('gas starts', g, 6, 14, -23, 0.05); ev('gas rise', swept(gd, 500, 2200, 0.5, 1.3) * bell(m, 0.7), 6, 14, -28, cue=False)
ev('label pop', pop(700), 6, 30, -24, cue=False)
# 7  back in the kitchen the gas climbs to his face and stings
ev('whoosh', whoosh(), 7, -5, -25, cue=False)
arr = n[7] - 34                                     # frame at which the gas reaches the face
rd = (arr - 2) / FPS
ev('gas climbing', swept(rd, 450, 3000, 0.5, 1.5) * np.linspace(0.08, 1, int(rd * SR)) ** 1.6, 7, 2, -22, 0.03)
ev('gas reaches the eyes', sizzle(0.45), 7, arr, -18); ev('sniff', sniff(), 7, n[7] - 11, -24)
# 8  on the eye the gas turns to acid: sizzle, one tick per sparkle, a hit on JALAN
ev('zoom', whoosh(0.3, up=False), 8, -4, -23, cue=False)
ev('gas lands', hiss(1.3) * np.linspace(1, 0, int(1.3 * SR)) ** 1.5, 8, 0, -27, 0.05, cue=False)
sd = (66 - 18) / FPS
ev('acid sizzle', sizzle(sd, 1300) * np.minimum(1, tt(sd) / 0.5 + 0.25) * np.minimum(1, (sd - tt(sd)) / 0.4), 8, 18, -19, 0.03)
for (x, y, sz, t0) in pic.sparkle_pts():
    ev('sparkle', tick(rng.uniform(2600, 4200)), 8, t0, -25, cue=False)
ev('JALAN', thud(85, 0.3, 0.07), 8, 52, -15); ev('JALAN stab', stab((311.1, 329.6, 466.2)), 8, 52, -22, cue=False)
# 9  the signal runs eye to brain, brain to tear gland, and the gland switches on
ev('whoosh', whoosh(), 9, -5, -25, cue=False)
ev('hum', hum(n[9] / FPS - 0.1), 9, 1, -33, 0.25, cue=False)
ev('signal to brain', zap(380, 1500, 26 / FPS), 9, 10, -21); ev('brain lights up', ding(1318.5, 0.9), 9, 36, -18)
ev('label pop', pop(), 9, 26, -25, cue=False)
ev('order to the gland', zap(1500, 520, 20 / FPS), 9, 44, -21)
ev('gland switches on', ding(987.8, 0.9), 9, 63, -18); ev('gland chime 2', ding(1480.0, 0.9), 9, 67, -19, cue=False)
for i in (72, 80, 88):
    if i < n[9]:
        ev('tear drop', plip(1250), 9, i, -23, cue=False)
# 10  tears sweep across; each sparkle ticks out as the water reaches it; one tear rolls down
wd = (54 - 8) / FPS; m = int(wd * SR)
ev('tear wash', swept(wd, 420, 1900, 0.7, 0.7) * bell(m, 0.6) * (0.6 + 0.4 * slow(m, 12)), 10, 8, -17, 0.04)
for t in np.sort(rng.uniform(0.0, wd, 16)):
    ev('bubble', bloop(rng.uniform(450, 1300)), 10, 8 + t * FPS, -28, cue=False)
for (x, y, sz, t0) in pic.sparkle_pts():
    i = first(10, lambda q: 1010 - 1410 * pic.sm((q - 8) / 46) <= x)
    if i is not None:
        ev('sparkle washed', tick(rng.uniform(2200, 3200), down=True), 10, i, -26, cue=False)
ev('tear rolls', glide(720, 430, 34 / FPS, vib=0.01), 10, 50, -28, 0.05); ev('tear drop', plip(1000), 10, 85, -20)
# 11  the field at sunrise: birds, the rabbit hops in, bites, gets a puff in the nose and leaves
ev('whoosh', whoosh(), 11, -5, -26, cue=False)
d = n[11] / FPS
ev('morning air', wind(d) * np.minimum(1, tt(d) / 0.4) * np.minimum(1, (d - tt(d)) / 0.3), 11, 0, -37, 0.1, cue=False)
for i in (3, 15, 47, 64, 79):
    if i < n[11] - 6:
        ev('bird', birds(), 11, i, -28, cue=False)
hop = lambda: thud(120, 0.16, 0.04)
ev('hop', hop(), 11, 10, -20); ev('hop', hop(), 11, 20, -19)
ev('bite', crunch(), 11, 26, -14); ev('gas puff', pff(), 11, 28, -16); ev('squeak', squeak(), 11, 30, -20)
ev('jumps back', hop(), 11, 36, -20); ev('hops away', hop(), 11, 54, -22); ev('hops away', hop(), 11, 72, -26)
# 12  the lab: the same knife strokes but no hiss follows; a chime for the tear-free onion, a click as the enzyme is sealed
ev('whoosh', whoosh(), 12, -5, -26, cue=False)
for j, i in enumerate((6, 18, 30)):
    ev('knife on board', chop(), 12, i, -13); ev('slice', crack(0.05), 12, i - 0.6, -25, cue=False)
for j, f in enumerate((1046.5, 1318.5, 1568.0)):
    ev('no-tears chime', ding(f, 0.9), 12, 34 + 4 * j, -20, cue=(j == 0))
ev('enzyme sealed', lock(), 12, 64, -16); ev('smile', ding(2093.0, 0.8), 12, 92, -25, cue=False)

# ------------------------------------------------------------------ music bed: a light waltz, one chord per bar, the chords follow the shots
BEAT = 0.5; BAR = 3 * BEAT                          # 120 BPM in three; with the default 3 s shots every cut lands on a bar line
NOTE = {'C': 65.41, 'A': 55.0, 'F': 87.31, 'G': 98.0, 'E': 82.41, 'D': 73.42}
MAJ, MIN = (1, 1.26, 1.498), (1, 1.189, 1.498)
CH = {'C': ('C', MAJ), 'Am': ('A', MIN), 'F': ('F', MAJ), 'G': ('G', MAJ), 'E': ('E', MAJ), 'Dm': ('D', MIN)}
SEQ = {1: ('C', 'C'), 2: ('Am', 'Am'), 3: ('F', 'F'), 4: ('G', 'G'), 5: ('C', 'C'), 6: ('Am', 'Am'), 7: ('F', 'G'), 8: ('E', 'E'),
       9: ('Am', 'Am'), 10: ('F', 'C'), 11: ('Dm', 'G'), 12: ('C', 'F', 'C')}
FEEL = {2: 'sparse', 7: 'sparse', 8: 'tense', 9: 'sparse', 10: 'sparse'}      # everything else: full oom-pah-pah
mus = np.zeros(N); seen = {}; b = 0
while b * BAR < TOTAL - 0.2:
    t0 = b * BAR
    k = max(q for q in START if START[q] <= t0 + 1e-6)
    idx = seen.get(k, 0); seen[k] = idx + 1
    name = SEQ[k][idx % len(SEQ[k])]; root = NOTE[CH[name][0]]; iv = CH[name][1]
    feel = FEEL.get(k, 'waltz'); last = t0 + BAR >= TOTAL - 0.05
    for j, r in enumerate(iv):                      # soft held chord
        for det in (0.997, 1.003):
            put(mus, tone(root * 4 * r * det, BAR + 0.35, None, 0.4) * (0.8 if j else 1.0), t0, -26 if feel == 'tense' else -28, 0.3)
    if feel == 'tense':                             # the burn: no rhythm, a trembling low note
        tr = tone(root * 2, BAR + 0.2, None, 0.3) * (0.7 + 0.3 * np.sin(2 * np.pi * 6 * tt(BAR + 0.2)))
        put(mus, tr, t0, -21, 0.2)
    else:
        put(mus, tone(root * 2, 0.8, 0.26, 0.005), t0, -15)                 # bass note on beat one
        for q in (() if last else (1, 2) if feel == 'waltz' else (2,)):    # plucked chord on the other beats
            for r in iv[1:]:
                put(mus, tone(root * 8 * r, 0.4, 0.11, 0.003), t0 + q * BEAT, -25)
        if feel == 'waltz' and b % 2 == 0 and not last:
            put(mus, tone(root * 16 * iv[(b // 2) % 3], 0.7, 0.2, 0.003), t0, -29)   # a small bell note every second bar
    b += 1
mus[int((TOTAL - 0.9) * SR):] *= np.linspace(1, 0, len(mus) - int((TOTAL - 0.9) * SR)) ** 1.5
mus = lp(mus, 3200)
BED = A.bed if A.bed is not None else (-41.0 if A.voice else -43.0)                  # bed level, RMS dBFS: lower when no voice carries the mix
mus *= 10 ** ((BED - 20 * np.log10(np.sqrt(np.mean(mus ** 2)) + 1e-9)) / 20)

# ------------------------------------------------------------------ mix
SFX_DB = -4.0
if A.voice:
    sr, v = wavfile.read(A.voice)
    assert sr == SR, 'voice must be %d Hz mono' % SR
    v = np.resize(v.astype(np.float64) / 32768.0, N); v[int(TOTAL * SR):] = 0
    hopn = 480
    active = np.sqrt(np.convolve(v ** 2, np.ones(hopn * 4) / (hopn * 4), 'same')) > 0.02
    duck = np.convolve(np.where(active, 10 ** (-5.0 / 20), 1.0), np.ones(hopn * 8) / (hopn * 8), 'same')
    mix = v + mus * duck + sfx * 10 ** (SFX_DB / 20) * (0.5 + 0.5 * duck)
else:
    mix = mus + sfx * 10 ** (SFX_DB / 20)
mix = np.tanh(mix * 1.1) / 1.1


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


end = int(TOTAL * SR)
for name, x in (('sfx', sfx), ('music', mus), ('mix', mix)):
    wavfile.write(os.path.join(A.out, name + '.wav'), SR, (np.clip(x[:end], -1, 1) * 32767).astype(np.int16))
LOG.sort(key=lambda e: e['t'])
json.dump({'total_s': TOTAL, 'beat_s': BEAT, 'events': LOG}, open(os.path.join(A.out, 'events.json'), 'w'), indent=1)

print('%.2f s | %d cue sounds, music %d bars at %.0f BPM' % (TOTAL, len(LOG), b, 60 / BEAT))
print('music RMS %.1f dB | sfx RMS %.1f dB, peak %.1f dB | mix peak %.1f dB, DC %.5f' % (
    db(mus[:end]), db(sfx[:end]), 20 * np.log10(np.abs(sfx).max() + 1e-9), 20 * np.log10(np.abs(mix).max() + 1e-9), mix[:end].mean()))
print('shot   sfx RMS  sfx peak   low/mid/high (sfx, dB)   music RMS')
for k in sorted(n):
    seg = slice(int(START[k] * SR), int((START[k] + n[k] / FPS) * SR)); x = sfx[seg]
    print('%3d   %7.1f  %7.1f    %6.1f %6.1f %6.1f        %7.1f' % (k, db(x), 20 * np.log10(np.abs(x).max() + 1e-9), db(lp(x, 300)), db(bp(x, 300, 3000)), db(hp(x, 3000)), db(mus[seg])))
