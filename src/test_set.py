import sys
import util, setd, bpy; util.reset()
st = sys.argv[1]; out = sys.argv[2]; setd.mats(); setd.room(); A = setd.lung('A', -38); B = setd.lung('B', 38); setd.set_pump(A, .8); setd.set_pump(B, .2)
setd.lights(st, (-.35, -1.7, .78))
v = {'wide': ((5.2, -1.75, 1.62), (-1.2, .15, .98), 28, None), 'rev': ((-5.7, 1.5, 1.7), (1.5, -.2, .9), 30, None), 'foot': ((-1.15, -1.5, 1.35), (.75, 0, 1.0), 40, None)}[sys.argv[3]]
util.cam(v[0], v[1], v[2], None); util.setup(960, 402, 24, float(sys.argv[4]) if len(sys.argv) > 4 else 0); util.render(out)
