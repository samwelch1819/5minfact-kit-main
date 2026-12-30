"""Synthesize the sound effects and a simple music bed for the lift Short, and mix them under the voice.
Everything is generated with numpy: no samples, no downloads. Writes sfx.wav, music.wav and mix.wav."""
import json, math
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, stft, istft

SR, FPS = 48000, 30
edl = json.load(open('edl.json')); plan = json.load(open('plan.json'))
CUT = {int(k): v / FPS for k, v in edl['cut_frame'].items()}       # shot start times in seconds
TOTAL = edl['frames'] / FPS
N = int(TOTAL * SR) + SR // 10
rng = np.random.default_rng(7)
EV = plan['ev']


def tt(dur):
    return np.arange(int(dur * SR)) / SR


def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], 'bandpass', fs=SR, output='sos'), x)


def lp(x, f, order=4):
    return sosfilt(butter(order, f, 'lowpass', fs=SR, output='sos'), x)


def hp(x, f, order=4):
    return sosfilt(butter(order, f, 'highpass', fs=SR, output='sos'), x)


def swept(dur, f0, f1, bw=0.5, curve=1.0):
    """Noise whose band centre glides from f0 to f1 (bw = relative bandwidth)."""
    n = int(dur * SR)
    f, t, X = stft(rng.standard_normal(n), SR, nperseg=1024, noverlap=768)
    u = (np.arange(X.shape[1]) / max(1, X.shape[1] - 1)) ** curve
    fc = f0 * (f1 / f0) ** u
    mask = np.exp(-0.5 * ((np.log(f[:, None] + 1) - np.log(fc[None, :] + 1)) / bw) ** 2)
    _, y = istft(X * mask, SR, nperseg=1024, noverlap=768)
    y = np.resize(y, n)
    return y / (np.abs(y).max() + 1e-9)


def bell(n, a=0.5):
    u = np.linspace(0, 1, n)
    return np.sin(np.pi * u ** a) ** 2


def twang(f=150, dur=0.5):
    t = tt(dur)
    fi = f * (1 + 0.6 * np.exp(-t / 0.025))
    ph = 2 * np.pi * np.cumsum(fi) / SR
    y = (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3.01 * ph)) * np.exp(-t / 0.13)
    y += 0.5 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.04) + 0.35 * np.sin(2 * np.pi * f * 8.9 * t) * np.exp(-t / 0.03)
    return y / np.abs(y).max()


def crack(dur=0.07):
    t = tt(dur)
    return hp(rng.standard_normal(len(t)), 1800) * np.exp(-t / 0.009)


def sparks(dur=0.6, rate=260):
    n = int(dur * SR)
    imp = (rng.random(n) < rate / SR) * rng.uniform(0.3, 1.0, n) * rng.choice((-1, 1), n)
    y = bp(imp, 2500, 9000) * np.exp(-tt(dur) / (dur * 0.45))
    return y / (np.abs(y).max() + 1e-9)


def thud(f=65, dur=0.4, tau=0.10):
    t = tt(dur)
    ph = 2 * np.pi * np.cumsum(f * (1 + np.exp(-t / 0.02))) / SR
    y = np.sin(ph) * np.exp(-t / tau) + 0.5 * lp(rng.standard_normal(len(t)), 220) * np.exp(-t / 0.04)
    return y / np.abs(y).max()


def clank(parts, taus, dur=0.6):
    t = tt(dur)
    y = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / ta) / (1 + 0.25 * i) for i, (f, ta) in enumerate(zip(parts, taus)))
    y += 0.8 * crack(dur)[:len(t)] if dur >= 0.07 else 0
    return y / np.abs(y).max()


def buzz(dur=0.1):
    t = tt(dur)
    y = sum(np.sin(2 * np.pi * 100 * k * t) / k for k in range(1, 18, 2))
    return y / np.abs(y).max() * bell(len(t), 0.3)


def whir(dur, f0, f1, curve=1.0):
    t = tt(dur); u = (t / dur) ** curve
    fi = f0 + (f1 - f0) * u
    ph = 2 * np.pi * np.cumsum(fi) / SR
    y = sum(np.sin(k * ph) / k for k in range(1, 7)) * (0.8 + 0.2 * np.sin(ph / 3))
    y += 0.25 * bp(rng.standard_normal(len(t)), 900, 3500) * (0.4 + 0.6 * u)
    return y / np.abs(y).max()


def wind(dur):
    t = tt(dur)
    y = bp(rng.standard_normal(len(t)), 160, 1100, 2)
    m = 0.75 + 0.25 * np.sin(2 * np.pi * 0.9 * t + 1.0) * np.sin(2 * np.pi * 2.3 * t)
    return y / np.abs(y).max() * m


def screech(dur):
    t = tt(dur); u = t / dur
    fi = 2300 * (650 / 2300) ** u
    ph = 2 * np.pi * np.cumsum(fi) / SR
    y = (np.sin(ph + 0.8 * np.sin(2 * np.pi * 41 * t)) + 0.5 * np.sin(1.5 * ph)) * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * t))
    y = 0.55 * y + 0.9 * swept(dur, 2600, 800, 0.35)[:len(t)]
    env = np.minimum(1, t / 0.02) * (1 - u) ** 0.8
    return y / np.abs(y).max() * env


def ding(f, dur=1.1):
    t = tt(dur)
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.35) + 0.35 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.12) + 0.2 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.05)
    return y / np.abs(y).max()


def murmur(dur):
    t = tt(dur)
    y = bp(rng.standard_normal(len(t)), 220, 1400, 2)
    m = sum(0.5 + 0.5 * np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) for f in (1.7, 2.9, 4.3, 6.1)) / 4
    return y / np.abs(y).max() * (0.4 + 0.6 * m)


def applause(dur, rise=0.8):
    n = int(dur * SR); y = np.zeros(n + 2000)
    t = 0.0
    while t < dur:
        rate = 170 * min(1.0, (t / rise) ** 1.5 + 0.03)
        t += rng.exponential(1.0 / rate)
        L = int(rng.uniform(0.006, 0.014) * SR); i = int(t * SR)
        if i + L >= n:
            break
        b = rng.standard_normal(L) * np.exp(-np.arange(L) / (L * 0.3)) * rng.uniform(0.3, 1.0)
        y[i:i + L] += b
    y = bp(y[:n], 700, 3800, 2)
    return y / np.abs(y).max()


def chop():
    t = tt(0.25)
    y = bp(rng.standard_normal(len(t)), 220, 1700, 2) * np.exp(-t / 0.03) + np.sin(2 * np.pi * 105 * t) * np.exp(-t / 0.06)
    return y / np.abs(y).max()


def put(stem, sig, t, db, fade=0.004):
    sig = np.asarray(sig, np.float64).copy()
    f = int(fade * SR)
    if len(sig) > 2 * f:
        sig[:f] *= np.linspace(0, 1, f); sig[-f:] *= np.linspace(1, 0, f)
    i = int(t * SR)
    if i >= len(stem):
        return
    sig = sig[:len(stem) - i]
    stem[i:i + len(sig)] += sig * 10 ** (db / 20)


# ------------------------------------------------------------------ sound effects on the picture's own events
sfx = np.zeros(N)
s = CUT
# 1  hook: the rope snaps, sparks fall, the car jolts, the lights buzz
put(sfx, crack(), s[1] + 0.20, -9); put(sfx, twang(120, 0.6), s[1] + 0.20, -12); put(sfx, sparks(0.9), s[1] + 0.22, -20)
put(sfx, thud(55, 0.5), s[1] + 0.27, -10); put(sfx, buzz(0.10), s[1] + 0.23, -24); put(sfx, buzz(0.07), s[1] + 0.50, -26)
put(sfx, lp(wind(3.3), 500) * bell(int(3.3 * SR), 0.4), s[1] + 0.2, -30)
# 2  the camera climbs the shaft
d2 = s[3] - s[2]
put(sfx, swept(d2 - 0.2, 220, 900, 0.6) * bell(int((d2 - 0.2) * SR), 0.7), s[2] + 0.1, -27)
put(sfx, whir(1.4, 52, 52) * bell(int(1.4 * SR), 0.5), s[3] - 1.5, -30)
# 3  one rope goes, the others take the strain
put(sfx, crack(), s[3] + 0.10, -12); put(sfx, twang(170, 0.55), s[3] + 0.10, -13); put(sfx, sparks(0.6), s[3] + 0.12, -23)
put(sfx, whir(0.7, 70, 58) * bell(int(0.7 * SR), 0.4), s[3] + 0.25, -27)
# 4  the build-up, then all six ropes at once and the fall
t_snap = s[4] + (EV['s4_lead'] + 2) / FPS
lead = t_snap - s[4] - 0.05
put(sfx, swept(lead, 300, 3800, 0.45, 1.6) * np.linspace(0.05, 1, int(lead * SR)) ** 2, s[4] + 0.05, -22)
for k in range(6):
    put(sfx, twang(110 + 22 * k, 0.6), t_snap + 0.012 * k, -15)
put(sfx, crack(0.09), t_snap, -7); put(sfx, thud(48, 0.7, 0.18), t_snap + 0.02, -8); put(sfx, sparks(0.8, 420), t_snap + 0.02, -19)
dfall = s[5] - t_snap - 0.1
put(sfx, swept(dfall + 0.25, 1200, 260, 0.5) * np.linspace(0.2, 1, int((dfall + 0.25) * SR)) ** 1.5, t_snap + 0.12, -17)
# 5 and 6  the governor spins up, the weights swing out and strike the catch
d5, d6 = s[6] - s[5], s[7] - s[6]
put(sfx, whir(d5, 46, 78, 1.2) * np.minimum(1, tt(d5) / 0.3), s[5], -27)
t_hit = s[6] + 95.0 / 103 * d6 if 6 in s else s[6]
t_hit = s[6] + (83.0 / 89.0) * (plan['dur']['6'] - 1) / FPS
put(sfx, whir(t_hit - s[6] + 0.05, 78, 150, 1.5), s[6], -26)
put(sfx, clank((830, 1740, 2560, 3430, 4890), (0.20, 0.16, 0.11, 0.08, 0.05)), t_hit, -11); put(sfx, sparks(0.4), t_hit + 0.01, -23)
put(sfx, whir(s[7] - t_hit, 150, 150), t_hit, -29)
# 7  the rope still runs, then the jaws bite
t_grip = s[7] + EV['s7_grip'] / FPS
put(sfx, whir(t_grip - s[7], 150, 150) * (0.85 + 0.15 * np.sin(2 * np.pi * 11 * tt(t_grip - s[7]))), s[7], -27)
put(sfx, clank((300, 640, 1130, 1880), (0.30, 0.22, 0.14, 0.09), 0.8), t_grip, -8); put(sfx, thud(60, 0.5), t_grip, -10)
put(sfx, screech(0.22), t_grip, -19); put(sfx, sparks(0.5), t_grip + 0.01, -22)
# 8  the car is falling; the stopped rope pulls the lever
d8 = s[10] - s[8]
t_bite = s[9] + (EV['s9_start'] + 9) / FPS
t_stop = t_bite + EV.get("s9_stop", 30) / FPS
w = wind(t_stop - s[8] + 0.1)
w[int((t_bite - s[8]) * SR):] *= np.linspace(1, 0, len(w) - int((t_bite - s[8]) * SR)) ** 1.5
put(sfx, w * np.minimum(1, tt(len(w) / SR) / 0.15), s[8], -22)
t_pull = s[8] + EV['s8_pull'] / FPS
put(sfx, clank((1500, 2700, 4100), (0.05, 0.04, 0.03), 0.15), t_pull, -17)
put(sfx, swept(0.32, 1800, 3200, 0.3) * bell(int(0.32 * SR), 0.6), t_pull + 0.03, -24)
put(sfx, clank((900, 1650, 2900), (0.10, 0.07, 0.05), 0.3), t_pull + 0.36, -14)
# 9  the wedges bite the rail and drag the car to a stop
put(sfx, clank((420, 870, 1530, 2650), (0.14, 0.10, 0.07, 0.05), 0.4), t_bite, -10)
put(sfx, screech(t_stop - t_bite), t_bite + 0.01, -15); put(sfx, sparks(t_stop - t_bite, 520), t_bite + 0.01, -21)
put(sfx, thud(50, 0.6, 0.16), t_stop - 0.03, -8)
# 10  stillness: the lights buzz once and the lift chimes
put(sfx, buzz(0.11), s[10] + 0.10, -25); put(sfx, thud(70, 0.3, 0.06), s[10] + 0.05, -20)
put(sfx, ding(988), s[10] + 0.75, -19); put(sfx, ding(784), s[10] + 1.10, -20)
# 11 and 12  the hall: a crowd, the axe, the platform locking, applause
t_cut = s[12] + (EV['s12_lead'] + 5) / FPS
t_lock = s[12] + (EV['s12_lead'] + 11) / FPS
dm = t_cut - s[11]
put(sfx, murmur(dm) * np.minimum(1, tt(dm) / 0.6) * np.minimum(1, (dm - tt(dm)) / 0.15 + 0.2), s[11], -31)
put(sfx, swept(0.18, 900, 2600, 0.4) * bell(int(0.18 * SR), 0.5), t_cut - 0.16, -22)
put(sfx, chop(), t_cut, -9); put(sfx, twang(210, 0.3), t_cut + 0.01, -20)
put(sfx, chop(), t_lock, -10); put(sfx, clank((640, 1420, 2380), (0.10, 0.07, 0.05), 0.3), t_lock + 0.01, -14); put(sfx, thud(75, 0.4, 0.09), t_lock, -11)
da = TOTAL - (t_lock + 0.45)
ap = applause(da)
ap *= np.minimum(1, (da - tt(da)) / 0.5)
put(sfx, ap, t_lock + 0.45, -23)

# ------------------------------------------------------------------ music bed: pad, pulse and a soft plucked figure
BEAT = (s[4] + (EV['s4_lead'] + 2) / FPS) / 20.0            # 20 beats land on the big snap
NOTE = {'D': 73.42, 'Bb': 58.27, 'F': 87.31, 'C': 65.41, 'A': 55.0}
CH = {'Dm': ('D', (1, 1.189, 1.498)), 'Bb': ('Bb', (1, 1.26, 1.498)), 'F': ('F', (1, 1.26, 1.498)), 'C': ('C', (1, 1.26, 1.498)), 'A': ('A', (1, 1.335, 1.498))}
bars = ['Dm', 'Dm', 'Bb', 'Bb', 'A', 'Dm', 'Bb', 'F', 'C', 'Dm', 'Bb', 'F', 'F', 'C', 'Bb', 'F', 'F']
mus = np.zeros(N)
relief = s[10]


def tone(f, dur, tau=None, att=0.01):
    t = tt(dur)
    y = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    e = np.minimum(1, t / att) * (np.exp(-t / tau) if tau else np.minimum(1, (dur - t) / 0.35))
    return y * e


for b, name in enumerate(bars):
    t0 = b * 4 * BEAT
    if t0 >= TOTAL:
        break
    root = NOTE[CH[name][0]]; iv = CH[name][1]
    tense = b == 4                      # the bar before the snap: drone only
    late = t0 >= relief - 0.3           # after the stop: lighter
    bar_len = 4 * BEAT + 0.4
    for k, r in enumerate(iv):          # pad, two octaves above the bass
        for det in (0.997, 1.003):
            put(mus, tone(root * 4 * r * det, bar_len, None, 0.5) * (0.8 if k else 1.0), t0, -27 if not tense else -30, 0.3)
    put(mus, tone(root * 2, bar_len, None, 0.4), t0, -24, 0.3)
    for q in range(4):
        tb = t0 + q * BEAT
        if tb >= TOTAL - 0.5:
            break
        if not tense and not late and b >= 5:
            put(mus, tone(root, 0.5, 0.16, 0.004), tb, -15)                       # pulse on every beat in the middle section
        elif not tense and not late and q in (0, 2):
            put(mus, tone(root, 0.5, 0.16, 0.004), tb, -17)
        if not tense:
            steps = (0, 2, 1, 2) if not late else (0, 1, 2, 1)
            for e8 in range(2 if not late else 1):
                put(mus, tone(root * 8 * iv[steps[(2 * q + e8) % 4]], 0.4, 0.14, 0.003), tb + e8 * BEAT / 2, -25 if not late else -24)
mus[int((TOTAL - 0.9) * SR):] *= np.linspace(1, 0, len(mus) - int((TOTAL - 0.9) * SR)) ** 1.5
mus = lp(mus, 3200)
mus *= 10 ** ((-41.0 - 20 * np.log10(np.sqrt(np.mean(mus ** 2)) + 1e-9)) / 20)      # set the bed level: RMS -34 dBFS

# ------------------------------------------------------------------ mix
sr, v = wavfile.read('voice.wav'); v = np.resize(v.astype(np.float64) / 32768.0, N)
v[int(TOTAL * SR):] = 0
hop = 480
venv = np.sqrt(np.convolve(v ** 2, np.ones(hop * 4) / (hop * 4), 'same'))
active = venv > 0.02
duck = np.where(active, 10 ** (-5.0 / 20), 1.0)
duck = np.convolve(duck, np.ones(hop * 8) / (hop * 8), 'same')
MUS_DB, SFX_DB = 0.0, -4.0
bed = (mus * 10 ** (MUS_DB / 20)) * duck + sfx * 10 ** (SFX_DB / 20) * (0.5 + 0.5 * duck)
mix = v + bed
mix = np.tanh(mix * 1.1) / 1.1


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)


print('beat %.3f s (%.1f BPM)' % (BEAT, 60 / BEAT))
print('voice active RMS %.1f dB | music RMS %.1f dB | sfx RMS %.1f dB, peak %.1f dB | mix peak %.2f' % (
    db(v[active]), db(mus) + MUS_DB, db(sfx), 20 * np.log10(np.abs(sfx).max() + 1e-9), np.abs(mix).max()))
print('while the voice speaks: bed is %.1f dB below the voice' % (db(v[active]) - db(bed[active])))
for a in range(0, int(TOTAL), 3):
    seg = slice(a * SR, (a + 3) * SR)
    print('%2d-%2d s  voice %6.1f  sfx %6.1f  music %6.1f' % (a, a + 3, db(v[seg]), db(sfx[seg]), db(mus[seg]) + MUS_DB))
for name, x in (('sfx', sfx), ('music', mus * 10 ** (MUS_DB / 20)), ('mix', mix)):
    wavfile.write(name + '.wav', SR, (np.clip(x[:int(TOTAL * SR)], -1, 1) * 32767).astype(np.int16))
json.dump({'t_snap4': t_snap, 't_hit6': t_hit, 't_grip7': t_grip, 't_pull8': t_pull, 't_bite9': t_bite, 't_stop9': t_stop, 't_cut12': t_cut, 't_lock12': t_lock, 'beat': BEAT}, open('events.json', 'w'), indent=1)
