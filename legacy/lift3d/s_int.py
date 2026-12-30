"""Lift interior. --shot 1: hook, the rope snaps above the glass ceiling. --shot 10: relief after the stop."""
from kit import *

SHOT = ARGS.shot or 1
set_world((0.010, 0.015, 0.026))

STEEL = mat_p('steel', (0.17, 0.185, 0.21), 0.40, 0.6)
SEAM = mat_p('seam', (0.10, 0.11, 0.125), 0.5, 0.4)
FLOOR = mat_p('floor', (0.05, 0.055, 0.065), 0.35)
CHROME = mat_p('chrome', (0.75, 0.76, 0.78), 0.18, 1.0)
FRAME = mat_p('frame', (0.07, 0.075, 0.085), 0.5, 0.3)
BEAM = mat_p('beam', (0.20, 0.22, 0.25), 0.4, 0.7)
CONC = mat_noise('conc', (0.035, 0.045, 0.06), (0.075, 0.09, 0.115), 3.0, 0.9)
ROPE = mat_bands('rope', (0.30, 0.31, 0.33), (0.62, 0.63, 0.66), 55.0, 0.38, 0.85)
STRIP = mat_e('strip', (1.0, 0.85, 0.65), 9.0)
DOT = mat_e('dot', (0.75, 0.95, 1.0), 4.0)
PANEL = mat_p('panel', (0.03, 0.032, 0.036), 0.3, 0.5)

SKIN = mat_p('skin', (0.50, 0.31, 0.20), 0.55)
SHIRT = mat_p('shirt', (0.20, 0.40, 0.78), 0.65)
PANTS = mat_p('pants', (0.035, 0.045, 0.08), 0.6)
HAIR = mat_p('hair', (0.012, 0.011, 0.010), 0.85)
SHOE = mat_p('shoe', (0.07, 0.035, 0.02), 0.4)
TIE = mat_p('tie', (0.22, 0.025, 0.04), 0.5)

# ------------------------------------------------------------------ car interior (x -0.8..0.8, y -1.5..0.75, z 0..2.3)
box('floor', (-0.84, -1.5, -0.05), (0.84, 0.79, 0.0), FLOOR)
box('wall_back', (-0.84, 0.75, 0.0), (0.84, 0.79, 2.3), STEEL)
box('wall_l', (-0.84, -1.5, 0.0), (-0.80, 0.79, 2.3), STEEL)
box('wall_r', (0.80, -1.5, 0.0), (0.84, 0.79, 2.3), STEEL)
for x in (-0.27, 0.27):
    box('seam_b%.2f' % x, (x - 0.006, 0.742, 0.0), (x + 0.006, 0.752, 2.3), SEAM)
for y in (-0.35, 0.2):
    box('seam_l%.2f' % y, (-0.802, y - 0.006, 0.0), (-0.792, y + 0.006, 2.3), SEAM)
    box('seam_r%.2f' % y, (0.792, y - 0.006, 0.0), (0.802, y + 0.006, 2.3), SEAM)
box('skirt_b', (-0.80, 0.72, 0.0), (0.80, 0.75, 0.10), SEAM)
# handrails
tube('rail_back', [(-0.70, 0.67, 0.95), (0.70, 0.67, 0.95)], 0.022, CHROME)
tube('rail_left', [(-0.72, -0.55, 0.95), (-0.72, 0.62, 0.95)], 0.022, CHROME)
for x in (-0.6, 0.0, 0.6):
    cyl('rb%.1f' % x, 0.012, (x, 0.67, 0.95), (x, 0.75, 0.95), CHROME, seg=12)
for y in (-0.45, 0.05, 0.55):
    cyl('rl%.2f' % y, 0.012, (-0.72, y, 0.95), (-0.80, y, 0.95), CHROME, seg=12)
# button panel on the right wall
box('panel', (0.785, -0.30, 1.0), (0.80, -0.05, 1.55), PANEL)
for i in range(6):
    for j in range(2):
        s = sphere('btn%d%d' % (i, j), 0.018, (0.783, -0.22 + 0.09 * j, 1.08 + 0.065 * i), DOT, 1)
        s.scale = (0.3, 1, 1)
box('display', (0.783, -0.26, 1.46), (0.79, -0.09, 1.52), DOT)
# ceiling: an open frame with light strips, so the shaft shows through
for a, b in (((-0.84, -1.5, 2.30), (-0.72, 0.79, 2.38)), ((0.72, -1.5, 2.30), (0.84, 0.79, 2.38)),
             ((-0.84, 0.67, 2.30), (0.84, 0.79, 2.38)), ((-0.84, -0.42, 2.30), (0.84, -0.34, 2.38))):
    box('cframe', a, b, FRAME)
box('strip_l', (-0.715, -0.33, 2.285), (-0.68, 0.66, 2.30), STRIP)
box('strip_r', (0.68, -0.33, 2.285), (0.715, 0.66, 2.30), STRIP)

# ------------------------------------------------------------------ shaft above
box('shaft_back', (-1.5, 1.25, -2.0), (1.5, 1.4, 16.0), CONC)
box('shaft_l', (-1.5, -1.6, -2.0), (-1.34, 1.4, 16.0), CONC)
box('shaft_r', (1.34, -1.6, -2.0), (1.5, 1.4, 16.0), CONC)
for sx in (-1, 1):
    box('grail%d' % sx, (sx * 1.15 - 0.03, -0.05, -2.0), (sx * 1.15 + 0.03, 0.05, 16.0), BEAM)
    for k in range(8):
        box('gbr%d%d' % (sx, k), (min(sx * 1.15, sx * 1.34), -0.07, 2.6 + 1.8 * k), (max(sx * 1.15, sx * 1.34), 0.07, 2.68 + 1.8 * k), BEAM)
    box('upright%d' % sx, (sx * 0.96 - 0.04, -0.07, 0.0), (sx * 0.96 + 0.04, 0.07, 2.70), BEAM)
box('crosshead', (-1.02, -0.09, 2.66), (1.02, 0.09, 2.82), BEAM, 0.01)
box('hitch', (-0.13, -0.07, 2.82), (0.13, 0.07, 2.86), BEAM)
cyl('socket', 0.042, (0, 0, 2.86), (0, 0, 3.02), CHROME, seg=20)

# ------------------------------------------------------------------ the rope
ZB, ZTOP, HX = 3.80, 15.0, 0.0
F_SNAP = 6 if SHOT == 1 else -100
N_UP, N_LO = 16, 9
rope_up = tube('rope_up', [(HX, 0, ZB + i * (ZTOP - ZB) / (N_UP - 1)) for i in range(N_UP)], 0.036, ROPE)
rope_lo = tube('rope_lo', [(HX, 0, 3.0 + i * (ZB - 3.0) / (N_LO - 1)) for i in range(N_LO)], 0.036, ROPE)
fray_up = empty('fray_up', (HX, 0, ZB)); fray_lo = empty('fray_lo', (HX, 0, ZB))
rnd = random.Random(5)
for k in range(7):
    a = 2 * pi * k / 7
    d = (0.10 * cos(a) + rnd.uniform(-0.03, 0.03), 0.10 * sin(a), -0.15 - rnd.uniform(0, 0.07))
    child(tube('fu%d' % k, [(0, 0, 0), (d[0] * 0.5, d[1] * 0.5, d[2] * 0.6), d], 0.010, ROPE, res=1), fray_up)
    child(tube('fl%d' % k, [(0, 0, 0), (d[0] * 0.5, d[1] * 0.5, -d[2] * 0.6), (d[0], d[1], -d[2])], 0.010, ROPE, res=1), fray_lo)


def rope_pts(f):
    k = f - F_SNAP
    if k < 0:
        up = [(HX, 0, ZB + i * (ZTOP - ZB) / (N_UP - 1)) for i in range(N_UP)]
        lo = [(HX, 0, 3.0 + i * (ZB - 3.0) / (N_LO - 1)) for i in range(N_LO)]
        return up, lo
    zend = min(ZTOP - 0.5, ZB + 0.09 * k + 0.008 * k * k)
    ramp = min(1.0, k / 3.0)
    up = []
    for i in range(N_UP):
        z = zend + i * (ZTOP - zend) / (N_UP - 1)
        s = z - zend
        x = HX + 0.34 * ramp * exp(-0.30 * s) * sin(2.0 * s - 0.85 * k)
        y = 0.20 * ramp * exp(-0.30 * s) * cos(1.7 * s - 0.7 * k)
        up.append((x, y, z))
    L = ZB - 3.0
    sway = 0.16 + 0.30 * exp(-k / 8.0) * cos(0.8 * k)
    lo = []
    for i in range(N_LO):
        t = i / (N_LO - 1)
        lo.append((HX + sway * t ** 1.7, -0.10 * (1 - exp(-k / 5.0)) * t ** 1.7, 3.0 + L * t * (1 - 0.06 * sway * sway * t)))
    return up, lo


def sparks2(tag, origin, f0, n, seed, base, spread, speed, life, size=1.0):
    rnd = random.Random(seed)
    base = Vector(base).normalized()
    for i in range(n):
        ob = sphere('%s_%d' % (tag, i), size * rnd.uniform(0.0025, 0.0045), origin, SPARK, 1)
        d = (base + spread * Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
        vel = d * speed * rnd.uniform(0.45, 1.0)
        L = max(4, life + rnd.randint(-3, 3))
        for k in range(-1, L + 2):
            kk = max(0, min(k, L))
            p = Vector(origin) + vel * kk + Vector((0, 0, -0.0054)) * kk * kk
            sc = 0.0 if (k < 0 or k > L) else max(0.0, 1 - kk / L) ** 0.6
            ob.location = p; ob.scale = (sc, sc, sc)
            ob.keyframe_insert('location', frame=f0 + k); ob.keyframe_insert('scale', frame=f0 + k)


# ------------------------------------------------------------------ the man
M = make_person('man', SHIRT, PANTS, SKIN, HAIR, SHOE, tie=TIE)
M['head'].scale = (1.24, 1.24, 1.24)
N_FRAMES = 48 if SHOT == 1 else 24

key_l = area('key', (0.62, -1.05, 1.95), (-0.14, 0.22, 1.45), 0.5, 11.0, (1.0, 0.78, 0.55), spread=60)
area('rim', (-0.70, 0.60, 2.9), (-0.14, 0.25, 1.60), 0.5, 40.0, (0.42, 0.64, 1.0), spread=70)
point('shaft_glow', (0.6, -0.3, 6.0), 110.0, (0.40, 0.60, 1.0), 0.4)
area('fill', (0.2, -1.4, 0.5), (-0.2, 0.2, 1.3), 1.2, 6.0, (0.55, 0.70, 1.0))

if SHOT == 1:
    M['root'].location = (-0.14, 0.25, 0.0); M['root'].rotation_euler = (0, 0, radians(-12))
    # calm, then the flinch
    for f, t in ((0, 0.0), (F_SNAP + 1, 0.0), (F_SNAP + 6, 1.0), (F_SNAP + 12, 0.85), (N_FRAMES, 0.9)):
        M['hips'].location = (0, 0.02 * t, 0.93 - 0.07 * t); M['hips'].keyframe_insert('location', frame=f)
        pose(M, f, spine=(5 * t, 0, 0), head=(-6 - 9 * t, 0, 5 * t),
             sh_r=(-8 - 4 * t, 58 + 6 * t, 0), el_r=(-34 - 12 * t, 0, 0),
             sh_l=(-4 - 10 * t, -10 - 48 * t, 0), el_l=(-14 - 40 * t, 0, 0),
             hip_r=(-10 * t, 4, 0), kn_r=(20 * t, 0, 0), hip_l=(-10 * t, -4, 0), kn_l=(20 * t, 0, 0))
        face(M, f, gaze=(0.0, 0.70 + 0.30 * t), brow=4 + 12 * t, brow_up=0.004 + 0.012 * t,
             mouth=(1.0 - 0.15 * t, 0.28 + 0.55 * t), pupil=1.0 - 0.22 * t)
    for f in range(-1, N_FRAMES + 2):
        up, lo = rope_pts(f)
        tube_key(rope_up, up, f); tube_key(rope_lo, lo, f)
        key(fray_up, f, loc=up[0]); key(fray_lo, f, loc=lo[-1])
    sparks2('snap', (HX, 0, ZB), F_SNAP, 30, 3, (0.1, -0.35, -1.0), 0.95, 0.075, 17, size=3.6)
    fl = point('flash', (HX, -0.15, ZB), 0.0, (1.0, 0.62, 0.28), 0.05)
    for k, e in ((-1, 0.0), (0, 420.0), (1, 230.0), (2, 80.0), (3, 0.0)):
        fl.data.energy = e; fl.data.keyframe_insert('energy', frame=F_SNAP + k)
    # the lights flicker after the snap
    em = STRIP.node_tree.nodes['Emission'].inputs[1] if 'Emission' in STRIP.node_tree.nodes else \
        next(n for n in STRIP.node_tree.nodes if n.type == 'EMISSION').inputs[1]
    for f, v in ((0, 1.0), (F_SNAP, 1.0), (F_SNAP + 1, 0.25), (F_SNAP + 3, 0.3), (F_SNAP + 4, 1.0),
                 (F_SNAP + 8, 1.0), (F_SNAP + 9, 0.35), (F_SNAP + 11, 1.0)):
        em.default_value = 9.0 * v; em.keyframe_insert('default_value', frame=f)
        key_l.data.energy = 11.0 * v; key_l.data.keyframe_insert('energy', frame=f)
    cam, tgt = make_cam('cam1', 20, 4.0)
    rs = random.Random(9)
    for f in range(-1, N_FRAMES + 2):
        k = f - F_SNAP
        amp = 0.05 * exp(-k / 5.0) if 0 <= k < 26 else 0.0
        cam.location = (0.50, -1.45, 0.85 + (-0.03 * exp(-k / 4.0) if k >= 0 else 0.0)); cam.keyframe_insert('location', frame=f)
        tgt.location = (-0.10 + rs.uniform(-1, 1) * amp, 0.25, 1.78 + rs.uniform(-1, 1) * amp); tgt.keyframe_insert('location', frame=f)
else:
    # leaning on the left wall: braced at first, then the slump of relief
    M['root'].location = (-0.50, 0.24, 0.0); M['root'].rotation_euler = (0, 0, radians(20))
    for f, t in ((0, 0.0), (4, 0.0), (20, 1.0), (N_FRAMES, 1.0)):
        M['hips'].location = (0, 0, 0.88 + 0.03 * t); M['hips'].keyframe_insert('location', frame=f)
        pose(M, f, hips=(0, -7 * t, 0), spine=(4 + 5 * t, 4 * t, 0), head=(-8 + 22 * t, -6 * t, 4),
             sh_r=(-6, 30 - 16 * t, 0), el_r=(-40 + 22 * t, 0, 0),
             sh_l=(-34 + 16 * t, -6, -62 * t), el_l=(-62 - 44 * t, 0, 0),
             hip_r=(-14 + 8 * t, 4, 0), kn_r=(28 - 16 * t, 0, 0), hip_l=(-14 + 8 * t, -4, 0), kn_l=(28 - 16 * t, 0, 0))
        face(M, f, gaze=(0.25 * (1 - t), 0.5 - 1.1 * t), brow=14 - 16 * t, brow_up=0.012 - 0.012 * t,
             mouth=(0.9 - 0.35 * t, 0.7 - 0.25 * t), pupil=0.8 + 0.2 * t)
    em = next(n for n in STRIP.node_tree.nodes if n.type == 'EMISSION').inputs[1]
    for f, v in ((0, 1.0), (2, 1.0), (3, 0.2), (5, 0.3), (6, 1.0)):
        em.default_value = 9.0 * v; em.keyframe_insert('default_value', frame=f)
        key_l.data.energy = 11.0 * v; key_l.data.keyframe_insert('energy', frame=f)
    cam, tgt = make_cam('cam10', 24, 3.2)
    rs = random.Random(4)
    for f in range(-1, N_FRAMES + 2):
        amp = 0.03 * exp(-f / 4.0) if 0 <= f < 18 else 0.0
        cam.location = (0.36, -1.05, 1.46); cam.keyframe_insert('location', frame=f)
        tgt.location = (-0.40 + rs.uniform(-1, 1) * amp, 0.24, 1.40 + rs.uniform(-1, 1) * amp); tgt.keyframe_insert('location', frame=f)

setup_render()
run(lambda f: cam, N_FRAMES, os.path.join(HERE, 'f%02d' % SHOT))
