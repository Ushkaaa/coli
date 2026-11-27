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
if mode == 'clay':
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
