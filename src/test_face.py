import sys, time
import bpy, math
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
import chars
who = sys.argv[1]; view = sys.argv[2]; out = sys.argv[3]
t = time.time(); C = chars.cast(who); print('build', time.time() - t)
s = bpy.context.scene; bpy.context.view_layer.update()
m = Vector(C.mid) + Vector((0, 0, -.35 * C.ipd)); ipd = C.ipd; print([ (tuple(e.matrix_world.translation), e.matrix_world.to_scale()) for e in C.eyes]); print('ipd', ipd, 'mid', C.mid, 'er', C.eye_r)
cam = bpy.data.cameras.new('c'); cam.lens = 85; co = bpy.data.objects.new('c', cam); s.collection.objects.link(co); s.camera = co
a = {'front': 8, 'q': 38, 'side': 85}[view]; a = math.radians(a); D = 1.15
co.location = m + Vector((math.sin(a) * D, -math.cos(a) * D, .02)); co.rotation_euler = (m - co.location).to_track_quat('-Z', 'Y').to_euler()
chars.look(C, co.location + Vector((-.2, 0, 0)))
chars.pose_face(C, eye_left_slit=.25, eye_right_slit=.25, mouth_parling=.0)
def light(loc, e, col, sz):
    l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.color = col; l.size = sz; o = bpy.data.objects.new('l', l); o.location = m + Vector(loc); o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); s.collection.objects.link(o)
light((-.9, -.6, .35), 9, (1, .62, .33), .25); light((1.2, .5, .7), 5, (.45, .62, 1), 1.0)
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.010, .013, .02, 1)
s.render.engine = 'CYCLES'; s.cycles.samples = 24; s.cycles.use_denoising = True; s.cycles.device = 'CPU'
s.render.resolution_x, s.render.resolution_y = 700, 700; s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = .6
print([tuple(e.matrix_world.translation) for e in C.eyes]); bpy.context.view_layer.update(); print([(tuple(e.matrix_world.translation), tuple(e.matrix_world.to_euler())) for e in C.eyes]);
s.render.filepath = out; t = time.time(); bpy.ops.render.render(write_still=True); print('render', time.time() - t)
