"""Staging: lettering, the 5min marks, bursts, crash zooms, and what is drawn on the finished frame (captions, speed lines, the wipe)."""
import math
import os
import random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from . import ASSETS, W as PW, H as PH
from .draw import K, C, WHITE, ORANGE, fill, stroke, oval, rr, group
from .rig import LINE
from .motion import sm, back

YELLOW, RAY = '#FFD23F', C('#FF9C3F')


def find_font(name='Inter-Black'):
    """The caption face: FIVEMIN_FONT if set, otherwise the copy in assets/fonts."""
    env = os.environ.get('FIVEMIN_FONT')
    if env:
        return env
    for ext in ('otf', 'ttf'):
        p = os.path.join(ASSETS, 'fonts', '%s.%s' % (name, ext))
        if os.path.exists(p):
            return p
    raise SystemExit('Caption font not found: put %s.otf in assets/fonts/ or set FIVEMIN_FONT to a font file.' % name)


FONT = find_font()


# ------------------------------------------------------------------ lettering and the brand
_txt = {}


def text(im, s, cx, cy, size, col='#FFFFFF', stroke_col=None, sw=0.0, k=K):
    """k = the scale of the image being drawn on: K for the scene canvas, 1 for the finished frame."""
    key = (s, round(size, 1), col, stroke_col, sw, k)
    if key not in _txt:
        f = ImageFont.truetype(FONT, max(4, int(round(size * k)))); swp = int(round(sw * k))
        l, t, r, b = ImageDraw.Draw(Image.new('RGBA', (8, 8))).textbbox((0, 0), s, font=f, stroke_width=swp)
        img = Image.new('RGBA', (r - l + 8, b - t + 8), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((4 - l, 4 - t), s, font=f, fill=col, stroke_width=swp, stroke_fill=stroke_col)
        a = np.asarray(img); _txt[key] = (a[..., 2::-1].astype(np.float32), a[..., 3:4].astype(np.float32) / 255.0)
    rgb, al = _txt[key]; h, w = al.shape[:2]
    x0, y0 = int(round(cx * k - w / 2)), int(round(cy * k - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(im.shape[1], x0 + w), min(im.shape[0], y0 + h)
    if xa >= xb or ya >= yb:
        return
    a_, c_ = al[ya - y0:yb - y0, xa - x0:xb - x0], rgb[ya - y0:yb - y0, xa - x0:xb - x0]
    im[ya:yb, xa:xb] = (im[ya:yb, xa:xb] * (1 - a_) + c_ * a_).astype(np.uint8)


def roundel(im, cx, cy, r):
    """The 5 mark: goes on anything."""
    group(im, [(oval(cx, cy, r, r), ORANGE)], max(1.5, r * 0.09), LINE)
    text(im, '5', cx, cy - r * 0.02, r * 1.3)


def board(im, cx, cy, w, h, word):
    """A sign: 5MIN LIFTS, 5MIN MART, 5MIN anything."""
    group(im, [(rr(cx - w / 2, cy - h / 2, w, h, h * 0.24), ORANGE)], 5, LINE)
    stroke(im, rr(cx - w / 2 + 9, cy - h / 2 + 9, w - 18, h - 18, h * 0.18), WHITE, 3, True)
    text(im, '5MIN ' + word, cx, cy - h * 0.02, h * 0.5)


def burst(im, cx, cy, r0, r1, n, col, rot=0.0):
    pts = [(cx + (r1 if k % 2 == 0 else r0) * math.cos(rot + k * math.pi / n), cy + (r1 if k % 2 == 0 else r0) * math.sin(rot + k * math.pi / n)) for k in range(2 * n)]
    group(im, [(pts, col)], 5, LINE)


def rays(im, cx, cy, rot):
    for k in range(10):
        a0 = rot + k * math.pi / 5
        fill(im, [(cx, cy), (cx + 2400 * math.cos(a0), cy + 2400 * math.sin(a0)), (cx + 2400 * math.cos(a0 + 0.3), cy + 2400 * math.sin(a0 + 0.3))], RAY)


def canvas(col):
    im = np.zeros((PH * K, PW * K, 3), np.uint8); im[:] = C(col)
    return im


def punch(i, t0, z1, z2, n=60.0):
    """A crash zoom at t0: in fast with a little overshoot, then a slow creep."""
    return 1.0 if i < t0 else 1 + (z1 - 1) * back((i - t0) / 5.0) + (z2 - z1) * sm((i - t0 - 5) / n)


# ---- drawn on the finished frame, so the camera never moves them
def caption(out, i, cap):
    if cap and i > cap[0]:
        t0, s, cy, size, col = cap
        text(out, s, 540, cy, size * max(0.3, back((i - t0) / 5.0)), col, '#2A1710', 11, k=1)


def focus(out, cx, cy, seed):
    """Speed lines from the edges towards the face; they change every two frames."""
    rnd = random.Random(seed); n = 34
    for k in range(n):
        a = 2 * math.pi * (k + rnd.uniform(-0.35, 0.35)) / n; r0 = rnd.uniform(0.88, 1.12); w = rnd.uniform(16, 40)
        if math.sin(a) < -0.45:                           # the top stays clear for the caption and the signs
            continue
        tip = (540 + 520 * r0 * math.cos(a), 960 + 900 * r0 * math.sin(a))          # they only live in a band round the edge of the frame
        dx, dy = tip[0] - cx, tip[1] - cy; d = math.hypot(dx, dy) + 1e-6; dx, dy = dx / d, dy / d
        far = (tip[0] + dx * 700, tip[1] + dy * 700)
        pts = [tip, (far[0] - dy * w, far[1] + dx * w), (far[0] + dy * w, far[1] - dx * w)]
        cv2.fillPoly(out, [np.int32(np.round(np.array(pts) * 16))], (255, 255, 255), cv2.LINE_AA, 4)


def wipe(out, k, five):
    """The scene change: an orange disc swallows the frame and lets it go."""
    if k > 0:
        r = int(1250 * k)
        cv2.circle(out, (540, 960), r, ORANGE, -1, cv2.LINE_AA); cv2.circle(out, (540, 960), r, LINE, 8, cv2.LINE_AA)
        if five and r > 240:
            text(out, '5', 540, 950, min(900.0, r * 0.9), k=1)
