"""Puts vehicles, people and the camera into the scene and bakes all animation."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from common import MeshBuilder, mat, link, bake, keys, new_collection, register_mat
import layout as L
import vehicles as VH
import people as PP
import anim as A

F = slice(0, A.NF * A.SUB, A.SUB)      # fine grid -> frames


def fr(a):
    return np.asarray(a)[F]


# ----------------------------------------------------------------------------
# static traffic
# ----------------------------------------------------------------------------
NEAR_Y0, NEAR_Y1 = -26.0, 206.0          # stretch of the jam kept as separate cars (camera and heroes pass close)
KINDS = ['sedan', 'suv', 'hatch', 'van', 'pickup', 'boxvan', 'bus']
LEN = {'sedan_grey': 4.75, 'sedan': 4.75, 'suv': 4.85, 'hatch': 4.25, 'van': 5.1, 'pickup': 5.6, 'boxvan': 6.2, 'bus': 12.0}


def add_static_traffic(coll, meshes, rng, cam_y_reserved):
    objs = []

    def put(kind, brake, x, y, yaw, z=0.0):
        me, P = meshes[(kind, brake)]
        o = bpy.data.objects.new('car', me)
        coll.objects.link(o)
        o.location = (x, y, z)
        o.rotation_euler = (0, 0, yaw)
        objs.append((x, y, yaw, LEN[kind], 2.0, kind))
        return o

    # ---- the jam: four lanes heading +Y, bumper to bumper, brake lights on
    for li, lx in enumerate(L.JAM):
        y = NEAR_Y0 + rng.uniform(0, 4)
        while y < NEAR_Y1:
            p = rng.random()
            if li == 3 and p < 0.035:
                kind = 'bus'
            else:
                kind = rng.choice(['sedan', 'suv', 'hatch', 'van', 'pickup', 'boxvan'], p=[0.36, 0.27, 0.16, 0.09, 0.08, 0.04])
            if li == 1 and 100.0 < y < 116.0:
                kind = 'sedan_grey'            # neutral neighbour next to the Mustang (keeps the window shot clean)
            ln = LEN[kind]
            yc = y + ln / 2
            y += ln + rng.uniform(1.1, 2.6) + (rng.uniform(2, 7) if rng.random() < 0.06 else 0)
            if li == 0 and cam_y_reserved[0] < yc + ln / 2 and yc - ln / 2 < cam_y_reserved[1]:
                continue
            put(kind, True, lx + rng.uniform(-0.22, 0.22), yc, math.pi / 2 + rng.uniform(-0.025, 0.025), L.hill(lx, yc))
    # the rest of the jam (far ahead and behind the start): merged into short dense lumps two or three cars long.
    # Separate cars only where the camera or the heroes pass close; tiny separate cars flicker in a video reference.
    far = MeshBuilder()
    grey = mat('far_traffic_mass', (0.3, 0.3, 0.31), rough=0.6)
    for lx in L.JAM:
        for ya, yb in ((-292.0, NEAR_Y0 - 1.5), (NEAR_Y1 + 3.0, 1480.0)):
            y = ya + float(rng.uniform(0, 3))
            while y < yb:
                ln = min(float(rng.uniform(9, 14.5)), yb - y)
                z0 = L.hill(lx, y + ln / 2)
                jx = float(rng.uniform(-0.15, 0.15))
                far.box(lx - 0.93 + jx, lx + 0.93 + jx, y, y + ln, z0 + 0.28, z0 + 1.02, grey)
                far.box(lx - 0.78 + jx, lx + 0.78 + jx, y + 0.9, y + ln - 0.9, z0 + 1.02, z0 + 1.48, grey)
                y += ln + float(rng.uniform(1.3, 2.4))
    far.build('FarTrafficMass', coll)
    # ---- kerb parking on the chase street (y=-8) and S1, both sides, with free mouths
    def row(x0, x1, y, yaw, fill=0.7, skip=()):
        x = x0
        while x > x1:
            kind = rng.choice(['sedan', 'suv', 'hatch', 'van', 'pickup'], p=[0.4, 0.25, 0.2, 0.08, 0.07])
            ln = LEN[kind]
            xc = x - ln / 2
            x -= ln + rng.uniform(0.8, 1.6)
            if rng.random() > fill or any(a < xc < b for a, b in skip):
                continue
            put(kind, False, xc, y, yaw + rng.uniform(-0.02, 0.02))

    ch = L.S8_Y
    row(-30.0, -205.0, ch + L.S8_HW - 1.0, math.pi, 0.75, skip=[(A.SEC2_X - 9, A.SEC2_X + 9)])
    row(-30.0, -205.0, ch - L.S8_HW + 1.0, 0.0, 0.70, skip=[(L.ALLEY_X0 - 11, L.ALLEY_X1 + 11), (A.SEC2_X - 12, A.SEC2_X + 12)])
    row(-235.0, -370.0, ch + L.S8_HW - 1.0, math.pi, 0.6)
    row(-30.0, -205.0, L.S1_Y + L.S1_HW - 1.0, math.pi, 0.7, skip=[(L.SEC_X - 8, L.SEC_X + 8)])
    row(-30.0, -205.0, L.S1_Y - L.S1_HW + 1.0, 0.0, 0.7, skip=[(A.SEC2_X - 8, A.SEC2_X + 8)])
    row(-30.0, -205.0, -81.0 + 5.0, math.pi, 0.6, skip=[(L.ALLEY_X0 - 6, L.ALLEY_X1 + 6)])
    row(-30.0, -205.0, -81.0 - 5.0, 0.0, 0.6)
    row(205.0, 30.0, ch + L.S8_HW - 1.0, math.pi, 0.6)
    row(205.0, 30.0, 150.0 + 6.0, math.pi, 0.5)
    row(-30.0, -205.0, 150.0 - 6.0, 0.0, 0.5)
    # N-S street W1: parked along both kerbs
    for xk, yaw in ((L.W1_X + 5.0, -math.pi / 2), (L.W1_X - 5.0, math.pi / 2)):
        y = 130.0
        while y > -230.0:
            kind = rng.choice(['sedan', 'suv', 'hatch'])
            ln = LEN[kind]
            yc = y - ln / 2
            y -= ln + rng.uniform(0.8, 2.0)
            if rng.random() < 0.6 and not any(a - 9 < yc < a + 9 for a in (L.S8_Y, L.S1_Y, -81.0, -154.0)):
                put(kind, False, xk, yc, yaw)
    # a few cars parked in front of R3
    for xx in (26.0, 31.5, 37.0):
        put(rng.choice(['sedan', 'suv', 'hatch']), False, xx, 164.3, 0.0)
    return objs


# ----------------------------------------------------------------------------
# baking moving vehicles
# ----------------------------------------------------------------------------
def bake_simple(obj, st, z=0.0):
    """whole object: position, yaw, pitch (nose dive) and roll"""
    obj.rotation_mode = 'XYZ'
    bake(obj, 'location', np.stack([fr(st['x']), fr(st['y']), z + fr(st['heave'])], 1))
    bake(obj, 'rotation_euler', np.stack([fr(st['roll']), fr(st['pitch']), fr(st['yaw'])], 1))


def bake_hero(car, st, extra=None, burnout=None):
    P = car['spec']
    n = A.NF
    root, tilt, body = car['root'], car['tilt'], car['body']
    for o in (root, tilt, body):
        o.rotation_mode = 'XYZ'
    bake(root, 'location', np.stack([fr(st['x']), fr(st['y']), np.zeros(n)], 1))
    bake(root, 'rotation_euler', np.stack([np.zeros(n), np.zeros(n), fr(st['yaw'])], 1))
    roll = fr(st['roll']).copy()
    pitch = fr(st['pitch']).copy()
    heave = fr(st['heave']).copy()
    droop = np.zeros(n)
    if extra is not None:
        bake(tilt, 'rotation_euler', -fr(extra['tilt']) * car.get('pivot', 1), index=0)
        roll = roll - fr(extra['body_roll'])
        pitch = pitch + fr(extra['pitch'])
        heave = heave + fr(extra['heave'])
        droop = fr(extra['droop'])
    bake(body, 'rotation_euler', np.stack([roll, pitch, np.zeros(n)], 1))
    bake(body, 'location', np.stack([np.zeros(n), np.zeros(n), heave], 1))
    spin = st['s'] / P['wr']
    spin_r = spin.copy()
    if burnout is not None:
        spin_r = spin + np.cumsum(burnout) * A.DT
    for (piv, w, sgn), tag in zip(car['wheels'], ('FL', 'FR', 'RL', 'RR')):
        piv.rotation_mode = 'XYZ'
        front = tag[0] == 'F'
        sp = fr(spin if front else spin_r)
        steer = fr(st['steer']) if front else np.zeros(n)
        bake(piv, 'rotation_euler', np.stack([np.zeros(n), sp, steer], 1))
        if extra is not None and sgn < 0:
            base = piv.location.copy()
            bake(piv, 'location', np.stack([np.full(n, base.x), np.full(n, base.y), base.z - droop], 1))


# ----------------------------------------------------------------------------
# effects
# ----------------------------------------------------------------------------
def smoke_material():
    m = bpy.data.materials.new('tyre_smoke')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.78, 0.78, 0.8, 1)
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Specular IOR Level'].default_value = 0.0
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 1.6
    nt.links.new(inv.outputs[0], pw.inputs[0])
    mu = nt.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    nt.links.new(pw.outputs[0], mu.inputs[0])
    nt.links.new(oi.outputs['Alpha'], mu.inputs[1])
    nt.links.new(mu.outputs[0], b.inputs['Alpha'])
    m.surface_render_method = 'BLENDED'
    m.use_transparency_overlap = True
    m.diffuse_color = (0.8, 0.8, 0.8, 0.3)
    return register_mat(m)


def add_smoke(coll, name, t_emit, pos_fn, rng, life=1.9, size=(0.35, 1.7), alpha0=0.5, rise=0.55):
    """puffs born at times t_emit at pos_fn(t) -> (x, y, z)"""
    sm = bpy.data.materials.get('tyre_smoke') or smoke_material()
    mb = MeshBuilder()
    mb.sphere((0, 0, 0), 1.0, sm, seg=10, rings=7)
    proto = mb.build(name + '_proto', coll, smooth=True)
    me = proto.data
    bpy.data.objects.remove(proto)
    for k, t0 in enumerate(t_emit):
        o = bpy.data.objects.new(f'{name}_{k:02d}', me)
        coll.objects.link(o)
        p0 = np.array(pos_fn(t0), float)
        drift = np.array([rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), rise * rng.uniform(0.7, 1.3)])
        f0 = t0 * A.FPS
        ts = [0.0, 0.12, 0.45, 1.0]
        loc, scl, alp = [], [], []
        for u in ts:
            tt = u * life
            p = p0 + drift * tt + np.array([0, 0, 0.15])
            s = size[0] + (size[1] - size[0]) * (u ** 0.7)
            loc.append(p)
            scl.append(s)
            alp.append(alpha0 * (1 - u) ** 1.2 * (min(1.0, u / 0.12) if u < 0.12 else 1.0))
        frames = [f0 - 1] + [f0 + u * life * A.FPS for u in ts]
        loc = [loc[0]] + loc
        scl = [0.0] + scl
        alp = [0.0, alpha0 * 0.6] + alp[1:]
        for j in range(3):
            keys(o, 'location', [(f, float(l[j])) for f, l in zip(frames, loc)], index=j, interp='LINEAR')
            keys(o, 'scale', [(f, float(s)) for f, s in zip(frames, scl)], index=j, interp='LINEAR')
        keys(o, 'color', [(f, float(a)) for f, a in zip(frames, alp)], index=3, interp='LINEAR')
        o.color = (1, 1, 1, 0)
        o.scale = (0, 0, 0)


def add_skid(coll, name, st, t0, t1, half_track, wb_half, rng, step=0.05):
    """tyre marks appearing behind the rear wheels between t0 and t1"""
    m = mat('skid', (0.006, 0.006, 0.006), rough=0.7)
    ts = np.arange(t0, t1, step)
    for sgn in (-1, 1):
        pts = []
        for t in ts:
            i = int(t / A.DT)
            c, s = math.cos(st['yaw'][i]), math.sin(st['yaw'][i])
            pts.append((st['x'][i] - c * wb_half - s * sgn * half_track, st['y'][i] - s * wb_half + c * sgn * half_track))
        for k in range(len(pts) - 1):
            a, b = np.array(pts[k]), np.array(pts[k + 1])
            d = b - a
            ln = np.linalg.norm(d)
            if ln < 0.02:
                continue
            nrm = np.array([-d[1], d[0]]) / ln * 0.11
            mb = MeshBuilder()
            mb.quad((*(a - nrm), 0.008), (*(b - nrm), 0.008), (*(b + nrm), 0.008), (*(a + nrm), 0.008), m)
            o = mb.build(f'{name}_{k}', coll)
            f0 = ts[k + 1] * A.FPS
            for j in range(3):
                keys(o, 'scale', [(f0 - 1, 0.0), (f0, 1.0)], index=j, interp='CONSTANT')
            o.scale = (0, 0, 0)


# ----------------------------------------------------------------------------
# camera
# ----------------------------------------------------------------------------
def add_camera(scene, cam):
    cd = bpy.data.cameras.new('DroneCam')
    cd.sensor_width = 36.0
    cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start = 0.04
    cd.clip_end = 20000.0
    ob = bpy.data.objects.new('DroneCam', cd)
    scene.collection.objects.link(ob)
    scene.camera = ob
    ob.rotation_mode = 'QUATERNION'
    pos, d, up = fr(cam['pos']), fr(cam['dir']), fr(cam['up'])
    quats = np.zeros((A.NF, 4))
    prev = None
    for i in range(A.NF):
        z = -Vector(d[i])
        x = Vector(d[i]).cross(Vector(up[i])).normalized()
        y = z.cross(x).normalized()
        q = Matrix((x, y, z)).transposed().to_quaternion()
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        prev = q.copy()
        quats[i] = (q.w, q.x, q.y, q.z)
    bake(ob, 'location', pos)
    bake(ob, 'rotation_quaternion', quats)
    bake(cd, 'lens', fr(cam['focal']), index=0)
    return ob


def cam_log(path, cam):
    yaw, pitch, roll = A.cam_euler(cam)
    P = cam['pos']
    with open(path, 'w') as f:
        f.write('frame,x,y,z,yaw,pitch,roll,focal_mm\n')
        for fi in range(A.NF):
            i = fi * A.SUB
            f.write(f'{fi},{P[i,0]:.3f},{P[i,1]:.3f},{P[i,2]:.3f},{yaw[i]:.3f},{pitch[i]:.3f},{roll[i]:.3f},{cam["focal"][i]:.2f}\n')


# ----------------------------------------------------------------------------
# people
# ----------------------------------------------------------------------------
def head_keys(head, pairs, axis=2):
    """pairs: [(time s, angle deg)] on the head (z = turn left +, y = nod down +)"""
    head.rotation_mode = 'XYZ'
    keys(head, 'rotation_euler', [(t * A.FPS, math.radians(a)) for t, a in pairs], index=axis, interp='BEZIER')


def _loc(v, rec):
    """world-aligned offset from the hip -> the reclined mannequin's own frame"""
    c, sn = math.cos(rec), math.sin(rec)
    x, y, z = v
    return (c * x - sn * z, y, sn * x + c * z)


def add_occupants(coll, mustang, suv1):
    """Seats the three heroes and the cop and keys their acting from the storyboard (agents/02-storyboard.md).
    Mannequins carry heads, torsos, the hand to the gear lever, the hand on the grab handle and the microphone;
    eyes, mouth and breath are left to the text prompt."""
    out = {}
    F = A.FPS
    seat = mustang['seat']
    sw = mustang['steering']
    body = mustang['body']
    rec = seat['recline']

    def lean(obj, pairs, axis):
        obj.rotation_mode = 'XYZ'
        base = obj.rotation_euler[axis]
        keys(obj, 'rotation_euler', [(t * F, base + v) for t, v in pairs], index=axis, interp='BEZIER')

    # ---- Zade: control. Still head, the eyes do the work; one look at the mirror, one at the lanes, one at Addie's hand.
    hip = np.array([seat['x'] + 0.02, seat['y'], seat['z']])
    wheel = np.array(sw) - hip
    z = PP.seated('Zayd', 'zayd', coll, hands={'L': _loc(wheel + [-0.03, 0.15, 0.05], rec), 'R': _loc(wheel + [-0.03, -0.15, 0.05], rec)})
    z['root'].parent = body
    z['root'].location = tuple(hip)
    z['root'].rotation_euler = (0, -rec, 0)
    z['head'].rotation_euler = (0, rec, 0)
    head_keys(z['head'], [(0, 10), (6.6, 12), (8.4, 12), (8.6, -22), (8.95, -20), (9.15, 35), (9.45, 33), (9.6, -25), (9.9, -8), (10.5, -5),
                          (11.2, 35), (12.2, 70), (13.4, 40), (14.2, 5), (18.6, -5), (19.3, -30), (20.3, -10), (21.0, 0), (22.0, -15),
                          (22.4, 0), (24.6, 35), (25.4, 55), (26.2, 10), (28.5, 0), (29.5, -20)])
    head_keys(z['head'], [(0, 17 + 2), (8.4, 17 + 2), (8.6, 17 - 8), (8.95, 17 - 8), (9.15, 17 + 3), (30, 17 + 3)], axis=1)
    ar = z['arms']['R']
    ar.rotation_mode = 'XYZ'
    keys(ar, 'rotation_euler', [(0, 0), (10.5 * F, 0), (10.9 * F, math.radians(38)), (11.5 * F, math.radians(38)), (12.2 * F, 0),
                                (24.9 * F, 0), (25.2 * F, math.radians(30)), (25.6 * F, 0)], index=1, interp='BEZIER')
    keys(ar, 'rotation_euler', [(0, 0), (10.5 * F, 0), (10.9 * F, math.radians(-22)), (11.5 * F, math.radians(-22)), (12.2 * F, 0)], index=2, interp='BEZIER')
    lean(z['root'], [(0, 0), (19.2, 0), (19.5, 0.07), (20.3, 0.07), (20.6, 0)], 1)        # shoulders up, arms straight on two wheels
    out['zayd'] = z
    # ---- Addie: trusts him, her body does not. Right hand on the grab handle above the door, left palm to the dash.
    hipA = np.array([seat['x'] + 0.02, -seat['y'], seat['z']])
    a = PP.seated('Addie', 'addie', coll, hands={'L': (0.30, 0.10, 0.17), 'R': (0.10, -0.36, 0.62)})
    a['root'].parent = body
    a['root'].location = tuple(hipA)
    a['root'].rotation_euler = (0, -rec, 0)
    a['head'].rotation_euler = (0, rec, 0)
    head_keys(a['head'], [(0, 22), (6.6, 25), (8.2, 25), (8.45, 58), (9.5, 52), (9.75, 18), (11.2, 10), (11.6, -30), (13.0, 0), (15.0, 0),
                          (19.2, 0), (19.5, -25), (20.3, -20), (20.7, 0), (22.0, -35), (22.5, 0), (25.3, 35), (26.5, 0), (28.5, 20)])
    al = a['arms']['L']
    al.rotation_mode = 'XYZ'
    keys(al, 'rotation_euler', [(0, 0), (9.6 * F, 0), (9.85 * F, -0.95), (11.2 * F, -0.95), (13.6 * F, -0.4), (18.8 * F, -0.4),
                                (19.3 * F, -0.95), (20.5 * F, -0.6), (30 * F, -0.3)], index=1, interp='BEZIER')
    lean(a['root'], [(0, 0), (11.1, 0), (11.5, -0.18), (12.6, -0.10), (13.7, 0.12), (14.3, 0), (19.2, 0), (19.5, 0.12), (20.3, 0.10), (20.7, 0)], 0)
    out['addie'] = a
    # ---- Sibby: this is a ride. Between the front seats, elbows on their backs; thrown back when the car launches.
    s = PP.seated('Sibby', 'sibby', coll, hands={'L': (0.52, 0.30, 0.58), 'R': (0.52, -0.30, 0.58)})
    s['root'].parent = body
    s['root'].location = (seat['x'] - 0.70, 0.0, seat['z'] - 0.03)
    s['root'].rotation_euler = (0, 0.10, 0)
    head_keys(s['head'], [(0, 15), (5.0, 20), (7.0, 20), (7.5, -25), (8.1, 20), (8.7, -25), (9.3, 15), (9.6, 0), (11.0, 0), (12.5, -40),
                          (13.6, 150), (17.6, 160), (19.0, 20), (30, 0)])
    head_keys(s['head'], [(0, 0), (4.8, 0), (5.3, 14), (8.2, 14), (8.6, 0), (30, 0)], axis=0)        # head tilted at the loudhailer
    lean(s['root'], [(0, 0), (10.5, 0), (11.2, 0.0), (11.6, -0.42), (13.0, -0.30), (14.5, -0.12), (30, -0.12)], 1)
    for arm in s['arms'].values():
        arm.rotation_mode = 'XYZ'
        keys(arm, 'rotation_euler', [(0, 0), (10.5 * F, 0), (11.6 * F, 0.9), (30 * F, 0.9)], index=1, interp='BEZIER')    # lets go of the seat backs
    out['sibby'] = s
    # soft fill light in the cabin so faces read in the window close-up
    ld = bpy.data.lights.new('Mustang_cabin_fill', 'POINT')
    ld.energy = 14.0
    ld.color = (1.0, 0.86, 0.72)
    ld.shadow_soft_size = 0.5
    lo = bpy.data.objects.new('Mustang_cabin_fill', ld)
    coll.objects.link(lo)
    lo.parent = body
    lo.location = (seat['x'] + 0.55, 0.0, 1.12)
    keys(ld, 'energy', [(0, 6.0), (7.5 * 24, 6.0), (8.3 * 24, 22.0), (11.0 * 24, 22.0), (11.8 * 24, 6.0)], interp='BEZIER')
    # cop in SUV 1 with the loudhailer microphone at his mouth
    seat1 = suv1['seat']
    sw1 = suv1['steering']
    rec1 = seat1['recline']
    hip1 = np.array([seat1['x'] + 0.02, seat1['y'], seat1['z']])
    wheel1 = np.array(sw1) - hip1

    def mic(am, hand):
        am.cbox(tuple(hand + np.array([0.02, 0.0, 0.06])), (0.05, 0.06, 0.10), mat('mic', (0.01, 0.01, 0.01), rough=0.4))

    c = PP.seated('Cop', 'cop', coll, hands={'L': _loc(wheel1 + [-0.03, 0.12, 0.06], rec1), 'R': (0.17, -0.02, 0.74)}, extra={'R': mic})
    c['root'].parent = suv1['body']
    c['root'].location = tuple(hip1)
    c['root'].rotation_euler = (0, -rec1, 0)
    head_keys(c['head'], [(0, 0), (3.5, -5), (6.6, -25), (11.2, -25), (11.6, 10), (13.0, 50), (14.6, 10), (14.9, -25), (15.6, 0), (30, 0)])
    lean(c['root'], [(0, 0), (3.5, 0.14), (8.2, 0.16), (8.5, -0.06), (11.2, -0.06), (11.6, 0.12), (30, 0.08)], 1)
    out['cop'] = c
    return out


def add_pedestrians(coll, rng, suv1, n_each=(16, 13, 9)):
    """people in coats on the sidewalks: some stand, some walk; near the Mustang they turn to the siren"""
    peds = []
    spots = []
    for _ in range(n_each[0]):
        spots.append((rng.uniform(18.0, 22.4), rng.uniform(62.0, 136.0), 'E'))
    for _ in range(n_each[1]):
        spots.append((rng.uniform(-25.6, -18.2), rng.uniform(80.0, 140.0), 'W'))
    for _ in range(n_each[2]):
        if rng.random() < 0.5:
            spots.append((rng.uniform(-200.0, -35.0), L.S8_Y + L.S8_HW + rng.uniform(1.0, 3.2), 'N'))
        else:
            spots.append((rng.uniform(-200.0, -35.0), L.S8_Y - L.S8_HW - rng.uniform(1.0, 3.2), 'S'))
    # a small group on the plaza and at the corners
    for (x, y) in ((24.5, 58), (25.2, 59.1), (30.5, 47), (-19.5, 72.2), (-20.4, 73.0), (19.0, 138.0), (19.9, 138.6), (-19.0, 141.0)):
        spots.append((x, y, 'G'))
    for k, (x, y, side) in enumerate(spots):
        if side in ('S', 'N') and (L.ALLEY_X0 - 4 < x < L.ALLEY_X1 + 4 or abs(x - A.SEC2_X) < 6):
            continue
        walker = side != 'G' and rng.random() < 0.6
        p = PP.pedestrian(f'Ped{k:02d}', coll, rng, walker=walker)
        r = p['root']
        if side in ('E', 'W', 'G'):
            heading = math.pi / 2 if rng.random() < 0.5 else -math.pi / 2
        else:
            heading = 0.0 if rng.random() < 0.5 else math.pi
        if side == 'G':
            heading = rng.uniform(0, 6.28)
        r.rotation_euler = (0, 0, heading)
        r.location = (x, y, 0.16)
        if walker:
            v = rng.uniform(1.1, 1.5)
            t_stop = 30.0
            if side in ('E', 'W') and 85 < y < 135:
                t_stop = rng.uniform(4.5, 7.0)        # stop and look when the police car arrives
            dx, dy = math.cos(heading) * v, math.sin(heading) * v
            keys(r, 'location', [(0, x), (t_stop * 24, x + dx * t_stop), (720, x + dx * t_stop)], index=0, interp='LINEAR')
            keys(r, 'location', [(0, y), (t_stop * 24, y + dy * t_stop), (720, y + dy * t_stop)], index=1, interp='LINEAR')
            if t_stop < 29:
                for lg in p['legs']:
                    fc = lg.animation_data.action.fcurves.find('rotation_euler', index=1)
                    md = fc.modifiers[0]
                    md.use_restricted_range = True
                    md.frame_start = 0
                    md.frame_end = t_stop * 24
                    md.blend_out = 8
        # turn the head towards the stopped police SUV / the Mustang
        if side in ('E', 'W', 'G') and 60 < y < 145:
            tx, ty = -2.3, 126.8
            ang = math.atan2(ty - y, tx - x) - heading
            ang = (ang + math.pi) % (2 * math.pi) - math.pi
            ang = max(-1.35, min(1.35, ang))
            t1 = rng.uniform(4.2, 6.8)
            tm = math.atan2(111.0 - y, 3.35 - x) - heading
            tm = max(-1.35, min(1.35, (tm + math.pi) % (2 * math.pi) - math.pi))
            head_keys(p['head'], [(0, 0), (t1, 0), (t1 + 0.6, math.degrees(ang)), (11.0, math.degrees(ang)), (11.8, math.degrees(tm)), (14, math.degrees(tm) * 0.5), (16, 0)])
        peds.append(p)
    return peds
