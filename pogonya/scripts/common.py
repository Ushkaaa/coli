"""Shared helpers: fast mesh builder, materials, animation baking."""
import math
import bpy
import numpy as np

FPS = 24
NFRAMES = 720

_mats = {}


def new_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


# ----------------------------------------------------------------------------
# materials
# ----------------------------------------------------------------------------
def _principled(m):
    m.use_nodes = True
    nt = m.node_tree
    return nt, nt.nodes['Principled BSDF'], nt.nodes['Material Output']


def mat(name, color=(0.5, 0.5, 0.5), rough=0.6, metal=0.0, emit=None, strength=1.0, alpha=1.0,
        vcol=False, coat=0.0, spec=0.5):
    """Cached principled material. vcol=True multiplies base colour by the 'Col' attribute."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    nt, b, out = _principled(m)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Specular IOR Level'].default_value = spec
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.03
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    if alpha < 1.0:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
        m.use_transparency_overlap = False
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor')
        a.layer_name = 'Col'
        nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    m.diffuse_color = (*color, alpha)
    _mats[name] = m
    return m


def get_mat(name):
    return _mats[name]


def register_mat(m):
    _mats[m.name] = m
    return m


# ----------------------------------------------------------------------------
# mesh builder
# ----------------------------------------------------------------------------
class MeshBuilder:
    """Accumulates quads/tris with per-face material index, colour and per-corner UV."""

    def __init__(self):
        self.v = []      # list of (n,3) arrays
        self.nv = 0
        self.f = []      # list of (m,4) int arrays (quads; tri = repeated last idx -> handled separately)
        self.tri = []
        self.fm = []     # material index per quad
        self.fc = []     # colour per quad (m,3)
        self.fuv = []    # uv per quad corner (m,4,2)
        self.tm = []
        self.tc = []
        self.mats = []

    def mi(self, material):
        if material not in self.mats:
            self.mats.append(material)
        return self.mats.index(material)

    def add_quads(self, verts, quads, material, color=(1, 1, 1), uv=None):
        verts = np.asarray(verts, np.float32).reshape(-1, 3)
        quads = np.asarray(quads, np.int32).reshape(-1, 4)
        self.v.append(verts)
        self.f.append(quads + self.nv)
        self.nv += len(verts)
        n = len(quads)
        self.fm.append(np.full(n, self.mi(material), np.int32))
        self.fc.append(np.tile(np.asarray(color, np.float32)[:3], (n, 1)))
        self.fuv.append(np.zeros((n, 4, 2), np.float32) if uv is None else np.asarray(uv, np.float32).reshape(n, 4, 2))

    def add_tris(self, verts, tris, material, color=(1, 1, 1)):
        verts = np.asarray(verts, np.float32).reshape(-1, 3)
        tris = np.asarray(tris, np.int32).reshape(-1, 3)
        self.v.append(verts)
        self.tri.append(tris + self.nv)
        self.nv += len(verts)
        n = len(tris)
        self.tm.append(np.full(n, self.mi(material), np.int32))
        self.tc.append(np.tile(np.asarray(color, np.float32)[:3], (n, 1)))

    # axis aligned box, optional rotation about Z around its centre and translation
    BOXQ = np.array([[0, 1, 2, 3], [7, 6, 5, 4], [0, 4, 5, 1], [1, 5, 6, 2], [2, 6, 7, 3], [3, 7, 4, 0]], np.int32)

    def box(self, x0, x1, y0, y1, z0, z1, material, color=(1, 1, 1), bottom=True, M=None):
        v = np.array([[x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [x1, y0, z0],
                      [x0, y0, z1], [x0, y1, z1], [x1, y1, z1], [x1, y0, z1]], np.float32)
        if M is not None:
            v = v @ np.asarray(M, np.float32)[:3, :3].T + np.asarray(M, np.float32)[:3, 3]
        q = self.BOXQ if bottom else self.BOXQ[1:]
        self.add_quads(v, q, material, color)

    def cbox(self, c, s, material, color=(1, 1, 1), rz=0.0, M=None):
        """box by centre c and full size s, rotated rz about its own centre"""
        hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        v = np.array([[-hx, -hy, -hz], [-hx, hy, -hz], [hx, hy, -hz], [hx, -hy, -hz],
                      [-hx, -hy, hz], [-hx, hy, hz], [hx, hy, hz], [hx, -hy, hz]], np.float32)
        if rz:
            cs, sn = math.cos(rz), math.sin(rz)
            v = v @ np.array([[cs, sn, 0], [-sn, cs, 0], [0, 0, 1]], np.float32)
        v = v + np.asarray(c, np.float32)
        if M is not None:
            v = v @ np.asarray(M, np.float32)[:3, :3].T + np.asarray(M, np.float32)[:3, 3]
        self.add_quads(v, self.BOXQ, material, color)

    def quad(self, p0, p1, p2, p3, material, color=(1, 1, 1), uv=None):
        self.add_quads([p0, p1, p2, p3], [[0, 1, 2, 3]], material, color, uv)

    def cyl(self, c0, c1, r, material, color=(1, 1, 1), n=10, r1=None, caps=True):
        """cylinder/cone between points c0 and c1"""
        c0 = np.asarray(c0, np.float32)
        c1 = np.asarray(c1, np.float32)
        r1 = r if r1 is None else r1
        ax = c1 - c0
        L = np.linalg.norm(ax)
        ax = ax / L
        a = np.array([0, 0, 1], np.float32) if abs(ax[2]) < 0.9 else np.array([1, 0, 0], np.float32)
        u = np.cross(ax, a)
        u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        ang = np.linspace(0, 2 * math.pi, n, endpoint=False)
        ring = np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * w
        v = np.vstack([c0 + ring * r, c1 + ring * r1])
        q = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
        self.add_quads(v, q, material, color)
        if caps:
            vc = np.vstack([c0 + ring * r, c1 + ring * r1, c0, c1])
            t = [[2 * n, (i + 1) % n, i] for i in range(n)] + [[2 * n + 1, n + i, n + (i + 1) % n] for i in range(n)]
            self.add_tris(vc, t, material, color)

    def sphere(self, c, r, material, color=(1, 1, 1), seg=10, rings=6, scale=(1, 1, 1)):
        c = np.asarray(c, np.float32)
        verts = []
        for i in range(rings + 1):
            th = math.pi * i / rings
            for j in range(seg):
                ph = 2 * math.pi * j / seg
                verts.append([math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)])
        v = np.array(verts, np.float32) * r * np.asarray(scale, np.float32) + c
        q = []
        for i in range(rings):
            for j in range(seg):
                a = i * seg + j
                b = i * seg + (j + 1) % seg
                q.append([a, a + seg, b + seg, b])
        self.add_quads(v, q, material, color)

    def empty(self):
        return self.nv == 0

    def build(self, name, coll=None, smooth=False):
        me = bpy.data.meshes.new(name)
        V = np.vstack(self.v) if self.v else np.zeros((0, 3), np.float32)
        Q = np.vstack(self.f) if self.f else np.zeros((0, 4), np.int32)
        T = np.vstack(self.tri) if self.tri else np.zeros((0, 3), np.int32)
        nq, nt = len(Q), len(T)
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.ravel())
        me.loops.add(nq * 4 + nt * 3)
        me.loops.foreach_set('vertex_index', np.concatenate([Q.ravel(), T.ravel()]))
        me.polygons.add(nq + nt)
        starts = np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32)
        me.polygons.foreach_set('loop_start', starts)
        mi = np.concatenate(self.fm + self.tm) if (self.fm or self.tm) else np.zeros(0, np.int32)
        me.polygons.foreach_set('material_index', mi)
        for m in self.mats:
            me.materials.append(m)
        me.update(calc_edges=True)
        me.validate(verbose=False)
        # colour attribute (per corner) and uv
        fc = np.vstack(self.fc) if self.fc else np.zeros((0, 3), np.float32)
        tc = np.vstack(self.tc) if self.tc else np.zeros((0, 3), np.float32)
        lc = np.concatenate([np.repeat(fc, 4, axis=0), np.repeat(tc, 3, axis=0)])
        if len(lc) == len(me.loops):
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
            ca.data.foreach_set('color', np.hstack([lc, np.ones((len(lc), 1), np.float32)]).ravel())
            uv = np.vstack(self.fuv).reshape(-1, 2) if self.fuv else np.zeros((0, 2), np.float32)
            uv = np.concatenate([uv, np.zeros((nt * 3, 2), np.float32)])
            ul = me.uv_layers.new(name='UVMap')
            ul.data.foreach_set('uv', uv.ravel())
        if smooth:
            me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        ob = bpy.data.objects.new(name, me)
        link(ob, coll)
        return ob


def Mrt(tx=0, ty=0, tz=0, rz=0.0, rx=0.0, ry=0.0):
    """4x4 from translation and rotations (Z then Y then X)."""
    cz, sz = math.cos(rz), math.sin(rz)
    cy, sy = math.cos(ry), math.sin(ry)
    cx, sx = math.cos(rx), math.sin(rx)
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    M = np.eye(4)
    M[:3, :3] = Rz @ Ry @ Rx
    M[:3, 3] = (tx, ty, tz)
    return M


# ----------------------------------------------------------------------------
# animation helpers
# ----------------------------------------------------------------------------
def _fcurve(idblock, data_path, index):
    ad = idblock.animation_data or idblock.animation_data_create()
    if ad.action is None:
        ad.action = bpy.data.actions.new(idblock.name + '_act')
    act = ad.action
    fc = act.fcurves.find(data_path, index=index)
    if fc is None:
        fc = act.fcurves.new(data_path, index=index)
    try:
        if ad.action_slot is None and len(act.slots):
            ad.action_slot = act.slots[0]
    except AttributeError:
        pass
    return fc


def bake(idblock, data_path, values, frames=None, index=None, interp='LINEAR'):
    """values: (n,) or (n,k) array; one key per frame (frames default 0..n-1)."""
    values = np.asarray(values, np.float32)
    if values.ndim == 1:
        values = values[:, None]
        idxs = [0 if index is None else index]
    else:
        idxs = list(range(values.shape[1]))
    n = len(values)
    frames = np.arange(n, dtype=np.float32) if frames is None else np.asarray(frames, np.float32)
    code = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]
    for k, idx in enumerate(idxs):
        fc = _fcurve(idblock, data_path, idx)
        fc.keyframe_points.clear()
        fc.keyframe_points.add(n)
        co = np.empty(n * 2, np.float32)
        co[0::2] = frames
        co[1::2] = values[:, k]
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', np.full(n, code, np.int32))
        fc.update()
    return idblock


def keys(idblock, data_path, pairs, index=0, interp='BEZIER', cyclic=False):
    """sparse keyframes: pairs = [(frame, value), ...]"""
    fc = _fcurve(idblock, data_path, index)
    for f, v in pairs:
        kp = fc.keyframe_points.insert(f, v)
        kp.interpolation = interp
    if cyclic:
        fc.modifiers.new('CYCLES')
    fc.update()
    return fc


def sine_mod(idblock, data_path, index, amp, freq_hz, phase=0.0, offset=0.0):
    """pure F-modifier sine motion (no keys)"""
    fc = _fcurve(idblock, data_path, index)
    m = fc.modifiers.new('FNGENERATOR')
    m.function_type = 'SIN'
    m.amplitude = amp
    m.phase_multiplier = 2 * math.pi * freq_hz / FPS
    m.phase_offset = phase
    m.value_offset = offset
    m.use_additive = False
    return fc


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, float) - e0) / (e1 - e0), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def gauss_smooth(a, sigma):
    """temporal gaussian smoothing along axis 0 with edge padding"""
    a = np.asarray(a, float)
    if sigma <= 0:
        return a
    r = int(math.ceil(sigma * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    one = a.ndim == 1
    if one:
        a = a[:, None]
    pad = np.vstack([np.repeat(a[:1], r, 0), a, np.repeat(a[-1:], r, 0)])
    out = np.stack([np.convolve(pad[:, i], k, mode='valid') for i in range(a.shape[1])], 1)
    return out[:, 0] if one else out
