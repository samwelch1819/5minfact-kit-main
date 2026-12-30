"""Easing and the camera."""
import cv2
import numpy as np
from . import W, H


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sm(t):
    """Smooth step: ease in and out, 0 to 1."""
    t = clamp(t)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def back(t):
    """Ease out with a little overshoot: the snap in every take."""
    t = clamp(t)
    return 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2


def cam(f, z=1.0, cx=W / 2, cy=H / 2, dx=0.0, dy=0.0):
    """Zoom the finished frame by z about (cx, cy) and shift it by (dx, dy): crash zooms and screen shake."""
    M = np.float32([[z, 0, (1 - z) * cx + dx], [0, z, (1 - z) * cy + dy]])
    return cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
