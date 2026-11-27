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
for f in frames:
    p = os.path.join(out, f'{mode}_{f:04d}')
    if os.path.exists(p + ('.png' if fmt == 'PNG' else '.jpg')):
        continue
    sc.frame_set(f)
    sc.render.filepath = p
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
