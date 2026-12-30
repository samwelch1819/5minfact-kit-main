#!/usr/bin/env python3
"""Compose the lift Short from rendered frames: 2D camera moves on held frames, the scrolling shaft
wall and sparks for the see-through shots, labels, glow and vignette. One mp4 per shot, then a joined file.

  python3 compose.py                 all shots at their default lengths, then join
  python3 compose.py --only 8 9      rebuild only these shots, then join
  python3 compose.py --dur dur.json  per-shot lengths in frames, e.g. {"1": 84, "2": 130}
  python3 compose.py --sheet         also write check sheets of a few frames per shot
"""
import os, sys, json, math, subprocess, argparse, random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GOV = '/home/claude/governor/frames'
OUT = os.path.join(HERE, 'out')
W, H, FPS = 720, 1280, 30
DUR = {1: 90, 2: 120, 3: 90, 4: 90, 5: 60, 6: 90, 7: 90, 8: 90, 9: 90, 10: 90, 11: 120, 12: 90}
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'
WHITE, YELLOW, ORANGE, INK = (255, 255, 255, 255), (255, 212, 60, 255), (255, 140, 36, 255), (8, 10, 16, 255)

ap = argparse.ArgumentParser()
ap.add_argument('--only', nargs='*', type=int)
ap.add_argument('--dur', type=str)
ap.add_argument('--plan', type=str)
ap.add_argument('--sheet', action='store_true')
ap.add_argument('--nolabels', action='store_true')
ap.add_argument('--name', default='lift_short_silent.mp4')
ARGS = ap.parse_args()
if ARGS.dur:
    DUR.update({int(k): int(v) for k, v in json.load(open(ARGS.dur)).items()})

_cache = {}


def load(rel):
    p = rel if os.path.isabs(rel) else os.path.join(HERE, rel)
    if p not in _cache:
        im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
        if im is None:
            raise FileNotFoundError(p)
        im = im.astype(np.float32) / (65535.0 if im.dtype == np.uint16 else 255.0)
        im = im[..., [2, 1, 0, 3]] if im.shape[2] == 4 else im[..., ::-1]
        if len(_cache) > 40:
            _cache.clear()
        _cache[p] = np.ascontiguousarray(im)
    return _cache[p]


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def push(img, z, cx=0.5, cy=0.5, k=1.0):
    """Zoom by z; the window centre moves a fraction k of the way from the middle toward (cx, cy)."""
    ih, iw = img.shape[:2]
    w, h = iw / z, ih / z
    px = iw * (0.5 + (cx - 0.5) * k); py = ih * (0.5 + (cy - 0.5) * k)
    left = min(max(px - w / 2, 0), iw - w); top = min(max(py - h / 2, 0), ih - h)
    M = np.float32([[w / W, 0, left], [0, h / H, top]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def shake(img, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def over(fg, bg):
    a = fg[..., 3:4]
    return fg[..., :3] * a + bg * (1 - a)


# ------------------------------------------------------------------ look: glow, vignette, sepia
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / math.hypot(W / 2, H / 2)
VIG = np.cos(_r * (math.pi / 5.5)) ** 4
SEPIA = np.float32([[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]])


def look(rgb, sepia=0.0):
    rgb = np.clip(rgb, 0, 1)
    if sepia:
        rgb = rgb * (1 - sepia) + np.clip(rgb @ SEPIA.T, 0, 1) * sepia
    g = np.clip((rgb - 0.72) / 0.28, 0, 1) * 0.9
    g = cv2.GaussianBlur(g, (0, 0), 9)
    scr = 1 - (1 - rgb) * (1 - g)
    return (rgb + 0.55 * (scr - rgb)) * VIG[..., None]


# ------------------------------------------------------------------ labels
def label(lines, cx, y, size, leader=None, t_in=0, t_out=None):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    font = ImageFont.truetype(FONT, size)
    if leader:
        x0, y0, x1, y1 = leader
        d.line((x0, y0, x1, y1), fill=INK, width=9); d.ellipse((x1 - 11, y1 - 11, x1 + 11, y1 + 11), fill=INK)
        d.line((x0, y0, x1, y1), fill=WHITE, width=4); d.ellipse((x1 - 7, y1 - 7, x1 + 7, y1 + 7), fill=WHITE)
    yy_ = y
    for segs in lines:
        widths = [d.textlength(t, font=font) for t, c in segs]
        x = cx - sum(widths) / 2
        for (t, c), wd in zip(segs, widths):
            d.text((x, yy_), t, font=font, fill=c, stroke_width=max(4, size // 8), stroke_fill=INK)
            x += wd
        yy_ += int(size * 1.16)
    return {'rgba': np.asarray(layer, np.float32) / 255.0, 't_in': t_in, 't_out': t_out}


def draw_labels(rgb, labels, i, n):
    for L in labels:
        t_out = L['t_out'] if L['t_out'] is not None else n + 99
        a = min(1.0, max(0.0, (i - L['t_in'] + 1) / 5.0)) * min(1.0, max(0.0, (t_out - i) / 5.0))
        if a <= 0:
            continue
        lay = L['rgba']
        if a < 1:                                # slide up a little while fading in
            lay = shake(lay, 0, (1 - a) * 14)
        al = lay[..., 3:4] * a
        rgb = rgb * (1 - al) + lay[..., :3] * al
    return rgb


# ------------------------------------------------------------------ 2D layers for the see-through shots
def make_wall(seed=3, h=2560):
    rng = np.random.default_rng(seed)
    n = rng.random((h // 64, W // 60 + 1)).astype(np.float32)
    n = np.concatenate([n, n[:3]], 0)
    n = cv2.resize(n, (W, h + 192), interpolation=cv2.INTER_CUBIC)[:h]
    img = np.empty((h, W, 3), np.float32)
    img[:] = np.float32([0.030, 0.042, 0.068]) * (0.7 + 0.6 * n[..., None])
    for y in range(0, h, 160):
        img[y:y + 3] *= 0.5
    for y in range(90, h, 640):
        img[y:y + 46] *= 1.9
        img[y + 46:y + 52] *= 0.4
    for x in (70, 630):
        img[:, x:x + 9] *= 1.6
    img[900:1210, 40:215] += np.float32([0.26, 0.17, 0.08]) * 0.55      # a lit doorway going past
    img[2100:2400, 520:690] += np.float32([0.10, 0.16, 0.26]) * 0.5
    return img


def vblur(img, L):
    if L < 2:
        return img
    t = np.concatenate([img, img, img], 0)
    t = cv2.blur(t, (1, int(L)))
    return t[img.shape[0]:2 * img.shape[0]]


def scroll(img, off):
    h = img.shape[0]
    o = int(off) % h
    idx = (np.arange(H) + o) % h
    return img[idx]


class Sparks:
    def __init__(self, seed=5):
        self.rng = random.Random(seed); self.p = []

    def emit(self, x, y, n, vx, vy, life=(8, 18)):
        r = self.rng
        for _ in range(n):
            self.p.append([x + r.uniform(-3, 3), y + r.uniform(-4, 4), r.uniform(*vx), r.uniform(*vy), 0, r.randint(*life), r.uniform(1.6, 3.2)])

    def step_draw(self, rgb, grav=1.3):
        layer = np.zeros((H, W, 3), np.uint8)
        keep = []
        for s in self.p:
            x, y, vx, vy, age, life, wd = s
            k = 1 - age / life
            col = (int(255 * k ** 0.5), int(205 * k), int(90 * k * k))
            cv2.line(layer, (int(x - vx * 0.7), int(y - vy * 0.7)), (int(x), int(y)), col, max(1, int(wd * (0.5 + 0.5 * k))), cv2.LINE_AA)
            s[0] += vx; s[1] += vy; s[3] += grav; s[4] += 1
            if s[4] < life and -50 < s[0] < W + 50 and s[1] < H + 50:
                keep.append(s)
        self.p = keep
        return rgb + layer.astype(np.float32) / 255.0 * 1.25


# ------------------------------------------------------------------ shots: each yields n float RGB frames
def anim_hold(folder, frames, hold, n, zmax=1.08, cx=0.5, cy=0.5):
    A = len(frames)
    for i in range(n):
        if i < A:
            yield load('%s/f_%04d.png' % (folder, frames[i]))[..., :3]
        else:
            t = smooth((i - A + 1) / max(1, n - A))
            yield push(load(hold)[..., :3], 1 + (zmax - 1) * t, cx, cy, t)


def shot1(n):
    yield from anim_hold('f01', list(range(48)), 'f01/hold_0047.png', n, 1.20, 0.49, 0.54)


def shot2(n):
    tall = load('f02/tall.png')[..., :3]
    span = tall.shape[0] - H
    for i in range(n):
        t = smooth(min(1.0, i / max(1, n - 10)))
        y0 = span * (1 - t)
        M = np.float32([[1, 0, 0], [0, 1, y0]])
        yield cv2.warpAffine(tall, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)


def shot3(n):
    yield from anim_hold('f03', list(range(36)), 'f03/hold_0035.png', n, 1.08, 0.42, 0.45)


def shot4(n):
    A = 55
    lead = max(0, n - A)
    hold = load('f04/hold_0000.png')[..., :3]
    for i in range(n):
        if i < lead:
            t = smooth((i + 1) / lead)
            yield push(hold, 1 + 0.07 * t, 0.5, 0.42, t)
        else:
            yield push(load('f04/f_%04d.png' % (5 + i - lead))[..., :3], 1.07, 0.5, 0.42, 1.0)


def gov(first, count, n, hold=None):
    for i in range(n):
        if i < count:
            yield load('%s/f_%04d.png' % (GOV, first + i))[..., :3]
        elif hold is not None:
            t = smooth((i - count + 1) / max(1, n - count))
            yield push(load(hold)[..., :3], 1 + 0.06 * t, 0.60, 0.71, t)
        else:
            yield load('%s/f_%04d.png' % (GOV, first + count - 1))[..., :3]


def shot5(n):
    yield from gov(0, 60, n)


def shot6(n):
    yield from gov(60, 90, n)


def shot7(n):
    yield from gov(150, 40, n, GOV + '/hold.png')


def shot8(n):
    wall = vblur(make_wall(), 70)
    hold = load('f08/hold_0025.png')
    for i in range(n):
        bg = scroll(wall, i * 64)
        if i < 10:
            fg = load('f08/f_0000.png')
        elif i <= 25:
            fg = load('f08/f_%04d.png' % i)
        else:
            t = smooth((i - 25) / max(1, n - 26))
            fg = push(hold, 1 + 0.06 * t, 0.66, 0.56, t)
        yield over(fg, bg)


def shot9(n):
    base = make_wall(7)
    base = cv2.GaussianBlur(base, (0, 0), 5) * 1.25
    walls = {L: vblur(base, L) for L in (70, 46, 30, 18, 9, 1)}
    rng = np.random.default_rng(11)
    marks = (rng.random((2560, 1)) < 0.035).astype(np.float32) * rng.uniform(-0.22, 0.14, (2560, 1)).astype(np.float32)
    marks = np.repeat(marks, 58, 1)[..., None] * np.ones((1, 1, 3), np.float32)
    mk = {L: vblur(marks, max(6, L)) * (1.0 if L > 1 else 0.6) for L in (70, 46, 30, 18, 9, 1)}
    F_BITE, F_STOP = 17, 52
    sp = Sparks(9)
    off = 0.0
    hold = load('f09/hold_0019.png')
    for i in range(n):
        if i < F_BITE:
            v = 64.0
        else:
            v = 64.0 * max(0.0, 1 - (i - F_BITE) / (F_STOP - F_BITE)) ** 1.6
        off += v
        L = min(walls, key=lambda q: abs(q - v))
        bg = scroll(walls[L], off)
        if i < 8:
            fg = load('f09/f_0000.png')
        elif i <= 19:
            fg = load('f09/f_%04d.png' % i)
        else:
            fg = hold_small = push(hold, 1.0, 0.5, 0.5, 0.0)
        frame = over(fg, bg)
        band = frame[:, 331:389]
        frame[:, 331:389] = np.clip(band * (1 + scroll(mk[L], off * 1.0)), 0, 1)
        if F_BITE <= i and v > 1.5:
            k = v / 64.0
            for sx in (-1, 1):
                x = 360 + sx * 34
                sp.emit(x, 560 + 150 * sp.rng.random(), int(2 + 9 * k), (sx * 2, sx * 15), (-26 * k - 4, -6), (7, 17))
            glow = np.zeros((H, W), np.float32)
            cv2.circle(glow, (360, 630), 150, float(0.20 * k * (0.7 + 0.3 * sp.rng.random())), -1)
            glow = cv2.GaussianBlur(glow, (0, 0), 60)
            frame = frame + glow[..., None] * np.float32([1.0, 0.55, 0.2])
        frame = sp.step_draw(frame)
        if F_BITE <= i < F_BITE + 22:
            amp = 7.0 * math.exp(-(i - F_BITE) / 7.0)
            frame = shake(frame, sp.rng.uniform(-amp, amp), sp.rng.uniform(-amp, amp))
        yield frame


def shot10(n):
    yield from anim_hold('f10', list(range(24)), 'f10/hold_0023.png', n, 1.10, 0.45, 0.40)


def shot11(n):
    A = 42
    hold = load('f11/hold_0040.png')[..., :3]
    for i in range(n):
        t = smooth(i / max(1, n - 1))
        z = 1 + 0.13 * t
        src = load('f11/f_%04d.png' % (2 * (i // 2)))[..., :3] if i < A else hold
        yield push(src, z, 0.46, 0.42, t)


def shot12(n):
    yield from anim_hold('f12', list(range(44)), 'f12/hold_0043.png', n, 1.08, 0.5, 0.45)



# ------------------------------------------------------------------ retimed versions for a narration plan
EV = {'s4_lead': 35, 's7_grip': 15, 's8_pull': 10, 's9_start': 8, 's12_lead': 0}
PLAN_TIN = {}
if ARGS.plan:
    _pl = json.load(open(ARGS.plan))
    DUR.update({int(k): int(v) for k, v in _pl.get('dur', {}).items()})
    EV.update(_pl.get('ev', {})); PLAN_TIN = _pl.get('t_in', {})


def gov_at(p):
    i = int(math.floor(p)); f = p - i
    a = load('%s/f_%04d.png' % (GOV, min(i, 189)))[..., :3]
    if f < 1e-3 or i >= 189:
        return a
    return a * (1 - f) + load('%s/f_%04d.png' % (GOV, i + 1))[..., :3] * f


def shot4(n):
    lead = min(max(0, n - 12), EV['s4_lead'])
    hold = load('f04/hold_0000.png')[..., :3]
    for i in range(n):
        if i < lead:
            t = smooth((i + 1) / lead)
            yield push(hold, 1 + 0.07 * t, 0.5, 0.42, t)
        else:
            yield push(load('f04/f_%04d.png' % min(59, 5 + i - lead))[..., :3], 1.07, 0.5, 0.42, 1.0)


def shot5(n):
    for i in range(n):
        yield gov_at(59.0 * i / max(1, n - 1))


def shot6(n):
    for i in range(n):
        yield gov_at(60 + 89.0 * i / max(1, n - 1))


def shot7(n):
    pre = EV['s7_grip']                       # output frame on which the jaws grip (source frame 165)
    need = max(0, pre - 15)
    seq = (list(range(150, 162)) * (need // 12 + 1))[-need:] if need else []
    seq = (seq + list(range(150, 165)))[-pre:] if pre else []
    seq += list(range(165, 190))
    hold = load(GOV + '/hold.png')[..., :3]
    for i in range(n):
        if i < len(seq):
            yield load('%s/f_%04d.png' % (GOV, seq[i]))[..., :3]
        else:
            t = smooth((i - len(seq) + 1) / max(1, n - len(seq)))
            yield push(hold, 1 + 0.06 * t, 0.60, 0.71, t)


def shot8(n):
    wall = vblur(make_wall(), 70)
    hold = load('f08/hold_0025.png'); w0 = EV['s8_pull']
    for i in range(n):
        bg = scroll(wall, i * 64)
        j = i - w0 + 10
        if j < 10:
            fg = load('f08/f_0000.png')
        elif j <= 25:
            fg = load('f08/f_%04d.png' % j)
        else:
            t = smooth((j - 25) / max(1, n - (w0 + 16)))
            fg = push(hold, 1 + 0.06 * t, 0.66, 0.56, t)
        yield over(fg, bg)


def shot9(n):
    base = cv2.GaussianBlur(make_wall(7), (0, 0), 5) * 1.25
    walls = {L: vblur(base, L) for L in (70, 46, 30, 18, 9, 1)}
    rng = np.random.default_rng(11)
    marks = (rng.random((2560, 1)) < 0.035).astype(np.float32) * rng.uniform(-0.22, 0.14, (2560, 1)).astype(np.float32)
    marks = np.repeat(marks, 58, 1)[..., None] * np.ones((1, 1, 3), np.float32)
    mk = {L: vblur(marks, max(6, L)) * (1.0 if L > 1 else 0.6) for L in (70, 46, 30, 18, 9, 1)}
    s0 = EV['s9_start']
    F_BITE, F_STOP = s0 + 9, s0 + 9 + EV.get('s9_stop', 30)
    sp = Sparks(9); off = 0.0
    hold = load('f09/hold_0019.png')
    for i in range(n):
        v = 64.0 if i < F_BITE else 64.0 * max(0.0, 1 - (i - F_BITE) / (F_STOP - F_BITE)) ** 1.6
        off += v
        L = min(walls, key=lambda q: abs(q - v))
        bg = scroll(walls[L], off)
        j = i - s0 + 8
        fg = load('f09/f_0000.png') if j < 8 else load('f09/f_%04d.png' % j) if j <= 19 else push(hold, 1.0, 0.5, 0.5, 0.0)
        frame = over(fg, bg)
        frame[:, 331:389] = np.clip(frame[:, 331:389] * (1 + scroll(mk[L], off)), 0, 1)
        if F_BITE <= i and v > 1.5:
            k = v / 64.0
            for sx in (-1, 1):
                sp.emit(360 + sx * 34, 560 + 150 * sp.rng.random(), int(2 + 9 * k), (sx * 2, sx * 15), (-26 * k - 4, -6), (7, 17))
            glow = np.zeros((H, W), np.float32)
            cv2.circle(glow, (360, 630), 150, float(0.20 * k * (0.7 + 0.3 * sp.rng.random())), -1)
            frame = frame + cv2.GaussianBlur(glow, (0, 0), 60)[..., None] * np.float32([1.0, 0.55, 0.2])
        frame = sp.step_draw(frame)
        if F_BITE <= i < F_BITE + 22:
            amp = 7.0 * math.exp(-(i - F_BITE) / 7.0)
            frame = shake(frame, sp.rng.uniform(-amp, amp), sp.rng.uniform(-amp, amp))
        yield frame


def shot12(n):
    L = EV['s12_lead']
    if L <= 0:
        yield from anim_hold('f12', list(range(44)), 'f12/hold_0043.png', n, 1.08, 0.5, 0.45)
        return
    hold = load('f12/hold_0043.png')[..., :3]
    for i in range(n):
        if i < L:
            t = smooth((i + 1) / L)
            yield push(load('f12/f_0000.png')[..., :3], 1 + 0.03 * t, 0.5, 0.45, t)
        elif i < L + 44:
            yield push(load('f12/f_%04d.png' % (i - L))[..., :3], 1.03, 0.5, 0.45, 1.0)
        else:
            t = smooth((i - L - 43) / max(1, n - L - 44))
            yield push(hold, 1.03 + 0.05 * t, 0.5, 0.45, 1.0)


SHOTS = {1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5, 6: shot6, 7: shot7, 8: shot8, 9: shot9, 10: shot10, 11: shot11, 12: shot12}
SEP = {11: 0.42, 12: 0.42}


def labels_for(k):
    if ARGS.nolabels:
        return []
    if k == 1:
        return [label([[('LIFT KI RASSI', WHITE)], [('TOOT JAYE TO?', YELLOW)]], 360, 300, 64, t_in=10)]
    if k == 2:
        return [label([[('4 se 8', YELLOW), (' STEEL ROPES', WHITE)]], 500, 800, 42, leader=(420, 790, 322, 700), t_in=42)]
    if k == 3:
        return [label([[('1 ROPE', YELLOW), (' = POORI LIFT', WHITE)], [('KA WAZAN', WHITE)]], 360, 150, 50, t_in=22)]
    if k == 5:
        return [label([[('GOVERNOR', ORANGE)]], 360, 130, 68, t_in=12)]
    if k == 6:
        return [label([[('TEZ SPEED', WHITE)], [('WEIGHTS BAHAR', ORANGE)]], 360, 110, 50, t_in=20)]
    if k == 7:
        return [label([[('RASSI LOCK', ORANGE)]], 548, 612, 44, t_in=18)]
    if k == 8:
        return [label([[('GOVERNOR ROPE', WHITE)]], 470, 215, 38, leader=(600, 275, 624, 400), t_in=8),
                label([[('SAFETY BRAKE', ORANGE)]], 420, 930, 50, leader=(450, 920, 468, 815), t_in=30)]
    if k == 9:
        return [label([[('GUIDE RAIL', WHITE)]], 360, 150, 44, leader=(360, 215, 360, 330), t_in=6),
                label([[('BRAKE WEDGE', ORANGE)]], 360, 960, 50, leader=(300, 950, 300, 735), t_in=26)]
    if k == 10:
        return [label([[('KUCH HI FEET MEIN', WHITE)], [('RUK GAYI', YELLOW)]], 400, 120, 46, t_in=30)]
    if k == 11:
        return [label([[('1854', YELLOW)], [('NEW YORK', WHITE)]], 520, 120, 58, t_in=10),
                label([[('ELISHA OTIS', WHITE)]], 500, 760, 40, leader=(470, 750, 400, 640), t_in=50)]
    return []


_labels_default = labels_for


def labels_for(k):
    L = _labels_default(k)
    for lab, t in zip(L, PLAN_TIN.get(str(k), [])):
        lab['t_in'] = t
    return L


def encode(k, n):
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, 'shot%02d.tmp.mp4' % k); final = os.path.join(OUT, 'shot%02d.mp4' % k)
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS),
           '-i', '-', '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    labels = labels_for(k)
    picks = {0, n // 3, 2 * n // 3, n - 1}
    kept = []
    for i, fr in enumerate(SHOTS[k](n)):
        out = look(fr, SEP.get(k, 0.0))
        out = draw_labels(out, labels, i, n)
        u8 = (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)
        pr.stdin.write(u8.tobytes())
        if ARGS.sheet and i in picks:
            kept.append(u8[::2, ::2])
    pr.stdin.close()
    if pr.wait() != 0:
        raise SystemExit('ffmpeg failed on shot %d' % k)
    os.replace(tmp, final)
    if kept:
        Image.fromarray(np.concatenate(kept, 1)).save(os.path.join(OUT, 'sheet%02d.png' % k))
    print('shot %2d  %3d frames  %.2f s' % (k, n, n / FPS), flush=True)


todo = ARGS.only or sorted(SHOTS)
for k in todo:
    encode(k, DUR[k])
if all(os.path.exists(os.path.join(OUT, 'shot%02d.mp4' % k)) for k in SHOTS):
    lst = os.path.join(OUT, 'list.txt')
    with open(lst, 'w') as fh:
        for k in sorted(SHOTS):
            fh.write("file '%s'\n" % os.path.join(OUT, 'shot%02d.mp4' % k))
    tmp = os.path.join(OUT, 'joined.tmp.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy',
                    '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, os.path.join(OUT, ARGS.name))
    print('joined ->', os.path.join(OUT, ARGS.name), sum(DUR.values()), 'frames')
