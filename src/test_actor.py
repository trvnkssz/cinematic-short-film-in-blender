import sys
import util, setd, bpy, chars, actor, math; from mathutils import Vector; util.reset(); setd.mats()
out = sys.argv[1]; C = chars.cast('emile'); actor.dress(C); bpy.context.view_layer.update()
for b in ('upperarm01.L', 'lowerarm01.L', 'lowerarm02.L', 'wrist.L', 'finger3-1.L', 'spine01', 'spine05', 'neck01', 'head'):
    x = C.rig.data.bones[b]; print(b, [round(v, 3) for v in x.head_local], [round(v, 3) for v in x.tail_local], x.parent.name)
bpy.context.scene.collection.objects.link(o) if False else None
setd.box('fl', 4, 4, .02, setd.mats()['floor'], (0, 0, -.01), bv=0)
setd.lamp('k', 'AREA', (-1.6, -1.6, 2.2), 60, (1, .75, .5), (.6, .6), target=(0, 0, 1.1)); setd.lamp('f', 'AREA', (2, .4, 2), 50, (.5, .7, 1), (1, 1), target=(0, 0, 1.1))
w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.03, .035, .045, 1)
util.cam((-1.7, -3.4, 1.35), (0, 0, .95), 50, None); util.setup(500, 800, 20, .5); util.render(out)
