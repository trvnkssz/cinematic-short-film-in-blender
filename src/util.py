import bpy, math
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def cam(loc, tgt, lens=50, fstop=2.0, focus=None, roll=0, sensor=36):
    s = bpy.context.scene; c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_width = sensor; c.clip_start = .02
    o = bpy.data.objects.new('cam', c); s.collection.objects.link(o); s.camera = o; o.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); o.rotation_euler = q.to_euler()
    if roll: o.rotation_euler.rotate_axis('Z', math.radians(roll))
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(focus if focus is not None else tgt) - Vector(loc)).length; c.dof.aperture_blades = 9; c.dof.aperture_ratio = 1.6
    return o
def setup(w=1920, h=804, spp=32, exposure=0., exr=False, noise=.03):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = noise; c.adaptive_min_samples = 8
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'FAST'
    c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 4; c.transparent_max_bounces = 8; c.volume_bounces = 0; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 0; c.blur_glossy = 1.
    s.render.resolution_x = w; s.render.resolution_y = h; s.render.resolution_percentage = 100; s.render.use_persistent_data = True; s.render.fps = 24
    s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = exposure
    f = s.render.image_settings
    if exr: f.file_format = 'OPEN_EXR'; f.color_depth = '16'; f.exr_codec = 'DWAA'; f.color_mode = 'RGB'
    else: f.file_format = 'PNG'
def render(path):
    import time; t = time.time(); bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); print(f'RENDER {path} {time.time() - t:.1f}s', flush=True)
