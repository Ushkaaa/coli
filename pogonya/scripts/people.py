"""Simple mannequins: seated occupants (colour blocks from the character sheets) and pedestrians."""
import math
import bpy
import numpy as np
from common import MeshBuilder, mat, link, keys, sine_mod

SKIN = (0.55, 0.36, 0.27)


def _c(name, col, rough=0.75, **kw):
    return mat('cloth_' + name, col, rough=rough, **kw)


LOOKS = {
    'zayd': dict(jacket=(0.012, 0.012, 0.013), shirt=(0.01, 0.01, 0.01), pants=(0.015, 0.015, 0.018), hair=(0.01, 0.008, 0.007), bulk=1.08, hairstyle='short', jr=0.35, scale=0.96),
    'addie': dict(jacket=(0.95, 0.10, 0.42), shirt=(0.80, 0.76, 0.66), pants=(0.03, 0.05, 0.12), hair=(0.36, 0.09, 0.03), bulk=1.42, hairstyle='long', jr=0.45, open=True, scale=0.90),
    'sibby': dict(jacket=(0.13, 0.15, 0.08), shirt=(0.35, 0.28, 0.42), pants=(0.25, 0.33, 0.45), hair=(0.12, 0.06, 0.03), bulk=1.15, hairstyle='beanie', jr=0.7, scale=0.76),
    'cop': dict(jacket=(0.012, 0.016, 0.035), shirt=(0.012, 0.016, 0.035), pants=(0.012, 0.016, 0.035), hair=(0.25, 0.25, 0.25), bulk=1.2, hairstyle='short', jr=0.7),
    'driver': dict(jacket=(0.08, 0.08, 0.09), shirt=(0.3, 0.3, 0.3), pants=(0.05, 0.05, 0.06), hair=(0.05, 0.04, 0.03), bulk=1.1, hairstyle='short', jr=0.7),
}


def _head(name, look, coll):
    mb = MeshBuilder()
    skin = _c('skin', SKIN, 0.6)
    hair = _c(name + '_hair', look['hair'], 0.6)
    mb.sphere((0.0, 0, 0.125), 0.105, skin, seg=10, rings=7, scale=(1.0, 0.86, 1.12))
    mb.cbox((0.105, 0, 0.115), (0.03, 0.03, 0.045), skin)                      # nose
    mb.cbox((0.085, 0.038, 0.15), (0.02, 0.03, 0.012), _c('eye', (0.02, 0.02, 0.02)))
    mb.cbox((0.085, -0.038, 0.15), (0.02, 0.03, 0.012), _c('eye', (0.02, 0.02, 0.02)))
    hs = look['hairstyle']
    if hs == 'beanie':
        mb.sphere((-0.005, 0, 0.175), 0.118, _c('beanie', (0.012, 0.012, 0.012)), seg=10, rings=6, scale=(1.0, 0.95, 0.85))
        mb.sphere((0.01, 0, 0.0), 0.11, _c('scarf', (0.012, 0.012, 0.012)), seg=10, rings=5, scale=(1.15, 1.2, 0.6))
    else:
        mb.sphere((-0.03, 0, 0.155), 0.112, hair, seg=10, rings=7, scale=(1.0, 0.92, 1.0))
        if hs == 'long':
            mb.sphere((-0.085, 0, -0.03), 1.0, hair, seg=8, rings=6, scale=(0.065, 0.125, 0.30))
            for sgn in (-1, 1):
                mb.sphere((0.0, sgn * 0.098, -0.02), 1.0, hair, seg=6, rings=5, scale=(0.05, 0.035, 0.24))
    ob = mb.build(name + '_head', coll, smooth=True)
    return ob


def seated(name, kind, coll, hands=None, extra=None):
    """origin = hip point on the seat cushion, +X forward. hands: {'L': (x,y,z), 'R': (x,y,z)} targets.
    Returns dict(root, body, head, arms{})"""
    look = LOOKS[kind]
    k = look['bulk']
    jacket = _c(name + '_jacket', look['jacket'], look['jr'])
    shirt = _c(name + '_shirt', look['shirt'])
    pants = _c(name + '_pants', look['pants'])
    skin = _c('skin', SKIN, 0.6)
    root = link(bpy.data.objects.new(name, None), coll)
    root.empty_display_size = 0.2
    mb = MeshBuilder()
    for sgn in (-1, 1):
        mb.cyl((0.0, sgn * 0.10, 0.07), (0.42, sgn * 0.13, 0.11), 0.078, pants, n=8)
        mb.cyl((0.42, sgn * 0.13, 0.11), (0.60, sgn * 0.13, -0.28), 0.056, pants, n=8)
    mb.sphere((-0.04, 0, 0.32), 1.0, jacket, seg=10, rings=7, scale=(0.155 * k, 0.215 * k, 0.33))
    mb.sphere((-0.035, 0, 0.52), 1.0, jacket, seg=10, rings=6, scale=(0.15 * k, 0.255 * k, 0.13 * k))
    if look.get('open'):
        mb.cbox((0.10 * k, 0, 0.36), (0.07, 0.15, 0.42), shirt)
        mb.sphere((-0.03, 0, 0.61), 1.0, jacket, seg=10, rings=5, scale=(0.19, 0.25, 0.075))
    else:
        mb.cbox((0.125 * k, 0, 0.45), (0.03, 0.10, 0.22), shirt)
    mb.cyl((-0.02, 0, 0.58), (-0.01, 0, 0.71), 0.048, skin, n=8)
    body = mb.build(name + '_body', coll, smooth=True)
    body.parent = root
    head = _head(name, look, coll)
    head.parent = root
    head.location = (-0.01, 0, 0.70)
    arms = {}
    hands = hands or {'L': (0.30, 0.16, 0.20), 'R': (0.30, -0.16, 0.20)}
    for tag, sgn in (('L', 1), ('R', -1)):
        sh = np.array([-0.03, sgn * 0.235 * k, 0.55])
        hd = np.array(hands[tag], float)
        mid = (sh + hd) / 2
        el = mid + np.array([-0.06, sgn * 0.07, -0.12])
        am = MeshBuilder()
        am.cyl(sh - sh, el - sh, 0.058 * k, jacket, n=8)
        am.sphere(el - sh, 0.058 * k, jacket, seg=8, rings=5)
        am.cyl(el - sh, hd - sh, 0.048 * k, jacket, n=8)
        am.sphere(hd - sh, 0.047, skin, seg=8, rings=5)
        if extra and tag in extra:
            extra[tag](am, hd - sh)
        ao = am.build(f'{name}_arm{tag}', coll, smooth=True)
        ao.parent = root
        ao.location = tuple(sh)
        arms[tag] = ao
    sc = look.get('scale', 1.0)
    root.scale = (sc, sc, sc)
    return dict(root=root, body=body, head=head, arms=arms)


COATS = [(0.015, 0.015, 0.018), (0.02, 0.03, 0.06), (0.10, 0.10, 0.11), (0.28, 0.20, 0.11), (0.16, 0.03, 0.04), (0.06, 0.08, 0.05),
         (0.22, 0.22, 0.23), (0.03, 0.03, 0.035), (0.33, 0.30, 0.26)]
HAIRS = [(0.02, 0.015, 0.01), (0.10, 0.06, 0.03), (0.3, 0.22, 0.1), (0.25, 0.25, 0.25), (0.05, 0.03, 0.02)]


def pedestrian(name, coll, rng, walker=False):
    """origin at the feet, facing +X. Returns dict(root, head, legs)"""
    coat = _c(f'coat{int(rng.integers(0, len(COATS)))}', COATS[int(rng.integers(0, len(COATS)))])
    pants = _c('ped_pants', (0.02, 0.022, 0.03))
    skin = _c('skin', SKIN, 0.6)
    look = dict(hair=HAIRS[int(rng.integers(0, len(HAIRS)))], hairstyle='long' if rng.random() < 0.35 else 'short')
    if rng.random() < 0.2:
        look['hairstyle'] = 'beanie'
    root = link(bpy.data.objects.new(name, None), coll)
    root.empty_display_size = 0.2
    mb = MeshBuilder()
    mb.cyl((0, 0, 0.52), (0, 0, 1.02), 0.215, coat, n=9, r1=0.19)
    mb.sphere((0, 0, 1.22), 1.0, coat, seg=9, rings=6, scale=(0.15, 0.225, 0.30))
    mb.cyl((0, 0, 1.40), (0, 0, 1.52), 0.048, skin, n=7)
    for sgn in (-1, 1):
        mb.cyl((0, sgn * 0.24, 1.40), (0.02, sgn * 0.27, 0.86), 0.052, coat, n=7)
        mb.sphere((0.02, sgn * 0.27, 0.82), 0.045, skin, seg=6, rings=4)
    body = mb.build(name + '_body', coll, smooth=True)
    body.parent = root
    head = _head(name, look, coll)
    head.parent = root
    head.location = (0, 0, 1.50)
    legs = []
    for sgn in (-1, 1):
        lm = MeshBuilder()
        lm.cyl((0, 0, 0), (0, 0, -0.84), 0.075, pants, n=7, r1=0.055)
        lm.cbox((0.05, 0, -0.86), (0.24, 0.09, 0.07), _c('shoe', (0.01, 0.01, 0.01)))
        lo = lm.build(f'{name}_leg', coll, smooth=True)
        lo.parent = root
        lo.location = (0, sgn * 0.09, 0.90)
        legs.append(lo)
        if walker:
            sine_mod(lo, 'rotation_euler', 1, 0.42, 0.95, phase=(0 if sgn > 0 else math.pi) + float(rng.uniform(0, 6.28)) * 0)
    h = float(rng.uniform(0.94, 1.06))
    root.scale = (h, h, h)
    return dict(root=root, head=head, legs=legs, body=body)
