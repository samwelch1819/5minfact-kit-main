"""Safety gear, rendered on a transparent film so the shaft wall can scroll behind in 2D.
--shot 8: the stopped governor rope pulls the orange lever up. --shot 9: the orange wedges grip the guide rail."""
from kit import *

SHOT = ARGS.shot or 8
set_world((0.02, 0.028, 0.045))

STEEL = mat_p('steel', (0.20, 0.22, 0.25), 0.42, 0.7)
DSTEEL = mat_p('dsteel', (0.07, 0.078, 0.09), 0.5, 0.6)
RAIL = mat_p('railm', (0.50, 0.52, 0.56), 0.30, 0.8)
ORANGE = mat_p('orange', (1.0, 0.20, 0.010), 0.42, 0.0, coat=0.3)
ROPE = mat_bands('rope', (0.30, 0.31, 0.33), (0.70, 0.71, 0.74), 90.0, 0.36, 0.85)
GLASS = mat_a('glass', (0.55, 0.60, 0.68), 0.30, 0.3, 0.2)
FLOOR = mat_p('cfloor', (0.16, 0.17, 0.19), 0.5, 0.3)
WARM = mat_e('warm', (1.0, 0.82, 0.58), 3.0)
CHROME = mat_p('chrome', (0.75, 0.76, 0.78), 0.2, 1.0)
SKIN = mat_p('skin', (0.50, 0.31, 0.20), 0.55)
SHIRT = mat_p('shirt', (0.20, 0.40, 0.78), 0.65)
PANTS = mat_p('pants', (0.035, 0.045, 0.08), 0.6)
HAIR = mat_p('hair', (0.012, 0.011, 0.010), 0.85)
SHOE = mat_p('shoe', (0.07, 0.035, 0.02), 0.4)
TIE = mat_p('tie', (0.22, 0.025, 0.04), 0.5)

XR = 1.16          # guide rail centre
XG = 1.62          # governor rope
PIV = (1.00, -0.13, -0.08)   # lever pivot on the car frame (x, y, z)

# ------------------------------------------------------------------ car (seen from the front, front wall left off)
box('car_back', (-0.85, 0.72, 0.0), (0.85, 0.76, 2.3), GLASS)
box('car_l', (-0.89, -0.72, 0.0), (-0.85, 0.76, 2.3), GLASS)
box('car_r', (0.85, -0.72, 0.0), (0.89, 0.76, 2.3), GLASS)
box('car_floor', (-0.89, -0.72, -0.10), (0.89, 0.76, 0.0), FLOOR)
box('car_top', (-0.89, -0.72, 2.3), (0.89, 0.76, 2.40), FLOOR)
box('car_lamp', (-0.5, -0.2, 2.27), (0.5, 0.2, 2.30), WARM)
tube('handrail', [(-0.78, 0.66, 0.95), (0.78, 0.66, 0.95)], 0.02, CHROME)
for sx in (-1, 1):
    box('stile%d' % sx, (sx * 0.95 - 0.045, -0.07, -0.50), (sx * 0.95 + 0.045, 0.07, 2.75), STEEL)
box('plank', (-1.0, -0.10, -0.42), (1.0, 0.10, -0.22), STEEL, 0.01)
box('crosshead', (-1.0, -0.09, 2.60), (1.0, 0.09, 2.76), STEEL, 0.01)

# guide rails and the governor rope
for sx in (-1, 1):
    box('grail%d' % sx, (sx * XR - 0.03, -0.035, -8.0), (sx * XR + 0.03, 0.035, 10.0), RAIL)
    box('gback%d' % sx, (sx * XR - 0.075, 0.035, -8.0), (sx * XR + 0.075, 0.06, 10.0), RAIL)
tube('gov_rope', [(XG, -0.13, -8.0), (XG, -0.13, 10.0)], 0.013, ROPE)

# safety block: housing with sloped inner faces, two wedges either side of the rail
Z0, Z1 = -0.62, -0.24            # housing bottom and top
XB, XT = 0.14, 0.085             # inner face offset from the rail centre at bottom and top
SL = (XB - XT) / (Z1 - Z0)
WH, WB = 0.16, 0.087             # wedge height and bottom width
WT = WB - SL * WH
REST_Z = Z0 + 0.02
RISE = 0.13


def housing(sx, xr):
    pts = [(xr + sx * 0.215, Z0), (xr + sx * XB, Z0), (xr + sx * XT, Z1), (xr + sx * 0.215, Z1)]
    if sx < 0:
        pts = pts[::-1]
    return prism_xz('housing%d' % sx, pts, -0.09, 0.09, DSTEEL, 0.006)


def wedge_pts(sx):
    """Wedge outline about its bottom-inner corner; the inner face has grip teeth."""
    pts = [(sx * WB, 0.0), (sx * WT, WH)]
    n = 8
    for i in range(n + 1):
        z = WH - WH * i / n
        pts.append((0.0, z))
        if i < n:
            pts.append((-sx * 0.006, z - WH / n / 2))
    if sx < 0:
        pts = pts[::-1]
    return pts


wedges = []
for side in (-1, 1):               # both rails
    xr = side * XR
    box('hback%d' % side, (xr - 0.215, 0.06, Z0), (xr + 0.215, 0.10, Z1), DSTEEL)
    box('hcap%d' % side, (xr - 0.215, -0.09, Z1), (xr + 0.215, 0.10, Z1 + 0.035), STEEL)
    for sx in (-1, 1):
        housing(sx, xr)
        w = prism_xz('wedge%d%d' % (side, sx), wedge_pts(sx), -0.075, 0.075, ORANGE, 0.004)
        rod = cyl('wrod%d%d' % (side, sx), 0.011, (sx * WT * 0.5, -0.02, WH), (sx * WT * 0.5, -0.02, WH + 0.34), ORANGE, seg=12)
        rod.parent = w
        wedges.append((w, xr, sx))

# the lever, its rope clamp, the lift rod and the cross shaft (all orange)
lever = empty('lever', PIV)
child(box('lever_arm', (-0.10, -0.022, -0.028), (XG - PIV[0] + 0.04, 0.022, 0.028), ORANGE, 0.012), lever)
child(cyl('lever_hub', 0.055, (0, -0.035, 0), (0, 0.035, 0), ORANGE, seg=24), lever)
child(box('clamp', (XG - PIV[0] - 0.045, -0.04, -0.05), (XG - PIV[0] + 0.045, 0.04, 0.05), ORANGE, 0.01), lever)
cyl('pivot_pin', 0.022, (PIV[0], PIV[1] - 0.05, PIV[2]), (PIV[0], PIV[1] + 0.06, PIV[2]), CHROME, seg=16)
cyl('cross_shaft', 0.022, (-1.05, PIV[1], PIV[2]), (PIV[0], PIV[1], PIV[2]), ORANGE, seg=16)
box('pivot_brk', (PIV[0] - 0.05, -0.10, -0.22), (PIV[0] + 0.05, 0.0, 0.0), STEEL)
lift_bar = box('lift_bar', (XR - 0.10, -0.04, -0.012), (PIV[0] + 0.41, 0.0, 0.012), ORANGE, 0.005)

F_PULL, F_END = (10, 22) if SHOT == 8 else (8, 17)
N_FRAMES = 26 if SHOT == 8 else 20


def pull(f):
    t = (f - F_PULL) / (F_END - F_PULL)
    if t <= 0:
        return 0.0
    if t >= 1:
        return 1.0
    return min(1.08, 1 - (1 - t) ** 2.2 + 0.10 * sin(pi * t) * t)


for f in range(-1, N_FRAMES + 2):
    p = pull(f)
    lever.rotation_euler = (0, -radians(19.5) * p, 0); lever.keyframe_insert('rotation_euler', frame=f)
    dz = RISE * min(p, 1.0)
    for w, xr, sx in wedges:
        w.location = (xr + sx * (0.05 - SL * dz), 0.0, REST_Z + dz); w.keyframe_insert('location', frame=f)
    lift_bar.location = (0, 0, REST_Z + WH + 0.34 + dz); lift_bar.keyframe_insert('location', frame=f)

# ------------------------------------------------------------------ the man braces
if SHOT == 8:
    M = make_person('man', SHIRT, PANTS, SKIN, HAIR, SHOE, tie=TIE)
    M['head'].scale = (1.24, 1.24, 1.24)
    M['root'].location = (0.12, 0.15, 0.0); M['root'].rotation_euler = (0, 0, radians(14))
    M['hips'].location = (0, 0, 0.80)
    pose(M, spine=(10, 0, 0), head=(4, 0, -8), sh_r=(-20, 62, 0), el_r=(-28, 0, 0), sh_l=(-20, -62, 0), el_l=(-28, 0, 0),
         hip_r=(-34, 14, 0), kn_r=(62, 0, 0), hip_l=(-34, -14, 0), kn_l=(62, 0, 0))
    face(M, gaze=(0.5, -0.5), brow=16, brow_up=0.012, mouth=(0.9, 0.8), pupil=0.75)
    point('car_light', (0.0, -0.2, 2.0), 9.0, (1.0, 0.80, 0.56), 0.2)

# ------------------------------------------------------------------ lights and camera
if SHOT == 8:
    area('key', (-2.5, -6.0, 3.6), (0.9, 0.0, 0.2), 1.6, 210.0, (1.0, 0.78, 0.54), spread=50)
    area('rim', (3.2, 2.2, 2.6), (1.1, 0.0, 0.0), 1.0, 110.0, (0.42, 0.66, 1.0), spread=60)
    area('fill', (2.5, -6.0, -1.0), (1.0, 0.0, 0.0), 3.0, 40.0, (0.55, 0.70, 1.0))
    cam, tgt = make_cam('cam8', 80)
    cam.location = (0.84, -8.4, 0.0); tgt.location = (0.84, 0.0, 0.0)
else:
    area('key', (-0.6, -2.6, 0.9), (XR, 0.0, -0.40), 0.6, 26.0, (1.0, 0.78, 0.54), spread=55)
    area('rim', (2.4, 1.2, 0.5), (XR, 0.0, -0.42), 0.5, 30.0, (0.42, 0.66, 1.0), spread=60)
    area('fill', (2.0, -2.6, -1.4), (XR, 0.0, -0.42), 1.5, 12.0, (0.55, 0.70, 1.0))
    cam, tgt = make_cam('cam9', 85)
    cam.location = (XR, -2.75, -0.40); tgt.location = (XR, 0.0, -0.40)

ARGS.nomb = SHOT == 8
setup_render(transparent=True)
run(lambda f: cam, N_FRAMES, os.path.join(HERE, 'f%02d' % SHOT))
