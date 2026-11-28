"""Render frames of pogonya.blend.
usage: python render.py <blend> <main|clay> <out_dir> <frames> [scale%] [samples] [fmt]
frames: "0,96,192" or "0-119" or "0-719:2" """
import sys, os, time
import bpy

blend, mode, out, spec = sys.argv[1:5]
scale = int(sys.argv[5]) if len(sys.argv) > 5 else 100
samples = int(sys.argv[6]) if len(sys.argv) > 6 else 24
fmt = sys.argv[7] if len(sys.argv) > 7 else 'PNG'
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
os.makedirs(out, exist_ok=True)
frames = []
for part in spec.split(','):
    if '-' in part:
        rng, _, step = part.partition(':')
        a, b = rng.split('-')
        frames += list(range(int(a), int(b) + 1, int(step or 1)))
    else:
        frames.append(int(part))
sc.render.resolution_percentage = scale
sc.render.image_settings.file_format = fmt
if fmt == 'JPEG':
    sc.render.image_settings.quality = 90
sc.render.use_file_extension = True
if mode == 'blockout':
    # colour-coded blockout: flat solid colours, no lighting or textures. Cars get distinct paint colours and red
    # tail lights, heroes keep their own colours (black Mustang, black-and-white police, pink jacket).
    import zlib
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.show_shadows = False
    sh.show_object_outline = False
    sc.display.render_aa = 'FXAA'
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.world.use_nodes = False
    sc.world.color = (0.80, 0.82, 0.85)
    fixed = {'glass_clear': (0.75, 0.8, 0.85, 0.10), 'tyre_smoke': (0.85, 0.85, 0.85, 0.25), 'asphalt': (0.045, 0.045, 0.05, 1),
             'wall': (0.55, 0.53, 0.50, 1), 'roof': (0.42, 0.42, 0.42, 1), 'far_facade': (0.52, 0.50, 0.46, 1),
             'win_glass': (0.10, 0.13, 0.15, 1), 'shopfront': (0.30, 0.26, 0.2, 1), 'brick': (0.32, 0.14, 0.10, 1),
             'glass_dark': (0.03, 0.035, 0.04, 1), 'glass_tint': (0.02, 0.02, 0.025, 1), 'tire': (0.02, 0.02, 0.02, 1),
             'water': (0.75, 0.68, 0.55, 1)}
    for m in bpy.data.materials:
        if m.name in fixed:
            m.diffuse_color = fixed[m.name]
    palette = [(0.62, 0.62, 0.64), (0.88, 0.88, 0.86), (0.03, 0.03, 0.035), (0.20, 0.21, 0.22), (0.05, 0.10, 0.32),
               (0.42, 0.04, 0.04), (0.60, 0.52, 0.40), (0.05, 0.20, 0.12), (0.45, 0.46, 0.48), (0.10, 0.10, 0.11)]
    paints = []
    for i, c in enumerate(palette):
        pm = bpy.data.materials.new(f'blockout_paint_{i}')
        pm.diffuse_color = (*c, 1)
        paints.append(pm)
    cache = {}
    for o in bpy.data.objects:
        me = o.data if o.type == 'MESH' else None
        if me is None or 'paint_traffic' not in [m.name for m in me.materials if m]:
            continue
        k = zlib.crc32(f'{o.name}{o.location.x:.2f}{o.location.y:.2f}'.encode()) % len(paints)
        key = (me.name, k)
        if key not in cache:
            me2 = me.copy()
            for j, mm in enumerate(me2.materials):
                if mm and mm.name == 'paint_traffic':
                    me2.materials[j] = paints[k]
            cache[key] = me2
        o.data = cache[key]
    for o in bpy.data.objects:
        if o.name == 'Water':
            o.hide_render = True
elif mode == 'clay':
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    for m in bpy.data.materials:
        if m.name == 'glass_clear':
            m.diffuse_color = (0.75, 0.8, 0.85, 0.10)
        elif m.name == 'tyre_smoke':
            m.diffuse_color = (0.8, 0.8, 0.8, 0.22)
        else:
            m.diffuse_color = (0.62, 0.62, 0.62, 1.0)
    # the main characters keep distinctive colours on the grey model so that they can be told apart at a glance
    hero = {'car_black_gloss': (0.02, 0.02, 0.025), 'car_white': (0.92, 0.92, 0.9), 'chrome': (0.78, 0.78, 0.8), 'plastic_black': (0.03, 0.03, 0.03),
            'glass_tint': (0.02, 0.02, 0.03), 'rim_black': (0.03, 0.03, 0.03), 'tire': (0.06, 0.06, 0.06), 'interior': (0.16, 0.15, 0.14),
            'mustang_head': (1.0, 0.95, 0.7), 'mustang_tail': (0.9, 0.04, 0.03), 'paint_dark_suv': (0.10, 0.07, 0.20),
            'paint_light_sedan': (0.95, 0.85, 0.35), 'cloth_skin': (0.78, 0.55, 0.42), 'cloth_eye': (0.02, 0.02, 0.02), 'cloth_beanie': (0.02, 0.02, 0.02),
            'cloth_scarf': (0.03, 0.03, 0.03), 'mic': (0.02, 0.02, 0.02), 'skid': (0.02, 0.02, 0.02)}
    for m in bpy.data.materials:
        n = m.name
        if n in hero:
            m.diffuse_color = (*hero[n], 1)
        elif n.startswith('lb_red'):
            m.diffuse_color = (1.0, 0.05, 0.05, 1)
        elif n.startswith('lb_blue'):
            m.diffuse_color = (0.1, 0.25, 1.0, 1)
        elif n.startswith('lb_white') or n.startswith('pol_head'):
            m.diffuse_color = (0.95, 0.95, 0.9, 1)
        elif n.startswith('pol_tail'):
            m.diffuse_color = (0.9, 0.04, 0.03, 1)
        elif n.startswith(('cloth_Zayd', 'cloth_Addie', 'cloth_Sibby', 'cloth_Cop')):
            b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
            if b is not None:
                c = b.inputs['Base Color'].default_value
                m.diffuse_color = (min(1, c[0] * 1.6 + 0.03), min(1, c[1] * 1.6 + 0.03), min(1, c[2] * 1.6 + 0.03), 1)
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    # one soft directional light with contact shadows (what a blockout reference should carry)
    sh.show_shadows = True
    sh.shadow_intensity = 0.32
    sc.display.light_direction = (0.35, -0.45, 0.82)
    sc.display.shadow_focus = 0.2
    sh.show_object_outline = False
    sc.display.render_aa = 'FXAA'
    sc.render.use_motion_blur = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.world.use_nodes = False
    sc.world.color = (0.80, 0.82, 0.85)
    # The jam must read as separate, parked cars: grey cars on a grey road with no lane lines turn into a texture that
    # the video model re-invents every few frames. So the road is dark with white lane lines, traffic bodies get three
    # distinct light tones (all far lighter than the black Mustang), windows are dark and brake lights are red.
    import zlib
    road = {'asphalt': (0.30, 0.30, 0.31), 'patch': (0.27, 0.27, 0.28), 'mark_white': (0.93, 0.93, 0.92), 'mark_yellow': (0.93, 0.93, 0.92),
            'glass_dark': (0.10, 0.10, 0.11), 'tail_on': (0.92, 0.05, 0.04), 'head_on': (0.97, 0.95, 0.85),
            'far_traffic_mass': (0.70, 0.70, 0.70), 'paint_neutral_grey': (0.72, 0.72, 0.72)}
    for m in bpy.data.materials:
        if m.name in road:
            m.diffuse_color = (*road[m.name], 1)
    tones = []
    for i, v in enumerate((0.90, 0.74, 0.58)):
        pm = bpy.data.materials.new(f'clay_traffic_{i}')
        pm.diffuse_color = (v, v, v, 1)
        tones.append(pm)
    cache = {}
    for o in bpy.data.objects:
        me = o.data if o.type == 'MESH' else None
        if me is None or 'paint_traffic' not in [m.name for m in me.materials if m]:
            continue
        k = zlib.crc32(f'{o.location.x:.2f}{o.location.y:.2f}'.encode()) % len(tones)
        key = (me.name, k)
        if key not in cache:
            me2 = me.copy()
            for j, mm in enumerate(me2.materials):
                if mm and mm.name == 'paint_traffic':
                    me2.materials[j] = tones[k]
            cache[key] = me2
        o.data = cache[key]
    for o in bpy.data.objects:
        if o.name == 'Water':
            o.hide_render = True
else:
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 1
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.use_light_tree = True
    sc.render.use_persistent_data = False
    sc.render.threads_mode = 'AUTO'
# In the flat (Workbench) modes emission is not drawn, so lights that matter for the story are shown by colour:
# police roof bars flash, the Mustang's brake lights flare and all its lights go dark when it hides in the alley.
LIT = {}
if mode in ('clay', 'blockout'):
    for m in bpy.data.materials:
        n = m.name
        if not (n.startswith(('lb_red', 'lb_blue', 'lb_white')) or n in ('mustang_tail', 'mustang_head')):
            continue
        ad = m.node_tree.animation_data if m.use_nodes else None
        if ad is None or ad.action is None:
            continue
        fcs = [fc for fc in ad.action.fcurves if 'default_value' in fc.data_path]
        if not fcs:
            continue
        on = (1.0, 0.05, 0.05) if (n.startswith('lb_red') or n == 'mustang_tail') else ((0.1, 0.25, 1.0) if n.startswith('lb_blue') else (1.0, 0.97, 0.8))
        ref = 9.0 if n.startswith('mustang') else (8.0 if n.startswith('lb_white') else 45.0)
        LIT[n] = (m, fcs[0], on, ref)


def sync_lights(f):
    for n, (m, fc, on, ref) in LIT.items():
        k = max(0.0, min(1.0, fc.evaluate(f) / ref))
        k = 0.12 + 0.88 * k ** 0.5 if k > 0.01 else 0.07
        m.diffuse_color = (on[0] * k, on[1] * k, on[2] * k, 1.0)


for f in frames:
    p = os.path.join(out, f'{mode}_{f:04d}')
    if os.path.exists(p + ('.png' if fmt == 'PNG' else '.jpg')):
        continue
    sc.frame_set(f)
    sync_lights(f)
    sc.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
