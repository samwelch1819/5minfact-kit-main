"""Use the user's own trimmed narration as it is: clean the noise, keep the timing, and derive the shot plan."""
import numpy as np, json
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt, stft, istft
sr, y = wavfile.read('trim.wav'); y = y.astype(np.float64) / 32768.0
_, x = wavfile.read('raw.wav'); x = x.astype(np.float64) / 32768.0
FPS, TAIL = 30, 0.90
def db(s): return 20 * np.log10(np.sqrt(np.mean(s ** 2)) + 1e-9)

# phrases in the trimmed file (start, end, shot, text)
PH = [(0.17, 2.90, 1, 'Lift ki rassi toot jaye, to kya aap seedha neeche girenge?'),
      (3.23, 4.49, 2, 'Nahi. Lift ek nahi,'),
      (4.73, 6.69, 2, 'chaar se aath steel ropes par latki hoti hai.'),
      (6.87, 9.64, 3, 'Aur har rope akeli poori lift ka wazan utha sakti hai.'),
      (10.25, 10.83, 4, 'Par maan lo,'),
      (11.04, 12.36, 4, 'saari ropes ek saath toot gayin.'),
      (13.19, 14.91, 5, 'Ab upar laga governor jaagta hai.'),
      (15.66, 16.56, 6, 'Lift tez giri,'),
      (16.88, 18.63, 6, 'to iske weight bahar khul jate hain'),
      (19.27, 21.12, 7, 'aur yeh ek alag rassi ko jakad leta hai.'),
      (21.39, 23.71, 8, 'Woh rassi lift ke neeche lage brake kheenchti hai,'),
      (24.24, 26.05, 9, 'jo steel ki patri ko daboch lete hain.'),
      (26.32, 28.42, 10, 'Lift kuch hi feet mein ruk jati hai.'),
      (28.65, 33.44, 11, 'Yeh brake itna pakka hai ki 1854 mein ise banane wale Elisha Otis ne'),
      (33.69, 36.50, 12, 'bheed ke saamne apni hi lift ki rassi katwa di thi.')]

# fine segmentation, printed only to verify the table above
hop = int(sr * 0.010); win = int(sr * 0.030); n = (len(y) - win) // hop
lv = np.array([db(y[i * hop:i * hop + win]) for i in range(n)])
thr = np.percentile(lv, 8) + 0.30 * (np.percentile(lv, 98) - np.percentile(lv, 8))
on = lv > thr; seg = []; i = 0
while i < n:
    if on[i]:
        j = i
        while j < n and on[j]: j += 1
        seg.append([i * 0.01, j * 0.01 + 0.03]); i = j
    else: i += 1
m = []
for s_ in seg:
    if m and s_[0] - m[-1][1] < 0.10: m[-1][1] = s_[1]
    else: m.append(s_)
print('fine segments:', ' '.join('%.2f-%.2f' % (a, b) for a, b in m if b - a > 0.1))

def wiener(sig, prof, beta, floor):
    f, t, X = stft(sig, sr, nperseg=1024, noverlap=768); P = np.abs(X) ** 2
    g = np.sqrt(np.maximum(1 - beta * prof / (P + 1e-12), floor ** 2))
    k = np.ones(5) / 5
    g = np.apply_along_axis(lambda r: np.convolve(r, k, 'same'), 1, g)
    _, out = istft(X * g, sr, nperseg=1024, noverlap=768)
    return np.resize(out, len(sig))

def profile(sig):
    f, t, N = stft(sig, sr, nperseg=1024, noverlap=768)
    return np.mean(np.abs(N) ** 2, axis=1, keepdims=True)

# the trimmed file may sit at a different gain from the raw one: measure it on a passage both share
g_hum = 10 ** ((db(y[int(28.9 * sr):int(33.3 * sr)]) - db(x[int(61.94 * sr):int(66.34 * sr)])) / 20)
g_room = 10 ** ((db(y[int(6.9 * sr):int(9.6 * sr)]) - db(x[int(13.24 * sr):int(15.94 * sr)])) / 20)
print('gain of the trimmed file against the raw one: %.2f (hum passage), %.2f (clean passage)' % (g_hum, g_room))
hum = profile(x[int(60.3 * sr):int(61.4 * sr)] * g_hum)
room = profile(x[int(0.6 * sr):int(3.0 * sr)] * g_room)
clean_all = wiener(y, room, 1.6, 0.30)
clean_hum = wiener(y, hum, 2.4, 0.16)
# use the hum cleaner only around the passage recorded over the engine noise, with short crossfades
w = np.zeros(len(y)); a, b = int(28.45 * sr), int(33.60 * sr); f = int(0.03 * sr)
w[a:b] = 1; w[a - f:a] = np.linspace(0, 1, f); w[b:b + f] = np.linspace(1, 0, f)
v = clean_all * (1 - w) + clean_hum * w
v = sosfiltfilt(butter(4, 85, 'highpass', fs=sr, output='sos'), v)
hum_hp = sosfiltfilt(butter(4, 125, 'highpass', fs=sr, output='sos'), v)
v = v * (1 - w) + hum_hp * w

# soften what is left in the pauses (never inside a phrase), and the small click in the pause at 10.96 s
gate = np.full(len(y), 0.5)
for a_, b_, _, _ in PH:
    gate[int((a_ - 0.04) * sr):int((b_ + 0.05) * sr)] = 1.0
gate[int(10.88 * sr):int(11.00 * sr)] = 0.15
k = int(0.03 * sr); gate = np.convolve(gate, np.ones(k) / k, 'same')
v = v * gate
# report what changed
gaps = [(PH[k][1] + 0.04, PH[k + 1][0] - 0.04) for k in range(len(PH) - 1)] + [(29.99, 30.12)]
print('pauses, noise level before -> after:')
for (a_, b_) in gaps:
    if b_ - a_ > 0.06:
        s0 = y[int(a_ * sr):int(b_ * sr)]; s1 = v[int(a_ * sr):int(b_ * sr)]
        print('  %5.2f-%5.2f  %6.1f dB -> %6.1f dB' % (a_, b_, db(s0), db(s1)))
bpf = butter(4, [1000, 4000], 'bandpass', fs=sr, output='sos')
ys, vs = sosfiltfilt(bpf, y), sosfiltfilt(bpf, v)
ch = [db(vs[int(a_ * sr):int(b_ * sr)]) - db(ys[int(a_ * sr):int(b_ * sr)]) for a_, b_, _, _ in PH]
print('speech band (1-4 kHz) change per phrase, dB:', ' '.join('%.1f' % c for c in ch))
# clicks at edit points: very short high-frequency spikes inside the pauses
hf = np.abs(sosfiltfilt(butter(4, 7000, 'highpass', fs=sr, output='sos'), y))
med = np.median(hf) + 1e-6
clicks = [i / sr for i in np.where(hf > 60 * med)[0][::200] if not any(a_ <= i / sr <= b_ for a_, b_, _, _ in PH)]
print('possible clicks in pauses at:', ' '.join('%.2f' % c for c in clicks[:20]) or 'none')

total = len(y) / sr + TAIL
v = np.concatenate([v, np.zeros(int(TAIL * sr))])
v = v / np.abs(v).max() * 0.82
wavfile.write('voice.wav', sr, (v * 32767).astype(np.int16))
n_total = int(round(total * FPS))
first = {}
for a_, b_, s_, tx in PH: first.setdefault(s_, a_)
cut = {1: 0.0}
for s_ in range(2, 13):
    prev_end = max(b_ for a_, b_, q, _ in PH if q == s_ - 1)
    cut[s_] = max(first[s_] - 0.10, (prev_end + first[s_]) / 2)
frames = {s_: int(round(cut[s_] * FPS)) for s_ in cut}
dur = {s_: (frames[s_ + 1] if s_ < 12 else n_total) - frames[s_] for s_ in range(1, 13)}
edl = [{'i': k + 1, 'shot': s_, 'start': a_, 'end': b_, 'text': tx} for k, (a_, b_, s_, tx) in enumerate(PH)]
json.dump({'total_s': total, 'frames': n_total, 'cut_frame': frames, 'dur': dur, 'edl': edl}, open('edl.json', 'w'), indent=1)
def fr(t, s_): return int(round((t - frames[s_] / FPS) * FPS))
ev = {'s4_lead': fr(11.85, 4) - 2, 's7_grip': fr(20.57, 7), 's8_pull': fr(22.95, 8), 's9_start': fr(25.32, 9) - 9, 's9_stop': 24, 's12_lead': fr(35.70, 12) - 5}
t_in = {'1': [8], '2': [fr(4.73, 2)], '3': [fr(7.75, 3)], '5': [fr(13.85, 5)], '6': [10], '7': [ev['s7_grip'] + 3], '8': [8, ev['s8_pull'] + 4],
        '9': [10, ev['s9_start'] + 10], '10': [18], '11': [fr(30.13, 11), fr(32.30, 11)]}
json.dump({'dur': {str(k): v_ for k, v_ in dur.items()}, 'ev': ev, 't_in': t_in}, open('plan.json', 'w'), indent=1)
print('total %.2f s, %d frames' % (total, n_total)); print('dur', dur); print('ev', ev); print('t_in', t_in)
