import sys
import util, setd, bpy, chars, actor, math; from mathutils import Vector; util.reset(); setd.mats()
out, v, st = sys.argv[1:4]; setd.room(); A = setd.lung('A', -34); B = setd.lung('B', 34); setd.set_pump(A, .3); setd.set_pump(B, .3)
J = chars.cast('jeanne'); actor.lay(J, 'A'); lan = (1.42, -.10, 1.385)
if v in ('two', 'mirror'):
    C = chars.cast('emile'); actor.dress(C); actor.place(C, 0, 0); setd.set_pump(B, 0); bpy.context.view_layer.update(); actor.place(C, B['P'].location.x - 3, 0); actor.grip_handle(C, B, 'B'); actor.pump_pose(C, B, .5)
if v == 'boy': M = chars.cast('mathieu'); actor.lay(M, 'B')
setd.lights(st, lan if st != 'evening' else (-.35, -1.7, .78)); h = actor.headpos(J); print('HEAD', h); mg = bpy.data.objects['mglassA'].matrix_world.translation
if v == 'cu': util.cam(h + Vector((.30, -.72, .34)), h + Vector((-.015, 0, -.02)), 75, 2.8, h); chars.look(J, h + Vector((.6, -.2, 1)))
if v == 'two': util.cam(h + Vector((-.62, -.60, .20)), h + Vector((.22, .12, .06)), 40, 2.8, h); chars.look(J, mg)
if v == 'mirror': util.cam((-.62, .0, 1.62), mg, 60, 4, focus=mg + Vector((-.3, 0, -.5))); chars.look(J, (-.62, 0, 1.62))
if v == 'boy': h = actor.headpos(M); util.cam(h + Vector((.30, -.72, .34)), h + Vector((-.015, 0, -.02)), 75, 2.8, h); chars.look(M, h + Vector((-.6, 0, 1)))
util.setup(800, 335, 20, 1.2); util.render(out)
