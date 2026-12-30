#!/usr/bin/env python3
"""5minfact direction test: 12 seconds that show the house style.
The character is the SUBJECT of three small stories: he never narrates and never lip-syncs, things happen to him.
His reactions are pushed to the extreme, everything in his world carries 5min branding, and the effects are loud and punchy.
Kyun and the "5" mark only appear in between: a half-second sting between two scenes, the scene wipes, and the end card.

  python examples/style_test.py --sheet     sixteen check frames -> out/style_test/x_sheet1.png, x_sheet2.png
  python examples/style_test.py             writes out/5minfact_style_test.mp4 (needs ffmpeg on the PATH)

This file is a hand-written Short: the scenes, the timing and the sound cues are all code.
The shot files in shots/ are the data that a renderer will read instead, once it is built.
"""
import math
import os
import random
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cv2
import numpy as np
from scipy.io import wavfile
from kit import ROOT, FPS
from kit.draw import K, C, WHITE, ORANGE, TEARC, fill, stroke, oval, rr, group
from kit.rig import LINE, TEAR_D, pose, blend, everyman, kyun, qbez
from kit.motion import sm, back, cam
from kit.stage import PW, PH, YELLOW, text, roundel, board, burst, rays, canvas, punch, caption, focus, wipe
from kit.sound import SR, LIMIT, tt, lp, boom, crack, slide, ding, thock, beep, hiss, clicks, clank, twang, boing, rumble, pop, eyepop, whoosh

GY = 1500                                           # the ground line
NA, NK, NB, NC, NE = 100, 24, 100, 100, 45          # frames per scene: lift, Kyun sting, onion, bill, end card
A0, K0, B0, C0, E0 = 0, NA, NA + NK, NA + NK + NB, NA + NK + NB + NC
TOTAL = E0 + NE
OUT = os.path.join(ROOT, 'out', 'style_test'); os.makedirs(OUT, exist_ok=True)


# ------------------------------------------------------------------ scene A: the lift
def lift_bg():
    im = canvas('#B4BFCF')
    fill(im, [(0, 0), (PW, 0), (PW, 300), (0, 300)], C('#8B97AB'))
    for x in (373, 707):
        stroke(im, [(x, 300), (x, GY)], C('#8F9BAE'), 7)
    stroke(im, [(0, 300), (PW, 300)], LINE, 6)
    for x in (120, 760):
        group(im, [(rr(x, 110, 200, 46, 23), C('#FFF6D8'))], 4, LINE)
    board(im, 540, 380, 420, 100, 'LIFTS')
    stroke(im, [(40, 1190), (1040, 1190)], LINE, 36); stroke(im, [(40, 1190), (1040, 1190)], C('#E3E9F1'), 24)
    fill(im, [(0, GY), (PW, GY), (PW, PH), (0, PH)], C('#76829A')); stroke(im, [(0, GY), (PW, GY)], LINE, 6)
    return im


def scene_a(im, i):
    im[:] = LIFT
    fall = i >= 22
    if fall:                                              # the walls streak upward
        rnd = random.Random(7)
        for k in range(16):
            x, ln = rnd.uniform(20, 1060), rnd.uniform(140, 320); y = (rnd.uniform(0, 1700) - i * 95) % 1700 - 200
            stroke(im, [(x, y), (x, y + ln)], C('#E6ECF4'), 6)
    calm, mid = pose('smug', 'a_down'), pose('shock', 'a_down')
    ter = pose('terror', 'a_splay', fL=64, fR=64, fLx=-44, fRx=44, jump=20)
    x = 540.0
    if i < 22:
        p = dict(calm); p['lean'] = 2 * math.sin(i * 0.3); p['tilt'] = 3 * math.sin(i * 0.3 + 1)
    elif i < 26:
        q = (i - 21) / 4.0; p = blend(calm, mid, q); p['sqy'] = 1 - 0.20 * q; p['sqx'] = 1 + 0.14 * q
    else:                                                 # the take: he goes weightless as the lift drops
        p = blend(mid, ter, back((i - 26) / 5.0)); st = math.exp(-(i - 26) / 2.5); p['sqy'] = 1 + 0.18 * st; p['sqx'] = 1 - 0.10 * st
        x += 5 * math.sin(i * 2.9); p['mo'] += 0.14 * math.sin(i * 1.9); p['jump'] += 12 * math.sin(i * 0.45); p['tilt'] = 4 * math.sin(i * 1.1)
        p['fL'] += 30 * math.sin(i * 0.9); p['fR'] -= 30 * math.sin(i * 0.9); p['hLy'] += 14 * math.sin(i * 1.3); p['hRy'] -= 14 * math.sin(i * 1.3)
    p['tick'] = i
    if 26 <= i < 38:
        burst(im, x, GY - 620, 250, 380 + 22 * (i % 2), 14, C('#FFE27A'), i * 0.2)
    group(im, [(rr(790, 470, 150, 180, 20), C('#1C2230'))], 5, LINE)          # the floor display
    text(im, '5', 865, 538, 96, '#FF4B3A' if fall else '#3DD68C')
    if not fall:
        fill(im, [(840, 630), (890, 630), (865, 600)], C('#3DD68C'))
    elif (i // 4) % 2 == 0:
        fill(im, [(840, 602), (890, 602), (865, 634)], C('#FF4B3A'))
    fill(im, oval(x, GY + 14, 140 * (1 - p['jump'] / 260), 15), C('#5F6B82'))
    everyman(im, x, GY, 1.35, p)
    sh = 28 * math.exp(-(i - 22) / 5.0) + 5 if fall else 0.0
    return dict(z=punch(i, 26, 1.20, 1.26), cy=500, shake=sh, flash=0.6 if i == 22 else (0.25 if i == 23 else 0.0), cap=(30, 'RASSI TOOT GAYI!', 215, 96, YELLOW))


# ------------------------------------------------------------------ in between: Kyun's sting
def scene_k(im, i):
    im[:] = ORANGE
    rays(im, 540, 1180, i * 0.04)
    k = back(i / 6.0); leave = max(0.0, (i - (NK - 5)) / 4.0)        # it pops up, and drops out again at the end
    pk = pose('think', 'k_chin', mtilt=14 * math.sin(i * 0.45), hov=10 * math.sin(i * 0.6))
    st = math.sin(math.pi * min(1.0, i / 7.0)); pk['sqy'] = 1 + 0.16 * st; pk['sqx'] = 1 - 0.10 * st; pk['tick'] = i
    kyun(im, 540, 1640 + (1 - k) * 900 + leave * leave * 1100, 2.3, pk)
    return dict(z=1.0, cy=960, shake=6 * math.exp(-i / 3.0), flash=0.0, cap=(2, 'KYUN?', 330, 200, '#FFFFFF'))


# ------------------------------------------------------------------ scene B: the onion
def kitchen_bg():
    im = canvas('#4A93A4'); rnd = random.Random(1)
    for _ in range(220):
        r = rnd.uniform(2, 5); fill(im, oval(rnd.uniform(0, PW), rnd.uniform(0, 1320), r, r, n=10), C('#67A9B8'))
    board(im, 330, 470, 400, 92, 'KITCHEN')
    stroke(im, [(600, 520), (980, 520)], LINE, 24); stroke(im, [(600, 520), (980, 520)], C('#C98B4A'), 13)
    for cx, col in ((670, '#E9694B'), (790, '#FFD23F'), (910, '#7FCF8A')):
        group(im, [(rr(cx - 44, 398, 88, 112, 16), C(col)), (rr(cx - 34, 380, 68, 26, 8), C('#F6DDB0'))], 5, LINE)
    roundel(im, 790, 460, 27)
    return im


def onion_whole(im, cx, cy, r):
    body = [(cx + r * 1.05 * math.sin(t), cy - r * math.cos(t) - 0.34 * r * math.exp(-(t / 0.32) ** 2)) for t in np.linspace(-math.pi, math.pi, 48, endpoint=False)]
    group(im, [(body, C('#E79A4A'))], 5, LINE)
    for dx in (-0.45, 0.0, 0.45):
        stroke(im, qbez((cx + dx * r * 0.5, cy - r * 0.9), (cx + dx * r * 1.7, cy), (cx + dx * r * 0.6, cy + r * 0.85), 10), C('#B9702C'), 3.5)


def knife(im, hx, hy, ang, s=1.0):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    T = lambda px, py: (hx + (px * ca - py * sa) * s, hy + (px * sa + py * ca) * s)
    group(im, [([T(30, -17), T(215, -21), T(246, 7), T(30, 21)], C('#D9E1EA'))], 4.5 * s, LINE)
    stroke(im, [T(42, 13), T(228, 9)], WHITE, 4 * s)
    group(im, [([T(-52, -15), T(34, -15), T(34, 15), T(-52, 15)], C('#3A2A22'))], 4.5 * s, LINE)
    return T


def scene_b(im, i):
    im[:] = KITCH
    x, fy, s = 540.0, 1662.0, 1.5
    hold = dict(apron=1, hLx=31, hLy=125, hRx=-30, hRy=96, opL=0.1, opR=0.05)
    chop, sniff = pose('smug', **hold), pose('sniff', tilt=-4, **hold)
    bawl = pose('bawl', apron=1, hLx=-104, hLy=-64, hRx=104, hRy=-64, opL=1, opR=1, tilt=-13, lean=-2)
    if i < 30:
        p = dict(chop); p['hRy'] = 96 - 44 * abs(math.sin(math.pi * (i + 4.5) / 9.0)); p['tilt'] = 2 * math.sin(i * 0.5)
    elif i < 40:
        p = blend(chop, sniff, sm((i - 30) / 6.0)); p['ms'] += 0.5 * math.sin(i * 2.2)
    elif i < 44:
        q = (i - 39) / 4.0; p = dict(sniff); p['sqy'] = 1 - 0.12 * q; p['tilt'] = 9 * q; p['bob'] = 10 * q
    else:
        p = blend(sniff, bawl, back((i - 44) / 5.0))
        x += 4 * math.sin(i * 2.7); p['mo'] += 0.2 * math.sin(i * 1.6); p['tilt'] += 3 * math.sin(i * 0.8)
        p['hLy'] += 16 * math.sin(i * 1.9); p['hRy'] -= 16 * math.sin(i * 1.9)
    p['tick'] = i
    if 44 <= i < 56:
        burst(im, x, 1000, 270, 400 + 24 * (i % 2), 14, C('#9BD6F2'), i * 0.2)
    everyman(im, x, fy, s, p, layers=('body',))
    fill(im, [(0, 1320), (PW, 1320), (PW, PH), (0, PH)], C('#F6DDB0')); fill(im, [(0, 1440), (PW, 1440), (PW, PH), (0, PH)], C('#E9C992'))
    stroke(im, [(0, 1320), (PW, 1320)], LINE, 6); stroke(im, [(0, 1440), (PW, 1440)], LINE, 5)
    group(im, [(rr(250, 1348, 600, 84, 24), C('#C98B4A'))], 5, LINE)
    onion_whole(im, 140, 1290, 62)
    group(im, [(oval(470, 1404, 74, 72, 0, 180, 360, 30), C('#A96BC0'))], 5, LINE)                  # the cut onion, and a few slices
    for r in (50, 28):
        stroke(im, oval(470, 1404, r, r, 0, 190, 350, 20), C('#E3C4EE'), 4)
    for k in range(3):
        group(im, [(oval(596 + 44 * k, 1398 - 3 * k, 32, 13), C('#F1E3F6'))], 4, LINE); stroke(im, oval(596 + 44 * k, 1398 - 3 * k, 18, 6), C('#A96BC0'), 3, True)
    if i >= 50:                                           # where the fountains land
        for side in (-1, 1):
            group(im, [(oval(540 + side * 350, 1330, min(120.0, 24 + 3.0 * (i - 50)), 11), TEARC)], 3, TEAR_D)
    a = everyman(im, x, fy, s, p, layers=('arms',))
    if i < 44:                                            # the knife is in his hand until the tears win
        T = knife(im, a['hR'][0] - 8, a['hR'][1] + 6, 180.0)
        group(im, [(oval(*T(-34 + 20 * k, 4), 11, 13), a['skin']) for k in range(3)], 4, LINE)
    else:
        knife(im, 760, 1396, 172.0)
    if 14 <= i < 52:                                      # the gas finds his eyes
        pr = sm((i - 14) / 14.0)
        for k in range(3):
            stroke(im, [(470 + 70 * v * pr + 26 * math.sin(v * 9 + i * 0.35 + k * 2) + (k - 1) * 30, 1330 - 290 * v * pr) for v in [q / 12.0 for q in range(13)]], C('#FFB25E'), 9)
    return dict(z=punch(i, 44, 1.14, 1.20), cy=600, shake=16 * math.exp(-(i - 44) / 5.0) + 3 if i >= 44 else 0.0, flash=0.4 if i == 44 else 0.0,
                cap=(48, 'PYAAZ KA BADLA!', 215, 96, YELLOW), lines=(540, 1060) if 44 <= i < 66 else None)


# ------------------------------------------------------------------ scene C: the bill
def street_bg():
    im = canvas('#BFE3F2')
    for cx, cy in ((860, 190), (200, 120)):
        fill(im, oval(cx, cy, 120, 44), WHITE); fill(im, oval(cx - 70, cy + 14, 70, 32), WHITE); fill(im, oval(cx + 80, cy + 16, 76, 30), WHITE)
    group(im, [(rr(40, 330, 590, 1190, 18), C('#F8E9C9'))], 6, LINE)                # the shop
    board(im, 335, 426, 500, 116, 'MART')
    for k in range(6):                                    # striped awning
        x0, wd, col = 60 + k * 91.67, 91.67, (ORANGE if k % 2 == 0 else WHITE)
        group(im, [([(x0, 510), (x0 + wd, 510), (x0 + wd, 600), (x0, 600)], col), (oval(x0 + wd / 2, 600, wd / 2, 30, 0, 0, 180, 14), col)], 4, LINE)
    group(im, [(rr(90, 700, 230, 430, 16), C('#9ED3E6'))], 6, LINE)
    stroke(im, [(120, 860), (220, 730)], WHITE, 10); stroke(im, [(160, 900), (280, 746)], WHITE, 6)
    group(im, [(rr(370, 690, 220, 830, 14), C('#8A5A3C'))], 6, LINE); group(im, [(rr(398, 730, 164, 290, 10), C('#9ED3E6'))], 5, LINE)
    group(im, [(rr(410, 1080, 140, 60, 10), WHITE)], 4, LINE); text(im, 'OPEN', 480, 1109, 36, '#2FA39A')
    group(im, [(oval(566, 1200, 14, 14), C('#FFD23F'))], 4, LINE)
    stroke(im, [(630, 600), (736, 600)], LINE, 12); stroke(im, [(720, 600), (720, 640)], LINE, 6); roundel(im, 720, 692, 54)     # the hanging sign
    fill(im, [(0, GY), (PW, GY), (PW, PH), (0, PH)], C('#C7CDD6')); stroke(im, [(0, GY), (PW, GY)], LINE, 6)
    car = C('#F4F6FA')                                    # the 5MIN MOTORS car
    group(im, [([(722, 1296), (772, 1180), (980, 1180), (1034, 1296)], car), (rr(660, 1290, 390, 160, 44), car)], 6, LINE)
    group(im, [([(744, 1290), (784, 1200), (862, 1200), (862, 1290)], C('#9ED3E6'))], 4, LINE)
    group(im, [([(880, 1290), (880, 1200), (968, 1200), (1008, 1290)], C('#9ED3E6'))], 4, LINE)
    fill(im, [(666, 1392), (1044, 1392), (1044, 1414), (666, 1414)], ORANGE)
    text(im, '5MIN MOTORS', 855, 1348, 34, '#3B2219')
    for wx in (750, 960):
        group(im, [(oval(wx, 1456, 58, 58), C('#2A2F3A'))], 6, LINE); roundel(im, wx, 1456, 27)
    group(im, [(rr(662, 1304, 28, 44, 10), C('#FFE27A'))], 4, LINE)
    return im


def scene_c(im, i):
    im[:] = STREET
    x, s = 320.0, 1.3
    hold = dict(hRx=44, hRy=40, opR=0.1)
    read, shock = pose('happy', lookx=0.5, looky=0.55, **hold), pose('shock', lookx=0.5, looky=0.6, **hold)
    gob = pose('gobsmack', lookx=0.45, looky=0.65, hLx=-38, hLy=-79, opL=0.15, bob=22, **hold)      # free fist against his cheek
    if i < 24:
        p = dict(read); p['tilt'] = 3 * math.sin(i * 0.35)
    elif i < 30:
        q = (i - 23) / 6.0; p = blend(read, shock, q); p['sqy'] = 1 - 0.16 * q; p['sqx'] = 1 + 0.12 * q
    else:
        p = blend(shock, gob, back((i - 30) / 5.0)); st = math.exp(-(i - 30) / 2.5); p['sqy'] = 1 + 0.16 * st; p['sqx'] = 1 - 0.09 * st
        x += 4 * math.sin(i * 2.8); p['mo'] += 0.15 * math.sin(i * 1.7); p['jaw'] += 0.08 * math.sin(i * 1.7)
    p['tick'] = i
    if 30 <= i < 42:
        burst(im, x, GY - 600, 240, 370 + 24 * (i % 2), 14, C('#FFE27A'), i * 0.2)
    fill(im, oval(x, GY + 14, 135, 14), C('#A9B0BC'))
    a = everyman(im, x, GY, s, p)
    hx, hy = a['hR']                                      # the bill: it keeps unrolling, down to the ground and off along it
    ln = 150.0 if i < 30 else min(1700.0, 150 + 70.0 * (i - 30))
    down = min(ln, GY - 6 - hy)
    if ln > down:
        group(im, [(rr(hx - 48, GY - 8, min(700.0, ln - down) + 96, 36, 6), WHITE)], 4, LINE)
    group(im, [(rr(hx - 48, hy - 6, 96, down + 6, 6), WHITE)], 4, LINE)
    roundel(im, hx, hy + 46, 24)
    for k in range(int((down - 96) // 30)):
        stroke(im, [(hx - 32, hy + 96 + 30 * k), (hx + (32 if k % 3 else 8), hy + 96 + 30 * k)], C('#9AA3B2'), 4)
    group(im, [(oval(hx - 22 + 22 * k, hy + 2, 12, 14), a['skin']) for k in range(3)], 4, LINE)
    return dict(z=punch(i, 30, 1.10, 1.14), cy=500, shake=24 * math.exp(-(i - 30) / 5.0) + 2 if i >= 30 else 0.0, flash=0.5 if i == 30 else 0.0,
                cap=(34, 'ITNA BILL?!', 215, 112, YELLOW), lines=(300, 1010) if 30 <= i < 52 else None)


# ------------------------------------------------------------------ end card
def scene_e(im, i):
    im[:] = ORANGE
    rays(im, 540, 600, i * 0.02)
    k = back(i / 8.0)
    group(im, [(oval(540, 600, 250 * k, 250 * k), WHITE)], 8, LINE); text(im, '5', 540, 590, 340 * max(0.05, k), '#FF8A1F')
    if i >= 8:
        text(im, '5MINFACT', 540, 960, 128 * max(0.05, back((i - 8) / 6.0)), '#FFFFFF', '#3B2219', 11)
    q = back((i - 18) / 6.0) if i >= 18 else 0.0
    j = math.sin(math.pi * min(1.0, max(0.0, (i - 18) / 11.0)))
    pe = blend(pose('happy', 'a_down', lookx=0.3, looky=-0.8), pose('joy', hLx=-92, hLy=-128, hRx=92, hRy=-128, opL=1, opR=1), q); pe['jump'] = 60 * j; pe['tick'] = i
    everyman(im, 300, 1740, 1.05, pe)
    pk = blend(pose('happy', 'k_down', lookx=-0.3, looky=-0.8), pose('joy', 'k_up', bang=1.0), q); pk['jump'] = 70 * j
    pk['spark'] = max(0.0, min(1.0, (i - 19) / 16.0)) if i < 35 else 0.0
    kyun(im, 790, 1740, 1.1, pk)
    return dict(z=1.0, cy=960, shake=0.0, flash=0.0)


LIFT, KITCH, STREET = lift_bg(), kitchen_bg(), street_bg()
SCENES = ((scene_a, NA), (scene_k, NK), (scene_b, NB), (scene_c, NC), (scene_e, NE))
WIPES = ((K0, True, False, False), (B0, False, True, False), (C0, True, True, True), (E0, True, False, False))   # frame, in, out, with the 5


def frame(g):
    im = np.empty((PH * K, PW * K, 3), np.uint8)
    start = 0
    for fn, n in SCENES:
        if g < start + n:
            i = g - start; fx = fn(im, i); break
        start += n
    out = cv2.resize(im, (PW, PH), interpolation=cv2.INTER_AREA)
    r = random.Random(g * 5 + 3)
    out = cam(out, fx['z'], 540, fx['cy'], r.uniform(-1, 1) * fx['shake'], r.uniform(-1, 1) * fx['shake'])
    if fx.get('lines'):
        focus(out, fx['lines'][0], fx['lines'][1], g // 2)
    caption(out, i, fx.get('cap'))
    if fx['flash'] > 0:
        out = cv2.addWeighted(out, 1 - fx['flash'], np.full_like(out, 255), fx['flash'], 0)
    for b, w_in, w_out, five in WIPES:
        if w_in and b - 4 <= g < b:
            wipe(out, (g - b + 5) / 4.0, five)
        elif w_out and b <= g < b + 4:
            wipe(out, 1 - (g - b + 1) / 4.0, five)
    return out


# ------------------------------------------------------------------ sound: every cue sits on a picture frame number
def audio(path):
    n = int(TOTAL / FPS * SR); a = np.zeros(n)

    def put(sig, fr, db):
        i0 = int(fr / FPS * SR)
        if 0 <= i0 < n:
            sig = sig[:n - i0]; a[i0:i0 + len(sig)] += sig * 10 ** (db / 20)

    # A: a calm lift, cut dead by the snap
    calm = np.zeros(int(22 / FPS * SR))
    for fr, f in ((0, 1568.0), (5, 784.0), (10, 987.8), (15, 1174.7)):
        s = ding(f, 0.8) * (0.9 if fr == 0 else 0.5); j = int(fr / FPS * SR); s = s[:len(calm) - j]; calm[j:j + len(s)] += s
    hum = tt(22 / FPS); calm += 0.12 * (np.sin(2 * np.pi * 50 * hum) + 0.5 * np.sin(2 * np.pi * 100 * hum))
    calm[-240:] *= np.linspace(1, 0, 240)
    put(calm, 0, -15)
    put(crack(), 22, -5); put(boom(), 22, -2); put(twang(), 22, -11); put(rumble(2.5), 22, -15)
    for fr in (25, 32, 39, 46, 53, 60, 67, 74):
        put(beep(), fr, -18)
    put(slide(250, 900, 0.18), 26, -12); put(eyepop(), 26, -10); put(eyepop(), 28, -10); put(whoosh(0.25), 26, -13)
    put(slide(1900, 520, 2.3, vib=0.025), 27, -10); put(hiss(2.4, 300, 2500), 26, -15); put(pop(), 30, -13)
    # in between: Kyun
    put(whoosh(), K0 - 5, -11); put(boing(), K0, -6); put(pop(), K0 + 2, -12); put(ding(659.3, 0.3), K0 + 6, -11); put(ding(987.8, 0.5), K0 + 10, -10)
    put(whoosh(), B0 - 4, -11); put(pop(), B0, -14)
    # B: the onion
    for fr in (5, 14, 23):
        put(thock(), B0 + fr, -8)
    put(hiss(1.0, 3000, 9000), B0 + 16, -20); put(hiss(0.12, 1300, 4200), B0 + 32, -16); put(hiss(0.12, 1300, 4200), B0 + 37, -16)
    put(slide(300, 700, 0.13), B0 + 40, -13); put(boom(0.6), B0 + 44, -4); put(whoosh(0.25), B0 + 44, -13); put(clank(), B0 + 46, -12)
    for fr in (44, 62, 80):
        put(lp(slide(640, 300, 0.56, saw=True, vib=0.05), 2200), B0 + fr, -8)
    put(hiss(1.8, 2000, 7000, 0.4), B0 + 45, -19); put(pop(), B0 + 48, -13)
    # B -> C wipe
    put(whoosh(), C0 - 5, -11); put(pop(), C0, -14)
    # C: the bill
    put(ding(2093, 0.6), C0 + 2, -15); put(ding(2637, 0.6), C0 + 6, -15); put(hiss(0.15, 2500, 9000), C0 + 14, -20); put(slide(400, 1400, 0.1), C0 + 24, -13)
    put(boom(), C0 + 30, -2); put(eyepop(), C0 + 30, -9); put(eyepop(), C0 + 32, -9); put(whoosh(0.25), C0 + 30, -13)
    put(lp(slide(800, 110, 0.42, saw=True), 2600), C0 + 30, -9); put(thock(), C0 + 33, -12)
    put(clicks(0.7, 26, 50), C0 + 32, -16); put(ding(2637, 0.7), C0 + 53, -11); put(ding(3136, 0.7), C0 + 55, -12); put(pop(), C0 + 34, -13)
    # end card
    put(whoosh(), E0 - 5, -11); put(boom(0.5), E0, -8); put(pop(), E0 + 8, -13)
    put(slide(400, 1600, 0.12, tau=0.05), E0 + 18, -11); put(ding(1318.5), E0 + 20, -9); put(ding(1975.5), E0 + 24, -10)
    a = np.tanh(a * 1.3) / 1.3
    a *= 0.84 / np.abs(a).max()
    wavfile.write(path, SR, (a * 32767).astype(np.int16))


PICKS = [10, 24, 30, 70, K0 + 6, K0 + 14, B0 + 10, B0 + 36, B0 + 50, B0 + 85, C0 + 15, C0 + 36, C0 + 70, E0 + 6, E0 + 22, E0 + 41]


def main():
    if '--sheet' in sys.argv:
        tiles = [cv2.resize(frame(g), (360, 640), interpolation=cv2.INTER_AREA) for g in PICKS]
        for k in (0, 1):
            t = tiles[8 * k:8 * k + 8]
            cv2.imwrite(os.path.join(OUT, 'x_sheet%d.png' % (k + 1)), np.concatenate([np.concatenate(t[:4], 1), np.concatenate(t[4:], 1)], 0))
        print('wrote', os.path.join(OUT, 'x_sheet1.png'), 'and x_sheet2.png'); return
    parts, start = [], 0
    for idx, (fn, cnt) in enumerate(SCENES):
        tmp = os.path.join(OUT, 'x%d.tmp.mp4' % idx); final = os.path.join(OUT, 'x%d.mp4' % idx)
        pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (PW, PH), '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for g in range(start, start + cnt):
            pr.stdin.write(frame(g).tobytes())
        pr.stdin.close()
        if pr.wait() != 0:
            raise SystemExit('ffmpeg failed on scene %d' % idx)
        os.replace(tmp, final); parts.append(final); start += cnt; print('scene', idx, 'done', flush=True)
    lst = os.path.join(OUT, 'x_list.txt'); open(lst, 'w').write(''.join("file '%s'\n" % q for q in parts))
    silent = os.path.join(OUT, 'x_silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', silent], check=True)
    wav = os.path.join(OUT, 'x.wav'); audio(wav)
    tmp = os.path.join(ROOT, 'out', '5minfact_style_test.tmp.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', LIMIT, '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', tmp], check=True)
    final = os.path.join(ROOT, 'out', '5minfact_style_test.mp4'); os.replace(tmp, final); print('wrote', final)


if __name__ == '__main__':
    main()
