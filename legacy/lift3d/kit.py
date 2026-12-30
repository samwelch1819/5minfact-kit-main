"""Shared kit for the lift Short: scene reset, mesh and material helpers, a simple
posable figure, lights, cameras and a resumable render loop (Blender bpy, Cycles CPU)."""
import bpy, bmesh, os, sys, time, random, argparse
from math import sin, cos, radians, degrees, pi, sqrt, atan2, exp
from mathutils import Vector, Matrix, Euler

ap = argparse.ArgumentParser()
ap.add_argument('--out', default=None)
ap.add_argument('--frames', nargs=2, type=int)
ap.add_argument('--list', type=str)
ap.add_argument('--still', type=int)
ap.add_argument('--name', default='still.png')
ap.add_argument('--pct', type=int, default=100)
ap.add_argument('--samples', type=int, default=10)
ap.add_argument('--hold', nargs='*', type=int)
ap.add_argument('--holdpct', type=int, default=130)
ap.add_argument('--holdsamples', type=int, default=20)
ap.add_argument('--shot', type=int, default=0)
ap.add_argument('--nomb', action='store_true')
ARGS = ap.parse_args()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
W, H, FPS = 720, 1280, 30
HERE = os.path.dirname(os.path.abspath(__file__))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))

# ------------------------------------------------------------------ mesh helpers


def link(ob):
    scene.collection.objects.link(ob)
    return ob


def finish_mesh(me, sharp=32.0):
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lim = radians(sharp)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(0.0) < lim
    bm.to_mesh(me); bm.free(); me.update()


def mesh_obj(name, verts, faces, mat, bevel=0.0, sharp=32.0, uvs=None, xform=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    if uvs is not None:
        layer = me.uv_layers.new(name='UVMap')
        for i, uv in enumerate(uvs):
            layer.data[i].uv = uv
    if xform is not None:
        me.transform(xform)
    finish_mesh(me, sharp)
    ob = link(bpy.data.objects.new(name, me))
    if mat is not None:
        me.materials.append(mat)
    if bevel > 0:
        m = ob.modifiers.new('bevel', 'BEVEL')
        m.width = bevel; m.segments = 3; m.limit_method = 'ANGLE'; m.angle_limit = radians(32)
        try:
            m.harden_normals = True
        except Exception:
            pass
    return ob


def box(name, lo, hi, mat, bevel=0.0):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return mesh_obj(name, v, f, mat, bevel)


def quad(name, p0, p1, p2, p3, mat):
    return mesh_obj(name, [p0, p1, p2, p3], [(0, 1, 2, 3)], mat)


def prism_xz(name, pts, y0, y1, mat, bevel=0.0, sharp=32.0, xform=None):
    n = len(pts)
    v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh_obj(name, v, f, mat, bevel, sharp, xform=xform)


def cyl(name, r, a, b, mat, seg=40, bevel=0.0, r2=None):
    a, b = Vector(a), Vector(b); d = b - a
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                          radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    verts = [tuple(v.co) for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    xf = Matrix.Translation((a + b) / 2) @ q.to_matrix().to_4x4()
    return mesh_obj(name, verts, faces, mat, bevel, xform=xf)


def lathe_y(name, prof, mat, seg=96, bevel=0.0, xform=None):
    """Revolve a closed (radius, y) profile about the Y axis."""
    n = len(prof); v = []; f = []
    for i in range(seg):
        a = 2 * pi * i / seg
        v += [(r * cos(a), y, r * sin(a)) for r, y in prof]
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(n):
            j2 = (j + 1) % n
            f.append((i * n + j, i2 * n + j, i2 * n + j2, i * n + j2))
    return mesh_obj(name, v, f, mat, bevel, xform=xform)


def sphere(name, r, loc, mat, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    verts = [tuple(v.co) for v in bm.verts]
    faces = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    ob = mesh_obj(name, verts, faces, mat, sharp=180.0)
    ob.location = loc
    return ob


def capsule_pts(a, b, r, n=10):
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); base = atan2(d.y, d.x)
    pts = []
    for i in range(n + 1):
        ang = base - pi / 2 + pi * i / n
        pts.append((b.x + r * cos(ang), b.y + r * sin(ang)))
    for i in range(n + 1):
        ang = base + pi / 2 + pi * i / n
        pts.append((a.x + r * cos(ang), a.y + r * sin(ang)))
    return pts


def rounded_rect(x0, z0, x1, z1, r, n=6):
    pts = []
    for cx, cz, a0 in ((x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180), (x1 - r, z0 + r, 270)):
        for i in range(n + 1):
            a = radians(a0 + 90 * i / n)
            pts.append((cx + r * cos(a), cz + r * sin(a)))
    return pts


def rot_pts(pts, ang):
    c, s = cos(ang), sin(ang)
    return [(x * c - z * s, x * s + z * c) for x, z in pts]


def tube_xz(name, path, r, mat, ring=12):
    """Tube along a path in the x-z plane. UV: u = metres along the path, v = around."""
    n = len(path); v = []; f = []; uvs = []
    s = [0.0]
    for i in range(1, n):
        s.append(s[-1] + sqrt((path[i][0] - path[i - 1][0]) ** 2 + (path[i][1] - path[i - 1][1]) ** 2))
    for i in range(n):
        p0 = path[max(i - 1, 0)]; p1 = path[min(i + 1, n - 1)]
        tx, tz = p1[0] - p0[0], p1[1] - p0[1]
        L = sqrt(tx * tx + tz * tz); tx, tz = tx / L, tz / L
        nx, nz = -tz, tx
        for k in range(ring):
            a = 2 * pi * k / ring            # seam (a = 0) faces +Y, away from the camera
            v.append((path[i][0] + r * sin(a) * nx, r * cos(a), path[i][1] + r * sin(a) * nz))
    for i in range(n - 1):
        for k in range(ring):
            k2 = (k + 1) % ring
            f.append((i * ring + k, i * ring + k2, (i + 1) * ring + k2, (i + 1) * ring + k))
            uvs += [(s[i], k / ring), (s[i], (k + 1) / ring), (s[i + 1], (k + 1) / ring), (s[i + 1], k / ring)]
    return mesh_obj(name, v, f, mat, sharp=180.0, uvs=uvs)


def spring_mesh(name, L, coil_r, wire_r, turns, mat, spt=18, ring=6):
    """Coil spring along +Y from the origin, length L."""
    n = int(turns * spt); v = []; f = []
    for i in range(n + 1):
        t = 2 * pi * i / spt
        y = L * i / n
        c = Vector((coil_r * cos(t), y, coil_r * sin(t)))
        T = Vector((-coil_r * sin(t), L / (2 * pi * turns), coil_r * cos(t))).normalized()
        N = Vector((cos(t), 0, sin(t)))
        B = T.cross(N)
        for k in range(ring):
            a = 2 * pi * k / ring
            v.append(tuple(c + wire_r * (cos(a) * N + sin(a) * B)))
    for i in range(n):
        for k in range(ring):
            k2 = (k + 1) % ring
            f.append((i * ring + k, i * ring + k2, (i + 1) * ring + k2, (i + 1) * ring + k))
    f.append(tuple(range(ring)))
    f.append(tuple(range(n * ring + ring - 1, n * ring - 1, -1)))
    return mesh_obj(name, v, f, mat, sharp=60.0)


# ------------------------------------------------------------------ materials


def _nodes(m):
    try:
        m.use_nodes = True
    except Exception:
        pass
    return m.node_tree


def _principled(nt):
    b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        nt.nodes.clear()
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(b.outputs[0], o.inputs[0])
    return b


def mat_p(name, col, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    b = _principled(_nodes(m))
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat and 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.25
    return m


def mat_e(name, col, strength):
    m = bpy.data.materials.new(name)
    nt = _nodes(m); nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    try:
        m.cycles.emission_sampling = 'NONE'
    except Exception as ex:
        print('emission_sampling:', ex)
    return m


def mat_noise(name, c0, c1, scale, rough):
    m = bpy.data.materials.new(name)
    nt = _nodes(m); b = _principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 4.0
    rp = nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].position = 0.3; rp.color_ramp.elements[0].color = (*c0, 1)
    rp.color_ramp.elements[1].position = 0.75; rp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    return m



# ------------------------------------------------------------------ more helpers
SPARK = mat_e('spark', (1.0, 0.55, 0.15), 14.0)


def empty(name, loc=(0, 0, 0), parent=None):
    ob = link(bpy.data.objects.new(name, None)); ob.location = loc
    if parent is not None:
        ob.parent = parent
    return ob


def child(ob, parent, loc=None):
    ob.parent = parent
    if loc is not None:
        ob.location = loc
    return ob


def mat_a(name, col, alpha, rough=0.4, metal=0.0):
    """Principled with alpha, for see-through bodies."""
    m = mat_p(name, col, rough, metal)
    b = _principled(m.node_tree)
    b.inputs['Alpha'].default_value = alpha
    return m


def mat_grad(name, stops, z0, z1, strength=1.0):
    """Emission that blends colours by world height between z0 and z1. stops = [(pos, rgb), ...]"""
    m = bpy.data.materials.new(name)
    nt = _nodes(m); nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    mr = nt.nodes.new('ShaderNodeMapRange'); rp = nt.nodes.new('ShaderNodeValToRGB')
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial')
    mr.inputs[1].default_value = z0; mr.inputs[2].default_value = z1
    el = rp.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for i, (p, c) in enumerate(stops):
        el[i].position = p; el[i].color = (*c, 1)
    e.inputs[1].default_value = strength
    nt.links.new(geo.outputs['Position'], sep.inputs[0]); nt.links.new(sep.outputs[2], mr.inputs[0])
    nt.links.new(mr.outputs[0], rp.inputs[0]); nt.links.new(rp.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    try:
        m.cycles.emission_sampling = 'NONE'
    except Exception:
        pass
    return m


def mat_bands(name, c0, c1, scale, rough=0.4, metal=0.8, diag=True):
    """Striped metal, used for stranded rope."""
    m = bpy.data.materials.new(name)
    nt = _nodes(m); b = _principled(nt)
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    try:
        wv.bands_direction = 'DIAGONAL' if diag else 'Z'
    except Exception:
        pass
    wv.inputs['Scale'].default_value = scale
    rp = nt.nodes.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].color = (*c0, 1); rp.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs[0], rp.inputs[0])
    nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


def tube(name, pts, r, mat, res=3, cyclic=False):
    """Round tube along a 3D polyline (a curve object). Points can be keyframed later."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    sp.use_cyclic_u = cyclic
    cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    ob = link(bpy.data.objects.new(name, cu))
    cu.materials.append(mat)
    return ob


def tube_key(ob, pts, f):
    sp = ob.data.splines[0]
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        sp.points[i].keyframe_insert('co', frame=f)


def key(ob, f, loc=None, rot=None, scale=None):
    if loc is not None:
        ob.location = loc; ob.keyframe_insert('location', frame=f)
    if rot is not None:
        ob.rotation_euler = tuple(radians(a) for a in rot); ob.keyframe_insert('rotation_euler', frame=f)
    if scale is not None:
        ob.scale = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        ob.keyframe_insert('scale', frame=f)


def linear_keys(ob):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    try:
        curves = ad.action.fcurves
    except Exception:
        curves = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves += list(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'


# ------------------------------------------------------------------ figure
def limb(tag, L, r, mat, parent, loc=(0, 0, 0), seg=20):
    """A joint empty with a capsule hanging down -Z from it. Returns the joint."""
    j = empty(tag, loc, parent)
    child(cyl(tag + '_m', r, (0, 0, 0), (0, 0, -L), mat, seg=seg), j)
    child(sphere(tag + '_b0', r * 1.02, (0, 0, 0), mat, 2), j)
    child(sphere(tag + '_b1', r * 1.02, (0, 0, -L), mat, 2), j)
    return j


def make_person(tag, shirt, pants, skin, hair, shoe, tie=None, eyes=True):
    """Toy-style figure about 1.78 m tall, facing -Y. Left is +X. Returns a dict of joints."""
    P = {}
    white = mat_p(tag + '_white', (0.92, 0.92, 0.90), 0.35)
    dark = mat_p(tag + '_dark', (0.02, 0.016, 0.014), 0.5)
    root = P['root'] = empty(tag + '_root')
    hips = P['hips'] = empty(tag + '_hips', (0, 0, 0.93), root)
    child(box(tag + '_pelvis', (-0.185, -0.115, -0.13), (0.185, 0.115, 0.05), pants, 0.05), hips)
    spine = P['spine'] = empty(tag + '_spine', (0, 0, 0), hips)
    P['torso'] = child(box(tag + '_torso', (-0.19, -0.115, 0.0), (0.19, 0.115, 0.52), shirt, 0.075), spine)
    child(cyl(tag + '_neck', 0.055, (0, 0, 0.49), (0, 0, 0.61), skin, seg=16), spine)
    if tie is not None:
        child(prism_xz(tag + '_tie', [(-0.022, 0.47), (0.022, 0.47), (0.034, 0.17), (0.0, 0.11), (-0.034, 0.17)],
                       -0.127, -0.117, tie), spine)
        child(box(tag + '_knot', (-0.03, -0.130, 0.455), (0.03, -0.115, 0.50), tie, 0.008), spine)
    head = P['head'] = empty(tag + '_head', (0, 0, 0.585), spine)
    child(sphere(tag + '_skull', 0.15, (0, 0, 0.14), skin, 3), head)
    if hair is not None:
        hr = child(sphere(tag + '_hair', 0.158, (0, 0.03, 0.172), hair, 3), head)
        hr.scale = (1.0, 1.0, 0.95)
        P['hair'] = hr
        tf = child(sphere(tag + '_tuft', 0.078, (0.012, -0.062, 0.262), hair, 3), head)
        tf.scale = (1.45, 1.0, 0.62)
    for sx in (-1, 1):
        ear = child(sphere(tag + '_ear%d' % sx, 0.032, (sx * 0.146, 0.0, 0.135), skin, 2), head)
        ear.scale = (0.5, 0.8, 1.0)
    child(sphere(tag + '_nose', 0.021, (0, -0.152, 0.118), skin, 2), head)
    P['pupils'] = []; P['brows'] = []
    if eyes:
        for sx in (-1, 1):
            e = child(sphere(tag + '_eye%d' % sx, 0.043, (sx * 0.060, -0.126, 0.160), white, 2), head)
            e.scale = (1.0, 0.5, 1.0)
            p = child(sphere(tag + '_pupil%d' % sx, 0.021, (sx * 0.060, -0.1440, 0.160), dark, 2), head)
            p.scale = (1.0, 0.5, 1.0)
            P['pupils'].append(p)
            b = child(box(tag + '_brow%d' % sx, (-0.036, -0.007, -0.009), (0.036, 0.007, 0.009), hair or dark, 0.004), head,
                      (sx * 0.060, -0.143, 0.222))
            P['brows'].append(b)
        m = child(sphere(tag + '_mouth', 0.03, (0, -0.134, 0.072), dark, 2), head)
        m.scale = (1.0, 0.35, 0.28)
        P['mouth'] = m
    for sx, s in ((-1, 'r'), (1, 'l')):
        sh = P['sh_' + s] = limb(tag + '_sh_' + s, 0.28, 0.052, shirt, spine, (sx * 0.228, 0, 0.455))
        el = P['el_' + s] = limb(tag + '_el_' + s, 0.25, 0.046, shirt, sh, (0, 0, -0.28))
        P['hand_' + s] = child(sphere(tag + '_hand_' + s, 0.054, (0, 0, -0.275), skin, 3), el)
        hp = P['hip_' + s] = limb(tag + '_hip_' + s, 0.40, 0.078, pants, hips, (sx * 0.097, 0, -0.10))
        kn = P['kn_' + s] = limb(tag + '_kn_' + s, 0.40, 0.066, pants, hp, (0, 0, -0.40))
        child(box(tag + '_shoe_' + s, (-0.058, -0.18, -0.46), (0.058, 0.075, -0.375), shoe, 0.03), kn)
    return P


def pose(P, f=None, **rot):
    """Set joint rotations in degrees, e.g. pose(P, 10, sh_l=(-40, 0, 0)). With f, also keyframe."""
    for k, v in rot.items():
        j = P[k]
        j.rotation_euler = tuple(radians(a) for a in v)
        if f is not None:
            j.keyframe_insert('rotation_euler', frame=f)


def face(P, f=None, gaze=(0.0, 0.0), brow=0.0, brow_up=0.0, mouth=(1.0, 0.28), pupil=1.0):
    """gaze = pupil offset (x, z) in units of eye radius; brow = tilt in degrees (inner end up > 0)."""
    for i, p in enumerate(P['pupils']):
        sx = -1 if i == 0 else 1
        p.location = (sx * 0.060 + gaze[0] * 0.018, -0.1440, 0.160 + gaze[1] * 0.018)
        p.scale = (pupil, 0.5, pupil)
        if f is not None:
            p.keyframe_insert('location', frame=f); p.keyframe_insert('scale', frame=f)
    for i, b in enumerate(P['brows']):
        sx = -1 if i == 0 else 1
        b.location = (sx * 0.060, -0.143, 0.222 + brow_up)
        b.rotation_euler = (0, radians(sx * brow), 0)
        if f is not None:
            b.keyframe_insert('location', frame=f); b.keyframe_insert('rotation_euler', frame=f)
    if 'mouth' in P:
        P['mouth'].scale = (mouth[0], 0.35, mouth[1])
        if f is not None:
            P['mouth'].keyframe_insert('scale', frame=f)


# ------------------------------------------------------------------ cameras, lights, world
def make_cam(name, lens, fstop=None, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36
    cd.clip_start = 0.05; cd.clip_end = 200
    if ortho:
        cd.type = 'ORTHO'; cd.ortho_scale = ortho
    ob = link(bpy.data.objects.new(name, cd))
    tgt = link(bpy.data.objects.new(name + '_tgt', None))
    c = ob.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    if fstop:
        cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
    return ob, tgt


def area(name, loc, target, size, energy, col, spread=None, rect=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'DISK'; ld.size = size; ld.energy = energy; ld.color = col
    if rect:
        ld.shape = 'RECTANGLE'; ld.size, ld.size_y = rect
    ob = link(bpy.data.objects.new(name, ld)); ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if spread:
        try:
            ld.spread = radians(spread)
        except Exception as ex:
            print('spread:', ex)
    return ob


def point(name, loc, energy, col, size=0.1):
    ld = bpy.data.lights.new(name, 'POINT'); ld.energy = energy; ld.color = col; ld.shadow_soft_size = size
    ob = link(bpy.data.objects.new(name, ld)); ob.location = loc
    return ob


def set_world(col, strength=1.0):
    world = bpy.data.worlds.new('world'); scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg is None:
        world.node_tree.nodes.clear()
        bg = world.node_tree.nodes.new('ShaderNodeBackground')
        wo = world.node_tree.nodes.new('ShaderNodeOutputWorld')
        world.node_tree.links.new(bg.outputs[0], wo.inputs[0])
    bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
    return world


def setup_render(transparent=False, w=W, h=H, bounces=4, fastgi=True, ao_factor=0.6, ao_dist=1.5, shutter=0.35):
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, ARGS.pct
    r.fps = FPS
    r.film_transparent = transparent
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    r.image_settings.compression = 15
    r.use_motion_blur = not ARGS.nomb
    r.motion_blur_shutter = shutter
    r.use_persistent_data = True
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = ARGS.samples
    cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.adaptive_min_samples = max(4, ARGS.samples // 2)
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.denoising_prefilter = 'FAST'
    except Exception as e:
        print('denoiser:', e)
    cy.max_bounces = bounces; cy.diffuse_bounces = min(bounces, 1); cy.glossy_bounces = min(bounces, 1)
    cy.transmission_bounces = 0; cy.volume_bounces = 0
    cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 4.0
    if fastgi:
        cy.use_fast_gi = True; cy.fast_gi_method = 'REPLACE'; cy.ao_bounces = 1; cy.ao_bounces_render = 1
        scene.world.light_settings.ao_factor = ao_factor; scene.world.light_settings.distance = ao_dist
    vs = scene.view_settings
    try:
        vs.view_transform = 'Standard'; vs.look = 'None'
    except Exception as e:
        print('view:', e)
    vs.exposure = 0.0


def run(cam_for, n_frames, out):
    """Handle --still, --frames, --list and --hold. Frames are written as f_0000.png and are resumable."""
    out = ARGS.out or out
    os.makedirs(out, exist_ok=True)
    r = scene.render
    scene.frame_start, scene.frame_end = 0, n_frames - 1

    def render(f, path, pct, samples):
        scene.camera = cam_for(f)
        r.resolution_percentage = pct
        scene.cycles.samples = samples
        scene.cycles.adaptive_min_samples = max(4, samples // 2)
        scene.frame_set(f)
        r.filepath = path
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        return time.time() - t0

    if ARGS.still is not None:
        dt = render(ARGS.still, os.path.join(out, ARGS.name), ARGS.pct, ARGS.samples)
        print('STILL frame %d  %.1f s' % (ARGS.still, dt), flush=True)
    todo = []
    if ARGS.frames:
        todo += list(range(ARGS.frames[0], ARGS.frames[1] + 1))
    if ARGS.list:
        todo += [int(x) for x in ARGS.list.split(',') if x.strip()]
    log = open(os.path.join(out, 'times.log'), 'a')
    for f in todo:
        p = os.path.join(out, 'f_%04d.png' % f)
        if os.path.exists(p):
            continue
        dt = render(f, p + '.tmp.png', ARGS.pct, ARGS.samples)
        os.replace(p + '.tmp.png', p)
        log.write('%d %.2f\n' % (f, dt)); log.flush()
        print('FRAME %d  %.1f s' % (f, dt), flush=True)
    for f in (ARGS.hold or []):
        p = os.path.join(out, 'hold_%04d.png' % f)
        if os.path.exists(p):
            continue
        dt = render(f, p + '.tmp.png', ARGS.holdpct, ARGS.holdsamples)
        os.replace(p + '.tmp.png', p)
        print('HOLD %d  %.1f s' % (f, dt), flush=True)


def sparks2(tag, origin, f0, n, seed, base, spread, speed, life, size=1.0, parent=None):
    rnd = random.Random(seed)
    base = Vector(base).normalized()
    for i in range(n):
        ob = sphere('%s_%d' % (tag, i), size * rnd.uniform(0.0025, 0.0045), origin, SPARK, 1)
        if parent is not None:
            ob.parent = parent
        d = (base + spread * Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))).normalized()
        vel = d * speed * rnd.uniform(0.45, 1.0)
        L = max(4, life + rnd.randint(-3, 3))
        for k in range(-1, L + 2):
            kk = max(0, min(k, L))
            p = Vector(origin) + vel * kk + Vector((0, 0, -0.0054)) * kk * kk
            sc = 0.0 if (k < 0 or k > L) else max(0.0, 1 - kk / L) ** 0.6
            ob.location = p; ob.scale = (sc, sc, sc)
            ob.keyframe_insert('location', frame=f0 + k); ob.keyframe_insert('scale', frame=f0 + k)


def flash(tag, origin, f0, energy, col=(1.0, 0.62, 0.28)):
    fl = point(tag, origin, 0.0, col, 0.05)
    for k, e in ((-1, 0.0), (0, energy), (1, energy * 0.55), (2, energy * 0.2), (3, 0.0)):
        fl.data.energy = e; fl.data.keyframe_insert('energy', frame=f0 + k)
    return fl
