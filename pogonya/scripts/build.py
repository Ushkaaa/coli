"""Builds the whole scene and saves pogonya.blend.  usage: python build.py <out_dir>"""
import sys, os, math, time, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
from common import new_collection, link, bake, keys, mat
import layout as L, city as C, vehicles as VH, people as PP, anim as A, populate as PO

OUT = sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
t0 = time.time()
sc = bpy.context.scene
sc.render.fps = 24
sc.frame_start, sc.frame_end = 0, A.NF - 1
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
sc.unit_settings.system = 'METRIC'
sc.unit_settings.scale_length = 1.0

# ---------------------------------------------------------------- city
c_city = new_collection('City')
city = C.City()
objs = city.build(c_city)
C.build_world(sc)
for kind, pos, col, en in city.lights:
    ld = bpy.data.lights.new('AlleyLamp', 'POINT')
    ld.energy, ld.color, ld.shadow_soft_size = en, col, 0.12
    lo = bpy.data.objects.new('AlleyLamp', ld)
    c_city.objects.link(lo)
    lo.location = pos
print('city built', round(time.time() - t0, 1), 's')

# ---------------------------------------------------------------- animation data
V = A.build_vehicles()
cam = A.build_camera(V)
T = A.T
rng = np.random.default_rng(5)

# ---------------------------------------------------------------- traffic
c_tr = new_collection('Traffic')
meshes = VH.build_traffic_meshes()
def recolor(key, color, name):
    me = meshes[key][0].copy()
    m = mat(name, color, rough=0.2, coat=0.6)
    for i, mm in enumerate(me.materials):
        if mm.name == 'paint_traffic':
            me.materials[i] = m
    return me

meshes[('sedan_grey', True)] = (recolor(('sedan', True), (0.10, 0.11, 0.12), 'paint_neutral_grey'), meshes[('sedan', True)][1])
static = PO.add_static_traffic(c_tr, meshes, rng, (107.0, 121.8))
obst = list(city.obst)
for x, y, yaw, ln, w, kind in static:
    a, b = (ln / 2, 1.0) if abs(math.cos(yaw)) > 0.7 else (1.0, ln / 2)
    obst.append((x - a, x + a, y - b, y + b, 0, 3.2 if kind == 'bus' else (2.6 if kind == 'boxvan' else 1.9), 'parked'))
probs, worst = A.validate_camera(cam, V, obst)
print('camera clearance (closest approach per obstacle type):', {k: (round(v[0], 2), round(v[1], 2)) for k, v in sorted(worst.items())})
print('CAMERA PROBLEMS:', len(probs), [(round(p[0], 2), p[1], round(p[2], 2)) for p in probs[:40]])

# ---------------------------------------------------------------- hero vehicles
c_hero = new_collection('Heroes')
mu = VH.build_mustang(c_hero)
mu['pivot'] = 1
tw = A.two_wheel()
# in the two-wheel corner the lean comes from the tilt itself, so tame the ordinary body roll there
V['mustang']['roll'] = V['mustang']['roll'] * (1 - 0.65 * A.sstep(T, 18.9, 19.2) * (1 - A.sstep(T, 20.3, 20.8)))
burn = 70.0 * A.sstep(T, 11.2, 11.45) * (1 - A.sstep(T, 12.3, 13.3))
PO.bake_hero(mu, V['mustang'], extra=tw, burnout=burn)
suv1 = VH.build_police(c_hero, 'SUV1', lift=0.19, hero=True, phase=0)
PO.bake_hero(suv1, V['suv1'])
for nm, ph in (('suv2', 3), ('suv3', 7), ('suv4', 9)):
    car = VH.build_police(c_hero, nm.upper(), lift=0.0, hero=False, phase=ph)
    PO.bake_hero(car, V[nm])

dark = link(bpy.data.objects.new('DarkSUV', recolor(('suv', False), (0.012, 0.014, 0.02), 'paint_dark_suv')), c_hero)
PO.bake_simple(dark, V['dark'])
sedan = link(bpy.data.objects.new('LightSedan', recolor(('sedan', False), (0.72, 0.72, 0.70), 'paint_light_sedan')), c_hero)
PO.bake_simple(sedan, V['sedan'])
for nm, kind in (('o2', 'sedan'), ('o3', 'hatch'), ('o4', 'suv'), ('o5', 'sedan'), ('o6', 'van')):
    o = link(bpy.data.objects.new('Oncoming_' + nm, meshes[(kind, False)][0]), c_tr)
    PO.bake_simple(o, V[nm])

# Mustang lights: tail (running / brake / off), headlights off once parked in the alley
ms = V['mustang']
fa = PO.fr(ms['a'])
ft = np.arange(A.NF) / 24.0
tail = np.where(fa < -2.5, 9.0, 2.0) * (ft < 29.75)
head = 9.0 * (ft < 29.75)
for m, vals in ((mu['mats']['tail'], tail), (mu['mats']['head'], head)):
    b = m.node_tree.nodes['Principled BSDF']
    idx = list(b.inputs).index(b.inputs['Emission Strength'])
    bake(m.node_tree, f'nodes["Principled BSDF"].inputs[{idx}].default_value', vals, index=0)
for sgn in (-1, 1):
    ld = bpy.data.lights.new('Mustang_headlamp', 'SPOT')
    ld.spot_size, ld.color = math.radians(65), (1.0, 0.9, 0.75)
    lo = link(bpy.data.objects.new('Mustang_headlamp', ld), c_hero)
    lo.parent = mu['body']
    lo.location = (mu['x_of'](0) + 0.12, sgn * 0.61, 0.62)
    lo.rotation_euler = (0, math.radians(-85), 0)
    bake(ld, 'energy', 1300.0 * (ft < 29.75), index=0)

# ---------------------------------------------------------------- people
c_pp = new_collection('People')
PO.add_occupants(c_pp, mu, suv1)
PO.add_pedestrians(c_pp, rng, suv1)

# ---------------------------------------------------------------- effects
c_fx = new_collection('FX')
P = mu['spec']
def rear_wheel(st, half_track, wb_half):
    def fn(t, k=[0]):
        i = int(t / A.DT)
        sgn = 1 if k[0] % 2 == 0 else -1
        k[0] += 1
        c, s = math.cos(st['yaw'][i]), math.sin(st['yaw'][i])
        return (st['x'][i] - c * wb_half - s * sgn * half_track, st['y'][i] - s * wb_half + c * sgn * half_track, 0.2)
    return fn
PO.add_smoke(c_fx, 'BurnoutSmoke', np.arange(11.25, 13.35, 0.045), rear_wheel(ms, 0.73, 1.37), rng, life=2.1, size=(0.35, 1.9), alpha0=0.55)
PO.add_smoke(c_fx, 'AlleyTurnSmoke', np.arange(25.15, 25.95, 0.07), rear_wheel(ms, 0.73, 1.37), rng, life=1.4, size=(0.3, 1.2), alpha0=0.35)
PO.add_smoke(c_fx, 'SedanBrakeSmoke', np.arange(21.5, 22.1, 0.06), rear_wheel(V['sedan'], 0.78, -1.39), rng, life=1.4, size=(0.3, 1.2), alpha0=0.4)
PO.add_skid(c_fx, 'SkidU', ms, 11.3, 13.5, 0.73, 1.37, rng)
PO.add_skid(c_fx, 'SkidAlley', ms, 25.1, 25.95, 0.73, 1.37, rng)
PO.add_skid(c_fx, 'SkidSedan', V['sedan'], 21.45, 22.08, 0.78, -1.39, rng)

# ---------------------------------------------------------------- camera
camob = PO.add_camera(sc, cam)
PO.cam_log(os.path.join(OUT, 'camera_log.csv'), cam)

# ---------------------------------------------------------------- data for the top view / checks
np.savez_compressed(os.path.join(OUT, 'anim_data.npz'),
                    foot=np.array([f[:5] for f in city.foot], np.float32), foot_near=np.array([f[5] == 'near' for f in city.foot]),
                    static=np.array([s[:5] for s in static], np.float32),
                    cam_pos=PO.fr(cam['pos']), cam_dir=PO.fr(cam['dir']), cam_focal=PO.fr(cam['focal']),
                    **{f'v_{k}': np.stack([PO.fr(v['x']), PO.fr(v['y']), PO.fr(v['yaw'])], 1) for k, v in V.items()})

# ---------------------------------------------------------------- render defaults stored in the file
sc.render.engine = 'CYCLES'
sc.cycles.samples = 24
sc.cycles.use_denoising = True
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'Filmic'
sc.view_settings.look = 'Medium High Contrast'
sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'pogonya.blend'), compress=True)
print('saved; objects:', len(bpy.data.objects), 'total', round(time.time() - t0, 1), 's')
