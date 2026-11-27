"""Procedural downtown: avenue with monorail, hero buildings from the drone reference,
generated blocks, side street, brick alley, far field on a hill, bay."""
import math
import bpy
import numpy as np
from common import MeshBuilder, mat, register_mat, link, Mrt
import layout as L

HAZE = (0.60, 0.50, 0.43)


# ----------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------
def add_haze(m, d0=260.0, d1=2600.0, fmax=0.78):
    nt = m.node_tree
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    src = out.inputs['Surface'].links[0].from_socket
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    ln = nt.nodes.new('ShaderNodeVectorMath')
    ln.operation = 'LENGTH'
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = d0
    mr.inputs['From Max'].default_value = d1
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = fmax
    mr.clamp = True
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*HAZE, 1)
    em.inputs['Strength'].default_value = 0.85
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(geo.outputs['Position'], ln.inputs[0])
    nt.links.new(ln.outputs['Value'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(src, mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def _vcol(nt):
    a = nt.nodes.new('ShaderNodeVertexColor')
    a.layer_name = 'Col'
    return a


def make_materials():
    M = {}
    M['wall'] = add_haze(mat('wall', rough=0.8, vcol=True))
    M['roof'] = add_haze(mat('roof', rough=0.9, vcol=True))
    # window glass with randomly lit cells
    m = bpy.data.materials.new('win_glass')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    vc = _vcol(nt)
    b.inputs['Roughness'].default_value = 0.07
    b.inputs['Specular IOR Level'].default_value = 0.9
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    uv = nt.nodes.new('ShaderNodeUVMap')
    fl = nt.nodes.new('ShaderNodeVectorMath')
    fl.operation = 'FLOOR'
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '2D'
    gt = nt.nodes.new('ShaderNodeMath')
    gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.975
    mu = nt.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    mu.inputs[1].default_value = 1.5
    nt.links.new(uv.outputs['UV'], fl.inputs[0])
    nt.links.new(fl.outputs['Vector'], wn.inputs['Vector'])
    nt.links.new(wn.outputs['Value'], gt.inputs[0])
    nt.links.new(gt.outputs[0], mu.inputs[0])
    nt.links.new(mu.outputs[0], b.inputs['Emission Strength'])
    b.inputs['Emission Color'].default_value = (1.0, 0.72, 0.42, 1)
    m.diffuse_color = (0.15, 0.2, 0.22, 1)
    M['glass'] = add_haze(register_mat(m))
    # ground floor shop fronts (warm light)
    m = bpy.data.materials.new('shopfront')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.04, 0.04, 0.045, 1)
    b.inputs['Roughness'].default_value = 0.1
    uv = nt.nodes.new('ShaderNodeUVMap')
    fl = nt.nodes.new('ShaderNodeVectorMath')
    fl.operation = 'FLOOR'
    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '2D'
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.45
    mr.inputs['From Max'].default_value = 1.0
    mr.inputs['To Min'].default_value = 0.02
    mr.inputs['To Max'].default_value = 0.9
    nt.links.new(uv.outputs['UV'], fl.inputs[0])
    nt.links.new(fl.outputs['Vector'], wn.inputs['Vector'])
    nt.links.new(wn.outputs['Value'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Emission Strength'])
    b.inputs['Emission Color'].default_value = (1.0, 0.78, 0.5, 1)
    m.diffuse_color = (0.5, 0.4, 0.25, 1)
    M['shop'] = register_mat(m)
    # far facade: procedural windows from UV cells
    m = bpy.data.materials.new('far_facade')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    vc = _vcol(nt)
    uv = nt.nodes.new('ShaderNodeUVMap')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(uv.outputs['UV'], sep.inputs[0])
    masks = []
    for ax, thr in (('X', 0.32), ('Y', 0.42)):
        fr = nt.nodes.new('ShaderNodeMath')
        fr.operation = 'FRACT'
        nt.links.new(sep.outputs[ax], fr.inputs[0])
        g = nt.nodes.new('ShaderNodeMath')
        g.operation = 'GREATER_THAN'
        g.inputs[1].default_value = thr
        nt.links.new(fr.outputs[0], g.inputs[0])
        masks.append(g)
    mm = nt.nodes.new('ShaderNodeMath')
    mm.operation = 'MULTIPLY'
    nt.links.new(masks[0].outputs[0], mm.inputs[0])
    nt.links.new(masks[1].outputs[0], mm.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixRGB')
    mix.inputs['Color2'].default_value = (0.05, 0.06, 0.07, 1)
    nt.links.new(mm.outputs[0], mix.inputs['Fac'])
    nt.links.new(vc.outputs['Color'], mix.inputs['Color1'])
    nt.links.new(mix.outputs[0], b.inputs['Base Color'])
    rg = nt.nodes.new('ShaderNodeMapRange')
    rg.inputs['To Min'].default_value = 0.8
    rg.inputs['To Max'].default_value = 0.15
    nt.links.new(mm.outputs[0], rg.inputs['Value'])
    nt.links.new(rg.outputs['Result'], b.inputs['Roughness'])
    m.diffuse_color = (0.5, 0.48, 0.42, 1)
    M['far'] = add_haze(register_mat(m))
    # brick
    m = bpy.data.materials.new('brick')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    vc = _vcol(nt)
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    add = nt.nodes.new('ShaderNodeMath')
    comb = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(geo.outputs['Position'], sep.inputs[0])
    nt.links.new(sep.outputs['X'], add.inputs[0])
    nt.links.new(sep.outputs['Y'], add.inputs[1])
    nt.links.new(add.outputs[0], comb.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 4.0
    br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Color1'].default_value = (0.9, 0.9, 0.9, 1)
    br.inputs['Color2'].default_value = (0.6, 0.6, 0.6, 1)
    br.inputs['Mortar'].default_value = (0.35, 0.33, 0.3, 1)
    nt.links.new(comb.outputs[0], br.inputs['Vector'])
    mul = nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs['Fac'].default_value = 1.0
    nt.links.new(vc.outputs['Color'], mul.inputs['Color1'])
    nt.links.new(br.outputs['Color'], mul.inputs['Color2'])
    nt.links.new(mul.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    m.diffuse_color = (0.3, 0.12, 0.09, 1)
    M['brick'] = add_haze(register_mat(m))
    # asphalt with subtle variation
    m = bpy.data.materials.new('asphalt')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.35
    nz.inputs['Detail'].default_value = 6.0
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    nt.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.022, 0.022, 0.024, 1)
    ramp.color_ramp.elements[1].color = (0.05, 0.05, 0.052, 1)
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.78
    m.diffuse_color = (0.05, 0.05, 0.055, 1)
    M['asphalt'] = add_haze(register_mat(m))
    M['sidewalk'] = add_haze(mat('sidewalk', (0.20, 0.195, 0.185), rough=0.85))
    M['white'] = mat('mark_white', (0.62, 0.62, 0.6), rough=0.6)
    M['yellow'] = mat('mark_yellow', (0.65, 0.45, 0.05), rough=0.6)
    M['concrete'] = add_haze(mat('concrete', (0.50, 0.485, 0.46), rough=0.8))
    M['metal'] = mat('metal_dark', (0.015, 0.015, 0.016), rough=0.5, metal=0.6)
    M['steel'] = mat('pole_steel', (0.18, 0.19, 0.20), rough=0.45, metal=0.8)
    M['leaf'] = mat('leaf', (0.085, 0.13, 0.035), rough=0.9)
    M['trunk'] = mat('trunk', (0.06, 0.045, 0.035), rough=0.9)
    M['soil'] = mat('soil', (0.07, 0.06, 0.045), rough=0.95)
    M['dirt'] = mat('dirt', (0.16, 0.14, 0.11), rough=0.95)
    M['lamp'] = mat('lamp_warm', (0.9, 0.7, 0.4), emit=(1.0, 0.72, 0.38), strength=6.0)
    M['sig_red'] = mat('signal_red', (0.6, 0.02, 0.02), emit=(1.0, 0.04, 0.02), strength=14.0)
    M['sig_green'] = mat('signal_green', (0.02, 0.6, 0.2), emit=(0.05, 1.0, 0.4), strength=10.0)
    M['teal'] = mat('dumpster_teal', (0.03, 0.14, 0.13), rough=0.6)
    M['darkgreen'] = mat('bin_dark', (0.02, 0.05, 0.05), rough=0.6)
    M['cardboard'] = mat('cardboard', (0.30, 0.21, 0.12), rough=0.9)
    M['cont_w'] = mat('container_white', (0.6, 0.62, 0.62), rough=0.6)
    M['cont_b'] = mat('container_blue', (0.07, 0.17, 0.3), rough=0.6)
    M['sign'] = mat('sign_green', (0.02, 0.2, 0.1), rough=0.5)
    # water: bright low-sun glare
    m = bpy.data.materials.new('water')
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.35, 0.3, 0.25, 1)
    b.inputs['Roughness'].default_value = 0.2
    b.inputs['Emission Color'].default_value = (1.0, 0.82, 0.62, 1)
    b.inputs['Emission Strength'].default_value = 1.6
    m.diffuse_color = (0.8, 0.7, 0.55, 1)
    M['water'] = register_mat(m)
    return M


# ----------------------------------------------------------------------------
# styles
# ----------------------------------------------------------------------------
STYLES = {
    'glass': dict(wall=(0.07, 0.085, 0.085), glass=(0.20, 0.30, 0.31), bay=1.7, floor=2.85, pier=0.16, span=0.30, depth=0.22, roof=(0.22, 0.22, 0.21)),
    'glass2': dict(wall=(0.05, 0.055, 0.06), glass=(0.10, 0.13, 0.16), bay=2.4, floor=3.4, pier=0.14, span=0.28, depth=0.2, roof=(0.25, 0.25, 0.25)),
    'stone': dict(wall=(0.52, 0.47, 0.39), glass=(0.10, 0.12, 0.14), bay=2.6, floor=3.3, pier=0.52, span=0.50, depth=0.35, roof=(0.50, 0.50, 0.48)),
    'stone2': dict(wall=(0.44, 0.42, 0.38), glass=(0.09, 0.11, 0.13), bay=3.0, floor=3.4, pier=0.45, span=0.46, depth=0.35, roof=(0.44, 0.44, 0.43)),
    'concrete': dict(wall=(0.36, 0.36, 0.35), glass=(0.10, 0.13, 0.15), bay=3.2, floor=3.4, pier=0.34, span=0.44, depth=0.3, roof=(0.40, 0.40, 0.40)),
    'brick': dict(wall=(0.26, 0.10, 0.07), glass=(0.08, 0.09, 0.10), bay=2.5, floor=3.3, pier=0.58, span=0.52, depth=0.3, roof=(0.20, 0.19, 0.18), brick=True),
    'brick2': dict(wall=(0.33, 0.17, 0.11), glass=(0.08, 0.09, 0.10), bay=2.8, floor=3.4, pier=0.55, span=0.50, depth=0.3, roof=(0.24, 0.23, 0.22), brick=True),
    'bays': dict(wall=(0.42, 0.28, 0.21), glass=(0.035, 0.04, 0.045), bay=6.6, floor=3.6, pier=0.30, span=0.08, depth=0.7, group=4, gspan=0.45, roof=(0.33, 0.34, 0.34)),
    'r1west': dict(wall=(0.42, 0.28, 0.21), glass=(0.03, 0.035, 0.04), bay=6.6, floor=3.6, pier=0.3, span=0.1, depth=0.7, strips=[(0.30, 0.345)]),
    'ribs': dict(wall=(0.56, 0.53, 0.46), glass=(0.07, 0.08, 0.09), bay=1.5, floor=3.4, pier=0.55, span=0.12, depth=0.45, roof=(0.35, 0.36, 0.36)),
    'bands': dict(wall=(0.56, 0.53, 0.46), glass=(0.05, 0.06, 0.07), bay=2.3, floor=3.4, pier=0.50, span=0.16, depth=0.45, roof=(0.35, 0.36, 0.36)),
}
GEN_STYLES = ['stone', 'stone', 'stone', 'stone', 'stone2', 'stone2', 'stone2', 'concrete', 'concrete', 'brick', 'brick2', 'glass2']


class City:
    def __init__(self, seed=11):
        self.rng = np.random.default_rng(seed)
        self.M = make_materials()
        self.near = MeshBuilder()
        self.far = MeshBuilder()
        self.ground = MeshBuilder()
        self.marks = MeshBuilder()
        self.props = MeshBuilder()
        self.trees = MeshBuilder()
        self.rail = MeshBuilder()
        self.alley = MeshBuilder()
        self.obst = []      # (x0,x1,y0,y1,z0,z1,name)
        self.foot = []      # (x0,x1,y0,y1,h,kind)
        self.lights = []    # (kind, pos, colour, energy)

    # ------------------------------------------------------------------ buildings
    def _jit(self, c, a=0.06):
        j = 1.0 + self.rng.uniform(-a, a)
        return tuple(float(np.clip(v * j, 0, 1)) for v in c)

    def building(self, x0, x1, y0, y1, h, style, z0=0.0, blank='', shops='SNEW', top=True, name='b', side_styles=None):
        st = STYLES[style] if isinstance(style, str) else style
        mb, rng, M = self.near, self.rng, self.M
        wall = self._jit(st['wall'])
        glass = st['glass']
        wm = M['brick'] if st.get('brick') else M['wall']
        d0 = st['depth']
        d = d0
        side_styles = side_styles or {}
        gf = 4.6 if h > 10 else 0.0
        nf = max(1, int(round((h - gf) / st['floor'])))
        fh = (h - gf) / nf
        uoff = float(rng.integers(0, 500))
        sides = (('S', x0, x1, y0, 1.0, 0), ('N', x0, x1, y1, -1.0, 0), ('W', y0, y1, x0, 1.0, 1), ('E', y0, y1, x1, -1.0, 1))
        for nm, a0, a1, c, inw, ax in sides:
            Ls = a1 - a0
            if Ls < 0.5:
                continue
            flip = nm in ('N', 'W')

            def P(a, z, off):
                return (a, c + inw * off, z0 + z) if ax == 0 else (c + inw * off, a, z0 + z)

            def quad(aa, ab, za, zb, off, material, color, uv=None):
                pts = [P(aa, za, off), P(ab, za, off), P(ab, zb, off), P(aa, zb, off)]
                if flip:
                    pts = pts[::-1]
                    uv = uv[::-1] if uv is not None else None
                mb.quad(*pts, material, color, uv)

            def box(aa, ab, za, zb, o0, o1, material, color):
                p, q = c + inw * o0, c + inw * o1
                lo, hi = min(p, q), max(p, q)
                if ax == 0:
                    mb.box(aa, ab, lo, hi, z0 + za, z0 + zb, material, color, bottom=False)
                else:
                    mb.box(lo, hi, aa, ab, z0 + za, z0 + zb, material, color, bottom=False)

            if nm in blank:
                quad(a0, a1, 0, h, 0.0, wm, wall)
                continue
            ss = STYLES[side_styles[nm]] if nm in side_styles else st
            d = ss['depth']
            glass = ss['glass']
            if 'strips' in ss:
                quad(a0, a1, 0, h, 0.0, wm, wall)
                for f0, f1 in ss['strips']:
                    sa, sb = a0 + Ls * f0, a0 + Ls * f1
                    quad(sa, sb, gf + 2, h - 3, -0.03, M['glass'], glass, [(uoff, 0), (uoff + 1, 0), (uoff + 1, nf), (uoff, nf)])
                    for j in range(1, nf):
                        zz = gf + j * fh
                        if gf + 2 < zz < h - 3:
                            box(sa, sb, zz, zz + 0.3, -0.07, 0.0, wm, wall)
                continue
            nb = max(1, int(round(Ls / ss['bay'])))
            bw = Ls / nb
            quad(a0, a1, gf, h, d, M['glass'], glass, [(uoff, 0), (uoff + nb, 0), (uoff + nb, nf), (uoff, nf)])
            if gf:
                if nm in shops:
                    n2 = max(1, nb // 2)
                    quad(a0, a1, 0, gf, d, M['shop'], (1, 1, 1), [(uoff, 3), (uoff + n2, 3), (uoff + n2, 4), (uoff, 4)])
                    for i in range(n2 + 1):
                        p = a0 + i * Ls / n2
                        box(max(a0, p - 0.4), min(a1, p + 0.4), 0, gf, 0, d + 0.05, wm, wall)
                else:
                    quad(a0, a1, 0, gf, 0.0, wm, wall)
            pw = ss['pier'] * bw
            for i in range(nb + 1):
                p = a0 + i * bw
                w = pw if 0 < i < nb else max(pw, 0.7)
                box(max(a0, p - w / 2), min(a1, p + w / 2), gf, h, 0, d + 0.05, wm, wall)
            grp = ss.get('group', 1)
            for j in range(nf + 1):
                zc = gf + j * fh
                sh = ss['span'] * fh
                if grp > 1 and j % grp == 0:
                    sh = ss.get('gspan', 0.4) * fh
                za, zb = max(gf, zc - sh / 2), min(h, zc + sh / 2)
                if j == 0:
                    zb = gf + sh / 2 + 0.35
                if j == nf:
                    za = h - sh / 2 - 0.45
                box(a0, a1, za, zb, d * 0.18, d + 0.05, wm, wall)
        rc = self._jit(st.get('roof', (0.3, 0.3, 0.3)), 0.12)
        hz = z0 + h
        if top:
            mb.box(x0 + d0, x1 - d0, y0 + d0, y1 - d0, hz - 0.5, hz - 0.05, M['roof'], rc, bottom=False)
            t = 0.35
            for bx in ((x0, x1, y0, y0 + t), (x0, x1, y1 - t, y1), (x0, x0 + t, y0, y1), (x1 - t, x1, y0, y1)):
                mb.box(bx[0], bx[1], bx[2], bx[3], hz - 0.05, hz + 0.75, wm, wall, bottom=False)
            self.roof_stuff(mb, x0 + 1.5, x1 - 1.5, y0 + 1.5, y1 - 1.5, hz, rc)
        self.obst.append((x0, x1, y0, y1, z0, hz + 1.0, name))
        self.foot.append((x0, x1, y0, y1, h, 'near'))

    def roof_stuff(self, mb, x0, x1, y0, y1, hz, rc):
        rng, M = self.rng, self.M
        if x1 - x0 < 4 or y1 - y0 < 4:
            return
        w, dpt = (x1 - x0), (y1 - y0)
        pw, pd = w * rng.uniform(0.25, 0.5), dpt * rng.uniform(0.3, 0.55)
        px, py = rng.uniform(x0, x1 - pw), rng.uniform(y0, y1 - pd)
        ph = rng.uniform(2.6, 4.5)
        mb.box(px, px + pw, py, py + pd, hz - 0.05, hz + ph, M['roof'], tuple(v * 0.8 for v in rc), bottom=False)
        if rng.random() < 0.3 and w > 10 and dpt > 10:        # rooftop water tank on legs
            tx, ty = rng.uniform(x0 + 2, x1 - 2), rng.uniform(y0 + 2, y1 - 2)
            for ddx in (-0.9, 0.9):
                for ddy in (-0.9, 0.9):
                    mb.box(tx + ddx - 0.07, tx + ddx + 0.07, ty + ddy - 0.07, ty + ddy + 0.07, hz - 0.05, hz + 2.6, M['roof'], (0.1, 0.1, 0.1), bottom=False)
            mb.cyl((tx, ty, hz + 2.6), (tx, ty, hz + 5.4), 1.5, M['roof'], (0.22, 0.16, 0.11), n=10)
            mb.cyl((tx, ty, hz + 5.4), (tx, ty, hz + 6.3), 1.55, M['roof'], (0.16, 0.12, 0.09), n=10, r1=0.1)
        for _ in range(int(rng.integers(3, 9))):
            a, b = rng.uniform(1.2, 3.2), rng.uniform(1.2, 3.2)
            ux, uy = rng.uniform(x0, x1 - a), rng.uniform(y0, y1 - b)
            mb.box(ux, ux + a, uy, uy + b, hz - 0.05, hz + rng.uniform(0.7, 1.8), M['roof'], self._jit((0.45, 0.46, 0.46), 0.25), bottom=False)

    def far_building(self, x0, x1, y0, y1, h, style, z0=0.0):
        st = STYLES[style]
        mb, M = self.far, self.M
        wall = self._jit(st['wall'], 0.12)
        nb_x, nb_y, nf = (x1 - x0) / st['bay'], (y1 - y0) / st['bay'], h / st['floor']
        u = float(self.rng.integers(0, 50))
        zb, zt = z0 - 3.0, z0 + h
        v = np.array([[x0, y0, zb], [x1, y0, zb], [x1, y1, zb], [x0, y1, zb], [x0, y0, zt], [x1, y0, zt], [x1, y1, zt], [x0, y1, zt]], np.float32)
        q = [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        uv = []
        for n in (nb_x, nb_y, nb_x, nb_y):
            uv.append([(u, 0), (u + n, 0), (u + n, nf), (u, nf)])
        mb.add_quads(v, q, M['far'], wall, uv)
        rc = self._jit(st.get('roof', (0.3, 0.3, 0.3)), 0.2)
        mb.add_quads(v, [[4, 5, 6, 7]], M['roof'], rc)
        if (x1 - x0) > 10 and (y1 - y0) > 10:
            a, b = (x1 - x0) * 0.35, (y1 - y0) * 0.4
            px, py = x0 + (x1 - x0 - a) * self.rng.random(), y0 + (y1 - y0 - b) * self.rng.random()
            mb.box(px, px + a, py, py + b, zt, zt + 3.5, M['roof'], tuple(c * 0.8 for c in rc), bottom=False)
        self.foot.append((x0, x1, y0, y1, h, 'far'))

    def fill(self, x0, x1, y0, y1, hfun, near, lot=(18, 34), styles=None, hcap=None):
        rng = self.rng
        if x1 - x0 < 6 or y1 - y0 < 6:
            return
        depth = y1 - y0
        rows = [(y0, y1)] if depth < 38 else [(y0, y0 + depth * rng.uniform(0.44, 0.56))]
        if len(rows) == 1 and depth >= 38:
            rows.append((rows[0][1], y1))
        for ya, yb in rows:
            x = x0
            while x < x1 - 0.5:
                w = rng.uniform(*lot)
                if x1 - (x + w) < lot[0] * 0.7:
                    w = x1 - x
                cx, cy = x + w / 2, (ya + yb) / 2
                if cx < L.shore_x(cy) + 25:
                    x += w
                    continue
                h = hfun(cx, cy)
                if hcap:
                    h = min(h, hcap)
                stn = (styles or GEN_STYLES)[int(rng.integers(0, len(styles or GEN_STYLES)))]
                z0 = L.hill(cx, cy)
                if near:
                    self.building(x, x + w, ya, yb, h, stn, z0=z0)
                else:
                    self.far_building(x, x + w, ya, yb, h, stn, z0=z0)
                x += w

    # ------------------------------------------------------------------ layout
    def hfun(self, x, y):
        rng = self.rng
        if x < -230 and y > 200:
            h = rng.uniform(16, 44)
        elif x > 240:
            h = rng.uniform(8, 26)
        else:
            h = rng.uniform(14, 38)
        if rng.random() < 0.07 and y > 250 and abs(x) > 60:
            h = rng.uniform(45, 80)
        if y > 800:
            h *= 0.75
        return float(h)

    def blocks(self):
        """generic grid of blocks: yields (bx0,bx1,by0,by1) for all columns/rows except custom ones"""
        cols = [(L.W1_X + 10, L.BL_W, 'W'), (L.BL_E, L.NS_EAST[0] - 10, 'E')]
        for i in range(len(L.NS_WEST) - 1):
            cols.append((L.NS_WEST[i + 1] + 10, L.NS_WEST[i] - 10, 'W'))
        for i in range(len(L.NS_EAST) - 1):
            cols.append((L.NS_EAST[i] + 10, L.NS_EAST[i + 1] - 10, 'E'))
        north = [(L.EW0 + L.EW_PITCH * k + 12, L.EW0 + L.EW_PITCH * (k + 1) - 12) for k in range(0, 34)]
        south = [(-71.0, L.S8_S), (-144.0, -91.0), (-217.0, -164.0), (-290.0, -237.0)]
        for cx0, cx1, side in cols:
            first = (cx1 == L.BL_W) or (cx0 == L.BL_E)
            rows = list(north) + list(south)
            if first and side == 'W':
                rows.remove((-71.0, L.S8_S))          # alley block is custom
            elif side == 'W' and abs(cx1 - (L.W1_X - 10)) < 1e-6:
                rows += [(L.S8_N, 55.0), (75.0, 138.0)]   # S1 continues one block further west
            else:
                rows.append((L.S8_N, 138.0))
            for r in rows:
                yield cx0, cx1, r[0], r[1], side, first

    def is_near(self, x0, x1, y0, y1):
        return x0 > -400 and x1 < 240 and y0 > -240 and y1 < 520

    def build_blocks(self):
        custom_rows = {(162.0, 211.0)}
        for bx0, bx1, by0, by1, side, first in self.blocks():
            near = self.is_near(bx0, bx1, by0, by1)
            if first and (by0, by1) == (L.S8_N, 138.0):
                continue      # east hero block handled separately
            if first and abs(by0 - 162.0) < 1e-6:
                continue      # blocks with L3 / R3
            if first and side == 'W' and abs(by0 - 527.0) < 1.0:
                # tall brown tower seen far on the left of the avenue
                self.far_building(-62, -30, 532, 566, 96.0, 'brick2')
                self.fill(bx0, -64, by0, by1, self.hfun, near)
                continue
            if first and side == 'W' and abs(by0 - 235.0) < 1.0:
                self.building(-62, L.BL_W, 236, 283, 36.0, 'glass2')
                self.fill(bx0, -64, by0, by1, self.hfun, near)
                continue
            if first and side == 'E' and abs(by0 - 308.0) < 1.0:
                self.building(L.BL_E, 52, 309, 356, 23.0, 'concrete')
                self.fill(54, bx1, by0, by1, self.hfun, near)
                continue
            lot = (18, 34) if near else (26, 60)
            hcap = 34 if (near and first and by1 < 300) else None
            if near and side == 'W' and by1 < -80:
                hcap = 19        # keep the view from above the alley towards the avenue open
            self.fill(bx0, bx1, by0, by1, self.hfun, near, lot=lot, hcap=hcap)
            if near:
                self.block_slab(bx0, bx1, by0, by1, side, first)

    def block_slab(self, bx0, bx1, by0, by1, side, first, split=None):
        """sidewalk slab from curb to curb around a block"""
        if first and side == 'W':
            sx0, sx1 = L.W1_X + L.NS_HW, -L.AVE_CURB
        elif first and side == 'E':
            sx0, sx1 = L.AVE_CURB, L.NS_EAST[0] - L.NS_HW
        else:
            sx0, sx1 = bx0 - L.NS_SW, bx1 + L.NS_SW
        sy0 = by0 - (5.0 if by0 > 70 else 4.0)
        sy1 = by1 + (5.0 if by1 > 50 else 4.0)
        if abs(by0 - 75.0) < 1e-6:
            sy0 = 70.0
        if abs(by1 - 55.0) < 1e-6:
            sy1 = 60.0
        parts = [(sx0, sx1)] if split is None else split
        for a, b in parts:
            self.ground.box(a, b, sy0, sy1, 0.0, 0.16, self.M['sidewalk'], bottom=False)

    def hero_blocks(self):
        b = self.building
        # ---- west, north of side street 1 (S1): L1 glass tower, brick L2, low L2b
        b(-55.3, L.BL_W, 78.7, 103.5, 39.5, 'glass', name='L1')
        b(-39.0, L.BL_W, 105.0, 138.0, 26.0, 'brick', name='L2')
        b(-55.3, -40.0, 104.5, 138.0, 13.0, 'stone', name='L2b')
        self.block_slab(0, 0, 75.0, 138.0, 'W', True, split=[(L.W1_X + L.NS_HW, L.SEC_X - L.SEC_HW), (L.SEC_X + L.SEC_HW, -L.AVE_CURB)])
        cap = lambda x, y: float(self.rng.uniform(17, 31))
        self.fill(L.W1_X + 10, L.SEC_X - 5.0, 75.0, 138.0, cap, True, styles=['brick', 'brick2', 'stone', 'stone2', 'concrete'])
        # ---- west, block north of the first full cross street: L3
        b(-41.0, L.BL_W, 162.0, 196.0, 18.0, 'stone2', name='L3')
        b(-41.0, L.BL_W, 197.0, 211.0, 30.0, 'stone', name='L3b')
        self.fill(L.W1_X + 10, -43.0, 162.0, 211.0, self.hfun, True, hcap=30)
        self.block_slab(L.W1_X + 10, L.BL_W, 162.0, 211.0, 'W', True)
        # ---- west, block between the chase street (y=-8) and S1, split by the narrow secondary street
        low = lambda x, y: float(self.rng.uniform(13, 19))
        mid = lambda x, y: float(self.rng.uniform(15, 27))
        self.fill(L.SEC2_X + 5.0, L.BL_W, L.S8_N, 55.0, mid, True, styles=['brick', 'stone', 'brick2', 'stone2'], lot=(14, 20))
        self.fill(L.W1_X + 10, L.SEC2_X - 5.0, L.S8_N, 55.0, mid, True, styles=['brick', 'brick2', 'stone', 'stone2', 'concrete'])
        self.block_slab(0, 0, L.S8_N, 55.0, 'W', True, split=[(L.W1_X + L.NS_HW, L.SEC2_X - L.SEC_HW), (L.SEC2_X + L.SEC_HW, -L.AVE_CURB)])
        # ---- west, alley block south of the chase street
        b(L.ALLEY_X1, -100.0, L.ALLEY_Y0, L.ALLEY_Y1, 20.5, 'brick', blank='W', name='alleyE')
        b(-162.0, L.ALLEY_X0, L.ALLEY_Y0, L.ALLEY_Y1, 21.5, 'brick2', blank='E', name='alleyW')
        self.fill(-100.0, L.BL_W, L.ALLEY_Y0, L.ALLEY_Y1, low, True, styles=['brick', 'stone', 'brick2', 'stone2'], lot=(16, 26))
        self.fill(L.W1_X + 10, -162.0, L.ALLEY_Y0, L.ALLEY_Y1, cap, True, styles=['brick2', 'stone', 'concrete'])
        self.block_slab(0, 0, L.ALLEY_Y0, L.ALLEY_Y1, 'W', True, split=[(L.W1_X + L.NS_HW, L.ALLEY_X0), (L.ALLEY_X1, -L.AVE_CURB)])
        # ---- east hero block: R0, R1 (pink tower with tall bays), R2 (cream, vertical bands), plaza, site
        b(L.BL_E, 86.0, L.S8_N, 36.0, 30.0, 'concrete', name='R0')
        b(41.0, 88.0, 40.0, 80.0, 60.0, 'bays', name='R1', side_styles={'W': 'r1west', 'E': 'r1west'})
        b(37.5, 80.0, 84.0, 136.0, 50.0, 'bands', name='R2', side_styles={'W': 'ribs', 'E': 'ribs'})
        self.fill(90.0, L.NS_EAST[0] - 10, L.S8_N, 138.0, self.hfun, True)
        self.block_slab(L.BL_E, L.NS_EAST[0] - 10, L.S8_N, 138.0, 'E', True)
        self.site(23.6, 36.6, 83.0, 137.5)
        # ---- east, R3 block
        b(L.BL_E + 0.8, 41.0, 167.0, 208.0, 26.0, 'stone', name='R3')
        self.fill(43.0, L.NS_EAST[0] - 10, 162.0, 211.0, self.hfun, True, hcap=32)
        self.block_slab(L.BL_E, L.NS_EAST[0] - 10, 162.0, 211.0, 'E', True)

    def site(self, x0, x1, y0, y1):
        g, M = self.props, self.M
        g.box(x0, x1, y0, y1, 0.16, 0.19, M['dirt'], bottom=False)
        for bx in ((x0, x0 + 0.08, y0, y1), (x0, x1, y0, y0 + 0.08), (x0, x1, y1 - 0.08, y1)):
            g.box(*bx, 0.16, 2.3, M['darkgreen'], bottom=False)
        for (cx, cy, m, rz) in ((27.5, 95, 'cont_w', 0.0), (31.5, 108, 'cont_b', 1.57), (27.0, 124, 'cont_w', 0.1), (32.5, 131, 'cont_w', 1.57)):
            g.cbox((cx, cy, 0.19 + 1.3), (6.0, 2.4, 2.6), M[m], rz=rz)
        g.cbox((29.5, 116, 0.6), (3.0, 2.0, 0.8), M['dirt'])

    # ------------------------------------------------------------------ ground
    def build_ground(self):
        g, M = self.ground, self.M
        cs = 50.0
        xs = np.arange(-1400, 1000 + 1, cs)
        ys = np.arange(-450, 2700 + 1, cs)
        for x in xs[:-1]:
            for y in ys[:-1]:
                if x + cs / 2 < L.shore_x(y + cs / 2) - 30:
                    continue
                p = [(x, y), (x + cs, y), (x + cs, y + cs), (x, y + cs)]
                g.quad(*[(a, b, L.hill(a, b)) for a, b in p], M['asphalt'])
        w = MeshBuilder()
        w.quad((-12000, -3000, -2.5), (3000, -3000, -2.5), (3000, 14000, -2.5), (-12000, 14000, -2.5), M['water'])
        self.water = w

    def markings(self):
        mk, M = self.marks, self.M
        z = 0.012
        ew = [(yc - L.EW_HW, yc + L.EW_HW) for yc in L.EW_NORTH] + [(L.S8_Y - L.S8_HW, L.S8_Y + L.S8_HW)] + [(yc - 6, yc + 6) for yc in L.EW_SOUTH]
        self.ew_roads = ew

        def in_x(y, extra=0.0):
            return any(a - extra <= y <= b + extra for a, b in ew)

        def line(x, y0, y1, w=0.14, m='white'):
            mk.quad((x - w / 2, y0, z), (x + w / 2, y0, z), (x + w / 2, y1, z), (x - w / 2, y1, z), M[m])

        y0a, y1a = -300.0, 620.0
        # solid edges + dashed lane lines, both carriageways
        for sgn in (1, -1):
            segs = []
            y = y0a
            edges = sorted(ew)
            for a, b in edges:
                if a > y1a:
                    break
                if a > y:
                    segs.append((y, a))
                y = max(y, b)
            if y < y1a:
                segs.append((y, y1a))
            for a, b in segs:
                line(sgn * L.MED, a + 4, b - 4, 0.16, 'yellow')
                line(sgn * (L.JAM[-1] + L.LANE_W / 2), a + 4, b - 4, 0.14, 'white')
                for xl in (L.JAM[0] + L.LANE_W / 2, L.JAM[1] + L.LANE_W / 2, L.JAM[2] + L.LANE_W / 2):
                    yy = a + 6
                    while yy + 3 < b - 5:
                        line(sgn * xl, yy, yy + 3.0)
                        yy += 9.0
            # stop lines and crosswalks at the full cross streets
            for a, b in ew:
                if a < y0a or b > y1a:
                    continue
                x0, x1 = (L.MED, L.AVE_CURB) if sgn > 0 else (-L.AVE_CURB, -L.MED)
                ys = a - 5.2 if sgn > 0 else b + 5.2
                mk.quad((x0, ys - 0.2, z), (x1, ys - 0.2, z), (x1, ys + 0.2, z), (x0, ys + 0.2, z), M['white'])
                for yc in (a - 3.6, a - 0.9, b + 0.9, b + 3.6):
                    mk.quad((-L.AVE_CURB, yc - 0.1, z), (L.AVE_CURB, yc - 0.1, z), (L.AVE_CURB, yc + 0.1, z), (-L.AVE_CURB, yc + 0.1, z), M['white'])
        # T junction with S1: crosswalk across the avenue on its north side, stop line for oncoming lanes
        for yc in (72.6, 75.6):
            mk.quad((-L.AVE_CURB, yc - 0.1, z), (L.AVE_CURB, yc - 0.1, z), (L.AVE_CURB, yc + 0.1, z), (-L.AVE_CURB, yc + 0.1, z), M['white'])
        for xc in (-18.0, -20.6):
            mk.quad((xc - 0.1, 60, z), (xc + 0.1, 60, z), (xc + 0.1, 70, z), (xc - 0.1, 70, z), M['white'])
        # S1 centre line (double yellow), parking edge lines
        for yc in (L.S1_Y, L.S8_Y):
            x = -24.0
            while x > L.W1_X + 8:
                mk.quad((x - 3, yc - 0.07, z), (x, yc - 0.07, z), (x, yc + 0.07, z), (x - 3, yc + 0.07, z), M['yellow'])
                x -= 7.0
        # cross streets centre lines (near)
        for yc in L.EW_NORTH[:5] + [L.S8_Y]:
            for (xa, xb) in ((L.AVE_CURB + 6, 200.0), (L.W1_X + 10, -L.AVE_CURB - 6) if yc != L.S8_Y else (-380.0, L.W1_X - 8)):
                x = xa
                while x + 3 < xb:
                    mk.quad((x, yc - 0.07, z), (x + 3, yc - 0.07, z), (x + 3, yc + 0.07, z), (x, yc + 0.07, z), M['yellow'])
                    x += 9.0
        # W1 street centre line
        y = -230.0
        while y < 500:
            if not in_x(y, 6) and not (58 < y < 72):
                mk.quad((L.W1_X - 0.07, y, z), (L.W1_X + 0.07, y, z), (L.W1_X + 0.07, y + 3, z), (L.W1_X - 0.07, y + 3, z), M['yellow'])
            y += 9.0

    # ------------------------------------------------------------------ monorail
    def monorail(self):
        r, M = self.rail, self.M
        ps = L.pillars(-320.0, 1500.0)
        for i, p in enumerate(ps):
            hz = L.hill(0, p)
            r.box(-0.5, 0.5, p - 0.7, p + 0.7, hz - 1.0, hz + 7.0, M['concrete'], bottom=False)
            r.box(-7.5, 0.7, p - 0.65, p + 0.65, hz + 7.0, hz + 7.8, M['concrete'])
            if -320 < p < 640:
                self.ground.box(-1.25, 1.25, p - 10.0, p + 1.3, 0.0, 0.18, M['concrete'], bottom=False)
                self.ground.box(-0.75, 0.75, p - 9.2, p - 1.6, 0.18, 0.30, M['soil'], bottom=False)
                self.obst.append((-0.5, 0.5, p - 0.7, p + 0.7, 0, 7.0, 'pillar'))
                self.obst.append((-7.5, 0.7, p - 0.65, p + 0.65, 7.0, 7.8, 'arm'))
            if i + 1 < len(ps):
                q = ps[i + 1]
                hz2 = L.hill(0, q)
                for bx in L.BEAMS_X:
                    v = [(bx - 0.45, p, hz + 7.8), (bx - 0.45, q, hz2 + 7.8), (bx + 0.45, q, hz2 + 7.8), (bx + 0.45, p, hz + 7.8),
                         (bx - 0.45, p, hz + 9.3), (bx - 0.45, q, hz2 + 9.3), (bx + 0.45, q, hz2 + 9.3), (bx + 0.45, p, hz + 9.3)]
                    r.add_quads(v, MeshBuilder.BOXQ, M['concrete'])
        for bx in L.BEAMS_X:
            self.obst.append((bx - 0.45, bx + 0.45, -320, 640, 7.8, 9.3, 'beam'))

    # ------------------------------------------------------------------ street furniture
    def tree(self, x, y, s=1.0):
        t, M, rng = self.trees, self.M, self.rng
        h = 3.0 * s
        t.cyl((x, y, 0.16), (x, y, h + 1.0), 0.16 * s, M['trunk'], n=6, r1=0.10 * s, caps=False)
        zmax = 0
        for k in range(5):
            r = rng.uniform(1.4, 2.3) * s
            c = (x + rng.uniform(-1.4, 1.4) * s, y + rng.uniform(-1.4, 1.4) * s, h + 1.0 + k * 0.75 * s + rng.uniform(0, 0.5))
            t.sphere(c, r, M['leaf'], seg=8, rings=5, scale=(1, 1, 0.85))
            zmax = max(zmax, c[2] + r)
        self.obst.append((x - 3.6 * s, x + 3.6 * s, y - 3.6 * s, y + 3.6 * s, 2.4, zmax, 'tree'))

    def lamp(self, x, y, toward, hgt=9.0):
        p, M = self.props, self.M
        p.cyl((x, y, 0.16), (x, y, hgt), 0.09, M['steel'], n=6, r1=0.06, caps=False)
        ex = (x + toward[0] * 2.4, y + toward[1] * 2.4, hgt + 0.25)
        p.cyl((x, y, hgt), ex, 0.05, M['steel'], n=5, caps=False)
        p.cbox((ex[0], ex[1], ex[2] - 0.08), (0.7, 0.35, 0.14), M['lamp'], rz=math.atan2(toward[1], toward[0]))
        self.obst.append((min(x, ex[0]) - 0.2, max(x, ex[0]) + 0.2, min(y, ex[1]) - 0.2, max(y, ex[1]) + 0.2, 0, hgt + 0.5, 'lamp'))

    def signal(self, x, y, facing, arm=None, red=True):
        """traffic signal on a pole at (x,y); optional mast arm (dx,dy) carrying two more heads"""
        p, M = self.props, self.M
        p.cyl((x, y, 0.16), (x, y, 6.6 if arm else 3.6), 0.10, M['steel'], n=6, caps=False)

        def head(hx, hy, hz):
            p.cbox((hx, hy, hz), (0.36, 0.36, 1.0), M['metal'])
            fx, fy = facing
            lit = M['sig_red'] if red else M['sig_green']
            zz = hz + 0.30 if red else hz - 0.30
            p.cbox((hx + fx * 0.19, hy + fy * 0.19, zz), (0.24 if fy else 0.04, 0.04 if fy else 0.24, 0.24), lit)

        head(x + facing[0] * 0.3, y + facing[1] * 0.3, 3.2)
        if arm:
            ex, ey = x + arm[0], y + arm[1]
            p.cyl((x, y, 6.5), (ex, ey, 6.9), 0.07, M['steel'], n=6, caps=False)
            for f in (0.55, 1.0):
                head(x + arm[0] * f, y + arm[1] * f, 6.4 + 0.4 * f - 0.65)
            self.obst.append((min(x, ex) - 0.3, max(x, ex) + 0.3, min(y, ey) - 0.3, max(y, ey) + 0.3, 5.2, 7.3, 'mastarm'))
        self.obst.append((x - 0.3, x + 0.3, y - 0.3, y + 0.3, 0, 6.6 if arm else 4.0, 'signalpole'))

    def furniture(self):
        rng = self.rng
        ew = [(yc - L.EW_HW - 6, yc + L.EW_HW + 6) for yc in L.EW_NORTH] + [(L.S8_Y - 9, L.S8_Y + 9), (52, 80)] + [(yc - 11, yc + 11) for yc in L.EW_SOUTH]
        clear = lambda y: not any(a <= y <= b for a, b in ew)
        # trees along the avenue
        y = -200.0
        while y < 520:
            if clear(y):
                if not (36 < y < 84):
                    self.tree(19.8, y + rng.uniform(-1, 1), rng.uniform(1.2, 1.6))
                if y < 40 or y > 84:
                    self.tree(-21.8, y + rng.uniform(-1, 1) + 4, rng.uniform(1.0, 1.35))
            y += 10.5
        # lamps along the avenue
        y = -190.0
        while y < 600:
            if clear(y):
                self.lamp(18.0, y, (-1, 0))
                self.lamp(-18.0, y + 18, (1, 0)) if clear(y + 18) else None
            y += 36.5
        # chase street (y=-8) and S1: trees + lamps on the sidewalks, kept away from the avenue corner,
        # the alley mouth and the secondary street
        for (yn, ys) in ((L.S8_Y + L.S8_HW + 2.4, L.S8_Y - L.S8_HW - 2.4), (72.6, 57.4)):
            x = -46.0
            while x > L.W1_X + 14:
                if not (L.SEC_X - 9 < x < L.SEC_X + 9) and not (L.SEC2_X - 9 < x < L.SEC2_X + 9) and not (L.ALLEY_X0 - 12 < x < L.ALLEY_X1 + 12):
                    self.tree(x, yn, rng.uniform(0.7, 0.9))
                if not (L.ALLEY_X0 - 11 < x - 6 < L.ALLEY_X1 + 11) or yn > 50:
                    self.tree(x - 6, ys, rng.uniform(0.7, 0.9))
                x -= 15.0
            x = -52.0
            while x > L.W1_X + 14:
                if not (L.SEC_X - 6 < x < L.SEC_X + 6) and not (L.SEC2_X - 6 < x < L.SEC2_X + 6) and not (L.ALLEY_X0 - 10 < x < L.ALLEY_X1 + 10):
                    self.lamp(x, yn - 1.4, (0, -1), hgt=7.5)
                x -= 38.0
        # signals at full intersections (red for the jam), mast arms kept on the right-hand side
        for yc in L.EW_NORTH[:6] + [L.S8_Y]:
            hw = L.EW_HW if yc > 0 else L.S8_HW
            self.signal(17.9, yc + hw + 1.2, (0, -1), arm=(-7.0, 0), red=True)
            self.signal(-17.9, yc - hw - 1.2, (0, 1), arm=(7.0, 0) if yc > 0 else None, red=False)
            self.signal(17.9, yc - hw - 1.2, (-1, 0), red=False)
            self.signal(-17.9, yc + hw + 1.2, (1, 0), red=False)
        self.signal(-17.9, 58.6, (0, 1), red=False)
        self.signal(-18.2, 71.4, (-1, 0), red=True)
        # planters on the plaza in front of R1
        for py in (44, 52, 60, 68, 76):
            self.props.box(26.0, 28.5, py - 1.2, py + 1.2, 0.16, 0.75, self.M['concrete'], bottom=False)
            self.props.box(26.2, 28.3, py - 1.0, py + 1.0, 0.75, 0.95, self.M['leaf'], bottom=False)

    # ------------------------------------------------------------------ alley
    def fire_escape(self, wall_x, side, yc, floors=5, z0=4.2, fh=3.3, length=3.6, depth=0.95):
        """side=+1: platform extends towards +x from wall_x; -1 towards -x"""
        a, M = self.alley, self.M
        x_in, x_out = wall_x, wall_x + side * depth
        xa, xb = min(x_in, x_out), max(x_in, x_out)
        y0, y1 = yc - length / 2, yc + length / 2
        for k in range(floors):
            z = z0 + k * fh
            a.box(xa, xb, y0, y1, z - 0.05, z, M['metal'])
            # railing
            a.box(x_out - 0.02, x_out + 0.02, y0, y1, z + 0.95, z + 1.0, M['metal'])
            a.box(x_out - 0.02, x_out + 0.02, y0, y1, z + 0.5, z + 0.53, M['metal'])
            for yy in np.linspace(y0, y1, 9):
                a.box(x_out - 0.015, x_out + 0.015, yy - 0.015, yy + 0.015, z, z + 1.0, M['metal'])
            for yy in (y0, y1):
                a.box(xa, xb, yy - 0.02, yy + 0.02, z + 0.95, z + 1.0, M['metal'])
            # stair to the next platform
            if k + 1 < floors:
                run = length - 1.0
                ang = math.atan2(fh, run)
                ln = math.hypot(fh, run)
                xm = x_in + side * depth * 0.5
                dirn = 1 if k % 2 == 0 else -1
                Mx = Mrt(xm, yc, z + fh / 2, rx=dirn * ang)
                a.cbox((0, 0, 0), (0.55, ln, 0.06), M['metal'], M=Mx)
        zb = z0 - 0.05
        a.box(x_out - side * 0.3 - 0.2, x_out - side * 0.3 + 0.2, y0 + 0.2, y0 + 0.25, 2.7, zb, M['metal'])
        self.obst.append((xa - 0.05, xb + 0.05, y0, y1, 2.6, z0 + (floors - 1) * fh + 1.1, 'fire_escape'))

    def build_alley(self):
        """alley mouth is at its north end (y = ALLEY_Y1 = -17) on the chase street; yy() maps 'metres into the alley' to world y"""
        a, M = self.alley, self.M
        x0, x1 = L.ALLEY_X0, L.ALLEY_X1
        yy = lambda d: L.ALLEY_Y1 - d
        a.quad((x0, L.ALLEY_Y0 - 4, 0.005), (x1, L.ALLEY_Y0 - 4, 0.005), (x1, L.ALLEY_Y1 + 4, 0.005), (x0, L.ALLEY_Y1 + 4, 0.005), M['asphalt'])
        a.box(-130.5, -129.5, yy(25.4), yy(24.6), 0.006, 0.02, M['metal'])                      # drain
        a.box(-130.9, -129.3, yy(43), yy(40.5), 0.006, 0.012, mat('patch', (0.03, 0.03, 0.03), rough=0.9))
        # fire escapes: east wall near the mouth (the camera rises beside it), further ones, bridge across
        self.fire_escape(x1, -1, yy(5.5), depth=0.8)
        self.fire_escape(x1, -1, yy(49.5), floors=4)
        self.fire_escape(x0, +1, yy(24.0))
        yb0, yb1 = yy(45.9), yy(45.0)
        a.box(x0, x1, yb0, yb1, 10.75, 10.8, M['metal'])
        for yv in (yb0, yb1):
            a.box(x0, x1, yv - 0.02, yv + 0.02, 11.75, 11.8, M['metal'])
            for xx in np.linspace(x0, x1, 8):
                a.box(xx - 0.015, xx + 0.015, yv - 0.015, yv + 0.015, 10.8, 11.8, M['metal'])
        self.obst.append((x0, x1, yb0 - 0.1, yb1 + 0.1, 10.7, 11.9, 'bridge'))
        # the single warm wall lamp
        ly = yy(8.0)
        a.box(x0, x0 + 0.25, ly - 0.15, ly + 0.15, 3.1, 3.16, M['metal'])
        a.cbox((x0 + 0.25, ly, 2.95), (0.22, 0.22, 0.36), M['lamp'])
        self.lights.append(('point', (x0 + 0.45, ly, 2.9), (1.0, 0.62, 0.3), 260.0))
        # dumpster, bins, cardboard (all beyond the spot where the Mustang stops, except the dumpster on the east wall)
        a.box(x1 - 1.0, x1 - 0.05, yy(21.4), yy(19.0), 0.0, 1.25, M['teal'])
        a.box(x1 - 1.05, x1, yy(21.45), yy(18.95), 1.25, 1.35, M['metal'])
        self.obst.append((x1 - 1.1, x1, yy(21.5), yy(18.9), 0, 1.4, 'dumpster'))
        a.box(x1 - 0.8, x1 - 0.1, yy(49.9), yy(49.0), 0.0, 1.1, M['darkgreen'])
        a.box(x1 - 0.8, x1 - 0.1, yy(51.3), yy(50.4), 0.0, 1.1, M['darkgreen'])
        for (cx, d, sz, rz) in ((x0 + 0.5, 44.0, 0.8, 0.2), (x0 + 0.45, 43.1, 0.6, -0.3), (x0 + 0.55, 44.8, 0.7, 0.5), (x0 + 0.5, 43.8, 0.5, 0.1)):
            a.cbox((cx, yy(d), sz / 2 if sz > 0.55 else 0.8 + sz / 2), (sz, sz * 1.1, sz), M['cardboard'], rz=rz)
        dk = mat('door_dark', (0.03, 0.025, 0.02), rough=0.6)
        for (wx, sgn, d) in ((x0, 1, 33.0), (x0, 1, 16.5), (x1, -1, 29.0), (x1, -1, 11.0), (x0, 1, 49.0)):
            a.box(min(wx, wx + sgn * 0.06), max(wx, wx + sgn * 0.06), yy(d) - 0.55, yy(d) + 0.55, 0.0, 2.2, dk)
        for (wx, sgn) in ((x0, 1), (x1, -1)):
            for d in np.arange(3.0, 52.0, 6.2):
                for zz in (6.0, 9.4, 12.8, 16.2):
                    if self.rng.random() < 0.55:
                        a.box(min(wx, wx + sgn * 0.05), max(wx, wx + sgn * 0.05), yy(d) - 0.5, yy(d) + 0.5, zz, zz + 1.6, self.M['metal'])

    # ------------------------------------------------------------------ assemble
    def build(self, coll):
        self.build_ground()
        self.hero_blocks()
        self.build_blocks()
        self.markings()
        self.monorail()
        self.furniture()
        self.build_alley()
        objs = {}
        for nm, mb in (('City_near', self.near), ('City_far', self.far), ('Ground', self.ground), ('Markings', self.marks),
                       ('Props', self.props), ('Trees', self.trees), ('Monorail', self.rail), ('Alley', self.alley), ('Water', self.water)):
            objs[nm] = mb.build(nm, coll)
        return objs


def build_world(scene):
    """procedural golden-hour sky + sun"""
    w = bpy.data.worlds.new('Sky')
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.03
    mr.inputs['From Max'].default_value = 0.6
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    e = ramp.color_ramp.elements
    e[0].position = 0.0
    e[0].color = (1.0, 0.66, 0.42, 1)
    e[1].position = 1.0
    e[1].color = (0.30, 0.40, 0.60, 1)
    mid = e.new(0.28)
    mid.color = (0.80, 0.70, 0.66, 1)
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    sv = (-math.sin(L.SUN_AZ) * math.cos(L.SUN_EL), math.cos(L.SUN_AZ) * math.cos(L.SUN_EL), math.sin(L.SUN_EL))
    dot = nt.nodes.new('ShaderNodeVectorMath')
    dot.operation = 'DOT_PRODUCT'
    dot.inputs[1].default_value = sv
    nrm = nt.nodes.new('ShaderNodeVectorMath')
    nrm.operation = 'NORMALIZE'
    nt.links.new(tc.outputs['Generated'], nrm.inputs[0])
    nt.links.new(nrm.outputs['Vector'], dot.inputs[0])
    g = nt.nodes.new('ShaderNodeMapRange')
    g.inputs['From Min'].default_value = 0.55
    g.inputs['From Max'].default_value = 1.0
    nt.links.new(dot.outputs['Value'], g.inputs['Value'])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 4.0
    nt.links.new(g.outputs['Result'], pw.inputs[0])
    glow = nt.nodes.new('ShaderNodeMixRGB')
    glow.blend_type = 'ADD'
    glow.inputs['Color2'].default_value = (9.0, 5.5, 2.6, 1)
    nt.links.new(pw.outputs[0], glow.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], glow.inputs['Color1'])
    nt.links.new(glow.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.62
    sun = bpy.data.lights.new('Sun', 'SUN')
    sun.energy = 7.5
    sun.color = (1.0, 0.50, 0.24)
    sun.angle = math.radians(1.6)
    so = bpy.data.objects.new('Sun', sun)
    scene.collection.objects.link(so)
    from mathutils import Vector
    so.rotation_euler = Vector(sv).to_track_quat('Z', 'Y').to_euler()
    return so
