"""Car roof and the six ropes. --shot 3: one rope snaps, five hold. --shot 4: all six snap and the car drops."""
from kit import *

SHOT = ARGS.shot or 3
set_world((0.008, 0.012, 0.022))

ROOF = mat_p('roof', (0.055, 0.06, 0.075), 0.55, 0.4)
BEAM = mat_p('beam', (0.22, 0.24, 0.27), 0.4, 0.7)
CHROME = mat_p('chrome', (0.72, 0.73, 0.76), 0.22, 1.0)
CONC = mat_noise('conc', (0.018, 0.025, 0.038), (0.05, 0.062, 0.085), 2.5, 0.9)
ROPE = mat_bands('rope', (0.26, 0.27, 0.29), (0.66, 0.67, 0.70), 70.0, 0.36, 0.85)
YEL = mat_p('yel', (0.30, 0.32, 0.35), 0.5)
LAMP = mat_e('lamp', (1.0, 0.72, 0.40), 14.0)
BOX = mat_p('jbox', (0.16, 0.20, 0.22), 0.5, 0.3)

# ------------------------------------------------------------------ shaft (fixed)
box('shaft_back', (-1.6, 1.30, -60.0), (1.6, 1.45, 16.0), CONC)
box('shaft_l', (-1.6, -1.3, -60.0), (-1.45, 1.45, 16.0), CONC)
box('shaft_r', (1.45, -1.3, -60.0), (1.6, 1.45, 16.0), CONC)
for k in range(-18, 6):
    z = 3.2 * k + 1.9
    box('ring%d' % k, (-1.45, 1.22, z), (1.45, 1.30, z + 0.22), CONC)
    for sx in (-1, 1):
        box('gbr%d_%d' % (sx, k), (min(sx * 1.17, sx * 1.45), -0.07, z - 0.9), (max(sx * 1.17, sx * 1.45), 0.07, z - 0.82), BEAM)
for sx in (-1, 1):
    box('grail%d' % sx, (sx * 1.17 - 0.03, -0.05, -60.0), (sx * 1.17 + 0.03, 0.05, 16.0), BEAM)

# ------------------------------------------------------------------ car top (moves)
car = empty('car')


def cpart(ob):
    ob.parent = car
    return ob


cpart(box('roof', (-0.92, -0.78, -2.4), (0.92, 0.78, 0.0), ROOF, 0.012))
for a, b in (((-0.92, -0.78, 0.0), (0.92, -0.74, 0.10)), ((-0.92, 0.74, 0.0), (0.92, 0.78, 0.10)),
             ((-0.92, -0.78, 0.0), (-0.88, 0.78, 0.10)), ((0.88, -0.78, 0.0), (0.92, 0.78, 0.10))):
    cpart(box('toe', a, b, YEL))
for sx in (-1, 1):
    cpart(box('upr%d' % sx, (sx * 0.80 - 0.05, -0.07, 0.0), (sx * 0.80 + 0.05, 0.07, 0.56), BEAM))
    cpart(box('shoe%d' % sx, (sx * 1.02 - 0.12, -0.09, 0.42), (sx * 1.02 + 0.10, 0.09, 0.62), BEAM, 0.01))
cpart(box('crosshead', (-0.95, -0.09, 0.55), (0.95, 0.09, 0.71), BEAM, 0.012))
cpart(box('plate', (-0.42, -0.11, 0.71), (0.42, 0.11, 0.735), CHROME))
cpart(box('jbox', (0.38, 0.40, 0.0), (0.70, 0.66, 0.22), BOX, 0.01))
cpart(tube('conduit', [(0.54, 0.40, 0.11), (0.54, 0.15, 0.11), (0.60, 0.09, 0.30), (0.60, 0.09, 0.55)], 0.016, BOX))
# caged work lamp
LX, LY, LZ = -0.58, 0.48, 0.34
cpart(cyl('lamp_post', 0.018, (LX, LY, 0.0), (LX, LY, LZ - 0.07), BEAM, seg=12))
cpart(sphere('lamp_bulb', 0.055, (LX, LY, LZ), LAMP, 2))
for a in range(4):
    ang = pi * a / 4
    ring = [(LX + 0.085 * cos(t) * cos(ang), LY + 0.085 * cos(t) * sin(ang), LZ + 0.085 * sin(t)) for t in [2 * pi * i / 16 for i in range(16)]]
    cpart(tube('cage%d' % a, ring, 0.005, BEAM, res=1, cyclic=True))
lamp_light = point('lamp_light', (LX, LY - 0.05, LZ + 0.05), 34.0, (1.0, 0.70, 0.40), 0.06)
lamp_light.parent = car

# rope sockets
RX = [-0.30 + 0.12 * i for i in range(6)]
Z0 = 0.93
for i, x in enumerate(RX):
    cpart(cyl('rod%d' % i, 0.012, (x, 0, 0.735), (x, 0, 0.80), CHROME, seg=12))
    cpart(cyl('spring%d' % i, 0.028, (x, 0, 0.745), (x, 0, 0.83), BEAM, seg=16))
    cpart(cyl('sock%d' % i, 0.032, (x, 0, 0.83), (x, 0, Z0), CHROME, seg=16, r2=0.021))

# ------------------------------------------------------------------ ropes
R_ROPE, ZTOP = 0.0185, 15.0
N_LO, N_UP = 7, 12
rnd = random.Random(21)
if SHOT == 3:
    N_FRAMES = 36
    SNAP = {0: 3}
    ZB = [1.78, 9, 9, 9, 9, 9]
else:
    N_FRAMES = 60
    SNAP = {0: 7, 1: 6, 2: 6, 3: 7, 4: 6, 5: 8}
    ZB = [1.55, 1.95, 1.40, 1.75, 2.05, 1.50]
DIRS = [(-0.9, -0.25), (-0.45, 0.5), (-0.2, -0.6), (0.25, 0.55), (0.5, -0.45), (0.95, 0.2)]
PH = [rnd.uniform(0, 6.28) for _ in range(6)]


def car_z(f):
    if SHOT == 3:
        k = f - 3
        return -0.045 * exp(-k / 7.0) * sin(0.5 * k) if k >= 0 else 0.0
    k = f - 6
    return -0.00545 * k * k if k > 0 else 0.0


def rope_pts(i, f):
    """Lower and upper halves of rope i at frame f."""
    x, zc = RX[i], car_z(f)
    zb = min(ZB[i], 3.2) if i in SNAP else 2.6
    k = f - SNAP[i] if i in SNAP else -1
    if k < 0:
        # intact: shot 3's five holding ropes shiver after the snap
        amp = 0.0
        if SHOT == 3 and f >= 3:
            amp = 0.010 * exp(-(f - 3) / 9.0) * sin(1.9 * (f - 3) + PH[i])
        lo = [(x + amp * sin(pi * j / (N_LO - 1) * 0.5), 0, zc + Z0 + (zb - Z0 - zc) * j / (N_LO - 1)) for j in range(N_LO)]
        up = [(x + amp * (1 - j / (N_UP - 1)), 0, zb + (ZTOP - zb) * j / (N_UP - 1)) for j in range(N_UP)]
        return lo, up
    dx, dy = DIRS[i]
    L = zb - Z0
    sway = 0.30 + 0.45 * exp(-k / 8.0) * cos(0.8 * k + 0.4 * i)
    lo = []
    for j in range(N_LO):
        t = j / (N_LO - 1)
        b = sway * t ** 1.7
        lo.append((x + dx * b * L, dy * b * L, zc + Z0 + L * t * (1 - 0.12 * sway * sway * t)))
    zend = min(ZTOP - 0.5, zb + 0.10 * k + 0.012 * k * k)
    ramp = min(1.0, k / 3.0)
    up = []
    for j in range(N_UP):
        z = zend + (ZTOP - zend) * j / (N_UP - 1)
        s = z - zend
        w = 0.30 * ramp * exp(-0.35 * s)
        up.append((x + w * sin(2.1 * s - 0.9 * k + PH[i]), w * 0.6 * cos(1.8 * s - 0.7 * k + PH[i]), z))
    return lo, up


ropes = []
for i in range(6):
    lo, up = rope_pts(i, -1)
    ob_lo = tube('rope_lo%d' % i, lo, R_ROPE, ROPE); ob_up = tube('rope_up%d' % i, up, R_ROPE, ROPE)
    fr_lo = empty('fray_lo%d' % i); fr_up = empty('fray_up%d' % i)
    for w in range(6):
        a = 2 * pi * w / 6 + rnd.uniform(-0.3, 0.3)
        d = (0.055 * cos(a), 0.055 * sin(a), 0.085 + rnd.uniform(0, 0.05))
        child(tube('fl%d_%d' % (i, w), [(0, 0, 0), (d[0] * 0.4, d[1] * 0.4, d[2] * 0.6), d], 0.0055, ROPE, res=1), fr_lo)
        child(tube('fu%d_%d' % (i, w), [(0, 0, 0), (d[0] * 0.4, d[1] * 0.4, -d[2] * 0.6), (d[0], d[1], -d[2])], 0.0055, ROPE, res=1), fr_up)
    ropes.append((ob_lo, ob_up, fr_lo, fr_up))

for f in range(-1, N_FRAMES + 2):
    car.location = (0, 0, car_z(f)); car.keyframe_insert('location', frame=f)
    for i, (ob_lo, ob_up, fr_lo, fr_up) in enumerate(ropes):
        lo, up = rope_pts(i, f)
        tube_key(ob_lo, lo, f); tube_key(ob_up, up, f)
        on = 1.0 if (i in SNAP and f >= SNAP[i]) else 0.0
        key(fr_lo, f, loc=lo[-1], scale=on); key(fr_up, f, loc=up[0], scale=on)
for i, f0 in SNAP.items():
    zb = ZB[i]
    sparks2('snap%d' % i, (RX[i], -0.02, zb), f0, 16 if SHOT == 4 else 26, 30 + i, (DIRS[i][0] * 0.5, -0.5, -0.6), 0.95, 0.055, 15, size=2.4)
    flash('flash%d' % i, (RX[i], -0.25, zb), f0, 55.0 if SHOT == 4 else 90.0)

# ------------------------------------------------------------------ lights and cameras
area('top', (0.3, 0.9, 7.0), (0.0, 0.0, 0.8), 1.2, 210.0, (0.42, 0.62, 1.0), spread=50)
area('front', (1.8, -3.0, 2.2), (0.0, 0.0, 0.9), 1.5, 9.0, (0.60, 0.72, 1.0))
area('warm', (-1.6, -2.2, 1.6), (0.0, 0.0, 1.2), 0.8, 30.0, (1.0, 0.74, 0.48), spread=60)
point('deep', (0.0, 0.3, -9.0), 160.0, (0.30, 0.48, 1.0), 0.5)

if SHOT == 3:
    cam, tgt = make_cam('cam3', 42, 3.5)
    rs = random.Random(8)
    for f in range(-1, N_FRAMES + 2):
        k = f - 3
        amp = 0.02 * exp(-k / 4.0) if 0 <= k < 16 else 0.0
        cam.location = (1.25, -2.30, 1.22); cam.keyframe_insert('location', frame=f)
        tgt.location = (-0.08 + rs.uniform(-1, 1) * amp, 0.0, 1.30 + rs.uniform(-1, 1) * amp); tgt.keyframe_insert('location', frame=f)
else:
    cam, tgt = make_cam('cam4', 36, 3.5)
    rs = random.Random(12)
    for f in range(-1, N_FRAMES + 2):
        k = f - 6
        amp = 0.03 * exp(-k / 5.0) if 0 <= k < 18 else 0.0
        lag = car_z(max(f - 3, 0)) * 0.94
        cam.location = (0.10, -2.30, 2.10); cam.keyframe_insert('location', frame=f)
        tgt.location = (rs.uniform(-1, 1) * amp, 0.0, 1.15 + lag + rs.uniform(-1, 1) * amp); tgt.keyframe_insert('location', frame=f)
    linear_keys(car)

setup_render()
run(lambda f: cam, N_FRAMES, os.path.join(HERE, 'f%02d' % SHOT))
