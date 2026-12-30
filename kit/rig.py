#!/usr/bin/env python3
"""5minfact figure rig: Everyman (the subject of every story) and Kyun (the mascot), drawn with OpenCV shapes (no AI, no image files).

A figure is drawn from a pose, which is a plain dict of numbers, so any two poses can be blended and every in-between is drawable:
    everyman(im, x, y, s, p)     feet at (x, y), s = size; returns where his hands, head and mouth ended up, for props
    kyun(im, x, y, s, p)
    p = pose('terror', 'a_splay')    presets by name, later ones win; pose(..., tilt=8) overrides single values
    blend(p0, p1, t)                 the pose t of the way from p0 to p1
House look: one warm dark outline round every figure, flat colour, round cheeks, the same face on both.
The big reactions (terror, bawl, gobsmack) are presets too: eyes that pop, a jaw that drops, hair on end, tears in fountains.
"""
import math
import numpy as np
from .draw import C, WHITE, ORANGE, TEARC, fill, stroke, oval, capsule, rr, bez, group

LINE = C('#3B2219')                     # the outline every 5minfact figure gets
PUPIL, MOUTH, TONGUE, TONGUE_D, TEAR_D = C('#1E120E'), C('#5A1E22'), C('#F08A8A'), C('#D96A6A'), C('#4D9BC4')


def grp(im, parts, ow):
    group(im, parts, ow, LINE)


def tub(im, pts, c, w, ow):
    stroke(im, pts, LINE, w + 2 * ow); stroke(im, pts, c, w)


def mixc(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


# ------------------------------------------------------------------ transforms and reach
def xf(x=0.0, y=0.0, rot=0.0, sx=1.0, sy=None):
    """Move, turn (degrees) and scale, as a 3x3 matrix. Chain with @: parent @ child."""
    sy = sx if sy is None else sy
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return np.array([[c * sx, -s * sy, x], [s * sx, c * sy, y], [0.0, 0.0, 1.0]])


def ap(m, pts):
    a = np.asarray(pts, np.float64)
    return (a @ m[:2, :2].T + m[:2, 2]).tolist()


def pt(m, x, y):
    return (m[0, 0] * x + m[0, 1] * y + m[0, 2], m[1, 0] * x + m[1, 1] * y + m[1, 2])


def qbez(p0, p1, p2, n=12):
    return [((1 - k / n) ** 2 * p0[0] + 2 * (1 - k / n) * (k / n) * p1[0] + (k / n) ** 2 * p2[0],
             (1 - k / n) ** 2 * p0[1] + 2 * (1 - k / n) * (k / n) * p1[1] + (k / n) ** 2 * p2[1]) for k in range(n + 1)]


def squircle(a, b, n=2.7, jaw=0.07, m=64):
    """A soft square with fuller cheeks: the head shape."""
    pts = []
    for k in range(m):
        t = 2 * math.pi * k / m; c, s = math.cos(t), math.sin(t)
        x, y = a * math.copysign(abs(c) ** (2 / n), c), b * math.copysign(abs(s) ** (2 / n), s)
        pts.append((x * (1 + jaw * max(0.0, y / b)), y))
    return pts


def five(cx, cy, k=1.0):
    """The brand "5" as a path to stroke."""
    return [(cx + px * k, cy + py * k) for px, py in [(9, -15), (-7, -15), (-9, -1)] + bez((-9, -1), (14, -9), (14, 18), (-9, 16), 10)]


def drop_shape(cx, cy, r, ang):
    """A drop flying in direction ang (degrees): its round head leads, the tail trails."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return [[(cx - sa * r * 0.8, cy + ca * r * 0.8), (cx - ca * r * 2.3, cy - sa * r * 2.3), (cx + sa * r * 0.8, cy - ca * r * 0.8)], oval(cx, cy, r, r, n=20)]


def ik(S, T, L1, L2, side):
    """Two-bone reach from S towards T: returns the middle joint (elbow, knee) and the end. The joint bends outwards on `side` (-1 left, +1 right)."""
    dx, dy = T[0] - S[0], T[1] - S[1]; d = math.hypot(dx, dy)
    if d < 1e-6:
        dx, dy, d = 0.0, 1.0, 1.0
    ux, uy = dx / d, dy / d
    d2 = min(max(d, abs(L1 - L2) + 1e-3), L1 + L2 - 1e-3)
    a = math.acos(max(-1.0, min(1.0, (L1 * L1 + d2 * d2 - L2 * L2) / (2 * L1 * d2))))
    cand = [(S[0] + L1 * (ux * math.cos(q) - uy * math.sin(q)), S[1] + L1 * (ux * math.sin(q) + uy * math.cos(q))) for q in (a, -a)]
    return max(cand, key=lambda j: side * j[0]), (S[0] + ux * d2, S[1] + uy * d2)


# ------------------------------------------------------------------ poses
BASE = dict(
    # face
    eye=1.0, pupil=1.0, lookx=0.0, looky=0.0, lidL=0.0, lidR=0.0, squeeze=0.0, arc=0.0, bhL=0.0, bhR=0.0, btL=0.0, btR=0.0,
    mo=0.0, mw=1.0, ms=0.4, mr=0.0, mx=0.0, grit=0.0, tears=0.0,
    # the big reactions: eyes pop, jaw drops, teeth and tongue show, hair stands, skin pales or flushes, sweat flies, tears fountain
    pop=0.0, jaw=0.0, teeth=0.0, tongue=0.0, fright=0.0, pale=0.0, flush=0.0, sweat=0.0, bawl=0.0, tick=0.0,
    # body: squash and stretch, jump, lean (deg), head tilt (deg), bob, breath, foot lifts, hands (relative to their own shoulder),
    # how open each hand is, pointing finger, hair tuft sway, apron on/off, head size (a big take swells the head)
    sqx=1.0, sqy=1.0, jump=0.0, lean=0.0, tilt=0.0, bob=0.0, br=0.0, fL=0.0, fR=0.0, fLx=0.0, fRx=0.0,
    hLx=-28.0, hLy=150.0, hRx=28.0, hRy=150.0, opL=0.25, opR=0.25, point=0.0, tuft=0.0, apron=0.0, hs=1.0,
    # Kyun's mark: hover, tilt, 0 = "?" .. 1 = "!", sparkles
    hov=0.0, mtilt=0.0, bang=0.0, spark=0.0)
PRESET = {
    'neutral': {},
    'happy': dict(mo=0.55, ms=1.0, bhL=3, bhR=3, lookx=0.15, looky=0.1),
    'smug': dict(lidL=0.45, lidR=0.45, mo=0.0, ms=0.9, bhL=5, bhR=5),
    'shock': dict(eye=1.25, pupil=0.7, bhL=16, bhR=16, mo=0.75, mr=1.0, mw=0.8, ms=0.0),
    'think': dict(lookx=-0.5, looky=-0.7, lidR=0.5, bhL=10, bhR=-4, mo=0.0, ms=-0.25, mw=0.8, mx=8),
    'sniff': dict(eye=0.7, lidL=0.25, lidR=0.25, bhL=10, bhR=10, btL=-0.8, btR=-0.8, mo=0.0, ms=-0.9, flush=0.35),
    'ouch': dict(squeeze=1.0, bhL=6, bhR=6, btL=-0.9, btR=-0.9, tears=1.0, mo=0.7, mr=0.25, mw=1.0, ms=-1.0),
    'joy': dict(eye=0.0, arc=1.0, bhL=7, bhR=7, mo=0.7, ms=1.0, mw=1.2),
    # the extremes
    'terror': dict(pop=1.0, pupil=0.4, bhL=24, bhR=24, btL=-1.2, btR=-1.2, mo=2.3, mw=2.6, mr=0.35, ms=0.0, jaw=1.6, teeth=1.0, tongue=1.0,
                   fright=1.0, pale=0.7, sweat=1.0, hs=1.15),
    'bawl': dict(squeeze=1.0, bawl=1.0, bhL=2, bhR=2, btL=-1.4, btR=-1.4, mo=2.4, mw=2.2, mr=0.3, ms=-0.5, jaw=1.3, tongue=1.0, flush=0.85, hs=1.12),
    'gobsmack': dict(pop=1.35, pupil=0.34, bhL=24, bhR=24, mo=3.0, mw=1.8, mr=0.55, ms=0.0, jaw=1.7, tongue=1.0, pale=0.3, sweat=1.0, fright=0.4, hs=1.15),
    # Everyman's arms
    'a_down': dict(hLx=-28, hLy=150, hRx=28, hRy=150, point=0, opL=0.25, opR=0.25), 'a_wave': dict(hRx=94, hRy=-118, opR=1.0),
    'a_up': dict(hLx=-40, hLy=-134, hRx=40, hRy=-134, opL=1.0, opR=1.0), 'a_chin': dict(hLx=48, hLy=104, hRx=-38, hRy=-28, opR=0.1, opL=0.1),
    'a_point': dict(hRx=128, hRy=-80, point=1.0, opR=0.0), 'a_ouch': dict(hLx=-6, hLy=-54, hRx=6, hRy=-54, opL=0.5, opR=0.5),
    'a_talk': dict(hRx=84, hRy=-30, hLx=-34, hLy=140, opR=0.9),
    'a_splay': dict(hLx=-112, hLy=-104, hRx=112, hRy=-104, opL=1.0, opR=1.0),
    # Kyun's arms
    'k_down': dict(hLx=-32, hLy=62, hRx=32, hRy=62), 'k_wave': dict(hLx=-32, hLy=62, hRx=44, hRy=-64), 'k_up': dict(hLx=-26, hLy=-74, hRx=26, hRy=-74),
    'k_chin': dict(hLx=-32, hLy=62, hRx=-12, hRy=52), 'k_point': dict(hLx=-32, hLy=62, hRx=62, hRy=-48),
}


def pose(*names, **over):
    p = dict(BASE)
    for n in names:
        p.update(PRESET[n])
    p.update(over)
    return {k: float(v) for k, v in p.items()}


def blend(a, b, t):
    return {k: a[k] + (b[k] - a[k]) * t for k in a}


# ------------------------------------------------------------------ the face both figures share
def face(im, m, w, p, skin, gap=34, mouth_dy=50, blush=None, blush_dy=34):
    """m maps face space (origin between the eyes) to the frame; w is the line scale."""
    L = lambda pts: ap(m, pts)
    pop, tk = p['pop'], p['tick']
    if blush is not None:
        for side in (-1, 1):
            fill(im, L(oval(side * (gap + 28), blush_dy, 19, 14)), blush)
    for side in (-1, 1):
        ex, ey = side * (gap + 8 * pop), 0.0
        if p['squeeze'] > 0.5:                            # squeezed shut: > <
            q = 1 + 0.5 * p['bawl']
            stroke(im, L([(ex + side * 14 * q, -12 * q), (ex - side * 8 * q, 0), (ex + side * 14 * q, 12 * q)]), LINE, 6.5 * w * (1 + 0.25 * p['bawl']))
            if p['tears'] > 0.5:                          # streams down the cheeks, and drops flying off
                st = [(ex + side * 2, 12), (ex + side * 9, 40), (ex + side * 6, 72)]
                stroke(im, L(st), TEAR_D, 18 * w); stroke(im, L(st), TEARC, 12.5 * w)
                stroke(im, L([(ex + side * 7, 30), (ex + side * 9, 46)]), WHITE, 3.5 * w)
                for tx, ty, r in ((ex + side * 52, 10, 7.5), (ex + side * 62, 46, 9)):
                    group(im, [(L(q), TEARC) for q in drop_shape(tx, ty, r, 90)], 2.6 * w, TEAR_D)
        elif p['eye'] < 0.18:                             # closed: a smiling arc, or a blink
            stroke(im, L(oval(ex, 6, 17, 15, 0, 200, 340, 14) if p['arc'] > 0.5 else oval(ex, -4, 17, 9, 0, 20, 160, 14)), LINE, 6.5 * w)
        else:
            o = p['eye']
            rx, ry = 19 * (1 + 0.6 * max(0.0, o - 1)) * (1 + 0.75 * pop), 23 * o * (1 + 0.75 * pop)
            group(im, [(L(oval(ex, ey, rx, ry)), WHITE)], 3.4 * w, LINE)
            pr = min(10.5 * p['pupil'], ry * 0.8)
            px, py = ex + p['lookx'] * (rx - pr) * 0.8, ey + p['looky'] * (ry - pr) * 0.8
            fill(im, L(oval(px, py, pr, pr)), PUPIL); fill(im, L(oval(px + pr * 0.36, py - pr * 0.36, pr * 0.3, pr * 0.3)), WHITE)
            lid = p['lidL' if side < 0 else 'lidR']
            if lid > 0.03:                                # a lid part of the way down
                yc = ey - ry + 1.9 * ry * lid
                cap = [q for q in oval(ex, ey, rx, ry, 0, 180, 360, 28) if q[1] <= yc]
                if len(cap) > 2:
                    fill(im, L(cap), skin); stroke(im, L([cap[0], cap[-1]]), LINE, 4.5 * w)
        bh, bt = p['bhL' if side < 0 else 'bhR'], p['btL' if side < 0 else 'btR']
        by, bw = -38 - bh, 1 + 0.7 * pop                  # brows; they stretch to wrap over a popped eye
        outer, mid, inner = (ex + side * 18 * bw, by + 2 - 6 * bt), (ex, by - 6 * (1 + pop)), (ex - side * 16 * bw, by + 10 * bt)
        ctrl = (2 * mid[0] - 0.5 * (outer[0] + inner[0]), 2 * mid[1] - 0.5 * (outer[1] + inner[1]))
        stroke(im, L(qbez(outer, ctrl, inner, 10)), LINE, 8 * w)
    if p['bawl'] > 0.3:                                   # tears in two fountains
        for side in (-1, 1):
            ex = side * gap
            arc = [(ex + side * (10 + 165 * u), 2 - 120 * u + 250 * u * u + 3 * math.sin(tk * 1.3 + u * 9)) for u in [k / 14 for k in range(15)]]
            stroke(im, L(arc), TEAR_D, 23 * w); stroke(im, L(arc), TEARC, 16 * w)
            stroke(im, L([(q[0], q[1] - 4) for q in arc[1:9]]), WHITE, 3.5 * w)
            for k in range(3):
                ph = (tk * 0.11 + k / 3.0) % 1.0
                group(im, [(L(q), TEARC) for q in drop_shape(ex + side * (182 + 46 * ph + 12 * k), 120 + 110 * ph * ph - 44 * ph, 9 * (1 - 0.5 * ph), 90 - side * 30)], 2.4 * w, TEAR_D)
    mo, mw, ms, mr, mx = p['mo'], p['mw'], p['ms'], p['mr'], p['mx']
    if p['grit'] > 0.5:
        stroke(im, L([(-20, mouth_dy + 4), (-10, mouth_dy - 4), (0, mouth_dy + 4), (10, mouth_dy - 4), (20, mouth_dy + 4)]), LINE, 5.5 * w)
    elif mo < 0.08:                                       # closed: a line that curves with the smile
        wd = 20 * mw
        stroke(im, L(qbez((mx - wd, mouth_dy - 4 * ms), (mx, mouth_dy + 9 * ms), (mx + wd, mouth_dy - 4 * ms - (6 if mx else 0)))), LINE, 6 * w)
    else:                                                 # open: from a flat-topped smile, through a round "o", to a scream
        wd, hh, cn = 24 * mw * (1 - 0.45 * mr), 30 * mo, mouth_dy - 5 * ms
        deep = hh * (1 - 0.45 * mr) * (1 - 0.35 * max(0.0, -ms))
        top = qbez((mx - wd, cn), (mx, cn - 1.1 * hh * mr + 6 * max(0.0, ms) * (1 - mr) - 14 * max(0.0, -ms)), (mx + wd, cn))
        bot = qbez((mx + wd, cn), (mx, cn + 2 * deep), (mx - wd, cn))
        group(im, [(L(top + bot[1:-1]), MOUTH)], 3.4 * w, LINE)
        if p['tongue'] > 0.3:                             # a big tongue that shakes, and the uvula on a full scream
            wob = 3 * math.sin(tk * 1.7); ty = cn + deep * 0.64
            fill(im, L(oval(mx + wob, ty, wd * 0.55, deep * 0.30)), TONGUE)
            stroke(im, L([(mx + wob, ty - deep * 0.2), (mx + wob, ty + deep * 0.14)]), TONGUE_D, 3 * w)
            if mo > 1.3:
                fill(im, L(oval(mx + 2.5 * math.sin(tk * 2.3), cn + 10, 6, 12)), TONGUE)
        elif mo > 0.35:
            fill(im, L(oval(mx, cn + hh * (0.62 - 0.2 * mr), wd * 0.5, hh * 0.22)), TONGUE)
        if p['teeth'] > 0.3 and mo > 0.6:
            stroke(im, L([(q[0], q[1] + 9) for q in top[2:-2]]), WHITE, 9 * w)


# ------------------------------------------------------------------ Everyman
SK, HAIRC, HAIR_L, SHIRT, SHIRT_D, PANT, SHOE = C('#E0A377'), C('#2A1A14'), C('#6A4634'), C('#5DA9F6'), C('#3F86D6'), C('#56627A'), C('#8A5A3C')
APRON, APRON_D = C('#2FA39A'), C('#1F7F78')


def hand_parts(hd, u, op, point, side):
    """Palm, four fingers and a thumb as shapes. u = the way the forearm points; op 0..1 = how open the hand is."""
    ux, uy = u; nx, ny = -uy, ux
    parts = [oval(hd[0] + ux * 6, hd[1] + uy * 6, 22, 22)]
    for k, (off, ln) in enumerate(((-15, 24), (-5, 30), (5, 29), (14, 23))):
        reach = (0.30 + 0.70 * op) * ln
        if point > 0.05:
            reach = ln * 0.3 + (40 * point if k == 1 else 0)
        a = math.radians(off * 1.5 * (0.4 + 0.6 * op))
        dx, dy = ux * math.cos(a) - uy * math.sin(a), ux * math.sin(a) + uy * math.cos(a)
        base = (hd[0] + ux * 14 + nx * off, hd[1] + uy * 14 + ny * off)
        parts.append(capsule(base, (base[0] + dx * reach, base[1] + dy * reach), 8, 7))
    tb = min(((hd[0] + q * nx * 17 + ux * 2, hd[1] + q * ny * 17 + uy * 2) for q in (-1, 1)), key=lambda c: side * c[0])     # thumb on the inner side
    q = 1 if (tb[0] - hd[0]) * nx + (tb[1] - hd[1]) * ny > 0 else -1
    parts.append(capsule(tb, (tb[0] + (ux * 0.5 + q * nx * 0.85) * (10 + 10 * op), tb[1] + (uy * 0.5 + q * ny * 0.85) * (10 + 10 * op)), 8.5, 7.5))
    return parts


def everyman(im, x, y, s, p, layers=('body', 'arms')):
    """layers lets a scene draw his body, then a counter or a table, then his arms over it."""
    root = xf(x, y - p['jump'] * s, 0.0, s * p['sqx'], s * p['sqy'])
    w = s * math.sqrt(p['sqx'] * p['sqy']); ow = 5 * w
    up = xf(0, -175 + p['bob'], p['lean'])                # everything above the hips
    W = lambda pts: ap(root, pts)
    U = lambda pts: ap(root @ up, pts)
    # head space: origin at the middle of the head, turning (and swelling) at the neck; a dropped jaw also pushes the skull up, clear of the shoulders
    hm = root @ up @ xf(0, -176 - 16 * p['jaw'], p['tilt'], p['hs']) @ xf(0, -88)
    Hd = lambda pts: ap(hm, pts)
    jw = 0.45 * p['jaw']
    warp = lambda yy: yy + (jw * yy * yy / 90.0 if yy > 0 else 0.0)     # the jaw drop: the lower the point, the further it falls
    skin = mixc(mixc(SK, C('#F1E4DA'), p['pale']), C('#E9694B'), 0.55 * p['flush'])
    out = {'s': w, 'head': pt(hm, 0, 0), 'mouth': pt(hm, 0, warp(56)), 'skin': skin}
    if 'body' in layers:
        for side in (-1, 1):                              # legs: hips ride on the body, feet stay where they are put
            hip = pt(up, side * 34, 0)
            knee, foot = ik(hip, (side * 38 + p['fLx' if side < 0 else 'fRx'], -34 - p['fL' if side < 0 else 'fR']), 70.7, 70.7, side)
            grp(im, [(W(capsule(hip, knee, 27)), PANT), (W(capsule(knee, foot, 25)), PANT)], ow)
            grp(im, [(W(oval(foot[0] + side * 12, foot[1] + 16, 44, 21)), SHOE)], ow)
        br = 1 + 0.02 * p['br']
        grp(im, [(U(capsule((0, -116), (0, -52), 82 * br, 72 * br)), SHIRT)], ow)
        fill(im, U(oval(0, -176, 62, 18)), SHIRT_D)       # the head's shadow on the shirt
        grp(im, [(U([(-6, -171), (-48, -168), (-25, -133)]), WHITE), (U([(6, -171), (48, -168), (25, -133)]), WHITE)], 3 * w)
        if p['apron'] > 0.5:                              # apron with the "5" on its chest
            for sx in (-1, 1):
                stroke(im, U([(sx * 40, -146), (sx * 22, -178)]), APRON_D, 10 * w)
            grp(im, [(U([(-46, -148), (46, -148), (60, -64), (72, 48), (-72, 48), (-60, -64)]), APRON)], ow)
            group(im, [(U(oval(0, -96, 28, 28)), WHITE)], 3 * w, LINE); stroke(im, U(five(0, -96, 1.2)), ORANGE, 6.5 * w)
        else:                                             # lanyard and the "5" card
            for sx in (-1, 1):
                stroke(im, U([(sx * 30, -157), (0, -87)]), ORANGE, 7 * w)
            grp(im, [(U(rr(-24, -91, 48, 58, 8)), WHITE)], 3.5 * w)
            stroke(im, U(five(0, -62)), ORANGE, 5.5 * w)
        head = [(hx * (1 - 0.16 * p['jaw'] * max(0.0, hy / 90.0)), warp(hy)) for hx, hy in squircle(98, 90)]
        grp(im, [(Hd(oval(-99, 10, 17, 23)), skin), (Hd(oval(99, 10, 17, 23)), skin), (Hd(head), skin)], ow)
        for sx in (-1, 1):
            stroke(im, Hd(qbez((sx * 104, 2), (sx * 95, 11), (sx * 104, 20), 8)), LINE, 3.5 * w)
        fr = p['fright']                                  # hair: a chunky cap with a wavy fringe; in a fright it stands on end
        arc = oval(0, -4, 106, 100, 0, 196, 344, 28)
        lift = 22.0 * min(1.0, max(fr, p['pop']))         # the hairline jumps up too, which clears the forehead for the brows
        F = lambda a_, b_, c_, n: qbez(*[(q[0], q[1] - lift * max(0.0, min(1.0, (101 - abs(q[0])) / 31.0))) for q in (a_, b_, c_)], n)
        fringe = [(101, -14)] + F((101, -14), (100, -40), (84, -58), 6)[1:] + F((84, -58), (60, -42), (34, -62), 8)[1:] \
            + F((34, -62), (6, -44), (-24, -66), 8)[1:] + F((-24, -66), (-84, -74), (-99, -16), 10)[1:]
        tip = (70 + p['tuft'] + (30 - 70) * fr, -152 - 78 * fr)
        parts = [(Hd(qbez((8, -98), (28, -132), tip, 8) + qbez(tip, (64, -118), (50, -92), 8)[1:]), HAIRC)]
        for a in (212, 238, 264, 302, 328):               # the spikes
            pa = lambda deg, k: (106 * k * math.cos(math.radians(deg)), -4 + 100 * k * math.sin(math.radians(deg)))
            parts.append((Hd([pa(a - 8, 0.98), pa(a + (4 if a < 270 else -4), 1 + 0.46 * fr), pa(a + 8, 0.98)]), HAIRC))
        grp(im, parts + [(Hd(arc + fringe), HAIRC)], ow * 0.8)
        if lift < 4:
            for a_, b_, c_ in (((-46, -94), (-14, -84), (18, -94)), ((32, -80), (58, -72), (78, -84))):
                stroke(im, Hd(qbez(a_, b_, c_, 8)), HAIR_L, 4.5 * w)
        face(im, hm @ xf(0, 6), w, p, skin, mouth_dy=warp(56) - 6, blush=mixc(mixc(C('#F28A5B'), C('#E0523A'), p['flush']), skin, 0.8 * p['pale']),
             blush_dy=warp(40) - 6 + 12 * p['pop'])
        stroke(im, Hd([(-1, 16), (-4, 32), (8, 35)]), LINE, 4.5 * w)                      # nose
        if p['sweat'] > 0.3:                              # sweat flying off
            for k, a in enumerate((-158, -128, -96, -52, -22)):
                ph = (p['tick'] * 0.09 + k * 0.23) % 1.0
                group(im, [(Hd(q), TEARC) for q in drop_shape((122 + 84 * ph) * math.cos(math.radians(a)), (122 + 84 * ph) * math.sin(math.radians(a)) - 10, 5 + 9 * (1 - ph), a)], 2.4 * w, TEAR_D)
    for side in (-1, 1):                                  # arms: the hand goes where the pose puts it, the elbow follows
        sh = pt(up, side * 78, -143)
        el, hd = ik(sh, (sh[0] + p['hLx' if side < 0 else 'hRx'], sh[1] + p['hLy' if side < 0 else 'hRy']), 80, 78, side)
        out['hL' if side < 0 else 'hR'] = pt(root, hd[0], hd[1])
        if 'arms' in layers:
            d = math.hypot(hd[0] - el[0], hd[1] - el[1]) + 1e-6; u = ((hd[0] - el[0]) / d, (hd[1] - el[1]) / d)
            parts = [capsule(sh, el, 20), capsule(el, hd, 19, 17)] + hand_parts(hd, u, p['opL' if side < 0 else 'opR'], p['point'] if side > 0 else 0.0, side)
            grp(im, [(W(q), skin) for q in parts], ow)
            mid = (sh[0] + (el[0] - sh[0]) * 0.6, sh[1] + (el[1] - sh[1]) * 0.6)
            grp(im, [(W(capsule(sh, mid, 27, 25)), SHIRT)], ow)
    return out


# ------------------------------------------------------------------ Kyun
YEL, AMB = C('#FFD23F'), C('#F2B705')
_mark = {}


def _resample(pts, n):
    a = np.asarray(pts, np.float64); seg = np.hypot(*np.diff(a, axis=0).T); cum = np.concatenate([[0.0], np.cumsum(seg)])
    t = np.linspace(0, cum[-1], n)
    return np.stack([np.interp(t, cum, a[:, 0]), np.interp(t, cum, a[:, 1])], 1)


def mark_paths(n=44):
    """The "?" and the "!" as centre lines with the same number of points, so one can turn into the other."""
    if 'q' not in _mark:
        q = [(70 * math.cos(math.radians(a)), -152 + 70 * math.sin(math.radians(a))) for a in range(172, 401, 4)]
        q += bez(q[-1], (30, -80), (0, -84), (0, -50), 12)[1:] + [(0, -26)]
        _mark['q'] = _resample(q, n); _mark['b'] = _resample([(0, -236), (0, -26)], n)
        _mark['wq'] = np.full(n, 58.0); _mark['wb'] = np.linspace(82, 46, n)
    return _mark['q'], _mark['b'], _mark['wq'], _mark['wb']


def kyun(im, x, y, s, p):
    root = xf(x, y - p['jump'] * s, 0.0, s * p['sqx'], s * p['sqy'])
    w = s * math.sqrt(p['sqx'] * p['sqy']); ow = 5 * w
    W = lambda pts: ap(root, pts)
    for sx in (-1, 1):
        grp(im, [(W(oval(sx * 30, -12, 29, 14)), AMB)], ow)
    q, b, wq, wb = mark_paths(); t = p['bang']
    mm = root @ xf(0, -182 - p['hov'], p['mtilt'])       # the mark floats over the dot, which is the head
    cs = ap(mm, q + (b - q) * t); rad = (wq + (wb - wq) * min(1.0, max(0.0, t))) / 2 * w
    for (cx, cy), r in zip(cs, rad):
        fill(im, oval(cx, cy, r + ow, r + ow, n=24), LINE)
    for (cx, cy), r in zip(cs, rad):
        fill(im, oval(cx, cy, r, r, n=24), YEL)
    if p['spark'] > 0.02:
        c0 = pt(mm, 0, -236); ln = math.sin(math.pi * min(1.0, p['spark']))
        for a in (-150, -120, -60, -30):
            ca, sa = math.cos(math.radians(a + p['mtilt'])), math.sin(math.radians(a + p['mtilt']))
            stroke(im, [(c0[0] + 72 * w * ca, c0[1] + 72 * w * sa), (c0[0] + (72 + 44 * ln) * w * ca, c0[1] + (72 + 44 * ln) * w * sa)], ORANGE, 9 * w * ln + 1)
    hands = []
    for side in (-1, 1):
        sh = (side * 56, -96)
        el, hd = ik(sh, (sh[0] + p['hLx' if side < 0 else 'hRx'], sh[1] + p['hLy' if side < 0 else 'hRy']), 42, 38, side)
        tub(im, W([sh, el, hd]), AMB, 11 * w, ow * 0.8); hands.append(hd)
    grp(im, [(W(oval(0, -98, 62, 62)), YEL)], ow)
    face(im, root @ xf(0, -104, p['tilt'], 0.62), w * 0.62, p, YEL, gap=34, mouth_dy=46, blush=C('#FFA45C'))
    for hd in hands:
        grp(im, [(W(oval(hd[0], hd[1], 17, 17)), YEL)], ow)
