import sys
import util, setd, bpy, chars, actor, math; from mathutils import Vector; util.reset(); setd.mats()
out = sys.argv[1]; v = sys.argv[2]; u = float(sys.argv[3]); setd.room(); A = setd.lung('A', -38); B = setd.lung('B', 38); setd.set_pump(A, .3)
C = chars.cast('emile'); actor.dress(C); actor.place(C, 0, 0); setd.set_pump(B, 0); bpy.context.view_layer.update(); actor.place(C, B['P'].location.x - 3, 0); actor.grip_handle(C, B, 'B'); actor.pump_pose(C, B, u); setd.lights('night', (-.35, -1.7, .78)); bpy.context.view_layer.update()
h = C.rig.matrix_world @ C.rig.pose.bones['head'].tail; hb = C.rig.matrix_world @ C.rig.pose.bones['head'].head; print('HEAD', hb, h, 'rig', C.rig.location)
if v == 'side': util.cam((-.1, -2.15, 1.35), (.1, 0, 1.15), 26, None)
if v == 'front': util.cam((1.75, -.75, 1.62), hb + Vector((0, 0, .02)), 60, 2.8); chars.look(C, (3.2, 0, 1.4))
if v == 'hands': util.cam((.95, -.75, 1.45), (.5, 0, 1.03), 50, None)
util.setup(720, 402 if v != 'side' else 480, 20, 1.); util.render(out)
