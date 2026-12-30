#!/usr/bin/env python3
"""2D Short: 'Lift ki rassi toot jaye to?' drawn with OpenCV shapes on the toolkit in onion2d.py (keep both files together).
Shot lengths and event frames are the ones the narration was synced to, so the existing voice and sound track fits unchanged.

  python3 lift2d.py --sheet        check sheets, three frames per shot
  python3 lift2d.py                render all shots and join -> out_lift/lift_2d_silent.mp4
  python3 lift2d.py --only 6 7     re-render some shots, then join
"""
from onion2d import *            # drawing toolkit, colours, label(), man(), cam()

OUTL = os.path.join(HERE, 'out_lift')
DUR = {1: 94, 2: 109, 3: 101, 4: 89, 5: 74, 6: 108, 7: 64, 8: 85, 9: 63, 10: 69, 11: 152, 12: 126}
# frames (inside their shot) on which the sound track has its hits
EV = {'snap1': 6, 'snap3': 3, 'snap4': 52, 'hit6': 100, 'grip7': 42, 'pull8': 49, 'start9': 27, 'bite9': 36, 'stop9': 60, 'cut12': 63, 'lock12': 69, 'clap12': 82}
STEEL, STEEL_L, STEEL_D = C('#8C97A6'), C('#C9D1DA'), C('#4A5360')
ORANGE, ORANGE_D = C('#FF8A1F'), C('#B4530A')
TEAL, TEAL_D = C('#2F6F68'), C('#1F4D48')
WOOD, WOOD_D, WOOD_L = C('#7A5632'), C('#5A3D22'), C('#9A7245')
COAT, FACE = C('#1E1B1A'), C('#D8A77E')
_cache = {}


# ------------------------------------------------------------------ small helpers
def dim(f, k):
    return cv2.convertScaleAbs(f, alpha=k, beta=0)


def flash(f, a):
    f[:] = cv2.addWeighted(f, 1 - a, np.full_like(f, 255), a, 0)


def shake(i, t0, amp=12, tau=5.0):
    t = i - t0
    if t < 0:
        return 0.0, 0.0
    r = random.Random(i * 7 + 1); a = amp * math.exp(-t / tau)
    return r.uniform(-a, a), r.uniform(-a, a)


def sparks(f, x, y, t, m=14, seed=0, a0=0.0, a1=2 * math.pi, v=(8, 22), g=1.0, life=20, size=7):
    """Sparks thrown from (x, y); t = frames since the event."""
    if t < 0:
        return
    rnd = random.Random(seed)
    for k in range(m):
        an = rnd.uniform(a0, a1); sp = rnd.uniform(*v); d = rnd.uniform(0, 3); L = life * rnd.uniform(0.6, 1.0)
        q = t - d
        if q < 0 or q > L:
            continue
        p1 = (x + sp * math.cos(an) * q, y + sp * math.sin(an) * q + 0.5 * g * q * q)
        q0 = max(0.0, q - 1.3)
        p0 = (x + sp * math.cos(an) * q0, y + sp * math.sin(an) * q0 + 0.5 * g * q0 * q0)
        line(f, p0, p1, mix(C('#FFF3B0'), C('#FF7A1A'), q / L), size * (1 - 0.6 * q / L))


def rope(f, pts, w=20, phase=None, col=STEEL_L, dark=C('#59636F')):
    """A rope along pts with braid marks; phase slides the marks along it to show the rope running."""
    path(f, pts, dark, w + 6); path(f, pts, col, w)
    acc = 0.0 if phase is None else phase
    step = max(18.0, w * 1.5)
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-6:
            continue
        ux, uy = (x1 - x0) / seg, (y1 - y0) / seg
        d = (-acc) % step
        while d < seg:
            px, py = x0 + ux * d, y0 + uy * d
            line(f, (px + uy * w * 0.4 - ux * w * 0.3, py - ux * w * 0.4 - uy * w * 0.3), (px - uy * w * 0.4 + ux * w * 0.3, py + ux * w * 0.4 + uy * w * 0.3), dark, max(2, w * 0.16))
            d += step
        acc += seg


def fray(f, x, y, ang, w=20, m=7, L=50, seed=0, col=STEEL_L):
    rnd = random.Random(seed)
    for k in range(m):
        a = ang + (k - (m - 1) / 2) * 0.24 + rnd.uniform(-0.08, 0.08); l = L * rnd.uniform(0.6, 1.0)
        line(f, (x, y), (x + l * math.cos(a), y + l * math.sin(a)), col, max(2, w * 0.2))


def little_man(f, x, y, s=1.0, pose='stand', t=0):
    """The office worker as a full figure, feet at (x, y). pose: stand | brace."""
    leg = C('#3A3F4B'); sp = (36 if pose == 'brace' else 14) * s
    for sx in (-1, 1):
        line(f, (x + sx * 12 * s, y - 150 * s), (x + sx * sp, y - 8 * s), leg, 30 * s)
        ell(f, x + sx * (sp + 6 * s), y - 4 * s, 22 * s, 10 * s, C('#6B4A2E'))
    rrect(f, x - 44 * s, y - 290 * s, 88 * s, 160 * s, 26 * s, SHIRT)
    poly(f, [(x - 7 * s, y - 286 * s), (x + 7 * s, y - 286 * s), (x + 10 * s, y - 215 * s), (x, y - 200 * s), (x - 10 * s, y - 215 * s)], TIE)
    for sx in (-1, 1):
        if pose == 'brace':
            w = 6 * s * math.sin(t * 0.9) * sx
            line(f, (x + sx * 40 * s, y - 270 * s), (x + sx * 110 * s, y - 300 * s + w), SHIRT, 24 * s); circ(f, x + sx * 116 * s, y - 302 * s + w, 15 * s, SKIN)
        else:
            line(f, (x + sx * 44 * s, y - 268 * s), (x + sx * 52 * s, y - 170 * s), SHIRT, 22 * s); circ(f, x + sx * 52 * s, y - 160 * s, 13 * s, SKIN)
    hy = y - 345 * s
    circ(f, x, hy, 58 * s, HAIR); ell(f, x, hy + 10 * s, 53 * s, 50 * s, SKIN); ell(f, x + 6 * s, hy - 44 * s, 34 * s, 14 * s, HAIR, -8)
    for sx in (-1, 1):
        circ(f, x + sx * 21 * s, hy + 6 * s, 13 * s, WHITE); circ(f, x + sx * 21 * s, hy + 6 * s, 6 * s, INK)
    if pose == 'brace':
        ell(f, x, hy + 34 * s, 10 * s, 8 * s, C('#5A1420'))
    else:
        ell(f, x, hy + 30 * s, 12 * s, 6 * s, INK, 0, 15, 165, w=max(2, 5 * s))


# ------------------------------------------------------------------ shots 1 and 10: inside the lift
def interior(f, low=True, light=1.0):
    """Inside the lift. low = seen from below with the glass roof in view. Returns the handrail height."""
    f[:] = grad('#A3ACBA', '#6F7887')
    top = 560 if low else 150
    for sx in (0, 1):
        m = (lambda x: x) if sx == 0 else (lambda x: W - x)
        poly(f, [(m(0), top - 130), (m(180), top), (m(180), H), (m(0), H)], C('#7C8594'))
        line(f, (m(180), top), (m(180), H), C('#5F6877'), 6); line(f, (m(420), top), (m(420), H), C('#7F8897'), 5)
    poly(f, [(0, -10), (W, -10), (W, top - 130), (900, top), (180, top), (0, top - 130)], C('#262C3A'))
    led = mix(C('#3A4254'), C('#EAF3FF'), light)
    if low:
        g = [(250, 40), (830, 40), (770, 470), (310, 470)]
        poly(f, g, C('#070B14'))
        for k in range(5):                                # the shaft seen through the glass roof
            x0 = 330 + 105 * k
            line(f, (540 + (x0 - 540) * 1.25, 44), (x0, 466), C('#141C2E'), 10)
        path(f, g, C('#55607A'), 12, True)
        for sx in (-1, 1):
            poly(f, [(540 + sx * 470, 110), (540 + sx * 425, 110), (540 + sx * 330, 520), (540 + sx * 352, 520)], led)
    else:
        rrect(f, 240, 40, 600, 50, 22, led)
    yr = 1290 if low else 1340
    for a, b in (((180, yr), (900, yr)), ((180, yr), (0, yr + 56)), ((900, yr), (W, yr + 56))):
        line(f, a, b, STEEL_D, 30); line(f, (a[0], a[1] - 4), (b[0], b[1] - 4), STEEL_L, 14)
    return yr


def s01(f, i, n):
    sn = EV['snap1']; t = i - sn
    dark = i in (7, 8, 15)
    yr = interior(f, True, 0.2 if dark else 1.0)
    if t < 0:
        rope(f, [(540, -40), (540, 470)], 26)
    else:                                                 # the rope has parted: the top end whips away, the stub stays on the roof
        w = 1 - math.exp(-t / 3.5)
        ex, ey = 540 + 120 * w + 14 * math.sin(t * 0.8) * math.exp(-t / 9), 300 - 250 * w
        rope(f, bez((545, -60), (545, ey * 0.3), (ex, ey * 0.6), (ex, ey), 12), 26); fray(f, ex, ey, math.pi / 2 + 0.3, 26, 7, 60, 3)
        sx_ = 540 - 46 * w + 8 * math.sin(t * 1.1) * math.exp(-t / 8)
        rope(f, [(540, 470), (536, 420), (sx_, 372)], 26); fray(f, sx_, 372, -math.pi / 2 - 0.3, 26, 7, 54, 5)
        sparks(f, 540, 320, t, 30, 2, 0.1 * math.pi, 0.9 * math.pi, (6, 20), 1.1, 28, 12)
    rrect(f, 505, 446, 70, 44, 12, STEEL_D)
    jy = 30 * math.exp(-(i - 8) / 4.0) * math.cos((i - 8) * 0.9) if i >= 8 else 0.0
    cx, cy = 540, 1040 + jy
    for sx in (-1, 1):                                    # arms out to the handrail
        sh, el, hd = (cx + sx * 330, cy + 370), (cx + sx * 440, yr + 60), (cx + sx * 405, yr - 4)
        line(f, sh, el, SHIRT, 104); line(f, el, hd, SKIN, 60); circ(f, hd[0], hd[1], 48, SKIN)
    man(f, cx, cy, 1.12, 'cry', (0.0, -1.0), squint=-0.25, apron=False)
    dx, dy = shake(i, sn, 16, 5)
    out = cam(f, 1 + 0.10 * sm((i - 22) / (n - 22)), 540, 1000, dx, dy)
    if dark:
        out = dim(out, 0.6)
    if t in (0, 1):
        flash(out, 0.4 if t == 0 else 0.18)
    label(out, i, 'L1', [[('LIFT KI RASSI', T_WHITE)], [('TOOT JAYE TO?', T_YEL)]], 540, 560, 96, 8)
    return out


def s10(f, i, n):
    dark = i in (3, 4)
    yr = interior(f, False, 0.25 if dark else 1.0)
    rrect(f, 790, 200, 170, 120, 16, C('#1B2230'))        # floor indicator: goes green with the chime
    on = i >= 22
    if on:
        glow(f, lambda o: circ(o, 875, 260, 44, C('#1E6B46')), 26, 1.0)
    circ(f, 875, 260, 28, C('#3DD68C') if on else C('#3A4254'))
    cx, cy = 500, 1040 + 30 * sm(i / 30)                  # he slumps a little as he lets the breath go
    man(f, cx, cy, 1.15, 'cry' if i < 30 else 'calm', (0.2, 0.5), squint=0.1 + 0.45 * sm((i - 18) / 16), apron=False)
    for a, b in (((-70, -150), (-96, -232)), ((10, -170), (16, -250)), ((90, -150), (128, -222))):      # ruffled hair
        line(f, (cx + a[0], cy + a[1]), (cx + b[0], cy + b[1]), HAIR, 22)
    line(f, (cx + 340, cy + 430), (cx + 262, cy + 660), SHIRT, 104); line(f, (cx + 262, cy + 660), (cx + 70, cy + 572), SKIN, 62)
    circ(f, cx + 50, cy + 562, 56, SKIN)                  # hand on his chest
    if i < 46:
        drop(f, cx + 206, cy - 40 + 2.4 * i, 17, TEAR)    # one drop of sweat
    for k in range(3):                                    # the breath out
        q = i - 26 - 7 * k
        if 0 <= q < 30:
            alpha(f, 0.45 * (1 - q / 30), lambda o: (circ(o, cx + 190 + 9 * q, cy + 150 - 1.5 * q, 16 + 1.8 * q, WHITE), circ(o, cx + 215 + 9 * q, cy + 128 - 1.5 * q, 12 + 1.4 * q, WHITE)))
    dx, dy = shake(i, 0, 14, 3)
    out = cam(f, 1.0, 540, 960, dx, dy)
    if dark:
        out = dim(out, 0.6)
    label(out, i, 'L10', [[('KUCH HI FEET MEIN', T_WHITE)], [('RUK GAYI', T_YEL)]], 540, 430, 84, 18)
    return out


# ------------------------------------------------------------------ shot 2: the building, camera cranes up the shaft
def building():
    if 'b' in _cache:
        return _cache['b']
    HT = 3300
    w = np.zeros((HT, W, 3), np.uint8)
    a, b = np.float32(C('#33265C')), np.float32(C('#F2A16B'))
    w[:] = (a + (b - a) * np.clip(np.linspace(0, 1, HT, dtype=np.float32)[:, None, None] * 1.6, 0, 1)).astype(np.uint8)
    poly(w, [(40, 560), (W - 40, 560), (W - 40, HT), (40, HT)], C('#2A2742'))
    poly(w, [(300, 150), (800, 150), (800, 560), (300, 560)], C('#3A3760')); poly(w, [(280, 130), (820, 130), (820, 160), (280, 160)], C('#1E1C33'))
    rnd = random.Random(5)
    for fl in range(6):
        y0 = 560 + fl * 430
        for xa, xb in ((60, 380), (724, 1020)):
            lit = rnd.random() < 0.7
            wall = C('#C9A27A') if lit else C('#4A4870')
            poly(w, [(xa, y0 + 26), (xb, y0 + 26), (xb, y0 + 430), (xa, y0 + 430)], wall)
            wx = xa + 30 + rnd.randint(0, 50)
            rrect(w, wx, y0 + 90, 120, 170, 8, C('#B48AD8') if lit else C('#6E5AA0')); line(w, (wx + 60, y0 + 90), (wx + 60, y0 + 260), wall, 6)
            kind = rnd.choice(('desk', 'plant', 'lamp')); fx = xa + 180 + rnd.randint(0, 30)
            if kind == 'desk':
                rrect(w, fx, y0 + 330, 110, 14, 4, C('#6B4A2E'))
                for dx in (12, 98):
                    line(w, (fx + dx, y0 + 344), (fx + dx, y0 + 426), C('#6B4A2E'), 8)
                rrect(w, fx + 30, y0 + 288, 50, 40, 5, C('#DDE8F5') if lit else C('#7A86A0'))
            elif kind == 'plant':
                poly(w, [(fx + 20, y0 + 372), (fx + 70, y0 + 372), (fx + 62, y0 + 428), (fx + 28, y0 + 428)], C('#8A5A3C')); ell(w, fx + 45, y0 + 332, 34, 46, C('#2E7D4F'))
            else:
                line(w, (fx + 45, y0 + 26), (fx + 45, y0 + 120), C('#3A3A4A'), 4); circ(w, fx + 45, y0 + 132, 18, C('#FFE9A6') if lit else C('#8A86A0'))
        poly(w, [(40, y0), (W - 40, y0), (W - 40, y0 + 26), (40, y0 + 26)], C('#1E1C33'))
    poly(w, [(0, 3140), (W, 3140), (W, HT), (0, HT)], C('#15131F'))
    poly(w, [(396, 500), (708, 500), (708, 3140), (396, 3140)], C('#0D1322'))               # the shaft
    for x in (410, 694):
        line(w, (x, 500), (x, 3140), C('#2B3550'), 6)
    for y in range(600, 3140, 215):
        line(w, (396, y), (708, y), C('#141C30'), 5)
    wx_, wy_, R = 590, 330, 78                                                              # the grooved wheel in the machine room
    rrect(w, wx_ - 40, wy_ + 60, 80, 170, 8, TEAL); rrect(w, 660, 410, 110, 120, 10, TEAL_D)
    for k in range(6):                                                                      # six ropes: car, over the wheel, counterweight
        o = (k - 2.5) * 6
        line(w, (512 - o * 1.8, 2560), (wx_ - R - o, wy_), STEEL_L, 3); line(w, (wx_ + R + o, wy_), (668 + o, 1100), STEEL_L, 3)
        ell(w, wx_, wy_, R + o, R + o, STEEL_L, 0, 180, 360, w=3)
    circ(w, wx_, wy_, R - 16, STEEL); circ(w, wx_, wy_, R - 32, STEEL_D)
    for k in range(5):
        an = k * 2 * math.pi / 5 + 0.3
        line(w, (wx_, wy_), (wx_ + (R - 20) * math.cos(an), wy_ + (R - 20) * math.sin(an)), STEEL, 9)
    circ(w, wx_, wy_, 16, STEEL_L)
    rrect(w, 640, 1100, 56, 240, 6, C('#3B4254'))                                           # counterweight
    for y in range(1130, 1330, 30):
        line(w, (644, y), (692, y), C('#232838'), 3)
    rrect(w, 420, 2560, 184, 320, 12, C('#5A6478')); rrect(w, 432, 2572, 160, 296, 8, C('#B8C4D6')); rrect(w, 470, 2540, 84, 24, 6, STEEL_D)
    little_man(w, 512, 2862, 0.62)
    _cache['b'] = w
    return w


def s02(f, i, n):
    y0 = int(round(1380 * (1 - sm((i - 4) / (n - 24)))))
    f[:] = building()[y0:y0 + H]
    for k in range(5):                                    # glints running up the ropes
        sy = 2500 - ((i * 16 + k * 430) % 2150) - y0
        if 0 < sy < H:
            line(f, (512 + (k % 3 - 1) * 7, sy), (512 + (k % 3 - 1) * 7, sy + 34), WHITE, 3)
    if 0 < 440 - y0 < H and (i // 6) % 2:
        circ(f, 715, 440 - y0, 9, C('#3DD68C'))
    label(f, i, 'L2', [[('4 se 8', T_YEL)], [('STEEL ROPES', T_WHITE)]], 800, 960, 64, 48, leader=(600, 1034, 524, 930))
    return f


# ------------------------------------------------------------------ shots 3 and 4: the car roof and its six ropes
RX = [290 + 100 * k for k in range(6)]


def roof_bg(f, scroll=0.0):
    f[:] = grad('#1D2637', '#0F141E')
    for k in range(8):
        y = (k * 300 + scroll) % 2400 - 240
        poly(f, [(0, y), (W, y), (W, y + 34), (0, y + 34)], C('#263148'))
    for x in (70, 1010):
        line(f, (x, 0), (x, H), C('#2D3A55'), 16)


def roof(f, dy=0.0):
    """Car roof with the crossbeam and six rope sockets; dy moves it down."""
    poly(f, [(0, 1560 + dy), (W, 1560 + dy), (W, H + 3000), (0, H + 3000)], C('#4D5766'))
    poly(f, [(0, 1560 + dy), (W, 1560 + dy), (W, 1590 + dy), (0, 1590 + dy)], C('#77828F'))
    for x in (190, 830):
        rrect(f, x, 1450 + dy, 60, 120, 6, C('#5E6875'))
    rrect(f, 150, 1380 + dy, 780, 90, 10, C('#9AA6B4')); rrect(f, 150, 1380 + dy, 780, 22, 10, C('#C4CEDA'))
    for x in RX:
        poly(f, [(x - 28, 1380 + dy), (x + 28, 1380 + dy), (x + 16, 1280 + dy), (x - 16, 1280 + dy)], C('#B4BEC9'))
        rrect(f, x - 34, 1366 + dy, 68, 22, 6, C('#6B7684'))
    lx, ly = 110, 1480 + dy                               # caged work lamp
    if ly < H + 100:
        line(f, (lx, ly + 90), (lx, ly), STEEL_D, 10)
        glow(f, lambda o: circ(o, lx, ly - 40, 70, C('#6A5320')), 40, 1.0)
        circ(f, lx, ly - 40, 30, C('#FFE9A6')); circ(f, lx, ly - 40, 44, STEEL_L, w=5)
        for a in (-0.6, 0.0, 0.6):
            line(f, (lx + 44 * math.sin(a), ly - 40 - 44 * math.cos(a)), (lx + 44 * math.sin(a), ly - 40 + 44 * math.cos(a)), STEEL_L, 4)


def s03(f, i, n):
    t = i - EV['snap3']
    roof_bg(f)
    dip = 24 * math.sin(math.pi * clamp(t / 18)) if t >= 0 else 0.0
    hl = sm((i - 42) / 10) * (0.6 + 0.4 * math.sin(i * 0.25))
    if hl > 0:                                            # one rope lights up: each can carry the car alone
        glow(f, lambda o: line(o, (RX[3], -40), (RX[3], 1280 + dip), mix((0, 0, 0), C('#FFD23F'), hl), 34), 26, 1.3)
    for k, x in enumerate(RX):
        if k == 0 and t >= 0:                             # the left rope has gone: its lower part swings aside
            w = 1 - math.exp(-t / 5.0); sw = 26 * math.sin(t * 0.35) * math.exp(-t / 22)
            ex, ey = x - 200 * w + sw, 760 + 170 * w
            rope(f, bez((x, 1280 + dip), (x - 10, 1100 + dip), (ex + 60, ey + 150), (ex, ey), 16), 24); fray(f, ex, ey, -math.pi / 2 - 0.5, 24, 7, 56, 1)
            uy = 700 - 70 * t
            if uy > -80:
                ux = x + 20 * math.sin(t * 0.7)
                rope(f, [(x, -40), (ux, uy)], 24); fray(f, ux, uy, math.pi / 2, 24, 7, 56, 2)
            sparks(f, x, 720, t, 16, 4, 0, 2 * math.pi, (5, 15), 0.9, 22, 7)
        else:
            vib = 4.5 * math.exp(-t / 9) * math.sin(t * 2.4 + k) if t >= 0 else 0.0
            rope(f, [(x, -40), (x + vib, 600), (x, 1280 + dip)], 24, None, mix(STEEL_L, C('#FFD23F'), hl if k == 3 else 0.0))
    roof(f, dip)
    out = cam(f, 1 + 0.05 * sm(i / n), 540, 1100, dx=-14 * sm(i / n))
    label(out, i, 'L3', [[('1 ROPE', T_YEL), (' = POORI LIFT', T_WHITE)], [('KA WAZAN', T_WHITE)]], 540, 230, 72, 30)
    return out


def s04(f, i, n):
    sn = EV['snap4']; t = i - sn
    fall = 2.2 * max(0, t - 2) ** 2                       # the car roof drops away
    u = max(0.0, i - sn - 6)                              # then the camera tilts down after it
    scroll = 3.2 * u * u if u < 11 else 387 + 70 * (u - 11)
    roof_bg(f, scroll)
    if u > 3:
        r = random.Random(i)
        for k in range(14):
            x, y = r.uniform(0, W), r.uniform(-200, H)
            line(f, (x, y), (x, y + r.uniform(200, 520)), C('#2B3854'), 5)
    amp = 7 * sm(i / sn) ** 2
    for k, x in enumerate(RX):
        if t < 0:                                         # the strain builds
            rope(f, [(x, -40), (x + amp * math.sin(i * 2.6 + k * 1.7), 640), (x, 1280)], 24)
            if i > sn - 24 and (i + k) % 3 == 0:
                r = random.Random(i * 13 + k); yy = r.uniform(500, 900)
                line(f, (x, yy), (x + r.choice((-1, 1)) * r.uniform(20, 44), yy - r.uniform(10, 40)), STEEL_L, 4)
        else:                                             # all six go at once
            dirx = (k - 2.5) / 2.5; w = 1 - math.exp(-t / 4.0)
            ex, ey = x + dirx * 150 * w + 16 * math.sin(t * 0.9 + k), 820 + 120 * w + fall
            rope(f, bez((x, 1280 + fall), (x, 1120 + fall), (ex - dirx * 40, ey + 120), (ex, ey), 12), 24); fray(f, ex, ey, -math.pi / 2 + dirx * 0.6, 24, 7, 56, k)
            ux, uy = x - dirx * 60 * w + 22 * math.sin(t * 0.7 + k * 2), 700 - 30 * t - scroll * 0.9
            if uy > -100:
                rope(f, [(x, -40), (ux, uy)], 24); fray(f, ux, uy, math.pi / 2 - dirx * 0.5, 24, 7, 56, k + 9)
            sparks(f, x, 760 + min(fall, 200), t, 9, 20 + k, 0, 2 * math.pi, (6, 18), 0.9, 20, 7)
    roof(f, fall)
    if 0 <= t < 14:
        alpha(f, 0.28 * (1 - t / 14), lambda o: [circ(o, x, 1250 + fall, 40 + 9 * t, C('#B9C2CC')) for x in RX])
    dx, dy = shake(i, sn, 22, 6)
    out = cam(f, 1 + 0.06 * sm(i / sn), 540, 1000, dx, dy)
    if t in (0, 1):
        flash(out, 0.55 if t == 0 else 0.25)
    return out


# ------------------------------------------------------------------ shots 5 to 7: the governor
def gov_room(f, fl=1560):
    f[:] = grad('#27393F', '#16242A')
    for x in (150, 540, 930):
        line(f, (x, 0), (x, fl), C('#22333A'), 6)
    poly(f, [(0, fl), (W, fl), (W, H), (0, H)], C('#101B1F')); line(f, (0, fl), (W, fl), C('#31474E'), 8)


def gov_stand(f, cx, cy, R, floor):
    poly(f, [(cx - 0.30 * R, cy), (cx + 0.30 * R, cy), (cx + 0.62 * R, floor), (cx - 0.62 * R, floor)], TEAL)
    poly(f, [(cx + 0.10 * R, cy), (cx + 0.30 * R, cy), (cx + 0.62 * R, floor), (cx + 0.34 * R, floor)], TEAL_D)
    rrect(f, cx - 0.9 * R, floor - 0.08 * R, 1.8 * R, 0.10 * R, 0.03 * R, TEAL_D)


def gov_angle(i, w0, w1, n, p=1.5):
    """Wheel angle after i frames when its speed rises from w0 to w1 rad/frame over n frames."""
    return sum(w0 + (w1 - w0) * (j / n) ** p for j in range(int(i)))


def gov_wheel(f, cx, cy, R, th, phi, ghost=0.0):
    """Rim, five spokes, hub, and two orange weights joined by a spring. phi 0..1 = how far the weights have swung out."""
    def spokes(o, a, c):
        for k in range(5):
            an = a + k * 2 * math.pi / 5
            line(o, (cx + 0.14 * R * math.cos(an), cy + 0.14 * R * math.sin(an)), (cx + 0.88 * R * math.cos(an), cy + 0.88 * R * math.sin(an)), c, 0.075 * R)
    circ(f, cx, cy, 0.93 * R, STEEL_L, w=0.14 * R)
    circ(f, cx, cy, R, STEEL_D, w=max(2, 0.012 * R)); circ(f, cx, cy, 0.86 * R, STEEL_D, w=max(2, 0.012 * R))
    if ghost > 0:
        alpha(f, 0.35, lambda o: (spokes(o, th - ghost, STEEL), spokes(o, th - 2 * ghost, STEEL)))
    spokes(f, th, STEEL)
    mids = []
    for wgt in range(2):
        a0 = th + wgt * math.pi; pts = []
        for q in range(13):
            uu = q / 12; an = a0 + uu * math.radians(105); rr = (0.40 + 0.40 * phi * uu ** 1.2) * R
            pts.append((cx + rr * math.cos(an), cy + rr * math.sin(an)))
        path(f, pts, ORANGE_D, 0.19 * R); path(f, pts, ORANGE, 0.15 * R)
        circ(f, pts[0][0], pts[0][1], 0.045 * R, STEEL_L); mids.append(pts[7])
    (x0, y0), (x1, y1) = mids
    L = math.hypot(x1 - x0, y1 - y0) + 1e-6; nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    zz = [(x0 + (x1 - x0) * q / 16 + nx * 0.035 * R * (0 if q in (0, 16) else (1 if q % 2 else -1)),
           y0 + (y1 - y0) * q / 16 + ny * 0.035 * R * (0 if q in (0, 16) else (1 if q % 2 else -1))) for q in range(17)]
    path(f, zz, STEEL_D, max(2, 0.016 * R))
    circ(f, cx, cy, 0.13 * R, STEEL_D); circ(f, cx, cy, 0.07 * R, STEEL_L)


def gov_rope(f, cx, cy, R, floor, phase, w=10):
    arc = [(cx + R * math.cos(math.pi + math.pi * q / 24), cy + R * math.sin(math.pi + math.pi * q / 24)) for q in range(25)]
    rope(f, [(cx - R, floor)] + arc + [(cx + R, floor)], w, phase)


def jaws(f, x, y, s, close):
    """Two orange cam jaws either side of the rope at x. close 0 = open, 1 = shut on the rope."""
    rrect(f, x - 250 * s, y - 150 * s, 500 * s, 300 * s, 30 * s, TEAL); rrect(f, x - 250 * s, y - 150 * s, 500 * s, 44 * s, 20 * s, TEAL_D)
    for sx in (-1, 1):
        px, py = x + sx * 128 * s, y
        a = math.radians(58 - 58 * close)
        d = (-sx * math.cos(a), -math.sin(a)); pn = (-d[1], d[0]); L = 118 * s
        tip = (px + d[0] * L, py + d[1] * L)
        poly(f, [(px + pn[0] * 62 * s, py + pn[1] * 62 * s), (tip[0] + pn[0] * 36 * s, tip[1] + pn[1] * 36 * s), (tip[0] - pn[0] * 36 * s, tip[1] - pn[1] * 36 * s), (px - pn[0] * 62 * s, py - pn[1] * 62 * s)], ORANGE)
        circ(f, px, py, 70 * s, ORANGE)
        for q in (-1, 0, 1):                              # teeth on the gripping face
            tx_, ty_ = tip[0] + pn[0] * 22 * s * q, tip[1] + pn[1] * 22 * s * q
            poly(f, [(tx_ + pn[0] * 9 * s, ty_ + pn[1] * 9 * s), (tx_ - pn[0] * 9 * s, ty_ - pn[1] * 9 * s), (tx_ - d[0] * 14 * s, ty_ - d[1] * 14 * s)], ORANGE_D)
        circ(f, px, py, 30 * s, STEEL_L); circ(f, px, py, 30 * s, STEEL_D, w=max(2, 4 * s))


def s05(f, i, n):
    gov_room(f, 1640)
    cx, cy, R, fl = 540, 900, 330, 1640
    th = gov_angle(i, 0.03, 0.26, n)
    gov_stand(f, cx, cy, R, fl)
    jaws(f, cx + R, 1400, 0.6, 0.0)
    gov_wheel(f, cx, cy, R, th, 0.06)
    gov_rope(f, cx, cy, R, fl, -th * R)
    for x, c in ((930, '#3DD68C'), (975, '#FFD23F')):
        circ(f, x, 250, 12, C(c))
    out = cam(f, 1 + 0.08 * sm(i / n), 540, 900)
    label(out, i, 'L5', [[('GOVERNOR', T_ORANGE)]], 540, 290, 110, 22)
    return out


def s06(f, i, n):
    hit = EV['hit6']; t = i - hit
    gov_room(f)
    cx, cy, R, w0, w1 = 540, 1010, 440, 0.26, 0.50
    th = math.radians(-123) - (gov_angle(hit, w0, w1, n, 1.0) - gov_angle(i, w0, w1, n, 1.0))      # at the hit a weight tip is at the catch
    phi = 1.0 if t >= 0 else 0.06 + 0.94 * sm((i - 6) / (hit - 6)) ** 1.25
    ca = math.radians(-18); kx, ky = cx + 0.88 * R * math.cos(ca), cy + 0.88 * R * math.sin(ca)
    push = 22 * sm(t / 3.0) if t >= 0 else 0.0
    gov_stand(f, cx, cy, R, H + 300)
    line(f, (W + 60, ky + 210), (kx + 44 + push, ky + 24), TEAL_D, 54)                             # the arm that carries the catch
    gov_wheel(f, cx, cy, R, th, phi, ghost=0.5 * (w0 + (w1 - w0) * i / n))
    gov_rope(f, cx, cy, R, H + 60, -th * R, 14)
    rrect(f, kx - 30 + push, ky - 44, 88, 88, 12, STEEL_D); rrect(f, kx - 22 + push, ky - 36, 72, 72, 8, STEEL_L)
    sparks(f, kx - 26, ky, t, 30, 8, 0, 2 * math.pi, (8, 26), 0.8, 24, 12)
    dx, dy = shake(i, hit, 16, 4)
    out = cam(f, 1.0, 540, 960, dx, dy)
    if t in (0, 1):
        flash(out, 0.45 if t == 0 else 0.2)
    label(out, i, 'L6', [[('TEZ SPEED', T_WHITE)], [('WEIGHTS BAHAR', T_ORANGE)]], 540, 230, 92, 10)
    return out


def s07(f, i, n):
    g = EV['grip7']; t = i - g
    gov_room(f)
    tau = min(max(t, 0), 2.5)
    th = 0.5 * min(i, g) + 0.5 * (tau - tau * tau / 5.0)                                           # the wheel jerks to a halt
    gov_wheel(f, 20, -40, 520, th, 1.0, ghost=0.25 if t < 0 else 0.0)
    jaws(f, 540, 1040, 1.5, sm((i - (g - 4)) / 4))
    tw = 6 * math.exp(-t / 5) * math.sin(2.6 * t) if t >= 0 else 0.0
    rope(f, [(540, -20), (540 + tw, 500), (540, 1040), (540, H + 20)], 24, -34 * min(i, g))
    sparks(f, 540, 1040, t, 28, 31, 0, 2 * math.pi, (7, 22), 0.9, 22, 11)
    dx, dy = shake(i, g, 14, 4)
    out = cam(f, 1.0, 540, 960, dx, dy)
    label(out, i, 'L7', [[('RASSI LOCK', T_ORANGE)]], 540, 1340, 104, 45)
    return out


# ------------------------------------------------------------------ shots 8 and 9: the safety brake under the car
def s08(f, i, n):
    pull = EV['pull8']; t = i - pull
    S = 64 * i                                            # how far the car has fallen
    f[:] = grad('#0E1626', '#090E18')
    for k in range(6):                                    # floor edges rushing up past the car
        y = (k * 420 - S) % 2520 - 300
        poly(f, [(0, y), (W, y), (W, y + 46), (0, y + 46)], C('#18233A'))
    r = random.Random(i)
    for k in range(10):
        x = r.uniform(10, 110) if k % 2 else r.uniform(880, 1070); y = r.uniform(-200, H)
        line(f, (x, y), (x, y + r.uniform(160, 420)), C('#22304E'), 5)
    rrect(f, 792, -20, 40, H + 40, 4, STEEL); line(f, (802, 0), (802, H), STEEL_L, 5)      # guide rail, fixed to the shaft
    for k in range(8):
        rrect(f, 780, (k * 300 - S) % 2400 - 200, 64, 26, 6, STEEL_D)
    # the governor rope runs with the car until the governor grips it; then it stands still, so its marks rush up like the rail's
    rope(f, [(960, -20), (960, H + 20)], 10)
    for k in range(8):
        y = (k * 300 + 120 - (64 * t if t >= 0 else 0)) % 2400 - 200
        rrect(f, 950, y, 20, 46, 6, WHITE)
    vy = 5 * math.sin(i * 1.3)
    x0, y0 = 140, 330 + vy                                # the car, see-through
    alpha(f, 0.5, lambda o: rrect(o, x0, y0, 600, 880, 26, C('#AEB8C6')))
    path(f, [(x0, y0), (x0 + 600, y0), (x0 + 600, y0 + 880), (x0, y0 + 880)], C('#D5DCE6'), 8, True)
    rrect(f, x0 - 20, y0 - 30, 640, 40, 8, C('#7C8796')); rrect(f, x0 - 20, y0 + 850, 660, 56, 8, C('#7C8796'))
    little_man(f, 430, y0 + 850, 1.45, 'brace', i)
    a = math.radians(-8 + 44 * sm(t / 9.0)) if t >= 0 else math.radians(-8)
    pvx, pvy = 770, y0 + 800
    ey = pvy - 190 * math.tan(a)
    lift = 38 * sm((i - pull - 2) / 9.0)
    by = y0 + 920                                         # safety block under the floor, around the rail
    rrect(f, 716, by, 192, 190, 14, C('#3B4454')); rrect(f, 792, by, 40, 190, 0, STEEL)
    poly(f, [(752, by + 160 - lift), (790, by + 160 - lift), (790, by + 50 - lift), (768, by + 50 - lift)], ORANGE)
    poly(f, [(834, by + 160 - lift), (872, by + 160 - lift), (856, by + 50 - lift), (834, by + 50 - lift)], ORANGE)
    line(f, (760, by + 46 - lift), (864, by + 46 - lift), ORANGE, 12)
    line(f, (850, pvy - 80 * math.tan(a)), (850, by + 46 - lift), ORANGE, 14)                # rod from the lever down to the wedges
    rrect(f, pvx - 40, pvy - 40, 60, 110, 10, C('#7C8796'))
    line(f, (pvx - 46, pvy + 46 * math.tan(a)), (960, ey), ORANGE, 28)                        # the lever
    circ(f, pvx, pvy, 20, STEEL_L); circ(f, pvx, pvy, 20, STEEL_D, w=4)
    rrect(f, 936, ey - 32, 48, 64, 10, ORANGE)                                              # the clamp that ties the lever to the rope
    if t in (0, 1, 2):
        glow(f, lambda o: line(o, (960, 0), (960, H), C('#8090A8'), 16), 14, 1.2)
    dx, dy = shake(i, pull, 10, 4)
    out = cam(f, 1.0, 540, 960, dx, dy)
    label(out, i, 'L8a', [[('GOVERNOR ROPE', T_WHITE)]], 720, 190, 60, 8, leader=(905, 272, 955, 420))
    label(out, i, 'L8b', [[('SAFETY BRAKE', T_ORANGE)]], 400, 1420, 78, 53, leader=(690, 1470, 730, 1410))
    return out


def s09(f, i, n):
    b, st = EV['bite9'], EV['stop9']; t = i - b; D = st - b
    v = 70.0 if t < 0 else 70.0 * (1 - sm(t / D))
    S = 70.0 * min(i, b) + sum(70.0 * (1 - sm(q / D)) for q in range(max(0, min(t, D))))
    f[:] = grad('#111B2C', '#0A0F1A')
    rrect(f, 480, -20, 120, H + 40, 6, STEEL); rrect(f, 494, -20, 20, H + 40, 4, STEEL_L)  # the guide rail, rushing up past the car
    for k in range(9):
        rrect(f, 502, (k * 260 - S) % 2340 - 200, 76, 22, 6, STEEL_D)
    if v > 10:
        r = random.Random(i)
        for k in range(7):
            x, y = r.uniform(488, 592), r.uniform(-100, H)
            line(f, (x, y), (x, y + v * 3.5), C('#B4BECB'), 4)
    u = 168 * sm((i - EV['start9']) / (b - EV['start9']))                                    # the wedges slide up their slopes
    xh = lambda y: 310 + (1400 - y) * 0.1425
    yt, yb = 1000 - u, 1330 - u
    xin = xh(yt) + 89
    for sx in (-1, 1):
        m = (lambda x: x) if sx < 0 else (lambda x: W - x)
        poly(f, [(m(110), 600), (m(424), 600), (m(310), 1400), (m(110), 1400)], C('#3A4352'))
        line(f, (m(424), 600), (m(310), 1400), C('#59647A'), 8)
        line(f, (m(xin - 44), 560), (m(xin - 44), yt + 10), ORANGE_D, 18)
        wedge = [(m(xh(yt)), yt), (m(xin), yt), (m(xin), yb), (m(xh(yb)), yb)]
        poly(f, wedge, ORANGE); path(f, wedge, ORANGE_D, 6, True)
        for q in range(7):
            yy = yt + 30 + q * 44
            line(f, (m(xin), yy), (m(xin - 16), yy + 10), ORANGE_D, 5)
        rrect(f, min(m(90), m(470)), 540, 380, 66, 10, C('#4B5567'))
    if t >= 0:
        kk = v / 70.0
        if kk > 0.03:
            glow(f, lambda o: (line(o, (480, yt + 10), (480, yb - 10), mix((0, 0, 0), ORANGE, kk), 22), line(o, (600, yt + 10), (600, yb - 10), mix((0, 0, 0), ORANGE, kk), 22)), 22, 1.4)
        for e in range(0, min(t, D) + 1, 2):
            yy = random.Random(e).uniform(yt + 20, yb - 20)
            sparks(f, 478, yy, t - e, 5, 100 + e, 1.05 * math.pi, 1.45 * math.pi, (8, 22), 1.2, 16, 7)
            sparks(f, 602, yy, t - e, 5, 200 + e, 1.55 * math.pi, 1.95 * math.pi, (8, 22), 1.2, 16, 7)
    r = random.Random(i + 99); a = 2.5 if t < 0 else 8 * v / 70.0
    dx, dy = shake(i, st, 14, 3)
    out = cam(f, 1.0, 540, 960, dx + r.uniform(-a, a), dy + r.uniform(-a, a))
    label(out, i, 'L9a', [[('GUIDE RAIL', T_WHITE)]], 540, 250, 84, 10, leader=(540, 352, 540, 450))
    label(out, i, 'L9b', [[('BRAKE WEDGE', T_ORANGE)]], 540, 1440, 84, 37, leader=(420, 1436, 420, 1260))
    return out


# ------------------------------------------------------------------ shots 11 and 12: New York, 1854
def hall(f, i, z, cx0, cy0, axe=0.0, cut=None, drop_=0.0, lock=None, hat=0.0, clap=None, arm=0.0):
    """The exhibition hall. axe -1 = at rest, 0 = raised, 1 = struck; cut / lock / clap = frames since the rope was cut,
    since the platform locked, since the applause began (None before); drop_ = how far the platform has dropped."""
    def T(x, y):
        return ((x - cx0) * z + 540, (y - cy0) * z + 960)

    def PL(pts, c):
        poly(f, [T(*p) for p in pts], c)

    def LN(a, b, c, w):
        line(f, T(*a), T(*b), c, max(1, w * z))

    def CI(x, y, r, c):
        p = T(x, y); circ(f, p[0], p[1], r * z, c)

    def PA(pts, c, w):
        path(f, [T(*p) for p in pts], c, max(1, w * z))

    def RR(x, y, w, h, r, c):
        p = T(x, y); rrect(f, p[0], p[1], w * z, h * z, r * z, c)

    f[:] = grad('#F4E6BF', '#E2C88E')
    for R_ in (560, 760, 980, 1220):                      # iron-and-glass roof
        PA([(540 + R_ * math.cos(math.pi + math.pi * q / 40), 1150 + R_ * 0.9 * math.sin(math.pi + math.pi * q / 40)) for q in range(41)], C('#A8946A'), 7)
    for q in range(1, 12):
        an = math.pi + math.pi * q / 12
        LN((540 + 560 * math.cos(an), 1150 + 504 * math.sin(an)), (540 + 1220 * math.cos(an), 1150 + 1098 * math.sin(an)), C('#B5A27A'), 5)
    PL([(-600, 1150), (1680, 1150), (1680, 2600), (-600, 2600)], C('#D9BF86'))
    for x in range(-480, 1600, 180):
        RR(x, 1230, 110, 300, 50, C('#C9AD72'))
    PL([(-600, 1560), (1680, 1560), (1680, 2600), (-600, 2600)], C('#B8996A'))
    for x in (330, 700):                                  # the two posts and their saw-toothed rails
        RR(x, 380, 50, 1500, 4, WOOD)
    for y in range(440, 1840, 46):
        PL([(380, y), (398, y), (380, y + 40)], WOOD_D); PL([(700, y), (682, y), (700, y + 40)], WOOD_D)
    RR(290, 340, 500, 56, 6, WOOD); RR(290, 340, 500, 14, 4, WOOD_L)
    LN((330, 396), (250, 520), WOOD_D, 16); LN((750, 396), (830, 520), WOOD_D, 16)
    py = 1180 + drop_; top = py - 240
    rel = 0.0 if cut is None else sm(cut / 5.0)
    bow = 54 * (1 - rel); ext = 20 * rel
    hemp, hemp_d = C('#D9C08A'), C('#6B5637')
    apex = (540, top - 12 - bow)

    def RP(pts, w):
        rope(f, [T(*p) for p in pts], w * z, None, hemp, hemp_d)

    if cut is None:
        RP([(540, 396), apex], 14)
    else:                                                 # cut at 600: the stub swings, the rest drops onto the platform
        sw = 24 * math.sin(cut * 0.5) * math.exp(-cut / 12.0)
        RP([(540, 396), (540 + sw * 0.4, 500), (540 + sw, 590)], 14)
        g = sm(cut / 14.0)
        end = lerp((540, 624), (648, top + 80), g); mid = lerp((540, (624 + top) / 2), (612, top - 44), g)
        RP(bez(apex, mid, mid, end, 12), 14)
    RR(396, py, 288, 34, 4, WOOD); RR(396, py, 288, 10, 3, WOOD_L)                       # the platform
    for x in (404, 664):
        RR(x, top, 14, 240, 2, WOOD_D)
    RR(398, top - 8, 284, 18, 3, WOOD_D)
    spring = [(400 - ext + (280 + 2 * ext) * q / 16, top - 12 - bow * math.sin(math.pi * q / 16)) for q in range(17)]
    PA(spring, C('#3F4852'), 12); PA(spring, C('#9AA6B4'), 5)
    if lock is not None and lock < 10:
        for x in (382, 698):
            p = T(x, top - 12); star(f, p[0], p[1], (44 - 3 * lock) * z, C('#FFF3B0'), lock * 0.3)
    for x, w in ((410, 70), (614, 62)):                   # barrels
        RR(x, py - 88, w, 88, 14, WOOD_L); LN((x, py - 62), (x + w, py - 62), WOOD_D, 6); LN((x, py - 28), (x + w, py - 28), WOOD_D, 6)
    ox, oy = 540, py                                      # Elisha Otis
    LN((ox - 16, oy - 110), (ox - 20, oy - 4), INK, 24); LN((ox + 16, oy - 110), (ox + 20, oy - 4), INK, 24)
    PL([(ox - 44, oy - 250), (ox + 44, oy - 250), (ox + 58, oy - 70), (ox - 58, oy - 70)], COAT)
    PL([(ox - 8, oy - 250), (ox + 8, oy - 250), (ox + 4, oy - 150), (ox - 4, oy - 150)], C('#E9E2D0'))
    hx, hy = ox, oy - 296
    CI(hx, hy - 6, 40, C('#5A5148')); CI(hx, hy + 2, 37, FACE); PL([(hx - 36, hy + 4), (hx + 36, hy + 4), (hx + 22, hy + 54), (hx - 22, hy + 54)], C('#6A5A4A'))
    CI(hx - 14, hy - 8, 5, INK); CI(hx + 14, hy - 8, 5, INK)
    hatp = lerp((hx, hy - 40), (hx + 100, hy - 120), hat)
    hand = lerp((ox + 62, oy - 120), (hatp[0] - 4, hatp[1] + 40), hat)
    LN((ox + 40, oy - 236), hand, COAT, 22); CI(hand[0], hand[1], 12, FACE)
    lh = lerp((ox - 62, oy - 120), (ox - 116, oy - 214), arm)
    LN((ox - 40, oy - 236), lh, COAT, 22); CI(lh[0], lh[1], 12, FACE)
    RR(hatp[0] - 30, hatp[1] - 66, 60, 66, 4, INK); RR(hatp[0] - 48, hatp[1] - 6, 96, 12, 4, INK)
    RR(396, 700, 92, 16, 3, WOOD_D); LN((400, 790), (480, 712), WOOD_D, 10)               # the helper on his ledge, with the axe
    gx, gy = 446, 700
    LN((gx - 10, gy - 78), (gx - 14, gy - 2), C('#3B2E25'), 18); LN((gx + 10, gy - 78), (gx + 14, gy - 2), C('#3B2E25'), 18)
    RR(gx - 26, gy - 160, 52, 88, 12, C('#6A5238'))
    CI(gx, gy - 186, 26, FACE); PL([(gx - 28, gy - 196), (gx + 30, gy - 196), (gx + 22, gy - 220), (gx - 22, gy - 220)], C('#3B2E25'))
    sh = (gx + 14, gy - 146)
    a = 1.6 + 2.48 * (axe + 1) if axe <= 0 else 4.08 + 2.6 * axe
    ca, sa = math.cos(a), math.sin(a)
    hd, ah = (sh[0] + 44 * ca, sh[1] + 44 * sa), (sh[0] + 104 * ca, sh[1] + 104 * sa)
    LN(sh, hd, C('#E9E2D0'), 14); LN(hd, ah, WOOD_L, 8)
    PL([(ah[0] + sa * 4, ah[1] - ca * 4), (ah[0] - sa * 34, ah[1] + ca * 34), (ah[0] - sa * 30 + ca * 26, ah[1] + ca * 30 + sa * 26), (ah[0] + ca * 10, ah[1] + sa * 10)], C('#AEB8C6'))
    r = random.Random(3)                                  # the crowd
    for row in range(3):
        yb = 1650 + row * 110
        for k in range(9):
            x = -40 + k * 140 + (70 if row % 2 else 0) + r.randint(-14, 14)
            bob = 6 * math.sin(i * 0.15 + k + row) if clap is None else 14 * abs(math.sin(i * 0.55 + k * 1.7 + row))
            col = (C('#3A2F27'), C('#4A3B30'), C('#2E2621'))[(k + row) % 3]
            PL([(x - 70, yb + 40 - bob), (x + 70, yb + 40 - bob), (x + 90, yb + 500), (x - 90, yb + 500)], col)
            CI(x, yb - bob, 46, col)
            if (k + row) % 3 != 1:
                RR(x - 34, yb - 118 - bob, 68, 74, 4, col); RR(x - 52, yb - 50 - bob, 104, 12, 4, col)
            else:
                CI(x, yb - 22 - bob, 54, C('#6B5A48'))
            if clap is not None:
                ph = math.sin(i * 0.9 + k)
                for sx in (-1, 1):
                    CI(x + sx * (26 + 16 * ph), yb - 150 - bob - 20 * (k % 2), 16, FACE)


def s11(f, i, n):
    hall(f, i, 1.0 + 0.10 * sm(i / n), 540, 890, axe=-1 + sm((i - 70) / 60), arm=0.7 * math.sin(math.pi * clamp((i - 20) / 50)))
    label(f, i, 'L11a', [[('1854', T_YEL)], [('NEW YORK', T_WHITE)]], 540, 130, 96, 48)
    label(f, i, 'L11b', [[('ELISHA OTIS', T_WHITE)]], 800, 1330, 62, 113, leader=(760, 1322, 610, 1100))
    return f


def s12(f, i, n):
    c, lk, cl = EV['cut12'], EV['lock12'], EV['clap12']
    d = 0.0 if i < c else (40.0 * ((i - c) / (lk - c)) ** 2 if i < lk else 40 + 6 * math.exp(-(i - lk) / 2.5) * math.sin((i - lk) * 1.6))
    hall(f, i, 1.26 + 0.10 * sm(i / n), 540, 990, axe=clamp((i - (c - 5)) / 5.0), cut=(i - c if i >= c else None), drop_=d,
         lock=(i - lk if i >= lk else None), hat=sm((i - lk - 4) / 16), clap=(i - cl if i >= cl else None), arm=0.8 * math.sin(math.pi * clamp((i - 10) / 36)))
    dx, dy = shake(i, lk, 12, 3)
    return cam(f, 1.0, 540, 960, dx, dy)


SHOTS = {1: s01, 2: s02, 3: s03, 4: s04, 5: s05, 6: s06, 7: s07, 8: s08, 9: s09, 10: s10, 11: s11, 12: s12}
PICKS = {1: (3, 9, 60), 2: (2, 55, 105), 3: (1, 12, 70), 4: (30, 54, 72), 5: (5, 40, 70), 6: (20, 98, 102), 7: (20, 43, 60), 8: (20, 52, 80), 9: (20, 40, 61), 10: (4, 30, 66), 11: (10, 80, 150), 12: (40, 66, 110)}


def frame(k, i, n):
    return SHOTS[k](np.zeros((H, W, 3), np.uint8), i, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', action='store_true'); ap.add_argument('--only', nargs='*', type=int); ap.add_argument('--name', default='lift_2d_silent.mp4')
    a = ap.parse_args()
    os.makedirs(OUTL, exist_ok=True)
    if a.sheet:                                           # four sheets: three shots each, three frames per shot
        for part in range(4):
            rows = []
            for k in range(1 + 3 * part, 4 + 3 * part):
                tiles = []
                for fr in PICKS[k]:
                    try:
                        im = frame(k, fr, DUR[k])
                    except Exception:
                        print('SHOT', k, 'frame', fr, 'failed:'); traceback.print_exc()
                        im = np.zeros((H, W, 3), np.uint8)
                    tiles.append(cv2.resize(im, (360, 640), interpolation=cv2.INTER_AREA))
                rows.append(np.concatenate(tiles, 1))
            cv2.imwrite(os.path.join(OUTL, 'sheet%d.png' % (part + 1)), np.concatenate(rows, 0))
        print('sheets written'); return
    t_all = time.time(); total = 0
    for k in (a.only or sorted(SHOTS)):
        n = DUR[k]; t0 = time.time()
        tmp = os.path.join(OUTL, 'shot%02d.tmp.mp4' % k); final = os.path.join(OUTL, 'shot%02d.mp4' % k)
        pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for i in range(n):
            pr.stdin.write(frame(k, i, n).tobytes())
        pr.stdin.close()
        if pr.wait() != 0:
            raise SystemExit('ffmpeg failed on shot %d' % k)
        os.replace(tmp, final); total += n
        print('shot %2d  %3d frames  drawn+encoded in %.1f s' % (k, n, time.time() - t0), flush=True)
    if all(os.path.exists(os.path.join(OUTL, 'shot%02d.mp4' % k)) for k in SHOTS):
        lst = os.path.join(OUTL, 'list.txt')
        open(lst, 'w').write(''.join("file '%s'\n" % os.path.join(OUTL, 'shot%02d.mp4' % k) for k in sorted(SHOTS)))
        tmp = os.path.join(OUTL, 'joined.tmp.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', '-movflags', '+faststart', tmp], check=True)
        os.replace(tmp, os.path.join(OUTL, a.name))
        print('joined -> %s  (%d frames this run, %.1f s wall)' % (os.path.join(OUTL, a.name), total, time.time() - t_all))


if __name__ == '__main__':
    main()
