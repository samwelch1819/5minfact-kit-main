"""Shapes. Everything is a list of points, filled with OpenCV at 2x size and scaled down afterwards for clean edges.
group() is what gives the house look: several parts drawn as one body, with one outline round their union.
"""
import math
import cv2
import numpy as np

K = 2                                   # everything is drawn at 2x and scaled down, for clean edges
SH = 4; SC = 1 << SH


def C(h):
    h = h.lstrip('#')
    return (int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16))


INK, WHITE = C('#0B1220'), C('#FFFFFF')
ORANGE, ORANGE_D = C('#FF8A1F'), C('#E06A00')
RED, TEARC = C('#7A1F2B'), C('#8FD3FF')


# ------------------------------------------------------------------ shapes
def P(pts):
    return (np.asarray(pts, np.float64) * (K * SC)).round().astype(np.int32)


def fill(im, pts, c):
    cv2.fillPoly(im, [P(pts)], c, cv2.LINE_AA, SH)


def stroke(im, pts, c, w, closed=False):
    cv2.polylines(im, [P(pts)], closed, c, max(1, int(round(w * K))), cv2.LINE_AA, SH)


def oval(cx, cy, rx, ry, rot=0.0, a0=0.0, a1=360.0, n=56):
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot)); pts = []
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n); px, py = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + px * cr - py * sr, cy + px * sr + py * cr))
    return pts[:-1] if a1 - a0 >= 360 else pts


def capsule(p0, p1, r0, r1=None, n=10):
    """A limb: a rounded bar from p0 (radius r0) to p1 (radius r1)."""
    r1 = r0 if r1 is None else r1
    a = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    pts = [(p1[0] + r1 * math.cos(a - math.pi / 2 + math.pi * k / n), p1[1] + r1 * math.sin(a - math.pi / 2 + math.pi * k / n)) for k in range(n + 1)]
    return pts + [(p0[0] + r0 * math.cos(a + math.pi / 2 + math.pi * k / n), p0[1] + r0 * math.sin(a + math.pi / 2 + math.pi * k / n)) for k in range(n + 1)]


def rr(x, y, w, h, r, n=8):
    r = max(0.5, min(r, w / 2, h / 2)); pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def bez(p0, p1, p2, p3, n=16):
    out = []
    for k in range(n + 1):
        t = k / n; u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0], u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def group(im, parts, ow, oc=INK):
    """Draw parts [(points, colour)] as one body: one outline round their union, no lines between them."""
    for pts, c in parts:
        fill(im, pts, oc); stroke(im, pts, oc, 2 * ow, True)
    for pts, c in parts:
        fill(im, pts, c)


def tube(im, pts, c, w, ow):
    """A thin limb along a path, with the same outline."""
    stroke(im, pts, INK, w + 2 * ow); stroke(im, pts, c, w)
