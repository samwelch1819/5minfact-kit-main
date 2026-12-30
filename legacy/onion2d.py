#!/usr/bin/env python3
"""2D Short: 'Pyaaz kaatte hi aansu kyun nikal aate hain?' Every frame is drawn with OpenCV shapes
(no 3D render, no AI video). 1080x1920, 30 fps, one mp4 per shot, then joined.

  python3 onion2d.py --sheet          check sheets with three frames per shot
  python3 onion2d.py                  render all shots and join
  python3 onion2d.py --only 3 4       re-render some shots, then join
  python3 onion2d.py --plan plan.json per-shot lengths in frames, e.g. {"dur": {"1": 84}}
"""
import cv2, numpy as np, math, random, os, sys, subprocess, json, time, argparse, traceback
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
SH = 4; SC = 1 << SH
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
FONT = os.environ.get('FIVEMIN_FONT') or os.path.join(HERE, '..', 'assets', 'fonts', 'Inter-Black.otf')
DUR = {k: 90 for k in range(1, 12)}; DUR[12] = 120


def C(h):
    h = h.lstrip('#')
    return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def back(t):
    t = clamp(t)
    return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2


INK, WHITE = C('#0B1220'), C('#FFFFFF')
SKIN, SKIN_D, HAIR, SHIRT, TIE, APRON = C('#C98A5E'), C('#A96E45'), C('#17171B'), C('#3F7FE0'), C('#8B1E2D'), C('#F4F1EA')
ONION, ON_M, ON_L, ON_XL = C('#8E2A5B'), C('#C24D86'), C('#F3C3D8'), C('#FBE3EE')
KNIFE, KNIFE_L, HANDLE = C('#C5D0DB'), C('#EEF3F7'), C('#3A2A20')
BOARD, BOARD_L = C('#B98443'), C('#D8A765')
BLUE, BLUE_D, GREEN, GREEN_D = C('#3BA0FF'), C('#1F6FCC'), C('#3DD68C'), C('#1E9E60')
YEL, YEL2, GAS, GAS_L, TEAR, RED = C('#FFE98A'), C('#FFD23F'), C('#FF8A1F'), C('#FFC27A'), C('#8FD3FF'), C('#FF3B3B')
T_WHITE, T_YEL, T_ORANGE, T_BLUE, T_GREEN, T_RED, T_TEAR = (255, 255, 255, 255), (255, 212, 60, 255), (255, 140, 36, 255), (90, 175, 255, 255), (70, 225, 150, 255), (255, 80, 80, 255), (150, 215, 255, 255)


def P(pts):
    return (np.asarray(pts, np.float64) * SC).round().astype(np.int32)


def ip(x, y):
    return (int(round(x * SC)), int(round(y * SC)))


def poly(f, pts, c):
    cv2.fillPoly(f, [P(pts)], c, cv2.LINE_AA, SH)


def circ(f, x, y, r, c, w=-1):
    cv2.circle(f, ip(x, y), int(round(max(r, 0.2) * SC)), c, int(w), cv2.LINE_AA, SH)


def ell(f, x, y, rx, ry, c, ang=0, a0=0, a1=360, w=-1):
    cv2.ellipse(f, ip(x, y), (int(round(max(rx, 0.2) * SC)), int(round(max(ry, 0.2) * SC))), ang, a0, a1, c, int(w), cv2.LINE_AA, SH)


def line(f, p0, p1, c, w=4):
    cv2.line(f, ip(*p0), ip(*p1), c, max(1, int(round(w))), cv2.LINE_AA, SH)


def path(f, pts, c, w=4, closed=False):
    cv2.polylines(f, [P(pts)], closed, c, max(1, int(round(w))), cv2.LINE_AA, SH)


def rrect(f, x, y, w, h, r, c):
    r = max(1.0, min(r, w / 2, h / 2)); pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for k in range(7):
            a = math.radians(a0 + 15 * k); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(f, pts, c)


def bez(p0, p1, p2, p3, n=28, t1=1.0):
    out = []
    for k in range(n + 1):
        t = t1 * k / n; u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def alpha(f, a, fn):
    if a <= 0:
        return
    ov = f.copy(); fn(ov)
    cv2.addWeighted(ov, a, f, 1 - a, 0, f)


_G = np.zeros((H, W, 3), np.uint8)


def glow(f, fn, sigma=22, k=1.0):
    _G[:] = 0; fn(_G)
    small = cv2.resize(_G, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), sigma / 4)
    cv2.addWeighted(f, 1.0, cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR), k, 0, f)


_grad = {}


def grad(top, bot):
    key = (top, bot)
    if key not in _grad:
        a, b = np.float32(C(top)), np.float32(C(bot))
        u = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        _grad[key] = np.broadcast_to(a + (b - a) * u, (H, W, 3)).astype(np.uint8).copy()
    return _grad[key]


def cam(f, z=1.0, cx=W / 2, cy=H / 2, dx=0.0, dy=0.0):
    M = np.float32([[z, 0, (1 - z) * cx + dx], [0, z, (1 - z) * cy + dy]])
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def drop(f, x, y, r, c):
    poly(f, [(x - r * 0.86, y - r * 0.5), (x, y - r * 2.2), (x + r * 0.86, y - r * 0.5)], c)
    circ(f, x, y, r, c); circ(f, x - r * 0.3, y - r * 0.25, r * 0.22, WHITE)


def star(f, x, y, r, c, rot=0.0):
    pts = [(x + (r if k % 2 == 0 else r * 0.3) * math.cos(rot + k * math.pi / 4), y + (r if k % 2 == 0 else r * 0.3) * math.sin(rot + k * math.pi / 4)) for k in range(8)]
    poly(f, pts, c)


_lab = {}


def label(f, i, key, lines, cx, y, size, t_in, t_out=None, leader=None):
    a = clamp((i - t_in + 1) / 6.0)
    if t_out is not None:
        a *= clamp((t_out - i) / 6.0)
    if a <= 0:
        return
    if key not in _lab:
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); font = ImageFont.truetype(FONT, size)
        ink = (8, 10, 16, 255)
        if leader:
            x0, y0, x1, y1 = leader
            d.line((x0, y0, x1, y1), fill=ink, width=13); d.ellipse((x1 - 15, y1 - 15, x1 + 15, y1 + 15), fill=ink)
            d.line((x0, y0, x1, y1), fill=(255, 255, 255, 255), width=6); d.ellipse((x1 - 10, y1 - 10, x1 + 10, y1 + 10), fill=(255, 255, 255, 255))
        yy = y
        for segs in lines:
            ws = [d.textlength(t, font=font) for t, c in segs]; x = cx - sum(ws) / 2
            for (t, c), wd in zip(segs, ws):
                d.text((x, yy), t, font=font, fill=c, stroke_width=max(6, size // 8), stroke_fill=ink); x += wd
            yy += int(size * 1.16)
        arr = np.asarray(im); ys, xs = np.where(arr[..., 3] > 0)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        _lab[key] = (y0, x0, arr[y0:y1, x0:x1, :3][..., ::-1].astype(np.float32), arr[y0:y1, x0:x1, 3:4].astype(np.float32) / 255.0)
    y0, x0, rgb, al = _lab[key]
    y0 = min(max(0, y0 + int((1 - a) * 20)), H - rgb.shape[0])
    roi = f[y0:y0 + rgb.shape[0], x0:x0 + rgb.shape[1]].astype(np.float32)
    f[y0:y0 + rgb.shape[0], x0:x0 + rgb.shape[1]] = (roi * (1 - al * a) + rgb * (al * a)).astype(np.uint8)


# ------------------------------------------------------------------ recurring drawings
def man(f, cx, cy, s=1.0, mood='calm', look=(0.0, 0.0), squint=0.0, red=0.0, tear=0.0, tt=0, apron=True):
    R = 170 * s
    rrect(f, cx - 330 * s, cy + 235 * s, 660 * s, 1700 * s, 150 * s, SHIRT)
    poly(f, [(cx - 72 * s, cy + 100 * s), (cx + 72 * s, cy + 100 * s), (cx + 64 * s, cy + 300 * s), (cx - 64 * s, cy + 300 * s)], SKIN_D)
    poly(f, [(cx - 130 * s, cy + 236 * s), (cx, cy + 345 * s), (cx - 24 * s, cy + 236 * s)], WHITE)
    poly(f, [(cx + 130 * s, cy + 236 * s), (cx, cy + 345 * s), (cx + 24 * s, cy + 236 * s)], WHITE)
    poly(f, [(cx - 28 * s, cy + 310 * s), (cx + 28 * s, cy + 310 * s), (cx + 42 * s, cy + 540 * s), (cx, cy + 590 * s), (cx - 42 * s, cy + 540 * s)], TIE)
    if apron:
        line(f, (cx - 160 * s, cy + 250 * s), (cx - 120 * s, cy + 470 * s), APRON, 24 * s)
        line(f, (cx + 160 * s, cy + 250 * s), (cx + 120 * s, cy + 470 * s), APRON, 24 * s)
        rrect(f, cx - 220 * s, cy + 450 * s, 440 * s, 1500 * s, 46 * s, APRON)
    circ(f, cx, cy, R * 1.03, HAIR)
    ell(f, cx, cy + R * 0.17, R * 0.95, R * 0.90, SKIN)
    ell(f, cx + R * 0.12, cy - R * 0.80, R * 0.60, R * 0.25, HAIR, -8)
    circ(f, cx - R * 1.0, cy + R * 0.14, R * 0.2, SKIN); circ(f, cx + R * 1.0, cy + R * 0.14, R * 0.2, SKIN)
    brow = {'calm': 0.0, 'cry': 0.45, 'worry': 0.35, 'happy': -0.15}[mood]
    for sx in (-1, 1):
        ex, ey = cx + sx * R * 0.38, cy + R * 0.12
        ry = max(R * 0.23 * (1 - 0.82 * squint), 3 * s)
        ell(f, ex, ey, R * 0.22, ry, mix(WHITE, C('#FFB0B0'), red))
        if squint < 0.8:
            pr = min(R * 0.105, ry * 0.85)
            circ(f, ex + look[0] * R * 0.08, ey + look[1] * R * 0.07, pr, INK)
            circ(f, ex + look[0] * R * 0.08 + pr * 0.35, ey + look[1] * R * 0.07 - pr * 0.35, pr * 0.3, WHITE)
        line(f, (ex - sx * R * 0.22, ey - R * 0.40 - brow * R * 0.26), (ex + sx * R * 0.24, ey - R * 0.38 + brow * R * 0.10), HAIR, 20 * s)
    alpha(f, 0.35, lambda o: (ell(o, cx - R * 0.58, cy + R * 0.42, R * 0.17, R * 0.10, C('#E86A5A')), ell(o, cx + R * 0.58, cy + R * 0.42, R * 0.17, R * 0.10, C('#E86A5A'))))
    if mood == 'happy':
        ell(f, cx, cy + R * 0.46, R * 0.36, R * 0.26, C('#5A1420'), 0, 0, 180)
        ell(f, cx, cy + R * 0.46, R * 0.31, R * 0.10, WHITE, 0, 0, 180)
    elif mood == 'cry':
        ell(f, cx, cy + R * 0.60, R * 0.20, R * 0.13, C('#5A1420'))
    elif mood == 'worry':
        ell(f, cx, cy + R * 0.66, R * 0.18, R * 0.10, INK, 0, 190, 350, w=11 * s)
    else:
        ell(f, cx, cy + R * 0.50, R * 0.20, R * 0.10, INK, 0, 15, 165, w=11 * s)
    if tear > 0:
        for sx in (-1, 1):
            ex, ey = cx + sx * R * 0.42, cy + R * 0.30
            ln = R * (0.35 + 0.95 * tear)
            alpha(f, 0.8, lambda o: line(o, (ex, ey), (ex + sx * R * 0.05, ey + ln), TEAR, 22 * s))
            ph = (tt * 0.04 + (0.0 if sx < 0 else 0.5)) % 1.0
            drop(f, ex + sx * R * 0.05 * ph, ey + ln * ph + R * 0.18, R * 0.09, TEAR)


def onion_face(f, x, y, r, pale=False):
    cols = [C('#E9DDB9'), C('#F7EFD9'), C('#EFE4C2'), C('#FBF5E3'), C('#EADDB8')] if pale else [ON_L, ON_XL, C('#F0B4CF'), ON_XL, C('#E9A6C6')]
    circ(f, x, y, r, C('#CDBE8E') if pale else ONION)
    for k, c in enumerate(cols):
        circ(f, x, y, r * (0.92 - 0.18 * k), c)
        circ(f, x, y, r * (0.92 - 0.18 * k), C('#D9CCA0') if pale else ON_M, w=3)


def bulb(cx, cy, rx, ry, n=60):
    pts = []
    for k in range(n):
        th = -math.pi + 2 * math.pi * k / n
        pts.append((cx + rx * math.sin(th), cy - ry * math.cos(th) - 0.30 * ry * math.exp(-(th / 0.30) ** 2)))
    return pts


def kitchen_back(f, pan=0.0):
    f[:] = grad('#F7E0B8', '#ECC690')
    rrect(f, 70, 230 - pan, 340, 440, 26, WHITE); rrect(f, 90, 250 - pan, 300, 400, 14, C('#BDE6FF'))
    line(f, (240, 250 - pan), (240, 650 - pan), WHITE, 16); line(f, (90, 450 - pan), (390, 450 - pan), WHITE, 16)
    circ(f, 170, 330 - pan, 44, C('#FFF6C9'))
    for k in range(9):
        rrect(f, 6 + 120 * k, 1170 - pan, 108, 108, 12, C('#FBEBCF'))
    line(f, (760, 330 - pan), (1000, 330 - pan), C('#8A5A33'), 20)
    for k, c in enumerate(('#D9534F', '#F0AD4E', '#5CB85C')):
        rrect(f, 780 + 72 * k, 230 - pan, 54, 92, 12, C(c))


def kitchen_front(f, pan=0.0, top=1330):
    poly(f, [(0, top - pan), (W, top - pan), (W, H + 900), (0, H + 900)], C('#7A4E2D'))
    line(f, (0, top - pan), (W, top - pan), C('#9C6A40'), 16)


def clamp_enzyme(f, x, y, r, open_deg, rot=180.0, eye=True):
    a0, a1 = rot + open_deg / 2, rot + 360 - open_deg / 2
    pts = [(x, y)] + [(x + r * math.cos(math.radians(a0 + (a1 - a0) * k / 40)), y + r * math.sin(math.radians(a0 + (a1 - a0) * k / 40))) for k in range(41)]
    poly(f, pts, BLUE); path(f, pts, BLUE_D, 9, True)
    if eye:
        ea = math.radians(rot + 115)
        circ(f, x + r * 0.50 * math.cos(ea), y + r * 0.50 * math.sin(ea), r * 0.17, WHITE)
        circ(f, x + r * 0.50 * math.cos(ea) - r * 0.05, y + r * 0.50 * math.sin(ea), r * 0.085, INK)


def funnel_enzyme(f, x, y, s=1.0, rot=0.0, sealed=False):
    base = [(-150, -120), (10, -44), (130, -44), (130, 44), (10, 44), (-150, 120)]
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = [(x + (px * ca - py * sa) * s, y + (px * sa + py * ca) * s) for px, py in base]
    poly(f, pts, GREEN); path(f, pts, GREEN_D, 9, True)
    ex, ey = x + (-40 * ca + 0 * sa) * s, y + (-40 * sa) * s - 46 * s
    circ(f, ex, ey, 24 * s, WHITE); circ(f, ex + 6 * s, ey, 12 * s, INK)
    if sealed:
        tx, ty = x + 130 * ca * s, y + 130 * sa * s
        circ(f, tx, ty, 62 * s, RED); line(f, (tx - 30 * s, ty - 30 * s), (tx + 30 * s, ty + 30 * s), WHITE, 16 * s); line(f, (tx - 30 * s, ty + 30 * s), (tx + 30 * s, ty - 30 * s), WHITE, 16 * s)


def gas_puffs(f, pts, r=34, k=1.0, core=True):
    """Orange gas: soft puffs at the given (x, y, size, strength) points, blended as haze so it stays orange on any colour."""
    m = np.zeros((H // 4, W // 4), np.uint8)
    for (x, y, sz, a) in sorted(pts, key=lambda q: q[3]):
        if a > 0.02:
            cv2.circle(m, (int(x / 4), int(y / 4)), max(1, int(r * sz / 4)), int(255 * min(1.0, a)), -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 5.0)
    ys, xs = np.where(m > 2)
    if len(ys) == 0:
        return
    y0, y1, x0, x1 = ys.min() * 4, (ys.max() + 1) * 4, xs.min() * 4, (xs.max() + 1) * 4
    al = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)[y0:y1, x0:x1].astype(np.float32) * (0.95 * k / 255.0)
    al = np.minimum(al, 0.93)[..., None]
    roi = f[y0:y1, x0:x1].astype(np.float32)
    f[y0:y1, x0:x1] = (roi * (1 - al) + np.float32(mix(GAS, GAS_L, 0.2)) * al).astype(np.uint8)
    if core:
        for (x, y, sz, a) in pts:
            if a > 0.35:
                circ(f, x, y, r * sz * 0.45, mix(GAS, GAS_L, 0.45))


def lid_line(x, lid):
    u = clamp((x - 540) / 440.0, -1.0, 1.0)
    return 900 - (250 - 460 * lid) * math.sqrt(1 - u * u)


def eye_big(f, i, lid=0.1, red=0.0, tearfilm=0.0, wash=None):
    """Close-up eye centred on (540, 900). lid 0 = wide open, 1 = shut; wash = x of the tear front."""
    f[:] = C('#C98A5E')
    alpha(f, 0.22, lambda o: (ell(o, 540, 1500, 760, 420, C('#B37448')), ell(o, 540, 330, 700, 260, C('#DDA27A'))))
    bg = f.copy()
    cx, cy, a, b = 540, 900, 440, 250
    top = [(cx + a * math.cos(math.pi - math.pi * k / 40), cy - b * math.sin(math.pi * k / 40)) for k in range(41)]
    bot = [(cx + a * math.cos(math.pi * k / 40), cy + b * 0.82 * math.sin(math.pi * k / 40)) for k in range(41)]
    poly(f, top + bot, mix(WHITE, C('#FFC4C4'), red * 0.8))
    if red > 0:
        rnd = random.Random(4)
        for sx in (-1, 1):
            for v in range(5):
                x0, y0 = cx + sx * a * 0.96, cy + rnd.uniform(-30, 40)
                ln = (90 + 60 * rnd.random()) * red
                path(f, [(x0 - sx * ln * q / 6, y0 + 14 * math.sin(q * 1.3 + v) + (v - 2) * 12 * q / 6) for q in range(7)], C('#E0524A'), 4)
    circ(f, cx, cy + 10, 205, C('#5B3317')); circ(f, cx, cy + 10, 188, C('#8A5426'))
    for k in range(28):
        an = 2 * math.pi * k / 28
        line(f, (cx + 95 * math.cos(an), cy + 10 + 95 * math.sin(an)), (cx + 180 * math.cos(an), cy + 10 + 180 * math.sin(an)), C('#6E4019'), 5)
    circ(f, cx, cy + 10, 88, INK); ell(f, cx + 62, cy - 52, 44, 30, WHITE, -30); circ(f, cx - 58, cy + 70, 16, WHITE)
    if tearfilm > 0:
        alpha(f, 0.55 * tearfilm, lambda o: poly(o, bot + [(cx + a * math.cos(math.pi * k / 40), cy + b * (0.82 - 0.30 * tearfilm) * math.sin(math.pi * k / 40)) for k in range(40, -1, -1)], TEAR))
    if wash is not None:
        xs = np.arange(W, dtype=np.float32)
        acol = np.where(xs < wash, 0.0, np.where(xs < wash + 170, 0.58, np.clip(0.58 - (xs - wash - 170) / 220.0 * 0.46, 0.12, 0.58))).astype(np.float32)[None, :, None]
        roi = f[640:1120].astype(np.float32)
        f[640:1120] = (roi * (1 - acol) + np.float32(TEAR) * acol).astype(np.uint8)
        if 110 < wash < 975:
            u = (wash - cx) / a; hh = b * math.sqrt(max(0.0, 1 - u * u))
            path(f, [(wash + 14 * math.sin(k * 1.2 + i * 0.35), cy - hh + hh * 1.82 * k / 16) for k in range(17)], WHITE, 10)
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [P(top + bot)], 255, cv2.LINE_8, SH)
    keep = m == 0
    f[keep] = bg[keep]
    lid_curve = [(cx + a * math.cos(math.pi - math.pi * k / 40), cy - (b - 2 * b * 0.92 * lid) * math.sin(math.pi * k / 40)) for k in range(41)]
    m[:] = 0
    cv2.fillPoly(m, [P(top + lid_curve[::-1])], 255, cv2.LINE_8, SH)
    sel = m > 0
    f[sel] = (bg[sel].astype(np.float32) * 0.4 + np.float32(C('#B97A4E')) * 0.6).astype(np.uint8)
    path(f, top, C('#A96E45'), 7)
    path(f, lid_curve, C('#3A2114'), 16)
    for k in range(6, 36, 3):
        x, y = lid_curve[k]
        line(f, (x, y), (x + (k - 20) * 2.2, y - 46), C('#3A2114'), 7)
    path(f, bot, C('#8A5A3C'), 9)
    path(f, [(cx - a * 0.9 + 2 * a * 0.9 * k / 30, cy - b - 170 - 60 * math.sin(math.pi * k / 30)) for k in range(31)], C('#2A1A12'), 46)


# ------------------------------------------------------------------ the twelve shots
def s01(f, i, n):
    kitchen_back(f)
    chop = abs(math.sin(i / 34 * math.pi * 3)) if i < 34 else 0.0
    cry = sm((i - 28) / 24)
    flinch = math.sin(clamp((i - 32) / 16) * math.pi) * 26
    hx, hy = 600, 770 - flinch
    man(f, hx, hy, 1.0, 'cry' if cry > 0.3 else 'calm', (-0.5, 0.9 - 0.5 * cry), squint=0.72 * cry, red=cry, tear=cry, tt=i)
    kitchen_front(f)
    rrect(f, 150, 1470, 780, 330, 46, BOARD); rrect(f, 150, 1450, 780, 310, 46, BOARD_L)
    onion_face(f, 440, 1580, 112)
    ell(f, 720, 1650, 128, 118, ONION, 0, 180, 360); ell(f, 700, 1600, 60, 40, ON_M, -20, 180, 360)
    for k in range(3):
        ell(f, 250 + 34 * k, 1660 - 6 * k, 46, 20, ON_L, -12); ell(f, 250 + 34 * k, 1660 - 6 * k, 46, 20, ON_M, -12, w=4)
    ky = 1310 + 170 * chop
    line(f, (350, 1160), (380, ky + 20), SHIRT, 96); circ(f, 385, ky + 40, 58, SKIN)
    rrect(f, 350, ky + 12, 150, 50, 20, HANDLE)
    poly(f, [(490, ky + 2), (830, ky + 24), (790, ky + 84), (490, ky + 72)], KNIFE); line(f, (490, ky + 72), (790, ky + 84), KNIFE_L, 7)
    w = sm((i - 50) / 16)
    lx, ly = lerp((800, 1500), (hx + 165, hy + 105), w)
    line(f, (860, 1160), (lx + 34, ly + 44), SHIRT, 96); circ(f, lx, ly, 58, SKIN)
    return cam(f, 1 + 0.10 * sm((i - 28) / max(1, n - 28)), 600, 840)


def s02(f, i, n):
    f[:] = grad('#14263F', '#0A1321')
    glow(f, lambda o: ell(o, 540, 1000, 430, 520, C('#23395C')), 90, 1.0)
    rrect(f, 60, 1560, 960, 90, 30, BOARD_L); rrect(f, 60, 1610, 960, 60, 30, BOARD)
    cx, cy = 540, 1010
    z = 1 + 0.04 * sm(i / n)
    cols = [ONION, ON_L, C('#E59ABF'), ON_XL, C('#F0B4CF'), C('#FFF4F8')]
    for k, c in enumerate(cols):
        sc = (1 - 0.155 * k) * z
        pts = bulb(cx, cy + 40 * k * 0.5, 390 * sc, 470 * sc)
        poly(f, pts, c); path(f, pts, ON_M if k else C('#5E1A3B'), 5, True)
    for k in range(5):
        line(f, (cx - 40 + 20 * k, cy + 470 * z), (cx - 70 + 35 * k, cy + 530 * z), C('#E8D9B5'), 6)
    rnd = random.Random(2)
    for k in range(1, 5):                      # sealed bubbles in neat rows between the layers
        rr = (1 - 0.155 * (k - 0.5)) * z
        m = 15 - 2 * k
        for j in range(m):
            th = -2.25 + 4.5 * j / (m - 1)
            x = cx + 390 * rr * math.sin(th) + math.sin(i * 0.035) * 5 * k
            y = cy + 20 * k - 470 * rr * math.cos(th) - 0.30 * 470 * rr * math.exp(-(th / 0.30) ** 2)
            pr = 15 + 1.6 * math.sin(i * 0.12 + j + k)
            c = BLUE if (j + k) % 2 else YEL2
            glow_c = mix((0, 0, 0), c, 0.5)
            circ(f, x, y, pr + 5, WHITE); circ(f, x, y, pr, c)
    alpha(f, 0.25, lambda o: ell(o, cx - 170, cy - 150, 60, 170, WHITE, 18))
    label(f, i, 's2a', [[('SAABUT PYAAZ MEIN', T_WHITE)], [('GAS', T_ORANGE), (' HAI HI NAHI', T_WHITE)]], 540, 190, 86, 14)
    return f


def s03(f, i, n):
    f[:] = grad('#3D1632', '#2A0F24')
    yb = -150 + 1650 * sm((i - 6) / 62)                       # blade tip
    cw, ch = 196, 128
    rnd = random.Random(7)
    juice = []
    for r in range(13):
        for c in range(7):
            x = -110 + c * (cw + 12) + (0 if r % 2 else (cw + 12) / 2); y = 330 + r * (ch + 12)
            seed = rnd.random()
            cut = abs(x + cw / 2 - 540) < cw / 2 + 62
            b = clamp((yb - (y - 30)) / 150) if cut else 0.0
            sx = (1 if x + cw / 2 >= 540 else -1)
            ox = sx * 46 * b
            if b > 0:
                age = (yb - (y - 30)) / 26.0
                for q in range(5):
                    a = seed * 6.28 + q * 1.3
                    juice.append((x + cw / 2 + sx * (40 + 9 * age * (1 + 0.3 * q)), y + ch / 2 + math.sin(a) * 40 + 0.5 * age * age, 10 + 4 * (q % 3), clamp(1 - age / 40)))
            body = C('#F7D3E3') if b == 0 else mix(C('#F7D3E3'), C('#E9A9C7'), b)
            rrect(f, x + ox, y, cw * (1 - 0.18 * b), ch, 26, C('#C7699A')); rrect(f, x + ox + 7, y + 7, cw * (1 - 0.18 * b) - 14, ch - 14, 20, body)
            if b < 0.4:
                rrect(f, x + ox + 22, y + 22, cw * 0.52, ch - 44, 16, C('#FDEFF5'))
                circ(f, x + ox + 60, y + ch / 2, 15, YEL2); circ(f, x + ox + cw - 42, y + ch / 2 + 14, 13, BLUE)
            else:
                t2 = (b - 0.4) / 0.6
                circ(f, x + ox + 60 + sx * 60 * t2, y + ch / 2 + 46 * t2, 15, YEL2); circ(f, x + ox + cw - 42 + sx * 80 * t2, y + ch / 2 - 30 * t2, 13, BLUE)
    for (x, y, r, a) in juice:
        if a > 0:
            alpha(f, 0.0, lambda o: None)
            circ(f, x, y, r * a, C('#FFEAF3'))
    poly(f, [(540, yb), (386, yb - 640), (386, yb - 2600), (694, yb - 2600), (694, yb - 640)], KNIFE)
    poly(f, [(540, yb), (386, yb - 640), (386, yb - 2600), (540, yb - 2600)], KNIFE_L)
    line(f, (540, yb), (540, yb - 2600), C('#9AA7B4'), 5)
    label(f, i, 's3a', [[('CELLS ', T_WHITE), ('PHAT-TE', T_YEL), (' HAIN', T_WHITE)]], 540, 1380, 84, 30)
    return cam(f, 1.0, dx=random.Random(i).uniform(-5, 5) * (1 if 6 < i < 68 else 0), dy=0)


def micro_bg(f, a='#4A1B3D', b='#2C1026'):
    f[:] = grad(a, b)
    alpha(f, 0.16, lambda o: (rrect(o, -160, 1180, 560, 420, 90, C('#F7D3E3')), rrect(o, -120, 1640, 620, 420, 90, C('#F7D3E3')), rrect(o, 760, 1500, 520, 460, 90, C('#F7D3E3'))))
    alpha(f, 0.12, lambda o: ell(o, 520, 1050, 560, 420, C('#FFE9F3')))


def molecules(f, i, n=12, seed=3, col=YEL):
    rnd = random.Random(seed)
    for k in range(n):
        x0, y0, ph = rnd.uniform(80, 1000), rnd.uniform(420, 1500), rnd.uniform(0, 6.28)
        x = x0 + 46 * math.sin(i * 0.03 + ph); y = y0 + 38 * math.cos(i * 0.026 + ph * 1.7)
        circ(f, x, y, 26, C('#E5C955')); circ(f, x, y, 21, col); circ(f, x - 7, y - 7, 6, WHITE)


def s04(f, i, n):
    micro_bg(f)
    molecules(f, i)
    t = sm(i / 60)
    x1, y1 = lerp((-200, 1380), (360, 760), t); x2, y2 = lerp((-320, 1640), (720, 1160), sm((i - 8) / 62))
    clamp_enzyme(f, x1, y1 + 14 * math.sin(i * 0.11), 150, 50 + 12 * math.sin(i * 0.2), 200)
    funnel_enzyme(f, x2, y2 + 14 * math.sin(i * 0.1 + 1), 1.15, -12)
    label(f, i, 's4a', [[('ENZYME 1', T_BLUE)]], 420, 420, 78, 40, leader=(400, 520, 370, 620))
    label(f, i, 's4b', [[('ENZYME 2', T_GREEN)]], 700, 1420, 78, 56, leader=(700, 1410, 720, 1310))
    return f


def s05(f, i, n):
    f[:] = grad('#0F3D46', '#092930')
    ex, ey, r = 400, 900, 190
    op = 56.0; drops = []
    for c in range(3):
        t0 = 4 + 26 * c
        k = i - t0
        if 0 <= k < 17:                                        # a molecule travels into the clamp
            x = -90 + (ex - 110 + 90) * sm(k / 16)
            circ(f, x, ey, 46, C('#E5C955')); circ(f, x, ey, 39, YEL); circ(f, x - 12, ey - 12, 10, WHITE)
        if 15 <= k < 26:
            op = 56 - 50 * math.sin(clamp((k - 15) / 10) * math.pi)
        if k >= 19:                                            # the droplet it releases flies to the pile
            q = sm((k - 19) / 20)
            px, py = 700 + 78 * (c - 1), 1210 - 26 * (c % 2)
            x, y = lerp((ex + r, ey), (px, py), q)
            drops.append((x, y - 190 * math.sin(q * math.pi)))
    clamp_enzyme(f, ex, ey, r, max(op, 4), 180)
    for (x, y) in drops:
        drop(f, x, y, 34, YEL2)
    label(f, i, 's5a', [[('SULPHUR WALA', T_WHITE)], [('ACID', T_YEL)]], 640, 1300, 78, 34, leader=(680, 1296, 700, 1258))
    return f


def s06(f, i, n):
    f[:] = grad('#0F3D46', '#092930')
    fx, fy, s = 430, 1080, 1.5
    for j in range(12):                                        # droplets stream into the wide end
        k = (i - 9 * j)
        if 0 <= k < 22:
            x, y = lerp((-60, 1260 - 8 * (j % 3)), (fx - 150, fy + 10), sm(k / 21))
            drop(f, x, y - 60 * math.sin(k / 21 * math.pi), 30, YEL2)
    sx, sy = fx + 130 * s, fy
    pts = []
    for j in range(60):                                        # orange puffs leave the narrow end and rise
        age = i - 14 - 2.2 * j
        if age <= 0:
            continue
        rnd = random.Random(j)
        x = sx + 60 * (1 - math.exp(-age / 14)) + 70 * math.sin(age * 0.07 + rnd.uniform(0, 6.28)) * min(1, age / 30)
        y = sy - 13.0 * age - 0.05 * age * age
        if y < -120:
            continue
        pts.append((x, y, 0.7 + min(1.6, age / 22), clamp(1.15 - age / 110)))
    gas_puffs(f, pts, 40)
    funnel_enzyme(f, fx, fy, s, 0)
    label(f, i, 's6a', [[('AANSU', T_WHITE)], [('WALI', T_WHITE)], [('GAS', T_ORANGE)]], 250, 400, 92, 30)
    return f


def s07(f, i, n):
    pan = 760 * (1 - sm((i - 8) / (n - 30)))
    arrive = sm((i - (n - 34)) / 14)
    kitchen_back(f, pan - 200)
    hx, hy = 640, 780 - pan + 760 * 0.0
    hy = 900 - pan + 0
    man(f, hx, hy, 0.95, 'worry' if arrive > 0.2 else 'calm', (-0.6, 0.9), squint=0.7 * math.sin(clamp((i - (n - 22)) / 10) * math.pi), red=arrive, tear=0.6 * sm((i - (n - 12)) / 10), tt=i)
    kitchen_front(f, pan, 2190)
    rrect(f, 60, 2300 - pan, 720, 300, 46, BOARD); rrect(f, 60, 2280 - pan, 720, 290, 46, BOARD_L)
    onion_face(f, 300, 2400 - pan, 120)
    ell(f, 560, 2470 - pan, 120, 108, ONION, 0, 180, 360)
    for sx_, hx_ in ((-1, 170), (1, 760)):
        line(f, (hx + sx_ * 270, hy + 430), (hx_, 2240 - pan), SHIRT, 92); circ(f, hx_, 2262 - pan, 56, SKIN)
    curve = bez((300, 2330), (120, 1900), (560, 1500), (590, 930), 60)
    head = sm((i - 2) / (n - 36)) * 60
    pts = []
    for k, (x, y) in enumerate(curve):
        if k <= head:
            w = math.sin(i * 0.12 + k * 0.5)
            pts.append((x + 26 * w, y - pan, 0.75 + 0.5 * (k % 3) / 2, clamp(0.95 - 0.5 * (head - k) / 60)))
    gas_puffs(f, pts, 40, 1.15, core=False)
    return f


def sparkle_pts():
    rnd = random.Random(11)
    return [(540 + rnd.uniform(-330, 330), 900 + rnd.uniform(-110, 150), rnd.uniform(0.7, 1.3), rnd.randint(18, 58)) for _ in range(16)]


def s08(f, i, n):
    lid = 0.10 + 0.40 * sm((i - 56) / 26)
    hit = sm((i - 22) / 30)
    eye_big(f, i, lid, red=hit, tearfilm=sm((i - 40) / 40))
    pts = []
    for j in range(26):
        rnd = random.Random(j)
        age = i - 1.6 * j
        if age <= 0 or age > 44:
            continue
        x0, y0 = rnd.uniform(-80, 120), rnd.uniform(1250, 1700)
        x1, y1 = 540 + rnd.uniform(-320, 320), 900 + rnd.uniform(-90, 140)
        q = sm(age / 30)
        pts.append((x0 + (x1 - x0) * q, y0 + (y1 - y0) * q - 80 * math.sin(q * math.pi), 0.9, clamp(1.2 - age / 40)))
    gas_puffs(f, pts, 38)
    for (x, y, sz, t0) in sparkle_pts():
        if i >= t0 and y > lid_line(x, lid) + 24:
            a = 0.6 + 0.4 * math.sin(i * 0.9 + x)
            star(f, x, y, 34 * sz * back((i - t0) / 6) * a, RED, i * 0.05); star(f, x, y, 15 * sz, C('#FFD0C4'), i * 0.05)
    label(f, i, 's8a', [[('GAS', T_ORANGE), (' + ', T_WHITE), ('PAANI', T_TEAR), (' = ', T_WHITE), ('ACID', T_RED)]], 540, 250, 84, 30)
    label(f, i, 's8b', [[('JALAN!', T_RED)]], 540, 1380, 110, 52)
    return cam(f, 1.0, dx=random.Random(i).uniform(-6, 6) * hit * (1 if i > 30 else 0), dy=0)


def s09(f, i, n):
    f[:] = grad('#101E36', '#0A1322')
    head = [(250, 700), (215, 830), (150, 990), (212, 1040), (196, 1110), (232, 1160), (270, 1290), (430, 1370), (600, 1380), (640, 1700), (1000, 1700), (1000, 1100)]
    poly(f, head, C('#223E5E')); circ(f, 620, 860, 440, C('#223E5E'))
    path(f, head[:10], C('#5E86AE'), 7); ell(f, 620, 860, 440, 440, C('#5E86AE'), 0, 172, 380, w=7)
    bx, by = 660, 760
    flash = math.sin(clamp((i - 34) / 14) * math.pi)
    ell(f, bx, by, 300, 215, mix(C('#F29FB5'), C('#FFE3EA'), flash)); ell(f, bx, by, 300, 215, C('#C96A86'), w=7)
    for k in range(7):
        ell(f, bx - 200 + 66 * k, by - 40 + 50 * math.sin(k * 1.7), 60, 46, C('#D9809A'), 20 * k, 20, 250, w=7)
    ell(f, bx + 170, by + 200, 90, 60, mix(C('#E58CA5'), C('#FFE3EA'), flash)); ell(f, bx + 170, by + 200, 90, 60, C('#C96A86'), w=6)
    ell(f, 305, 905, 60, 46, WHITE); circ(f, 290, 908, 26, C('#6E4019')); circ(f, 286, 908, 12, INK)
    gl = sm((i - 62) / 12)
    gx, gy = 380, 790
    if gl > 0:
        glow(f, lambda o: ell(o, gx, gy, 70, 46, mix((0, 0, 0), TEAR, gl * (0.75 + 0.25 * math.sin(i * 0.5)))), 30, 1.3)
    ell(f, gx, gy, 52, 30, mix(C('#3E8F9E'), TEAR, gl), -25)
    n1 = bez((330, 905), (430, 980), (500, 930), (560, 830), 30)
    n2 = bez((540, 760), (470, 700), (420, 720), (385, 785), 30)
    path(f, n1, C('#7A6A2A'), 7); path(f, n2, C('#7A6A2A'), 7)
    for nerve, a0, a1 in ((n1, 10, 36), (n2, 44, 64)):
        q = (i - a0) / (a1 - a0)
        if 0 <= q <= 1:
            x, y = nerve[int(q * 30)]
            tail = nerve[max(0, int(q * 30) - 8):int(q * 30) + 1]
            glow(f, lambda o: (path(o, tail, C('#FFE066'), 16), circ(o, x, y, 26, C('#FFF2A8'))), 20, 1.5)
            circ(f, x, y, 14, WHITE)
    if gl > 0:
        for k in range(3):
            ph = ((i - 62) * 0.045 + k / 3) % 1.0
            drop(f, 330 - 20 * ph, 850 + 150 * ph, 14, TEAR)
    label(f, i, 's9a', [[('DIMAAG KA HUKM', T_WHITE)]], 540, 210, 86, 26)
    label(f, i, 's9b', [[('AANSU BAHAO!', T_TEAR)]], 540, 1400, 96, 64)
    return f


def s10(f, i, n):
    wash = sm((i - 8) / 46)
    front = 1010 - 1410 * wash                                 # the tear front sweeps across the eye
    lid = 0.50 - 0.38 * sm((i - 30) / 40)
    eye_big(f, i, lid, red=1 - 0.8 * wash, tearfilm=1.0, wash=front)
    for (x, y, sz, t0) in sparkle_pts():
        if y < lid_line(x, lid) + 24:
            continue
        if x < front:
            star(f, x, y, 34 * sz * (0.8 + 0.2 * math.sin(i * 0.9 + x)), RED, i * 0.05); star(f, x, y, 15 * sz, C('#FFD0C4'), i * 0.05)
        elif x < front + 150:
            star(f, x - (x - front) * 0.6, y + (x - front) * 0.5, 34 * sz * clamp(1 - (x - front) / 150), RED, i * 0.05)
    roll = sm((i - 50) / 34)
    if roll > 0:
        alpha(f, 0.6, lambda o: line(o, (300, 1076), (292, 1076 + 440 * roll), TEAR, 26))
        drop(f, 292, 1106 + 440 * roll, 44, TEAR)
    label(f, i, 's10a', [[('AANSU ISE', T_TEAR)], [('DHO DETE HAIN', T_WHITE)]], 540, 210, 86, 22)
    return f


def rabbit(f, x, y, squeeze=False, flip=1):
    c1, c2 = C('#F3F0EA'), C('#D9D3C8')
    ell(f, x + flip * 120, y - 20, 170, 120, c1); circ(f, x + flip * 270, y - 30, 40, WHITE)
    ell(f, x + flip * 40, y + 90, 70, 30, c2); ell(f, x + flip * 200, y + 90, 80, 32, c2)
    for dx, an in ((-10, -18 * flip), (40, 8 * flip)):
        ell(f, x + flip * dx, y - 210, 34, 110, c1, an); ell(f, x + flip * dx, y - 205, 16, 80, C('#F4B6C0'), an)
    circ(f, x, y - 90, 96, c1)
    if squeeze:
        line(f, (x - flip * 50, y - 118), (x - flip * 20, y - 100), INK, 9); line(f, (x - flip * 50, y - 84), (x - flip * 20, y - 100), INK, 9)
    else:
        circ(f, x - flip * 30, y - 104, 15, INK); circ(f, x - flip * 34, y - 109, 5, WHITE)
    circ(f, x - flip * 92, y - 76, 13, C('#F28CA0'))


def s11(f, i, n):
    f[:] = grad('#FF9E5E', '#FFE9B8')
    glow(f, lambda o: circ(o, 770, 800, 240, C('#7A5A20')), 80, 1.2)
    circ(f, 770, 800, 170, C('#FFF4C6'))
    poly(f, [(0, 980), (260, 880), (560, 960), (860, 890), (1080, 950), (1080, 1300), (0, 1300)], C('#3F7D4E'))
    poly(f, [(0, 1080), (1080, 1040), (1080, 1300), (0, 1300)], C('#58A05F'))
    poly(f, [(0, 1250), (1080, 1230), (1080, 1920), (0, 1920)], C('#7B4A2A'))
    for r in range(4):
        for k in range(9):
            x, y = 40 + 130 * k + 30 * r, 1150 + 26 * r
            for d in (-16, 0, 16):
                line(f, (x, y + 50), (x + d, y - 30 + abs(d)), C('#2E7D3A'), 9)
    for k in range(6):
        line(f, (0, 1330 + 110 * k), (1080, 1310 + 110 * k), C('#6A3E22'), 14)
    ox, oy = 440, 1400
    for d, hgt in ((-70, 330), (-10, 420), (60, 360)):
        path(f, bez((ox, oy - 90), (ox + d * 0.4, oy - 200), (ox + d, oy - hgt + 80), (ox + d * 1.6, oy - hgt), 16), C('#3C9A4A'), 26)
    pts = bulb(ox, oy, 100, 120)
    poly(f, pts, C('#FBEFF5')); poly(f, [p for p in pts if p[1] < oy - 10] + [(ox + 100, oy - 10), (ox - 100, oy - 10)], ON_M); path(f, pts, ONION, 6, True)
    poly(f, [(0, 1470), (1080, 1470), (1080, 1920), (0, 1920)], C('#7B4A2A')); poly(f, [(290, 1470), (370, 1440), (510, 1440), (600, 1470)], C('#8A5633'))
    bite, puff = 26, 28
    if i < 20:
        rx = 1250 - 520 * sm(i / 20); ry = 1420 - 80 * abs(math.sin(i / 20 * math.pi * 2))
    elif i < 28:
        rx = 730 - 90 * math.sin(clamp((i - 20) / 6) * math.pi / 2); ry = 1420
    elif i < 36:
        q = (i - 28) / 8.0
        rx = 640 + 90 * sm(q); ry = 1420 - 70 * math.sin(q * math.pi)
    else:
        q = (i - 36) / 54.0
        rx = 730 + 720 * sm(q); ry = 1420 - 150 * abs(math.sin(q * math.pi * 3))
    away = i >= 42
    rabbit(f, rx + (240 if away else 0), ry, squeeze=28 <= i < 60, flip=-1 if away else 1)
    if i >= puff:
        age = i - puff
        cxp, cyp, rad = 545 - 1.2 * age, 1318 - 5.0 * age, 26 + 2.2 * age
        pts = [(cxp + rad * math.cos(k * 0.8), cyp + rad * 0.7 * math.sin(k * 0.8), 0.8 + age / 30, clamp(1.1 - age / 46)) for k in range(8)]
        gas_puffs(f, pts, 34)
    label(f, i, 's11a', [[('PYAAZ KA', T_WHITE)], [('HATHIYAR', T_ORANGE)]], 300, 250, 92, 34)
    return f


def s12(f, i, n):
    f[:] = grad('#EEF5FB', '#DCE9F4')
    line(f, (0, 560), (W, 560), C('#C3D5E5'), 14)
    for k, (x, c) in enumerate(((120, '#9AD0F5'), (250, '#B9E6C9'), (900, '#F6C1D1'))):
        poly(f, [(x - 28, 380), (x + 28, 380), (x + 28, 440), (x + 70, 548), (x - 70, 548), (x - 28, 440)], C(c)); line(f, (x - 34, 380), (x + 34, 380), C('#8FA6BA'), 9)
    grin = sm((i - 60) / 30)
    blink = math.sin(clamp((i - 52) / 8) * math.pi)
    man(f, 600, 760 + 26 * sm(i / 50), 0.92, 'happy' if grin > 0.2 else 'calm', (-0.7, 0.9), squint=0.85 * blink, apron=False)
    poly(f, [(0, 1290), (W, 1290), (W, H), (0, H)], C('#BFD5E7')); poly(f, [(0, 1290), (W, 1290), (W, 1340), (0, 1340)], C('#D7E6F2'))
    rrect(f, 60, 1430, 620, 300, 40, C('#E3E8EE')); rrect(f, 60, 1410, 620, 290, 40, WHITE)
    onion_face(f, 250, 1540, 104, pale=True)
    ell(f, 470, 1610, 112, 100, C('#EFE4C2'), 0, 180, 360); ell(f, 470, 1610, 112, 100, C('#CDBE8E'), 0, 180, 360, w=5)
    chop = abs(math.sin(i / 36 * math.pi * 3)) if i < 36 else 0.0
    ky = 1330 + 150 * chop
    glove = C('#37B6C8')
    circ(f, 150, ky + 60, 62, glove); rrect(f, 60, ky + 20, 110, 80, 30, glove)
    rrect(f, 190, ky + 34, 130, 46, 18, HANDLE)
    poly(f, [(310, ky + 24), (610, ky + 44), (574, ky + 100), (310, ky + 92)], KNIFE); line(f, (310, ky + 92), (574, ky + 100), KNIFE_L, 6)
    circ(f, 560, 1700, 60, glove)
    dx, dy = 800, 1360                                           # the glass dome with the sealed enzyme
    funnel_enzyme(f, dx - 20, dy - 150, 0.72, 0, sealed=True)
    rrect(f, dx - 190, dy - 20, 380, 46, 20, C('#8FA6BA'))
    dome = [(dx - 170, dy - 20)] + [(dx + 170 * math.cos(math.pi - math.pi * k / 30), dy - 200 - 200 * math.sin(math.pi * k / 30)) for k in range(31)] + [(dx + 170, dy - 20)]
    alpha(f, 0.22, lambda o: poly(o, dome, C('#BFE3F5')))
    path(f, dome, C('#7FA8C4'), 8); path(f, [(dx - 110, dy - 300), (dx - 130, dy - 160)], WHITE, 10)
    label(f, i, 's12a', [[('BINA AANSU', T_YEL)], [('WALI PYAAZ', T_WHITE)]], 540, 170, 92, 30)
    label(f, i, 's12b', [[('ENZYME 2', T_GREEN)], [('BAND', T_RED)]], 830, 1402, 54, 64)
    return cam(f, 1 + 0.06 * sm(i / n), 560, 1000)


def hook(f, i):
    label(f, i, 's1a', [[('PYAAZ KAATTE HI', T_WHITE)], [('AANSU KYUN?', T_YEL)]], 540, 170, 96, 8)
    return f


SHOTS = {1: s01, 2: s02, 3: s03, 4: s04, 5: s05, 6: s06, 7: s07, 8: s08, 9: s09, 10: s10, 11: s11, 12: s12}


def frame(k, i, n):
    f = np.zeros((H, W, 3), np.uint8)
    f = SHOTS[k](f, i, n)
    if k == 1:
        f = hook(f, i)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', action='store_true'); ap.add_argument('--only', nargs='*', type=int); ap.add_argument('--plan')
    ap.add_argument('--name', default='pyaaz_2d_silent.mp4')
    a = ap.parse_args()
    if a.plan:
        DUR.update({int(k): int(v) for k, v in json.load(open(a.plan)).get('dur', {}).items()})
    os.makedirs(OUT, exist_ok=True)
    if a.sheet:
        for part, ks in enumerate((range(1, 7), range(7, 13))):
            tiles = []
            for k in ks:
                for fr in (0.18, 0.55, 0.95):
                    try:
                        im = frame(k, int(DUR[k] * fr), DUR[k])
                    except Exception:
                        print('SHOT', k, 'failed:'); traceback.print_exc()
                        im = np.zeros((H, W, 3), np.uint8)
                    tiles.append(cv2.resize(im, (240, 427), interpolation=cv2.INTER_AREA))
            sheet = np.concatenate([np.concatenate(tiles[:9], 1), np.concatenate(tiles[9:], 1)], 0)
            cv2.imwrite(os.path.join(OUT, 'sheet%d.png' % (part + 1)), sheet)
        print('sheets written'); return
    t_all = time.time(); total = 0
    for k in (a.only or sorted(SHOTS)):
        n = DUR[k]; t0 = time.time()
        tmp = os.path.join(OUT, 'shot%02d.tmp.mp4' % k); final = os.path.join(OUT, 'shot%02d.mp4' % k)
        pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for i in range(n):
            pr.stdin.write(frame(k, i, n).tobytes())
        pr.stdin.close()
        if pr.wait() != 0:
            raise SystemExit('ffmpeg failed on shot %d' % k)
        os.replace(tmp, final); total += n
        print('shot %2d  %3d frames  drawn+encoded in %.1f s' % (k, n, time.time() - t0), flush=True)
    if all(os.path.exists(os.path.join(OUT, 'shot%02d.mp4' % k)) for k in SHOTS):
        lst = os.path.join(OUT, 'list.txt')
        open(lst, 'w').write(''.join("file '%s'\n" % os.path.join(OUT, 'shot%02d.mp4' % k) for k in sorted(SHOTS)))
        tmp = os.path.join(OUT, 'joined.tmp.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
        os.replace(tmp, os.path.join(OUT, a.name))
        print('joined -> %s  (%d frames this run, %.1f s wall)' % (os.path.join(OUT, a.name), total, time.time() - t_all))


if __name__ == '__main__':
    main()
