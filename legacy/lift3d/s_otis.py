"""1854, the exhibition hall. --shot 11: Otis on the raised platform, the helper lifts the axe.
--shot 12: the rope is cut, the platform drops a little and locks, Otis lifts his hat."""
from kit import *

SHOT = ARGS.shot or 11
set_world((0.50, 0.43, 0.34), 0.34)
rnd = random.Random(1854)

WOOD = mat_noise('wood', (0.24, 0.13, 0.055), (0.38, 0.22, 0.10), 6.0, 0.7)
WOOD2 = mat_p('wood2', (0.16, 0.085, 0.04), 0.7)
FLOORM = mat_noise('floorm', (0.26, 0.18, 0.11), (0.36, 0.26, 0.16), 2.0, 0.75)
IRON = mat_p('iron', (0.07, 0.11, 0.12), 0.5, 0.6)
SPRING = mat_p('springm', (0.60, 0.62, 0.66), 0.28, 0.9)
HEMP = mat_p('hemp', (0.62, 0.48, 0.27), 0.8)
CREAM = mat_p('cream', (0.55, 0.46, 0.33), 0.85)
SKYM = mat_e('skym', (1.0, 0.84, 0.60), 0.80)
BLACK = mat_p('black', (0.018, 0.018, 0.022), 0.55)
FAIR = mat_p('fair', (0.70, 0.50, 0.38), 0.55)
BEARD = mat_p('beard', (0.20, 0.15, 0.11), 0.8)
WHITE = mat_p('white', (0.80, 0.78, 0.72), 0.7)
VEST = mat_p('vest', (0.30, 0.17, 0.08), 0.7)
STEELM = mat_p('steelm', (0.55, 0.57, 0.60), 0.3, 0.9)
BAN = [mat_p('ban0', (0.45, 0.05, 0.04), 0.8), mat_p('ban1', (0.70, 0.60, 0.40), 0.8), mat_p('ban2', (0.05, 0.09, 0.26), 0.8)]
COATS = [mat_p('c%d' % i, c, 0.8) for i, c in enumerate(
    [(0.06, 0.05, 0.05), (0.17, 0.10, 0.06), (0.10, 0.14, 0.11), (0.25, 0.07, 0.07), (0.12, 0.13, 0.20), (0.30, 0.25, 0.17), (0.22, 0.20, 0.19)])]
HAIRS = [mat_p('h%d' % i, c, 0.85) for i, c in enumerate([(0.03, 0.025, 0.02), (0.12, 0.07, 0.035), (0.30, 0.29, 0.27)])]
SKINS = [mat_p('s%d' % i, c, 0.6) for i, c in enumerate([(0.70, 0.50, 0.38), (0.62, 0.42, 0.30), (0.74, 0.56, 0.44)])]

HY = 6.0                       # the hoist stands at y = 6
# ------------------------------------------------------------------ hall
box('floor', (-14, -16, -0.2), (14, 42, 0.0), FLOORM)
quad('skyback', (-40, 44, -2), (40, 44, -2), (40, 44, 40), (-40, 44, 40), SKYM)
quad('skytop', (-40, -20, 19), (40, -20, 19), (40, 44, 19), (-40, 44, 19), SKYM)
for sx in (-1, 1):
    box('sidewall%d' % sx, (sx * 10.6 - 0.2, -16, 0), (sx * 10.6 + 0.2, 42, 6.5), CREAM)
for y in (2, 7, 12, 17, 22, 27, 32):
    arc = [(10 * cos(pi * i / 28), y, 6.5 + 10 * sin(pi * i / 28)) for i in range(29)]
    tube('arch%d' % y, arc, 0.10, IRON, res=2)
    arc2 = [(10.6 * cos(pi * i / 28), y, 6.5 + 10.6 * sin(pi * i / 28)) for i in range(29)]
    tube('arch2%d' % y, arc2, 0.05, IRON, res=1)
    for sx in (-1, 1):
        cyl('col%d%d' % (y, sx), 0.15, (sx * 10, y, 0), (sx * 10, y, 6.5), IRON, seg=16)
for a in range(1, 12):
    ang = pi * a / 12
    tube('purlin%d' % a, [(10 * cos(ang), 2, 6.5 + 10 * sin(ang)), (10 * cos(ang), 32, 6.5 + 10 * sin(ang))], 0.04, IRON, res=1)
for i, (x, y) in enumerate(((-6.5, 7), (6.5, 7), (-4.2, 12), (4.2, 12), (-7.5, 17), (7.5, 17), (-2.5, 22), (2.5, 22))):
    zt = 6.5 + sqrt(max(0.0, 100 - x * x)) - 0.6
    box('banner%d' % i, (x - 0.55, y - 0.02, zt - 3.0), (x + 0.55, y + 0.02, zt), BAN[i % 3])

# ------------------------------------------------------------------ hoist frame
PX = 1.16                       # post centres
for sx in (-1, 1):
    box('post%d' % sx, (sx * PX - 0.12, HY - 0.12, 0), (sx * PX + 0.12, HY + 0.12, 8.5), WOOD, 0.01)
    x0 = sx * (PX - 0.12)
    pts = [(x0 + sx * 0.02, 1.0)]
    z = 1.0
    while z < 8.1:
        pts += [(x0 - sx * 0.08, z), (x0, z + 0.26)]
        z += 0.26
    pts.append((x0 + sx * 0.02, z))
    if sx > 0:
        pts = pts[::-1]
    prism_xz('rack%d' % sx, pts, HY - 0.07, HY + 0.07, IRON)
    box('foot%d' % sx, (sx * PX - 0.45, HY - 0.4, 0), (sx * PX + 0.45, HY + 0.4, 0.18), WOOD2, 0.02)
box('topbeam', (-1.55, HY - 0.14, 8.5), (1.55, HY + 0.14, 8.8), WOOD, 0.01)
for x in (0.0, -1.38):
    cyl('pulley%.1f' % x, 0.13, (x, HY - 0.05, 8.80), (x, HY + 0.05, 8.80), IRON, seg=24)
# helper's ledge with a ladder
LZ = 7.55
box('ledge', (-2.35, HY - 0.45, LZ - 0.08), (-1.28, HY + 0.45, LZ), WOOD2, 0.01)
tube('brace', [(-2.3, HY, LZ - 0.08), (-1.3, HY, LZ - 1.1)], 0.04, WOOD2, res=1)
for dy in (-0.22, 0.22):
    tube('ladder%.2f' % dy, [(-2.75, HY + dy, 0), (-2.25, HY + dy, LZ)], 0.035, WOOD2, res=1)
for k in range(1, 22):
    t = k / 22
    tube('rung%d' % k, [(-2.75 + 0.5 * t, HY - 0.22, LZ * t), (-2.75 + 0.5 * t, HY + 0.22, LZ * t)], 0.022, WOOD2, res=1)
# winch at the foot of the left post
cyl('drum', 0.20, (-1.62, HY - 0.35, 0.55), (-1.62, HY + 0.35, 0.55), WOOD2, seg=20)
for dy in (-0.4, 0.4):
    box('winchf%.1f' % dy, (-1.85, HY + dy - 0.04, 0), (-1.39, HY + dy + 0.04, 0.8), WOOD, 0.01)

# ------------------------------------------------------------------ platform (moves)
PZ, DROP = 5.0, 0.22
F_CUT = 5 if SHOT == 12 else 10 ** 6
N_FRAMES = 44 if SHOT == 12 else 42


def plat_dz(f):
    k = f - F_CUT
    if k <= 0:
        return 0.0
    if k < 6.35:
        return -0.00545 * k * k
    j = k - 6.35
    return -DROP - 0.03 * exp(-j / 2.5) * cos(1.3 * j)


plat = empty('plat', (0, HY, PZ))
child(box('deck', (-0.98, -0.85, -0.13), (0.98, 0.85, 0.0), WOOD, 0.01), plat)
for sx in (-1, 1):
    child(box('pstile%d' % sx, (sx * 0.88 - 0.06, -0.06, 0.0), (sx * 0.88 + 0.06, 0.06, 2.0), WOOD2, 0.01), plat)
    child(box('guide%d' % sx, (sx * 0.94, -0.10, 0.2), (sx * 1.03, 0.10, 0.5), IRON), plat)
child(box('pbar', (-0.94, -0.07, 1.92), (0.94, 0.07, 2.06), WOOD2, 0.01), plat)
for i, (bx, by) in enumerate(((0.55, 0.35), (-0.58, 0.40))):
    child(cyl('barrel%d' % i, 0.24, (bx, by, 0.0), (bx, by, 0.62), WOOD, seg=20, bevel=0.03), plat)
    for hz in (0.12, 0.50):
        child(cyl('hoop%d%.1f' % (i, hz), 0.247, (bx, by, hz), (bx, by, hz + 0.04), IRON, seg=20), plat)
child(box('crate', (-0.10, 0.30, 0.0), (0.22, 0.66, 0.36), WOOD2, 0.01), plat)

# the wagon spring on top: bowed while the rope pulls, flat and locked once it is cut
N_SP = 11


def spring_pts(lock):
    half = 1.00 + 0.085 * lock
    bow = 0.34 - 0.24 * lock
    return [(half * (2 * i / (N_SP - 1) - 1), 0.0, 2.10 + bow * (1 - (2 * i / (N_SP - 1) - 1) ** 2)) for i in range(N_SP)]


spring = tube('spring', spring_pts(0), 0.03, SPRING, res=2); spring.parent = plat
child(box('spring_seat', (-0.12, -0.08, 2.06), (0.12, 0.08, 2.12), IRON), plat)

# ------------------------------------------------------------------ rope
P1, P2, CUT = (0.0, 8.95), (-1.38, 8.95), (-0.52, 8.95)
N_R = 14


def path_a(f):
    """Platform side: spring centre -> centre pulley -> along the beam to the cut."""
    sz = PZ + plat_dz(f) + 2.10 + (0.34 - 0.24 * lock_at(f))
    up = [(0.0, sz + (P1[1] - sz) * i / 7) for i in range(8)]
    along = [(CUT[0] * i / 6, P1[1]) for i in range(1, 7)]
    return up + along


def drape_a(f):
    sz = PZ + plat_dz(f) + 2.10 + 0.10
    return [(0.03 * i + 0.30 * sin(min(1.0, i / 5) * pi / 2), sz + 0.10 * sin(pi * min(i, 3) / 3) - 0.135 * max(0, i - 2)) for i in range(N_R)]


def path_b():
    """Winch side: the cut -> left pulley -> down to the drum."""
    along = [(CUT[0] + (P2[0] - CUT[0]) * i / 4, P2[1]) for i in range(5)]
    down = [(P2[0] - 0.13, P2[1] - 0.1 - (P2[1] - 0.75) * i / 8) for i in range(9)]
    return along + down


def pile_b():
    return [(-1.75 - 0.05 * i + 0.12 * sin(1.9 * i), 0.08 + 0.02 * (i % 2)) for i in range(N_R)]


def lock_at(f):
    return clamp((f - F_CUT - 5.5) / 1.5)


def fall(f, delay=0):
    k = f - F_CUT - delay
    return 0.0 if k <= 0 else clamp((k / 15.0) ** 2)


rope_a = tube('rope_a', [(x, HY, z) for x, z in path_a(0)], 0.032, HEMP, res=2)
rope_b = tube('rope_b', [(x, HY - 0.0, z) for x, z in path_b()], 0.032, HEMP, res=2)
for f in range(-1, N_FRAMES + 2):
    plat.location = (0, HY, PZ + plat_dz(f)); plat.keyframe_insert('location', frame=f)
    tube_key(spring, spring_pts(lock_at(f)), f)
    t = fall(f)
    a0, a1 = path_a(f), drape_a(f)
    tube_key(rope_a, [(a0[i][0] + (a1[i][0] - a0[i][0]) * t, HY - 0.25 * t * min(1, i / 4), a0[i][1] + (a1[i][1] - a0[i][1]) * t) for i in range(N_R)], f)
    t = fall(f, 1)
    b0, b1 = path_b(), pile_b()
    tube_key(rope_b, [(b0[i][0] + (b1[i][0] - b0[i][0]) * t, HY + 0.3 * t * sin(i), b0[i][1] + (b1[i][1] - b0[i][1]) * t) for i in range(N_R)], f)
linear_keys(plat)

# ------------------------------------------------------------------ Otis and the helper
O = make_person('otis', BLACK, BLACK, FAIR, BEARD, BLACK)
O['root'].parent = plat; O['root'].location = (0.0, -0.42, 0.0)
O['head'].scale = (1.15, 1.15, 1.15)
child(box('coat', (-0.20, -0.125, -0.52), (0.20, 0.125, 0.02), BLACK, 0.06), O['hips'])
child(box('shirtfront', (-0.05, -0.122, 0.26), (0.05, -0.112, 0.50), WHITE, 0.01), O['spine'])
bd = child(sphere('beard', 0.105, (0, -0.085, 0.045), BEARD, 3), O['head']); bd.scale = (1.05, 0.8, 1.0)
hat = empty('hat', (0, 0.0, 0.275), O['head'])
child(cyl('hat_crown', 0.118, (0, 0, 0.0), (0, 0, 0.26), BLACK, seg=24), hat)
child(cyl('hat_brim', 0.20, (0, 0, 0.0), (0, 0, 0.022), BLACK, seg=24), hat)
hat.rotation_euler = (radians(-6), 0, 0)
hat2 = empty('hat2', (0, 0, -0.33), O['el_r'])             # the same hat, in his raised hand
child(cyl('hat2_crown', 0.118, (0, 0, 0.0), (0, 0, -0.26), BLACK, seg=24), hat2)
child(cyl('hat2_brim', 0.20, (0, 0, 0.0), (0, 0, -0.022), BLACK, seg=24), hat2)

Hp = make_person('helper', WHITE, WOOD2, SKINS[1], BEARD, BLACK)
Hp['root'].location = (-1.72, HY, LZ); Hp['root'].rotation_euler = (0, 0, radians(90))
child(box('vest', (-0.195, -0.12, 0.02), (0.195, 0.12, 0.40), VEST, 0.07), Hp['spine'])
cap = child(cyl('cap', 0.155, (0, -0.02, 0.265), (0, -0.02, 0.31), WOOD2, seg=20), Hp['head'])
axe = empty('axe', (0, 0, -0.26), Hp['el_r'])
child(cyl('axe_handle', 0.02, (0, 0, 0.12), (0, 0, -0.72), WOOD, seg=10), axe)
child(prism_xz('axe_head', [(-0.02, -0.60), (-0.02, -0.74), (0.02, -0.74), (0.02, -0.60)], -0.22, 0.03, STEELM), axe)

if SHOT == 11:
    pose(O, spine=(-2, 0, 0), head=(-4, 0, 0), sh_r=(4, 8, 0), el_r=(-12, 0, 0), sh_l=(4, -8, 0), el_l=(-12, 0, 0))
    key(hat2, 0, scale=0.0)
    for f, t in ((0, 0.0), (8, 0.0), (36, 1.0), (N_FRAMES, 1.0)):       # the helper raises the axe
        a = -62 - 100 * t
        pose(Hp, f, spine=(-4 * t, 0, 0), head=(-10 * t, 0, 0), sh_r=(a, 6, 0), el_r=(-34 + 20 * t, 0, 0), sh_l=(a + 6, -6, 0), el_l=(-40 + 20 * t, 0, 0))
    for f, t in ((0, 0.0), (10, 0.0), (30, 1.0), (N_FRAMES, 1.0)):     # Otis opens an arm to the crowd
        pose(O, f, sh_l=(4 - 18 * t, -8 - 58 * t, 0), el_l=(-12 - 30 * t, 0, 0), head=(-4 - 4 * t, 0, 6 * t))
else:
    for f, t in ((0, 0.0), (F_CUT, 1.0), (F_CUT + 6, 1.08), (N_FRAMES, 1.05)):   # the axe comes down
        a = -162 + 78 * t
        pose(Hp, f, spine=(8 * t, 0, 0), head=(6 * t, 0, 0), sh_r=(a, 6, 0), el_r=(-14 - 6 * t, 0, 0), sh_l=(a + 6, -6, 0), el_l=(-20 - 6 * t, 0, 0))
    J = F_CUT + 6
    for f, kn, up in ((0, 0, 0.0), (J, 0, 0.0), (J + 3, 1, 0.0), (J + 9, 0.15, 0.25), (J + 22, 0, 1.0), (N_FRAMES, 0, 1.0)):
        O['hips'].location = (0, 0, 0.93 - 0.08 * kn); O['hips'].keyframe_insert('location', frame=f)
        pose(O, f, spine=(6 * kn - 3 * up, 0, 0), head=(-4 - 6 * up, 0, 0), hip_r=(-16 * kn, 4, 0), kn_r=(32 * kn, 0, 0),
             hip_l=(-16 * kn, -4, 0), kn_l=(32 * kn, 0, 0), sh_l=(4 - 10 * kn, -8 - 30 * kn + 10 * up, 0), el_l=(-12 - 30 * kn, 0, 0),
             sh_r=(4 - 30 * kn - 152 * up, 8 + 20 * kn - 42 * up, 0), el_r=(-12 - 40 * kn + 2 * up, 0, 0))
    key(hat, 0, scale=1.0); key(hat, J + 9, scale=1.0); key(hat, J + 10, scale=0.0)
    key(hat2, 0, scale=0.0); key(hat2, J + 9, scale=0.0); key(hat2, J + 10, scale=1.0)
    for sx in (-1, 1):
        sparks2('lock%d' % sx, (sx * 1.05, HY - 0.08, PZ - DROP + 2.12), F_CUT + 6, 12, 60 + sx, (-sx * 0.6, -0.5, 0.2), 0.8, 0.045, 12, size=4.5)

# ------------------------------------------------------------------ the crowd, seen from behind
def spectator(i, x, y, cheer_f=None):
    s = rnd.uniform(0.88, 1.04)
    coat = COATS[rnd.randrange(len(COATS))]; skin = SKINS[rnd.randrange(3)]
    kind = rnd.choice(('top', 'top', 'bonnet', 'bare', 'cap'))
    cyl('sb%d' % i, 0.27 * s if kind == 'bonnet' else 0.22 * s, (x, y, 0), (x, y, 1.40 * s), coat, seg=16, r2=0.15 * s)
    sh = sphere('ss%d' % i, 0.20 * s, (x, y, 1.38 * s), coat, 2); sh.scale = (1.3, 0.8, 0.6)
    hd = empty('sh%d' % i, (x, y, 1.50 * s)); hd.rotation_euler = (radians(-22), 0, radians(rnd.uniform(-12, 12)))
    child(sphere('shd%d' % i, 0.125 * s, (0, 0, 0.12 * s), skin, 2), hd)
    child(sphere('shk%d' % i, 0.128 * s, (0, -0.03, 0.125 * s), HAIRS[rnd.randrange(3)], 2), hd)
    if kind == 'top':
        child(cyl('st%d' % i, 0.10 * s, (0, 0, 0.21 * s), (0, 0, 0.43 * s), BLACK, seg=16), hd)
        child(cyl('stb%d' % i, 0.165 * s, (0, 0, 0.21 * s), (0, 0, 0.23 * s), BLACK, seg=16), hd)
    elif kind == 'bonnet':
        b = child(sphere('sbn%d' % i, 0.15 * s, (0, 0.04, 0.14 * s), CREAM if i % 2 else COATS[3], 2), hd); b.scale = (1, 1.1, 1)
    elif kind == 'cap':
        child(cyl('scp%d' % i, 0.13 * s, (0, 0, 0.20 * s), (0, 0, 0.25 * s), COATS[1], seg=16), hd)
    else:
        b = child(sphere('shr%d' % i, 0.132 * s, (0, 0.025, 0.135 * s), BEARD, 2), hd)
    if cheer_f is not None:
        sx = rnd.choice((-1, 1))
        arm = empty('sa%d' % i, (x + sx * 0.22 * s, y, 1.36 * s))
        tip = (sx * rnd.uniform(0.02, 0.16), rnd.uniform(0.05, 0.2), rnd.uniform(0.58, 0.70))
        child(cyl('sam%d' % i, 0.045, (0, 0, 0), tip, coat, seg=10), arm)
        child(sphere('sah%d' % i, 0.055, tip, skin, 2), arm)
        if rnd.random() < 0.6:
            child(cyl('sat%d' % i, 0.10, (tip[0], tip[1], tip[2] + 0.04), (tip[0], tip[1], tip[2] + 0.24), BLACK, seg=14), arm)
            child(cyl('satb%d' % i, 0.16, (tip[0], tip[1], tip[2] + 0.04), (tip[0], tip[1], tip[2] + 0.06), BLACK, seg=14), arm)
        key(arm, 0, scale=0.0); key(arm, cheer_f, scale=0.0); key(arm, cheer_f + 5, scale=1.0)


i = 0
for row, y in enumerate((-7.2, -5.9, -4.6, -3.2, -1.8, -0.3, 1.2, 2.7)):
    n = 9
    for c in range(n):
        x = -4.4 + 8.8 * (c + 0.5) / n + rnd.uniform(-0.3, 0.3) + (0.45 if row % 2 else 0)
        cx_cam, y_lim = (2.0, -3.6) if SHOT == 11 else (1.2, -3.0)
        if abs(x - cx_cam) < 1.15 and y < y_lim:
            continue                      # keep a gap in front of the camera
        cheer = (F_CUT + 12 + rnd.randrange(14)) if (SHOT == 12 and rnd.random() < 0.55) else None
        spectator(i, x, y + rnd.uniform(-0.3, 0.3), cheer)
        i += 1

# ------------------------------------------------------------------ light and cameras
sd = bpy.data.lights.new('sun', 'SUN'); sd.energy = 3.0; sd.color = (1.0, 0.84, 0.62)
try:
    sd.angle = radians(5)
except Exception:
    pass
sun = link(bpy.data.objects.new('sun', sd))
sun.rotation_euler = (Vector((0, HY, 4)) - Vector((-11, -13, 22))).to_track_quat('-Z', 'Y').to_euler()
area('bounce', (6, -8, 3), (0, HY, 5.5), 6.0, 900.0, (0.70, 0.78, 1.0))

if SHOT == 11:
    cam, tgt = make_cam('cam11', 50, 5.6)
    cam.location = (2.0, -8.5, 1.75); tgt.location = (-0.15, HY, 5.3)
else:
    cam, tgt = make_cam('cam12', 50, 5.6)
    rs = random.Random(6)
    for f in range(-1, N_FRAMES + 2):
        k = f - (F_CUT + 6)
        amp = 0.06 * exp(-k / 4.0) if 0 <= k < 16 else 0.0
        cam.location = (1.2, -6.5, 1.85); cam.keyframe_insert('location', frame=f)
        tgt.location = (-0.1 + rs.uniform(-1, 1) * amp, HY, 6.3 + rs.uniform(-1, 1) * amp); tgt.keyframe_insert('location', frame=f)

setup_render(ao_factor=0.9, ao_dist=3.0)
run(lambda f: cam, N_FRAMES, os.path.join(HERE, 'f%02d' % SHOT))
