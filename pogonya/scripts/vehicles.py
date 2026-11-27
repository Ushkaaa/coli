"""Procedural vehicles: lofted bodies + details. Car local frame: +X forward, +Y left, Z up,
origin on the ground under the middle of the wheelbase."""
import math
import bpy
import numpy as np
from common import MeshBuilder, mat, register_mat, link, keys, FPS

# ----------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------
_made = {}


def glass_clear(name, tint=(0.75, 0.85, 0.85), opacity=0.10):
    if name in _made:
        return _made[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    mix = nt.nodes.new('ShaderNodeMixShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    gl = nt.nodes.new('ShaderNodeBsdfGlossy')
    tr.inputs['Color'].default_value = (*tint, 1)
    gl.inputs['Roughness'].default_value = 0.05
    gl.inputs['Color'].default_value = (0.8, 0.85, 0.9, 1)
    mix.inputs[0].default_value = opacity
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    m.use_transparency_overlap = False
    m.diffuse_color = (0.6, 0.75, 0.8, 0.35)
    _made[name] = m
    return m


def traffic_paint():
    if 'paint_traffic' in _made:
        return _made['paint_traffic']
    m = bpy.data.materials.new('paint_traffic')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation = 'CONSTANT'
    cols = [(0.36, 0.37, 0.38), (0.55, 0.55, 0.53), (0.02, 0.02, 0.025), (0.14, 0.15, 0.16), (0.45, 0.46, 0.47),
            (0.22, 0.02, 0.02), (0.02, 0.035, 0.10), (0.30, 0.28, 0.24), (0.60, 0.60, 0.59), (0.05, 0.055, 0.06),
            (0.26, 0.26, 0.27), (0.08, 0.07, 0.06), (0.38, 0.05, 0.035), (0.045, 0.085, 0.065), (0.03, 0.03, 0.035), (0.10, 0.11, 0.13)]
    el = ramp.color_ramp.elements
    el[0].position = 0.0
    el[0].color = (*cols[0], 1)
    el[1].position = 1.0 / len(cols)
    el[1].color = (*cols[1], 1)
    for i, c in enumerate(cols[2:], 2):
        e = el.new(i / len(cols))
        e.color = (*c, 1)
    nt.links.new(oi.outputs['Random'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.25
    b.inputs['Coat Weight'].default_value = 0.6
    b.inputs['Coat Roughness'].default_value = 0.05
    m.diffuse_color = (0.6, 0.6, 0.62, 1)
    _made['paint_traffic'] = m
    return m


def M():
    """shared vehicle materials"""
    return dict(
        black=mat('car_black_gloss', (0.006, 0.006, 0.007), rough=0.10, coat=1.0, spec=0.6),
        white=mat('car_white', (0.85, 0.85, 0.84), rough=0.25, coat=0.5),
        chrome=mat('chrome', (0.92, 0.92, 0.93), rough=0.07, metal=1.0),
        gtint=mat('glass_tint', (0.012, 0.014, 0.016), rough=0.04, spec=0.8),
        gdark=mat('glass_dark', (0.03, 0.04, 0.045), rough=0.05, spec=0.8),
        gclear=glass_clear('glass_clear'),
        tire=mat('tire', (0.018, 0.018, 0.018), rough=0.85),
        rimb=mat('rim_black', (0.01, 0.01, 0.01), rough=0.3),
        rims=mat('rim_silver', (0.55, 0.56, 0.58), rough=0.3, metal=0.9),
        under=mat('underbody', (0.02, 0.02, 0.02), rough=0.9),
        plastic=mat('plastic_black', (0.015, 0.015, 0.015), rough=0.55),
        interior=mat('interior', (0.03, 0.03, 0.035), rough=0.8),
        tail=mat('tail_on', (0.5, 0.01, 0.01), rough=0.3, emit=(1.0, 0.03, 0.02), strength=7.0),
        head=mat('head_on', (0.9, 0.9, 0.85), rough=0.2, emit=(1.0, 0.95, 0.85), strength=9.0),
        amber=mat('amber', (0.8, 0.35, 0.02), rough=0.3, emit=(1.0, 0.45, 0.05), strength=1.5),
        plate=mat('plate', (0.75, 0.75, 0.7), rough=0.5),
        traffic=traffic_paint(),
        yellowbus=mat('bus_white', (0.82, 0.82, 0.8), rough=0.4),
    )


def emis_mat(name, color, strength):
    return mat(name, tuple(c * 0.6 for c in color), rough=0.3, emit=color, strength=strength)


# ----------------------------------------------------------------------------
# loft
# ----------------------------------------------------------------------------
def _interp(tab, s):
    xs = [p[0] for p in tab]
    ys = [p[1] for p in tab]
    return float(np.interp(s, xs, ys))


def _seg_mat(segs, s, default):
    for s0, s1, m in segs:
        if s0 <= s < s1:
            return m
    return default


def loft_body(mb, P):
    """P: dict(L, W, fo, wb, wr, zb, top, belt, wroof, wplan, side, topm, lower, paint, rocker, rail, step)"""
    L, W = P['L'], P['W']
    hw = W / 2
    fo, wb, wr = P['fo'], P['wb'], P['wr']
    zb0 = P['zb']
    arch_r = wr + 0.075
    # stations
    st = set([0.0, L])
    for tab in (P['top'], P['belt'], P['wroof'], P['wplan']):
        st.update(p[0] for p in tab)
    for segs in (P['side'], P['topm'], P['lower']):
        for s0, s1, _ in segs:
            st.update((s0, s1))
    step = P.get('step', 0.10)
    st.update(np.arange(0, L, step * 2.5))
    for ax in (fo, fo + wb):
        st.update(np.arange(ax - arch_r, ax + arch_r + 1e-6, step * 0.7))
    st = sorted(s for s in st if 0 <= s <= L)
    ss = [st[0]]
    for s in st[1:]:
        if s - ss[-1] > 0.012:
            ss.append(s)
    ss[-1] = L
    x_of = lambda s: (fo + wb / 2) - s
    rings = []
    for s in ss:
        zb = zb0
        for ax in (fo, fo + wb):
            d = abs(s - ax)
            if d < arch_r:
                zb = max(zb, wr + math.sqrt(arch_r * arch_r - d * d))
        zt = _interp(P['top'], s)
        zbelt = min(_interp(P['belt'], s), zt)
        zb = min(zb, zbelt - 0.12)
        w = hw * _interp(P['wplan'], s)
        wrf = min(_interp(P['wroof'], s), 0.93 * w - 0.02)
        gh = zt - zbelt
        crown = P.get('crown', 0.02)
        pts = [(0, zb), (0.78 * w, zb), (0.985 * w, zb + 0.09), (w, zb + 0.5 * (zbelt - zb)),
               (0.985 * w, zbelt - 0.06), (0.93 * w, zbelt), (wrf, zbelt + gh * 0.93),
               (wrf - 0.05, zbelt + gh), (0.5 * wrf, zt + crown * 0.75), (0, zt + crown)]
        ring = [(x_of(s), y, z) for y, z in pts] + [(x_of(s), -y, z) for y, z in pts[-2:0:-1]]
        rings.append(ring)
    n = len(rings[0])  # 18
    V = np.array(rings, np.float32).reshape(-1, 3)
    for i in range(len(ss) - 1):
        sm = 0.5 * (ss[i] + ss[i + 1])
        for k in range(n):
            band = k if k < 9 else 17 - k
            if band == 0:
                m = P['under']
            elif band == 1:
                m = P.get('rocker', P['paint'])
            elif band in (2, 3, 4):
                m = _seg_mat(P['lower'], sm, P['paint'])
            elif band == 5:
                m = _seg_mat(P['side'], sm, P['paint'])
            elif band == 6:
                m = _seg_mat(P.get('railm', []), sm, P['paint'])
            else:
                m = _seg_mat(P['topm'], sm, P['paint'])
            a, b = i * n + k, i * n + (k + 1) % n
            c, d = (i + 1) * n + (k + 1) % n, (i + 1) * n + k
            mb.add_quads(V[[a, b, c, d]], [[0, 1, 2, 3]], m)
    # end caps (fans)
    for idx, flip in ((0, False), (len(ss) - 1, True)):
        ring = V[idx * n:(idx + 1) * n]
        cen = ring.mean(0)
        vv = np.vstack([ring, cen])
        tris = [[n, (k + 1) % n, k] if not flip else [n, k, (k + 1) % n] for k in range(n)]
        mb.add_tris(vv, tris, P.get('capm', P['paint']))
    return x_of


def wheel_mesh(name, R, wt, rim_mat, lip_mat, tire_mat, spokes=5, seg=20):
    """wheel centred at origin, axle along Y, outer face at +Y"""
    mb = MeshBuilder()
    h = wt / 2
    Rr = R * 0.66
    prof = [(-h, Rr, tire_mat), (-h, R - 0.05, tire_mat), (-h + 0.035, R, tire_mat), (h - 0.035, R, tire_mat),
            (h, R - 0.05, tire_mat), (h, Rr, tire_mat), (h - 0.006, Rr - 0.03, lip_mat), (h - 0.02, Rr - 0.04, rim_mat), (h - 0.07, Rr - 0.05, rim_mat),
            (h - 0.07, 0.07, lip_mat), (h - 0.02, 0.05, lip_mat), (h - 0.02, 0.0, lip_mat)]
    ang = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    rings = []
    for y, r, _ in prof:
        rings.append(np.stack([np.cos(ang) * r, np.full(seg, y), np.sin(ang) * r], 1))
    for i in range(len(prof) - 1):
        m = prof[i + 1][2]
        vv = np.vstack([rings[i], rings[i + 1]])
        q = [[j, seg + j, seg + (j + 1) % seg, (j + 1) % seg] for j in range(seg)]
        mb.add_quads(vv, q, m)
    # inner face
    vv = np.vstack([rings[0], [[0, -h, 0]]])
    mb.add_tris(vv, [[seg, j, (j + 1) % seg] for j in range(seg)], tire_mat)
    # spokes
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        ca, sa = math.cos(a), math.sin(a)
        rm = 0.5 * (Rr - 0.04 + 0.06)
        ln = Rr - 0.04 - 0.06
        c = np.array([ca * rm, h - 0.045, sa * rm])
        ex = np.array([ca, 0, sa]) * ln / 2
        ey = np.array([0, 1, 0]) * 0.02
        ez = np.array([-sa, 0, ca]) * 0.045
        v = [c + sx * ex + sy * ey + sz * ez for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        q = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
        mb.add_quads(v, q, rim_mat)
    return mb, name


def _finish(mb, name, coll):
    ob = mb.build(name, coll, smooth=True)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    try:
        ob.data.set_sharp_from_angle(angle=math.radians(38))
    except Exception:
        pass
    return ob


# ----------------------------------------------------------------------------
# POLICE lettering (triangulated font outline), cached
# ----------------------------------------------------------------------------
_text_cache = {}


def text_tris(body):
    if body in _text_cache:
        return _text_cache[body]
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = body
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.shear = 0.25
    cu.resolution_u = 3
    ob = bpy.data.objects.new('txt', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    me.calc_loop_triangles()
    v = np.array([p.co[:] for p in me.vertices], np.float32)
    t = np.array([lt.vertices[:] for lt in me.loop_triangles], np.int32)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bpy.data.meshes.remove(me)
    _text_cache[body] = (v, t)
    return v, t


# ----------------------------------------------------------------------------
# vehicle specs
# ----------------------------------------------------------------------------
def mustang_spec(m):
    L = 4.61
    return dict(
        L=L, W=1.73, fo=0.86, wb=2.74, wr=0.335, wt=0.24, zb=0.17, track=1.47, crown=0.025, step=0.07,
        top=[(0, 0.66), (0.10, 0.73), (0.5, 0.80), (1.56, 0.875), (1.60, 0.885), (2.22, 1.265), (2.55, 1.285),
             (2.95, 1.27), (3.95, 0.965), (4.30, 0.905), (4.52, 0.885), (L, 0.80)],
        belt=[(0, 0.64), (0.10, 0.72), (0.5, 0.785), (1.56, 0.86), (3.0, 0.875), (3.6, 0.915), (4.3, 0.895),
              (4.52, 0.875), (L, 0.79)],
        wroof=[(0, 0.70), (1.56, 0.72), (1.60, 0.70), (2.22, 0.575), (2.95, 0.575), (3.95, 0.62), (4.3, 0.70), (L, 0.70)],
        wplan=[(0, 0.86), (0.06, 0.95), (0.35, 0.995), (0.9, 1.0), (3.9, 1.0), (4.45, 0.97), (4.57, 0.93), (L, 0.88)],
        side=[(1.62, 3.02, m['gclear']), (3.10, 3.52, m['plastic'])],
        topm=[(1.60, 2.20, m['gclear']), (3.00, 3.93, m['gtint'])],
        railm=[(1.60, 3.02, m['chrome'])],
        lower=[], paint=m['black'], rocker=m['chrome'], under=m['under'])


def suv_spec(m, lift=0.0, hero=False, police=True):
    L = 5.05
    z = lift
    paint = m['black'] if police else m['traffic']
    fg = m['gclear'] if hero else m['gdark']
    return dict(
        L=L, W=2.0, fo=0.95, wb=3.0, wr=0.39 + lift * 0.15, wt=0.27, zb=0.21 + z, track=1.70, crown=0.03, step=0.09,
        top=[(0, 0.92 + z), (0.08, 1.02 + z), (0.5, 1.09 + z), (1.36, 1.16 + z), (1.40, 1.17 + z), (2.10, 1.70 + z),
             (2.6, 1.76 + z), (4.45, 1.73 + z), (4.60, 1.68 + z), (4.96, 1.24 + z), (L, 1.05 + z)],
        belt=[(0, 0.90 + z), (0.08, 1.0 + z), (0.5, 1.07 + z), (1.36, 1.13 + z), (4.6, 1.19 + z), (4.96, 1.19 + z), (L, 1.04 + z)],
        wroof=[(0, 0.86), (1.36, 0.88), (1.40, 0.84), (2.10, 0.74), (4.5, 0.73), (4.96, 0.80), (L, 0.86)],
        wplan=[(0, 0.90), (0.08, 0.97), (0.4, 1.0), (4.7, 1.0), (4.98, 0.97), (L, 0.93)],
        side=[(1.50, 2.72, fg), (2.72, 2.84, m['plastic']), (2.84, 3.70, m['gtint']), (3.70, 3.84, m['plastic']),
              (3.84, 4.52, m['gtint'])],
        topm=[(1.40, 2.08, fg), (4.62, 4.94, m['gtint'])],
        railm=[],
        lower=[(1.50, 3.72, m['white'])] if police else [],
        paint=paint, rocker=m['plastic'], under=m['under'])


def generic_spec(m, kind):
    g = m['gdark']
    p = m['traffic']
    if kind == 'sedan':
        L = 4.75
        return dict(L=L, W=1.83, fo=0.92, wb=2.78, wr=0.33, wt=0.22, zb=0.17, track=1.56, step=0.12,
                    top=[(0, 0.66), (0.1, 0.74), (1.2, 0.92), (1.25, 0.93), (2.05, 1.40), (2.5, 1.45), (3.3, 1.42),
                         (4.0, 1.06), (4.6, 1.02), (L, 0.86)],
                    belt=[(0, 0.64), (0.1, 0.72), (1.2, 0.90), (4.0, 0.98), (4.6, 0.98), (L, 0.84)],
                    wroof=[(0, 0.72), (1.2, 0.74), (1.25, 0.72), (2.05, 0.60), (3.3, 0.60), (4.0, 0.70), (L, 0.72)],
                    wplan=[(0, 0.86), (0.1, 0.96), (0.5, 1.0), (4.3, 1.0), (4.65, 0.96), (L, 0.9)],
                    side=[(1.35, 3.72, g)], topm=[(1.25, 2.03, g), (3.32, 3.98, g)], lower=[], paint=p, under=m['under'])
    if kind == 'hatch':
        L = 4.25
        return dict(L=L, W=1.79, fo=0.88, wb=2.62, wr=0.32, wt=0.21, zb=0.17, track=1.54, step=0.12,
                    top=[(0, 0.68), (0.1, 0.78), (1.05, 0.96), (1.1, 0.97), (1.85, 1.46), (2.4, 1.50), (3.6, 1.46),
                         (4.1, 1.05), (L, 0.9)],
                    belt=[(0, 0.66), (0.1, 0.76), (1.05, 0.94), (4.1, 1.02), (L, 0.88)],
                    wroof=[(0, 0.72), (1.05, 0.74), (1.1, 0.72), (1.85, 0.62), (3.6, 0.62), (4.1, 0.70), (L, 0.72)],
                    wplan=[(0, 0.87), (0.1, 0.96), (0.5, 1.0), (3.9, 1.0), (4.15, 0.96), (L, 0.92)],
                    side=[(1.2, 3.55, g)], topm=[(1.1, 1.83, g), (3.62, 4.08, g)], lower=[], paint=p, under=m['under'])
    if kind == 'suv':
        s = suv_spec(m, police=False)
        s['L'] = 4.85
        s['W'] = 1.93
        sc = 4.85 / 5.05
        for k in ('top', 'belt', 'wroof', 'wplan'):
            s[k] = [(a * sc, b) for a, b in s[k]]
        for k in ('side', 'topm'):
            s[k] = [(a * sc, b * sc, mm) for a, b, mm in s[k]]
        s['fo'] *= sc
        s['wb'] = 2.85
        s['wr'] = 0.37
        s['step'] = 0.13
        return s
    if kind == 'van':
        L = 5.1
        return dict(L=L, W=1.98, fo=0.95, wb=3.05, wr=0.35, wt=0.23, zb=0.19, track=1.68, step=0.13,
                    top=[(0, 0.80), (0.1, 0.92), (0.8, 1.10), (0.85, 1.12), (1.7, 1.76), (2.2, 1.82), (4.9, 1.80),
                         (5.05, 1.5), (L, 1.0)],
                    belt=[(0, 0.78), (0.1, 0.9), (0.8, 1.08), (5.0, 1.14), (L, 0.98)],
                    wroof=[(0, 0.80), (0.8, 0.82), (0.85, 0.80), (1.7, 0.74), (4.9, 0.74), (L, 0.80)],
                    wplan=[(0, 0.9), (0.1, 0.97), (0.4, 1.0), (4.9, 1.0), (L, 0.95)],
                    side=[(1.0, 2.3, g), (2.42, 3.5, g), (3.62, 4.8, g)], topm=[(0.85, 1.68, g)], lower=[], paint=p,
                    under=m['under'])
    if kind == 'pickup':
        L = 5.6
        return dict(L=L, W=2.0, fo=0.98, wb=3.55, wr=0.40, wt=0.26, zb=0.25, track=1.70, step=0.13,
                    top=[(0, 0.98), (0.1, 1.10), (1.35, 1.22), (1.4, 1.23), (2.05, 1.80), (2.4, 1.85), (3.3, 1.84),
                         (3.45, 1.32), (5.5, 1.30), (L, 1.25)],
                    belt=[(0, 0.96), (0.1, 1.08), (1.35, 1.20), (5.5, 1.28), (L, 1.23)],
                    wroof=[(0, 0.86), (1.35, 0.88), (1.4, 0.84), (2.05, 0.75), (3.3, 0.75), (3.45, 0.88), (L, 0.88)],
                    wplan=[(0, 0.92), (0.1, 0.98), (0.4, 1.0), (5.5, 1.0), (L, 0.97)],
                    side=[(1.5, 3.2, g)], topm=[(1.4, 2.03, g)], lower=[], paint=p, under=m['under'])
    if kind == 'boxvan':
        L = 6.2
        return dict(L=L, W=2.1, fo=1.0, wb=3.7, wr=0.37, wt=0.25, zb=0.25, track=1.75, step=0.15,
                    top=[(0, 0.95), (0.1, 1.1), (0.7, 1.25), (0.75, 1.27), (1.4, 2.25), (1.8, 2.55), (6.15, 2.55), (L, 2.4)],
                    belt=[(0, 0.93), (0.1, 1.08), (0.7, 1.23), (1.4, 1.30), (L, 1.30)],
                    wroof=[(0, 0.86), (0.7, 0.88), (0.75, 0.86), (1.4, 0.90), (L, 0.92)],
                    wplan=[(0, 0.92), (0.1, 0.98), (0.4, 1.0), (L, 1.0)],
                    side=[(0.9, 1.75, g)], topm=[(0.75, 1.38, g)], lower=[], paint=m['white'], under=m['under'])
    raise ValueError(kind)


# ----------------------------------------------------------------------------
# details
# ----------------------------------------------------------------------------
def add_generic_details(mb, P, x_of, m, brake=True, lights=True):
    L, W = P['L'], P['W']
    xf, xr = x_of(0), x_of(L)
    zf = _interp(P['belt'], 0.3) - 0.10
    zr = _interp(P['belt'], L - 0.3) - 0.06
    tail = m['tail'] if brake else m['plastic']
    for sgn in (-1, 1):
        y = sgn * W * 0.33
        mb.cbox((xf + 0.015, y, zf), (0.06, W * 0.2, 0.11), m['head'] if lights else m['chrome'])
        mb.cbox((xr - 0.01, y, zr), (0.06, W * 0.22, 0.13), tail)
    mb.cbox((xf + 0.01, 0, zf - 0.02), (0.05, W * 0.40, 0.13), m['plastic'])       # grille
    mb.cbox((xf + 0.0, 0, P['zb'] + 0.22), (0.10, W * 0.94, 0.16), m['plastic'])   # bumpers
    mb.cbox((xr - 0.0, 0, P['zb'] + 0.25), (0.10, W * 0.94, 0.16), m['plastic'])
    mb.cbox((xr - 0.06, 0, zr - 0.20), (0.02, 0.32, 0.16), m['plate'])
    # third brake light
    ztop = _interp(P['top'], L * 0.72)
    if brake:
        mb.cbox((xr + 0.25, 0, min(ztop, zr + 0.45)), (0.03, 0.30, 0.03), tail)
    # mirrors
    sm = P['side'][0][0] if P['side'] else L * 0.3
    for sgn in (-1, 1):
        mb.cbox((x_of(sm + 0.12), sgn * (W / 2 + 0.07), _interp(P['belt'], sm) + 0.07), (0.07, 0.16, 0.11), P['paint'])


def add_wheels_static(mb, P, x_of, m, rim='rims'):
    """wheels merged into the body mesh (traffic)"""
    wm, _ = wheel_mesh('w', P['wr'], P['wt'], m[rim], m[rim], m['tire'], spokes=5, seg=14)
    V = np.vstack(wm.v)
    for ax in (P['fo'], P['fo'] + P['wb']):
        for sgn in (1, -1):
            off = np.array([x_of(ax), sgn * P['track'] / 2, P['wr']], np.float32)
            for vv, ff, mm in _iter_faces(wm):
                v2 = vv.copy()
                if sgn < 0:
                    v2[:, 0] *= -1
                    v2[:, 1] *= -1
                if ff.shape[1] == 4:
                    mb.add_quads(v2 + off, ff, mm)
                else:
                    mb.add_tris(v2 + off, ff, mm)


def _iter_faces(wm):
    """yield (verts, local faces, material) chunks from a builder"""
    base = 0
    qi = ti = 0
    # chunks were appended in order: each add_* call appended one verts block
    for vblock in wm.v:
        n = len(vblock)
        found = False
        if qi < len(wm.f) and wm.f[qi].min() >= base and wm.f[qi].max() < base + n:
            yield vblock, wm.f[qi] - base, wm.mats[int(wm.fm[qi][0])]
            qi += 1
            found = True
        if not found and ti < len(wm.tri) and wm.tri[ti].min() >= base and wm.tri[ti].max() < base + n:
            yield vblock, wm.tri[ti] - base, wm.mats[int(wm.tm[ti][0])]
            ti += 1
        base += n


def add_mustang_details(mb, P, x_of, m, mats):
    L, W = P['L'], P['W']
    xf, xr = x_of(0), x_of(L)
    # grille recess + headlights
    mb.cbox((xf + 0.0, 0, 0.60), (0.06, 1.02, 0.17), m['plastic'])
    for sgn in (-1, 1):
        mb.cyl((xf + 0.05, sgn * 0.61, 0.615), (xf - 0.025, sgn * 0.61, 0.615), 0.088, m['chrome'], n=14)
        mb.cyl((xf - 0.025, sgn * 0.61, 0.615), (xf - 0.04, sgn * 0.61, 0.615), 0.074, mats['head'], n=14)
        mb.cbox((xf - 0.06, sgn * 0.40, 0.33), (0.03, 0.10, 0.05), m['amber'])
    # chrome bumpers
    mb.cbox((xf - 0.07, 0, 0.44), (0.09, 1.66, 0.085), m['chrome'])
    mb.cbox((xf - 0.02, 0, 0.30), (0.06, 1.40, 0.14), m['black'])
    mb.cbox((xr + 0.07, 0, 0.47), (0.09, 1.66, 0.085), m['chrome'])
    mb.cbox((xr + 0.02, 0, 0.33), (0.06, 1.40, 0.14), m['black'])
    mb.cbox((xr + 0.035, 0, 0.36), (0.02, 0.32, 0.15), m['plate'])
    mb.cbox((xf - 0.055, 0, 0.30), (0.02, 0.32, 0.15), m['plate'])
    # tail panel and triple tail lights
    mb.cbox((xr + 0.0, 0, 0.68), (0.03, 1.36, 0.17), m['plastic'])
    for sgn in (-1, 1):
        for k in range(3):
            mb.cbox((xr + 0.02, sgn * (0.38 + k * 0.075), 0.68), (0.03, 0.055, 0.14), mats['tail'])
        mb.cbox((xr + 0.02, sgn * 0.455, 0.68), (0.02, 0.25, 0.16), m['chrome'])
    mb.cyl((xr + 0.0, 0, 0.70), (xr + 0.03, 0, 0.70), 0.06, m['chrome'], n=12)       # fuel cap
    # exhaust tips
    for sgn in (-1, 1):
        mb.cyl((xr - 0.15, sgn * 0.5, 0.25), (xr + 0.06, sgn * 0.5, 0.25), 0.035, m['chrome'], n=8)
    # hood scoop, mirrors, door handles, side scoops
    mb.cbox((x_of(1.25), 0, 0.875), (0.35, 0.50, 0.035), m['black'])
    for sgn in (-1, 1):
        mb.cbox((x_of(1.78), sgn * (W / 2 + 0.03), 0.93), (0.10, 0.10, 0.07), m['chrome'])
        mb.cbox((x_of(2.85), sgn * (W / 2 - 0.02), 0.80), (0.14, 0.03, 0.02), m['chrome'])
        mb.cbox((x_of(3.25), sgn * (W / 2 - 0.01), 0.62), (0.22, 0.03, 0.16), m['plastic'])
        # louvres on the C pillar
        for k in range(5):
            mb.cbox((x_of(3.14 + k * 0.085), sgn * 0.70, 1.0), (0.015, 0.04, 0.11), m['plastic'])
    mb.cyl((x_of(1.05), 0.72, 0.84), (x_of(1.05), 0.72, 1.55), 0.004, m['chrome'], n=5)   # antenna
    # windshield frame chrome
    mb.cbox((x_of(2.22), 0, 1.29), (0.03, 1.10, 0.02), m['chrome'])


def add_interior(mb, P, x_of, m, seat_s, floor_z, rear=True, headrest=True, back_h=0.62, cush=0.24):
    """dark tub, seats, dashboard, steering wheel (left hand drive)"""
    W = P['W']
    mb.cbox((x_of(seat_s + 0.4), 0, floor_z), (2.6, W * 0.86, 0.04), m['interior'])
    seat_z = floor_z + cush
    for sgn in (1, -1):
        y = sgn * W * 0.21
        mb.cbox((x_of(seat_s), y, seat_z), (0.50, 0.50, 0.14), m['interior'])
        mb.cbox((x_of(seat_s + 0.27), y, seat_z + 0.05 + back_h / 2), (0.14, 0.48, back_h), m['interior'])
        if headrest:
            mb.cbox((x_of(seat_s + 0.31), y, seat_z + 0.12 + back_h), (0.10, 0.24, 0.18), m['interior'])
    if rear:
        mb.cbox((x_of(seat_s + 0.95), 0, seat_z), (0.45, W * 0.72, 0.14), m['interior'])
        mb.cbox((x_of(seat_s + 1.15), 0, seat_z + 0.22), (0.12, W * 0.72, 0.36), m['interior'])
    belt = _interp(P['belt'], seat_s - 0.6)
    mb.cbox((x_of(seat_s - 0.72), 0, belt - 0.10), (0.30, W * 0.84, 0.22), m['interior'])   # dashboard
    # steering wheel: ring of short cylinders, tilted
    cx, cy, cz = x_of(seat_s - 0.42), W * 0.21, belt + 0.03
    r = 0.185
    tilt = math.radians(25)
    pts = []
    for k in range(13):
        a = 2 * math.pi * k / 12
        yy, zz = math.cos(a) * r, math.sin(a) * r
        pts.append((cx + zz * math.sin(tilt), cy + yy, cz + zz * math.cos(tilt)))
    for a, b in zip(pts[:-1], pts[1:]):
        mb.cyl(a, b, 0.014, m['plastic'], n=6, caps=False)
    mb.cyl((cx, cy, cz), (cx + 0.25, cy, cz - 0.10), 0.03, m['plastic'], n=6)
    return (cx, cy, cz)


def add_police_details(mb, P, x_of, m, lb, z):
    L, W = P['L'], P['W']
    xf, xr = x_of(0), x_of(L)
    # light bar
    zt = _interp(P['top'], 2.75) + 0.03
    xb = x_of(2.75)
    mb.cbox((xb, 0, zt + 0.02), (0.32, 1.30, 0.03), m['plastic'])
    for sgn, mm in ((1, lb['red']), (-1, lb['blue'])):
        mb.cbox((xb, sgn * 0.44, zt + 0.075), (0.26, 0.40, 0.085), mm)
        mb.cbox((xb, sgn * 0.12, zt + 0.075), (0.26, 0.20, 0.085), lb['white'])
    for sgn in (-1, 1):
        mb.cbox((xb, sgn * 0.30, zt + 0.01), (0.06, 0.06, 0.06), m['plastic'])
    # push bumper
    for sgn in (-1, 1):
        mb.cbox((xf - 0.10, sgn * 0.42, 0.78 + z), (0.06, 0.07, 0.66), m['plastic'])
    for zz in (0.55, 0.80, 1.05):
        mb.cbox((xf - 0.11, 0, zz + z), (0.05, 0.92, 0.06), m['plastic'])
    # grille, headlights, tail lights, bumpers
    mb.cbox((xf + 0.01, 0, 0.88 + z), (0.05, 0.95, 0.24), m['plastic'])
    for sgn in (-1, 1):
        mb.cbox((xf + 0.02, sgn * 0.74, 0.90 + z), (0.08, 0.38, 0.15), lb['head'])
        mb.cbox((xf + 0.0, sgn * 0.72, 0.55 + z), (0.06, 0.16, 0.10), lb['head'])
        mb.cbox((x_of(4.985), sgn * 0.80, 1.07 + z), (0.06, 0.20, 0.26), lb['tail'])
        mb.cbox((x_of(1.62), sgn * (W / 2 + 0.11), 1.22 + z), (0.10, 0.22, 0.16), m['black'])     # mirrors
        mb.cyl((x_of(1.45), sgn * (W / 2 - 0.06), 1.26 + z), (x_of(1.38), sgn * (W / 2 - 0.02), 1.26 + z), 0.07,
               m['chrome'] if sgn > 0 else m['black'], n=10)                                        # spotlight
        for s0 in (2.45, 3.5):
            mb.cbox((x_of(s0), sgn * (W / 2 - 0.01), 1.07 + z), (0.16, 0.03, 0.03), m['black'])    # handles
    mb.cbox((xf - 0.02, 0, 0.48 + z), (0.12, W * 0.95, 0.24), m['plastic'])
    mb.cbox((xr + 0.02, 0, 0.50 + z), (0.12, W * 0.95, 0.26), m['plastic'])
    mb.cbox((xr + 0.07, 0, 0.80 + z), (0.02, 0.32, 0.16), m['plate'])
    mb.cyl((x_of(4.3), 0.5, 1.74 + z), (x_of(4.3), 0.5, 2.15 + z), 0.006, m['plastic'], n=5)
    # POLICE lettering on the white doors
    tv, tt = text_tris('POLICE')
    h = tv[:, 1].max() - tv[:, 1].min()
    wtxt = tv[:, 0].max() - tv[:, 0].min()
    sc = min(0.30 / h, 1.75 / wtxt)
    xc = x_of(2.62)
    zc = 0.80 + z
    for sgn in (1, -1):
        v = np.zeros((len(tv), 3), np.float32)
        v[:, 0] = xc - sgn * tv[:, 0] * sc
        v[:, 1] = sgn * (W / 2 + 0.006)
        v[:, 2] = zc + tv[:, 1] * sc
        mb.add_tris(v, tt if sgn > 0 else tt[:, ::-1], m['plastic'])


def add_underbody(mb, P, x_of, m):
    """axles, driveshaft, exhaust, tank – kept above 0.33 m for the fly-under shot"""
    wr = P['wr']
    for ax in (P['fo'], P['fo'] + P['wb']):
        mb.cyl((x_of(ax), -P['track'] / 2, wr), (x_of(ax), P['track'] / 2, wr), 0.05, m['under'], n=8)
    mb.cyl((x_of(P['fo'] + 0.5), 0, wr + 0.04), (x_of(P['fo'] + P['wb']), 0, wr + 0.02), 0.04, m['under'], n=8)
    mb.cyl((x_of(P['fo'] + 0.6), -0.45, wr + 0.03), (x_of(P['L'] - 0.1), -0.45, wr + 0.03), 0.04, m['rims'], n=8)
    mb.cbox((x_of(P['fo'] + P['wb'] + 0.55), 0.1, P['zb'] + 0.01), (0.6, 0.9, 0.06), m['under'])
    mb.cbox((x_of(P['fo'] + 0.2), 0, P['zb'] + 0.01), (0.7, 0.8, 0.06), m['under'])


# ----------------------------------------------------------------------------
# assembly
# ----------------------------------------------------------------------------
def make_hero(name, P, mb, m, coll, rim_mat, lip_mat, pivot=1):
    """returns dict(root, tilt, chassis, body, wheels[FL,FR,RL,RR], spec).
    pivot=+1: the two-wheel tilt hinges on the LEFT wheels (right side lifts); -1: hinges on the right wheels."""
    root = link(bpy.data.objects.new(name, None), coll)
    root.empty_display_size = 0.5
    tilt = link(bpy.data.objects.new(name + '_tilt', None), coll)
    tilt.parent = root
    off = pivot * (P['track'] / 2 + P['wt'] / 2)
    tilt.location = (0, off, 0)
    chassis = link(bpy.data.objects.new(name + '_chassis', None), coll)
    chassis.parent = tilt
    chassis.location = (0, -off, 0)
    body = _finish(mb, name + '_body', coll)
    body.parent = chassis
    wm, _ = wheel_mesh(name + '_wheel', P['wr'], P['wt'], rim_mat, lip_mat, m['tire'], spokes=5, seg=24)
    wob = _finish(wm, name + '_wheel', coll)
    wmesh = wob.data
    bpy.data.objects.remove(wob)
    wheels = []
    x_of = lambda s: (P['fo'] + P['wb'] / 2) - s
    for tag, ax, sgn in (('FL', P['fo'], 1), ('FR', P['fo'], -1), ('RL', P['fo'] + P['wb'], 1), ('RR', P['fo'] + P['wb'], -1)):
        piv = link(bpy.data.objects.new(f'{name}_w{tag}', None), coll)
        piv.parent = chassis
        piv.location = (x_of(ax), sgn * P['track'] / 2, P['wr'])
        piv.empty_display_size = 0.1
        w = link(bpy.data.objects.new(f'{name}_wheel{tag}', wmesh), coll)
        w.parent = piv
        if sgn < 0:
            w.rotation_euler = (0, 0, math.pi)
        wheels.append((piv, w, sgn))
    return dict(root=root, tilt=tilt, chassis=chassis, body=body, wheels=wheels, spec=P, x_of=x_of)


def anim_strength(material, pairs, cyclic=False, interp='CONSTANT'):
    b = material.node_tree.nodes['Principled BSDF']
    idx = list(b.inputs).index(b.inputs['Emission Strength'])
    return keys(material.node_tree, f'nodes["Principled BSDF"].inputs[{idx}].default_value', pairs, interp=interp, cyclic=cyclic)


def build_mustang(coll):
    m = M()
    mats = dict(head=emis_mat('mustang_head', (1.0, 0.93, 0.8), 9.0), tail=emis_mat('mustang_tail', (1.0, 0.03, 0.02), 2.0))
    P = mustang_spec(m)
    mb = MeshBuilder()
    x_of = loft_body(mb, P)
    add_mustang_details(mb, P, x_of, m, mats)
    sw = add_interior(mb, P, x_of, m, seat_s=2.62, floor_z=0.18, headrest=False, back_h=0.50, cush=0.11)
    add_underbody(mb, P, x_of, m)
    car = make_hero('Mustang', P, mb, m, coll, m['rimb'], m['chrome'])
    car['mats'] = mats
    car['steering'] = sw
    car['seat'] = dict(x=x_of(2.62), y=P['W'] * 0.21, z=0.375, recline=0.30)
    return car


_lightbar = {}


def lightbar_mats(tag, phase=0):
    """red/blue alternate at 2 Hz (12-frame period)"""
    if tag in _lightbar:
        return _lightbar[tag]
    lb = dict(red=emis_mat(f'lb_red_{tag}', (1.0, 0.02, 0.02), 40.0), blue=emis_mat(f'lb_blue_{tag}', (0.03, 0.12, 1.0), 40.0),
              white=emis_mat(f'lb_white_{tag}', (0.9, 0.95, 1.0), 6.0),
              head=emis_mat(f'pol_head_{tag}', (1.0, 0.97, 0.9), 6.0), tail=emis_mat(f'pol_tail_{tag}', (1.0, 0.03, 0.02), 2.0))
    anim_strength(lb['red'], [(phase + 0, 45.0), (phase + 6, 0.3), (phase + 12, 45.0)], cyclic=True)
    anim_strength(lb['blue'], [(phase + 0, 0.3), (phase + 6, 45.0), (phase + 12, 0.3)], cyclic=True)
    anim_strength(lb['white'], [(phase + 0, 8.0), (phase + 3, 0.5), (phase + 6, 8.0), (phase + 9, 0.5), (phase + 12, 8.0)], cyclic=True)
    _lightbar[tag] = lb
    return lb


def build_police(coll, name, lift=0.0, hero=False, phase=0):
    m = M()
    P = suv_spec(m, lift=lift, hero=hero)
    lb = lightbar_mats(name, phase)
    mb = MeshBuilder()
    x_of = loft_body(mb, P)
    add_police_details(mb, P, x_of, m, lb, lift)
    sw = add_interior(mb, P, x_of, m, seat_s=2.45, floor_z=0.50 + lift, rear=True) if hero else None
    add_underbody(mb, P, x_of, m)
    car = make_hero(name, P, mb, m, coll, m['rimb'], m['rimb'])
    car['mats'] = lb
    car['steering'] = sw
    car['seat'] = dict(x=x_of(2.45), y=P['W'] * 0.21, z=0.83 + lift, recline=0.12)
    # flashing lamps that light the surroundings
    zt = _interp(P['top'], 2.75) + 0.25
    for tag, col, y, ph in (('R', (1, 0.03, 0.03), 0.45, 0), ('B', (0.05, 0.15, 1), -0.45, 6)):
        ld = bpy.data.lights.new(f'{name}_lamp{tag}', 'POINT')
        ld.color = col
        ld.energy = 350
        ld.shadow_soft_size = 0.25
        lo = link(bpy.data.objects.new(f'{name}_lamp{tag}', ld), coll)
        lo.parent = car['body']
        lo.location = (x_of(2.75), y, zt)
        keys(ld, 'energy', [(phase + ph, 350.0), (phase + ph + 6, 3.0), (phase + ph + 12, 350.0)], interp='CONSTANT', cyclic=True)
    for sgn in (-1, 1):
        ld = bpy.data.lights.new(f'{name}_headlamp', 'SPOT')
        ld.energy = 2500
        ld.spot_size = math.radians(70)
        ld.color = (1.0, 0.95, 0.85)
        lo = link(bpy.data.objects.new(f'{name}_headlamp', ld), coll)
        lo.parent = car['body']
        lo.location = (x_of(0) + 0.1, sgn * 0.74, 0.9 + lift)
        lo.rotation_euler = (0, math.radians(-83), 0)
    return car


def build_traffic_meshes(coll_hidden=None):
    """one mesh per (kind, brake) – instanced by many objects"""
    m = M()
    meshes = {}
    for kind in ('sedan', 'hatch', 'suv', 'van', 'pickup', 'boxvan'):
        for brake in (True, False):
            P = generic_spec(m, kind)
            mb = MeshBuilder()
            x_of = loft_body(mb, P)
            add_generic_details(mb, P, x_of, m, brake=brake)
            add_wheels_static(mb, P, x_of, m)
            ob = _finish(mb, f'traffic_{kind}_{int(brake)}', None)
            me = ob.data
            bpy.data.objects.remove(ob)
            meshes[(kind, brake)] = (me, P)
    # bus
    for brake in (True, False):
        mb = MeshBuilder()
        L, W, H = 12.0, 2.55, 3.1
        mb.box(-L / 2, L / 2, -W / 2, W / 2, 0.35, H, m['yellowbus'])
        mb.box(-L / 2 + 0.3, L / 2 - 0.3, -W / 2 - 0.01, W / 2 + 0.01, 1.45, 2.45, m['gdark'])
        mb.box(L / 2 - 0.02, L / 2 + 0.02, -W / 2 + 0.15, W / 2 - 0.15, 1.3, 2.6, m['gdark'])
        mb.box(-L / 2 - 0.02, -L / 2 + 0.02, -W / 2 + 0.3, W / 2 - 0.3, 1.7, 2.5, m['gdark'])
        mb.box(-L / 2, L / 2, -W / 2 - 0.012, W / 2 + 0.012, 0.9, 1.1, mat('bus_stripe', (0.05, 0.25, 0.45), rough=0.4))
        for sgn in (-1, 1):
            mb.cbox((-L / 2 - 0.01, sgn * 0.95, 1.0), (0.05, 0.3, 0.25), m['tail'] if brake else m['plastic'])
            mb.cbox((L / 2 + 0.01, sgn * 0.95, 0.8), (0.05, 0.3, 0.18), m['head'])
        wm, _ = wheel_mesh('w', 0.5, 0.3, m['rims'], m['rims'], m['tire'], seg=14)
        for xx in (3.6, -2.8, -4.0):
            for sgn in (1, -1):
                off = np.array([xx, sgn * 1.1, 0.5], np.float32)
                for vv, ff, mm in _iter_faces(wm):
                    (mb.add_quads if ff.shape[1] == 4 else mb.add_tris)(vv * np.array([sgn, sgn, 1], np.float32) + off, ff, mm)
        ob = _finish(mb, f'traffic_bus_{int(brake)}', None)
        me = ob.data
        bpy.data.objects.remove(ob)
        meshes[('bus', brake)] = (me, dict(L=L, W=W))
    return meshes
