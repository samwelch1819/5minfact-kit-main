"""Shot 2: cutaway of the building at dusk, rendered once as a tall still (orthographic) and panned in 2D."""
from kit import *

set_world((0.012, 0.016, 0.03))
rnd = random.Random(42)

SLAB = mat_p('slab', (0.30, 0.31, 0.34), 0.8)
WALL = mat_p('wall', (0.22, 0.20, 0.20), 0.85)
WALLIN = mat_p('wallin', (0.42, 0.36, 0.30), 0.85)
WALLDK = mat_p('walldk', (0.05, 0.06, 0.10), 0.85)
SHAFT = mat_noise('shaftc', (0.02, 0.028, 0.045), (0.05, 0.062, 0.09), 1.2, 0.9)
STEEL = mat_p('steel', (0.30, 0.32, 0.36), 0.4, 0.7)
CARB = mat_p('carbody', (0.34, 0.36, 0.40), 0.4, 0.5)
CARIN = mat_p('carin', (0.46, 0.44, 0.40), 0.5, 0.2)
ROPE = mat_p('rope', (0.82, 0.84, 0.88), 0.5, 0.3)
CW = mat_p('cw', (0.10, 0.11, 0.13), 0.6, 0.5)
DESK = mat_p('desk', (0.20, 0.12, 0.07), 0.6)
DARK = mat_p('dark', (0.03, 0.034, 0.045), 0.6)
PLANT = mat_p('plant', (0.05, 0.22, 0.08), 0.7)
SCREEN = mat_e('screen', (0.55, 0.80, 1.0), 1.1)
WARM = mat_e('warm', (1.0, 0.80, 0.55), 5.0)
CITY = mat_p('city', (0.015, 0.02, 0.04), 0.9)
WIN = mat_e('win', (1.0, 0.75, 0.45), 1.6)
SKY = mat_grad('sky', [(0.0, (1.0, 0.42, 0.20)), (0.30, (0.78, 0.26, 0.36)), (0.62, (0.20, 0.14, 0.42)), (1.0, (0.02, 0.035, 0.13))], 0.0, 37.0, 1.0)

SKIN = mat_p('skin', (0.50, 0.31, 0.20), 0.55)
SHIRT = mat_p('shirt', (0.20, 0.40, 0.78), 0.65)
PANTS = mat_p('pants', (0.035, 0.045, 0.08), 0.6)
HAIR = mat_p('hair', (0.012, 0.011, 0.010), 0.85)
SHOE = mat_p('shoe', (0.07, 0.035, 0.02), 0.4)
TIE = mat_p('tie', (0.22, 0.025, 0.04), 0.5)

FH, NF = 3.2, 9                 # floor height, office floors
ROOF_Z = FH * NF                # 28.8: roof slab and machine-room floor
SX0, SX1 = -1.55, 1.40          # shaft inner faces

# sky and a far skyline
quad('sky', (-40, 30, -5), (40, 30, -5), (40, 30, 45), (-40, 30, 45), SKY)
for i in range(14):
    x = -9 + 1.4 * i + rnd.uniform(-0.3, 0.3); h = rnd.uniform(22, 35); w = rnd.uniform(1.0, 1.9)
    box('city%d' % i, (x, 18, 0), (x + w, 20, h), CITY)
    for _ in range(int(h * 1.2)):
        wx = x + rnd.uniform(0.12, w - 0.25); wz = rnd.uniform(1.0, h - 0.6)
        box('cw%d' % i, (wx, 17.95, wz), (wx + 0.14, 18.0, wz + 0.2), WIN)

# shaft
box('shaft_back', (SX0 - 0.25, 1.3, -1), (SX1 + 0.25, 1.5, ROOF_Z), SHAFT)
box('shaft_wl', (SX0 - 0.25, -1.4, -1), (SX0, 1.5, ROOF_Z), WALL)
box('shaft_wr', (SX1, -1.4, -1), (SX1 + 0.25, 1.5, ROOF_Z), WALL)
for x in (SX0 + 0.10, 0.52):
    box('rail%.2f' % x, (x - 0.025, 0.2, -1), (x + 0.025, 0.3, ROOF_Z), STEEL)
for k in range(NF * 2):
    box('rbr%d' % k, (SX0, 0.2, 1.6 * k + 0.9), (SX0 + 0.10, 0.3, 1.6 * k + 0.96), STEEL)
    point('shaftglow%d' % k, (-0.4, -0.3, 1.6 * k + 2.4), 34.0 if k % 2 else 0.0, (0.35, 0.55, 1.0), 0.3)

# office floors on both sides
for k in range(NF + 1):
    z = FH * k
    for x0, x1 in ((-6.0, SX0 - 0.25), (SX1 + 0.25, 6.0)):
        box('slab%d' % k, (x0, -1.4, z - 0.28), (x1, 3.0, z), SLAB)
        if k == NF:
            continue
        lit = rnd.random() < 0.72
        # back wall with two windows that show the dusk sky
        box('bw%d' % k, (x0, 2.9, z), (x1, 3.0, z + FH - 0.28), WALLIN if lit else WALLDK)
        for wi in range(2):
            wx0 = x0 + (x1 - x0) * (0.12 + 0.46 * wi); wx1 = wx0 + (x1 - x0) * 0.30
            quad('win%d' % k, (wx0, 2.89, z + 0.95), (wx1, 2.89, z + 0.95), (wx1, 2.89, z + 2.45), (wx0, 2.89, z + 2.45), SKY)
            box('wm%d' % k, ((wx0 + wx1) / 2 - 0.025, 2.86, z + 0.95), ((wx0 + wx1) / 2 + 0.025, 2.89, z + 2.45), DARK)
            box('ws%d' % k, (wx0 - 0.05, 2.84, z + 0.90), (wx1 + 0.05, 2.89, z + 0.95), DARK)
        box('lamp%d' % k, ((x0 + x1) / 2 - 0.9, 0.6, z + FH - 0.33), ((x0 + x1) / 2 + 0.9, 0.9, z + FH - 0.29), WARM if lit else DARK)
        if lit:
            point('room%d_%.0f' % (k, x0), ((x0 + x1) / 2, 0.2, z + FH - 0.6), 130.0, (1.0, 0.78, 0.52), 0.4)
        # furniture
        side = 1 if x0 > 0 else -1
        dx = (x0 + x1) / 2 + rnd.uniform(-0.5, 0.5)
        dx = max(x0 + 1.0, min(x1 - 1.0, dx))
        if abs(dx) < 4.2:
            box('desk%d' % k, (dx - 0.7, 0.9, z + 0.70), (dx + 0.7, 1.6, z + 0.76), DESK, 0.01)
            box('dleg%d' % k, (dx - 0.65, 0.95, z), (dx - 0.58, 1.55, z + 0.70), DARK)
            box('dleg2%d' % k, (dx + 0.58, 0.95, z), (dx + 0.65, 1.55, z + 0.70), DARK)
            box('mon%d' % k, (dx - 0.28, 1.25, z + 0.86), (dx + 0.28, 1.29, z + 1.22), DARK)
            box('scr%d' % k, (dx - 0.25, 1.24, z + 0.89), (dx + 0.25, 1.25, z + 1.19), SCREEN if lit else DARK)
            box('chair%d' % k, (dx - 0.22, 0.25, z + 0.42), (dx + 0.22, 0.7, z + 0.50), DARK, 0.02)
            box('chairb%d' % k, (dx - 0.22, 0.2, z + 0.50), (dx + 0.22, 0.27, z + 1.0), DARK, 0.02)
        px = x1 - 0.5 if side < 0 else x0 + 0.5
        if rnd.random() < 0.6:
            cyl('pot%d' % k, 0.14, (px, 1.8, z), (px, 1.8, z + 0.3), DARK, seg=16, r2=0.17)
            s = sphere('leaf%d' % k, 0.30, (px, 1.8, z + 0.62), PLANT, 2); s.scale = (0.9, 0.9, 1.25)

# machine room on the roof
box('mr_floor', (SX0 - 0.25, -1.4, ROOF_Z - 0.28), (SX1 + 0.25, 3.0, ROOF_Z), SLAB)
box('mr_wl', (-2.6, 2.6, ROOF_Z), (-2.45, 3.0, ROOF_Z + 3.9), WALL)
box('mr_back', (-2.6, 2.8, ROOF_Z), (2.6, 3.0, ROOF_Z + 3.9), WALL)
box('mr_wl2', (-2.6, -1.4, ROOF_Z), (-2.45, 3.0, ROOF_Z + 3.9), WALL)
box('mr_wr2', (2.45, -1.4, ROOF_Z), (2.6, 3.0, ROOF_Z + 3.9), WALL)
box('mr_roof', (-2.9, -1.6, ROOF_Z + 3.9), (2.9, 3.2, ROOF_Z + 4.15), SLAB)
box('lampmr', (-0.8, 0.9, ROOF_Z + 3.82), (0.8, 1.2, ROOF_Z + 3.9), WARM)
point('mr_light', (-0.3, -0.2, ROOF_Z + 3.3), 150.0, (1.0, 0.76, 0.50), 0.4)
for x in (-4.0, 3.9):
    box('ac%.0f' % x, (x - 0.6, 0.5, ROOF_Z), (x + 0.6, 1.5, ROOF_Z + 0.9), STEEL, 0.03)
cyl('tank', 0.55, (3.7, 2.0, ROOF_Z + 1.0), (3.7, 2.0, ROOF_Z + 2.2), DARK, seg=24)
cyl('mast', 0.03, (-3.9, 2.0, ROOF_Z), (-3.9, 2.0, ROOF_Z + 5.5), STEEL, seg=8)

# the traction wheel, face-on, with its motor
WX, WZ, WR = 0.25, ROOF_Z + 1.75, 0.62
prof = [(0.10, -0.12), (WR - 0.06, -0.12), (WR + 0.03, -0.10), (WR + 0.03, -0.05), (WR - 0.03, 0.0), (WR + 0.03, 0.05),
        (WR + 0.03, 0.10), (WR - 0.06, 0.12), (0.10, 0.12)]
wheel = lathe_y('wheel', prof, STEEL, seg=64)
wheel.location = (WX, 0.25, WZ)
for a in range(5):
    ang = 2 * pi * a / 5 + 0.3
    cyl('spoke%d' % a, 0.035, (WX, 0.11, WZ), (WX + (WR - 0.08) * cos(ang), 0.11, WZ + (WR - 0.08) * sin(ang)), DARK, seg=10)
cyl('hub', 0.13, (WX, 0.05, WZ), (WX, 0.45, WZ), DARK, seg=24)
box('motor', (WX + 0.25, 0.45, WZ - 0.42), (WX + 1.5, 1.35, WZ + 0.42), mat_p('motor', (0.05, 0.22, 0.26), 0.45, 0.3), 0.05)
box('bed', (WX - 0.8, -0.1, ROOF_Z), (WX + 1.7, 1.5, WZ - 0.72), DARK, 0.02)
box('ped', (WX - 0.12, 0.3, WZ - 0.72), (WX + 0.12, 0.6, WZ), DARK)

# the car, open at the front
CZ = 7.6
CX0, CX1 = -1.33, 0.37
car_mid = (CX0 + CX1) / 2
box('car_back', (CX0, 1.0, CZ), (CX1, 1.05, CZ + 2.45), CARIN)
box('car_l', (CX0, -0.6, CZ), (CX0 + 0.05, 1.05, CZ + 2.45), CARB)
box('car_r', (CX1 - 0.05, -0.6, CZ), (CX1, 1.05, CZ + 2.45), CARB)
box('car_floor', (CX0, -0.6, CZ - 0.12), (CX1, 1.05, CZ), CARB)
box('car_top', (CX0, -0.6, CZ + 2.45), (CX1, 1.05, CZ + 2.57), CARB)
box('car_lamp', (car_mid - 0.5, 0.2, CZ + 2.41), (car_mid + 0.5, 0.5, CZ + 2.45), WARM)
point('car_light', (car_mid, -0.1, CZ + 2.1), 22.0, (1.0, 0.80, 0.56), 0.2)
tube('car_rail', [(CX0 + 0.12, 0.95, CZ + 0.95), (CX1 - 0.12, 0.95, CZ + 0.95)], 0.02, ROPE)
box('sling_top', (CX0 - 0.08, 0.1, CZ + 2.85), (CX1 + 0.08, 0.3, CZ + 3.02), STEEL)
for x in (CX0 - 0.06, CX1 + 0.06):
    box('sling%.2f' % x, (x - 0.04, 0.12, CZ - 0.3), (x + 0.04, 0.28, CZ + 2.9), STEEL)
box('sling_bot', (CX0 - 0.08, 0.1, CZ - 0.34), (CX1 + 0.08, 0.3, CZ - 0.14), STEEL)
M = make_person('man', SHIRT, PANTS, SKIN, HAIR, SHOE, tie=TIE)
M['head'].scale = (1.24, 1.24, 1.24)
M['root'].location = (car_mid - 0.12, 0.45, CZ)
pose(M, head=(-14, 0, 6), sh_r=(-6, 30, 0), el_r=(-25, 0, 0), sh_l=(-4, -6, 0), el_l=(-12, 0, 0))
face(M, gaze=(0.3, 0.6), brow=4, mouth=(0.8, 0.3))

# counterweight and the six ropes
CWZ = 19.4
CWX = WX + WR + 0.175
box('cwt', (CWX - 0.25, 0.05, CWZ), (CWX + 0.25, 0.45, CWZ + 2.6), CW, 0.02)
for j in range(7):
    box('cwl%d' % j, (CWX - 0.245, 0.04, CWZ + 0.2 + 0.36 * j), (CWX + 0.245, 0.46, CWZ + 0.23 + 0.36 * j), STEEL)
for i in range(6):
    d = 0.07 * i
    xl = WX - WR - d
    pts = [(xl, 0.2, CZ + 3.02), (xl, 0.2, WZ)]
    for a in range(1, 16):
        ang = pi - pi * a / 16
        pts.append((WX + (WR + d) * cos(ang), 0.2, WZ + (WR + d) * sin(ang)))
    pts += [(WX + WR + d, 0.2, WZ), (WX + WR + d, 0.2, CWZ + 2.6)]
    tube('rope%d' % i, pts, 0.0145, ROPE, res=2)
    cyl('term%d' % i, 0.022, (xl, 0.2, CZ + 3.02), (xl, 0.2, CZ + 3.2), STEEL, seg=8)

# camera: orthographic, 9 m wide, z from 2 to 36
Z_LO, Z_HI = 2.0, 36.0
cam, tgt = make_cam('cam2', 50, None, ortho=Z_HI - Z_LO)
cam.location = (0, -40, (Z_LO + Z_HI) / 2); tgt.location = (0, 0, (Z_LO + Z_HI) / 2)
area('dusk', (-12, -25, 30), (0, 0, 18), 12.0, 9000.0, (0.55, 0.50, 0.85))

ARGS.nomb = True
setup_render(w=720, h=int(720 * (Z_HI - Z_LO) / 9.0))
run(lambda f: cam, 1, os.path.join(HERE, 'f02'))
