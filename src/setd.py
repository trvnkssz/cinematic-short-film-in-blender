"""Ward set, iron lungs, props. Units metres. Lungs in tandem on X axis; patients' heads toward +X."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler
from chars import N, ramp, mixc, math_, simple
LUNG = dict(A=-1.4, B=3.0)     # x of head plate
AXZ = 1.0                      # tank axis height
R = .37; TL = 2.0              # tank radius / length
HANDLE = lambda k: LUNG[k] - TL - .50     # rest x of pump handle grip
col = lambda: bpy.context.collection

def ob(name, me, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, smooth=True):
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot; col().objects.link(o)
    if mat: me.materials.append(mat)
    if smooth and hasattr(me, 'polygons'): me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if parent: o.parent = parent
    return o
def mesh(V, F, n='m'): m = bpy.data.meshes.new(n); m.from_pydata([tuple(v) for v in V], [], F); m.update(); return m
def bevel(o, w=.004, s=2, ang=35):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = s; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(ang)
    o.modifiers.new('wn', 'WEIGHTED_NORMAL'); return o
def box(name, sx, sy, sz, mat, loc, rot=(0, 0, 0), parent=None, bv=.004):
    V = [(x * sx / 2, y * sy / 2, z * sz / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = ob(name, mesh(V, F), mat, loc, rot, parent)
    return bevel(o, bv) if bv else o
def lathe(name, prof, mat, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, n=64, axis='X'):
    """prof: list of (axial, radius)"""
    V, F = [], []; k = len(prof)
    for i in range(n):
        a = 2 * math.pi * i / n
        for h, r in prof:
            V.append((h, r * math.cos(a), r * math.sin(a)) if axis == 'X' else (r * math.cos(a), r * math.sin(a), h))
    for i in range(n):
        for j in range(k - 1): F.append((i * k + j, i * k + j + 1, ((i + 1) % n) * k + j + 1, ((i + 1) % n) * k + j))
    o = ob(name, mesh(V, F), mat, loc, rot, parent); o.data.update()
    md = o.modifiers.new('es', 'EDGE_SPLIT'); md.split_angle = math.radians(38); return o
def tube(name, pts, r, mat, parent=None, n=10, loc=(0, 0, 0)):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3
    s = c.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1)
    for b, p in zip(s.bezier_points, pts): b.co = p; b.handle_left_type = b.handle_right_type = 'VECTOR' if n == 0 else 'AUTO'
    o = bpy.data.objects.new(name, c); o.location = loc; c.materials.append(mat); col().objects.link(o)
    if parent: o.parent = parent
    return o

# ------------------------------------------------------------------ materials
def coord(nt, kind='Object'): return N(nt, 'ShaderNodeTexCoord').outputs[kind]
def noise(nt, vec, s, d=5, r=.55, dist=0):
    n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = r
    n.inputs['Distortion'].default_value = dist; nt.links.new(vec, n.inputs['Vector']); return n.outputs[0]
def mat(name): m = bpy.data.materials.new(name); m.use_nodes = True; return m, m.node_tree, m.node_tree.nodes['Principled BSDF']
def bump(nt, h, p, st=.3, d=.004):
    b = N(nt, 'ShaderNodeBump'); b.inputs['Strength'].default_value = st; b.inputs['Distance'].default_value = d; nt.links.new(h, b.inputs['Height']); nt.links.new(b.outputs[0], p.inputs['Normal'])
def sepz(nt, v): s = N(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(v, s.inputs[0]); return s.outputs
BW = lambda a, b: [(a, (0, 0, 0)), (b, (1, 1, 1))]

def m_enamel(name, c, chip=.62, rough=.28):
    m, nt, p = mat(name); v = coord(nt); L = nt.links
    a = noise(nt, v, 3.2, 6, .6); b = noise(nt, v, 38, 6, .65)
    ch = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', a, .55), math_(nt, 'MULTIPLY', b, .5)), BW(chip, chip + .015), 'LINEAR').outputs[0]
    grime = ramp(nt, noise(nt, v, 5, 8, .7, .6), [(.35, (1, 1, 1)), (.75, (.55, .5, .42))]).outputs[0]
    base = mixc(nt, .8, c, grime, 'MULTIPLY'); cc = mixc(nt, ch, base, (.06, .035, .022)); L.new(cc, p.inputs['Base Color'])
    L.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, v, 14, 6, .7), .22), rough), p.inputs['Roughness'])
    h = math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', noise(nt, v, 9, 3), .8), ch); bump(nt, h, p, .25, .0022); return m
def m_metal(name, c=(.62, .60, .57), rough=.22, scratch=1.0):
    m, nt, p = mat(name); v = coord(nt); L = nt.links; p.inputs['Metallic'].default_value = 1
    t = noise(nt, v, 11, 8, .7); L.new(mixc(nt, ramp(nt, t, BW(.45, .8)).outputs[0], c, tuple(Vector(c) * .42)), p.inputs['Base Color'])
    L.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', noise(nt, v, 60, 5, .7), .28 * scratch), rough), p.inputs['Roughness']); return m
def m_leather(name, c=(.085, .042, .024)):
    m, nt, p = mat(name); v = coord(nt); L = nt.links; n = noise(nt, v, 26, 8, .65)
    L.new(mixc(nt, ramp(nt, n, BW(.35, .7)).outputs[0], tuple(Vector(c) * .5), tuple(Vector(c) * 1.5)), p.inputs['Base Color']); p.inputs['Roughness'].default_value = .46
    vo = N(nt, 'ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 260; L.new(v, vo.inputs['Vector'])
    bump(nt, math_(nt, 'ADD', vo.outputs[0], math_(nt, 'MULTIPLY', n, 2)), p, .4, .0016); return m
def m_cloth(name, c, weave=900, rough=.9, fold=.0, sheen=.3):
    m, nt, p = mat(name); v = coord(nt); L = nt.links
    n = noise(nt, v, 7, 5); L.new(mixc(nt, n, tuple(Vector(c) * .78), c), p.inputs['Base Color']); p.inputs['Roughness'].default_value = rough
    p.inputs['Sheen Weight'].default_value = sheen; p.inputs['Sheen Roughness'].default_value = .5
    w1 = N(nt, 'ShaderNodeTexWave'); w1.inputs['Scale'].default_value = weave / 6; w1.bands_direction = 'X'; L.new(v, w1.inputs['Vector'])
    w2 = N(nt, 'ShaderNodeTexWave'); w2.inputs['Scale'].default_value = weave / 6; w2.bands_direction = 'Z'; L.new(v, w2.inputs['Vector'])
    h = math_(nt, 'MULTIPLY', math_(nt, 'ADD', w1.outputs[1], w2.outputs[1]), .12)
    h = math_(nt, 'ADD', h, math_(nt, 'MULTIPLY', noise(nt, v, 24, 4), .9)); bump(nt, h, p, .5, .004); return m
def m_knit(name, c):
    m, nt, p = mat(name); L = nt.links; v = N(nt, 'ShaderNodeAttribute', attribute_name='rest').outputs['Vector']; s = sepz(nt, v)
    ang = N(nt, 'ShaderNodeMath', operation='ARCTAN2'); L.new(s[1], ang.inputs[0]); L.new(s[0], ang.inputs[1])
    # rib columns around + rows
    col_ = math_(nt, 'SINE', math_(nt, 'MULTIPLY', math_(nt, 'ADD', s[0], math_(nt, 'MULTIPLY', s[1], 1.0)), 900.)); row = math_(nt, 'SINE', math_(nt, 'ADD', math_(nt, 'MULTIPLY', s[2], 1100.), math_(nt, 'MULTIPLY', col_, 1.2)))
    k = math_(nt, 'ADD', math_(nt, 'MULTIPLY', col_, .5), math_(nt, 'MULTIPLY', row, .5))
    n = noise(nt, v, 9, 6, .6); fz = noise(nt, v, 700, 3, .7)
    base = mixc(nt, ramp(nt, n, BW(.3, .7)).outputs[0], tuple(Vector(c) * .62), c); L.new(mixc(nt, ramp(nt, k, [(.2, (.55,) * 3), (.8, (1, 1, 1))]).outputs[0], (0, 0, 0), base, 'MIX') if False else base, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .95; p.inputs['Sheen Weight'].default_value = .5; p.inputs['Sheen Roughness'].default_value = .4; p.inputs['Sheen Tint'].default_value = (*c, 1)
    bump(nt, math_(nt, 'ADD', k, math_(nt, 'MULTIPLY', fz, 1.4)), p, .55, .0018); return m
def m_wall():
    m, nt, p = mat('wall'); L = nt.links; g = N(nt, 'ShaderNodeNewGeometry').outputs['Position']; z = sepz(nt, g)[2]
    a = noise(nt, g, 1.1, 8, .62, .5); b = noise(nt, g, 9, 8, .7)
    up = mixc(nt, ramp(nt, a, BW(.35, .72)).outputs[0], (.40, .375, .31), (.27, .245, .19)); up = mixc(nt, ramp(nt, b, BW(.62, .75)).outputs[0], up, (.20, .175, .13))
    lo = mixc(nt, ramp(nt, a, BW(.35, .72)).outputs[0], (.115, .165, .135), (.07, .105, .085)); peel = ramp(nt, math_(nt, 'ADD', math_(nt, 'MULTIPLY', a, .6), math_(nt, 'MULTIPLY', b, .45)), BW(.615, .63), 'LINEAR').outputs[0]
    lo = mixc(nt, peel, lo, (.33, .30, .24)); dado = ramp(nt, math_(nt, 'ADD', math_(nt, 'SUBTRACT', z, 1.35), .5), BW(.4985, .5015), 'LINEAR').outputs[0]
    L.new(mixc(nt, dado, lo, up), p.inputs['Base Color']); L.new(mixc(nt, dado, (.38,) * 3, (.85,) * 3), p.inputs['Roughness'])
    bump(nt, math_(nt, 'SUBTRACT', math_(nt, 'ADD', math_(nt, 'MULTIPLY', b, .6), a), peel), p, .35, .008); return m
def m_floor():
    m, nt, p = mat('floor'); L = nt.links; g = N(nt, 'ShaderNodeNewGeometry').outputs['Position']
    br = N(nt, 'ShaderNodeTexBrick'); br.offset = .5; br.inputs['Scale'].default_value = 1; br.inputs['Brick Width'].default_value = 1.9; br.inputs['Row Height'].default_value = .14; br.inputs['Mortar Size'].default_value = .0035
    br.inputs['Color1'].default_value = (.135, .078, .042, 1); br.inputs['Color2'].default_value = (.085, .048, .027, 1); br.inputs['Mortar'].default_value = (.008, .005, .004, 1); L.new(g, br.inputs['Vector'])
    mp = N(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 16, 1); L.new(g, mp.inputs[0]); gr = noise(nt, mp.outputs[0], 5, 8, .65, .8); wr = noise(nt, g, 1.6, 6, .6)
    c = mixc(nt, .75, br.outputs[0], ramp(nt, gr, [(.3, (.45,) * 3), (.7, (1.25,) * 3)]).outputs[0], 'MULTIPLY'); c = mixc(nt, ramp(nt, wr, BW(.45, .75)).outputs[0], c, (.15, .115, .08)); L.new(c, p.inputs['Base Color'])
    L.new(math_(nt, 'ADD', math_(nt, 'MULTIPLY', wr, .4), .22), p.inputs['Roughness'])
    bump(nt, math_(nt, 'SUBTRACT', math_(nt, 'MULTIPLY', gr, .3), br.outputs[1]), p, .4, .004); return m
def m_glass(name='glass', rough=0., tint=(.9, .95, .95)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = N(nt, 'ShaderNodeOutputMaterial')
    t = N(nt, 'ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (*tint, 1); g = N(nt, 'ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = rough + .02
    f = N(nt, 'ShaderNodeFresnel'); f.inputs[0].default_value = 1.5; mx = N(nt, 'ShaderNodeMixShader'); nt.links.new(f.outputs[0], mx.inputs[0]); nt.links.new(t.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); return m
def m_mirror():
    m = bpy.data.materials.new('mirror'); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']; p.inputs['Metallic'].default_value = 1; p.inputs['Base Color'].default_value = (.80, .82, .80, 1); p.inputs['Roughness'].default_value = .012; return m
def m_emit(name, c, s):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = N(nt, 'ShaderNodeOutputMaterial'); e = N(nt, 'ShaderNodeEmission'); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = s; nt.links.new(e.outputs[0], o.inputs[0]); return m

M = {}
def mats():
    if M: return M
    M.update(enamel=m_enamel('enamel', (.42, .47, .40)), cream=m_enamel('cream', (.56, .52, .42), .66), chrome=m_metal('chrome'), steel=m_metal('steel', (.36, .35, .34), .38), iron=m_metal('iron', (.12, .115, .11), .5), brass=m_metal('brass', (.62, .42, .17), .24),
      leather=m_leather('leather'), rubber=simple('rubber', (.055, .040, .033), .55), linen=m_cloth('linen', (.60, .575, .52), 1100, .95), wool=m_cloth('wool', (.20, .185, .17), 500, .95, sheen=.6), wall=m_wall(), floor=m_floor(), glass=m_glass(),
      mirror=m_mirror(), wood=m_leather('wood', (.12, .062, .032)), white=simple('white', (.62, .60, .54), .35), black=simple('blk', (.012, .012, .012), .5), paint=m_enamel('paint', (.50, .48, .41), .68, .4))
    return M

# ------------------------------------------------------------------ iron lung
def lung(k, mirror_tilt):
    """returns dict(handle=empty animated along x, bellows=...)"""
    m = mats(); x0 = LUNG[k]; P = bpy.data.objects.new('lung' + k, None); P.location = (x0, 0, AXZ); col().objects.link(P)
    r = R; prof = [(-TL, r - .02), (-TL, r + .025), (-TL + .05, r + .025), (-TL + .05, r)]
    for s in (.62, 1.24): prof += [(-TL + s, r), (-TL + s, r + .012), (-TL + s + .04, r + .012), (-TL + s + .04, r)]
    prof += [(-.05, r), (-.05, r + .03), (0, r + .03), (0, r + .012), (.012, r)]
    lathe('tank' + k, prof, m['enamel'], parent=P, n=96)
    lathe('plate' + k, [(.012, r), (.022, r - .015), (.022, .16), (.03, .15), (.03, .125), (.0, .12)], m['cream'], parent=P)
    # rubber collar: soft folded iris round the neck
    lathe('collar' + k, [(.028, .15), (.045, .14), (.05, .118), (.038, .100), (.052, .088), (.066, .074), (.060, .062), (.03, .060)], m['rubber'], parent=P, n=72)
    for i in range(12):
        a = 2 * math.pi * i / 12; lathe(f'bolt{k}{i}', [(0, .0), (0, .011), (.010, .011), (.013, .007), (.013, 0)], m['chrome'], (.022, (r - .035) * math.cos(a), (r - .035) * math.sin(a)), parent=P, n=6)
    # clamps
    for i in range(6):
        a = 2 * math.pi * (i + .5) / 6; c, s = math.cos(a), math.sin(a); box(f'clamp{k}{i}', .09, .022, .03, m['chrome'], (-.02, (r + .035) * c, (r + .035) * s), (a - math.pi / 2, 0, 0), P, .006)
    # portholes, both sides + top
    for sd in (-1, 1):
        for i, px in enumerate((-1.62, -1.0, -.38)):
            a = math.radians(28); rot = Euler((0, 0, 0)); d = Vector((0, sd * math.cos(a), math.sin(a)))
            q = Vector((1, 0, 0)).rotation_difference(d).to_euler(); c = Vector((px, 0, 0)) + d * (r - .012)
            lathe(f'port{k}{sd}{i}', [(0, .115), (.03, .115), (.036, .108), (.036, .088), (.028, .084), (.015, .084)], m['chrome'], c, q, P, 48)
            lathe(f'pgl{k}{sd}{i}', [(.02, .0), (.02, .085)], m['glass'], c, q, P, 40); lathe(f'pbk{k}{sd}{i}', [(.012, .0), (.012, .085)], m['black'], c, q, P, 40)
    # gauge
    lathe('gauge' + k, [(-.03, .05), (.02, .05), (.024, .046), (.024, .042), (.016, .042), (.016, 0)], m['brass'], (-1.15, 0, r + .10), (0, math.radians(-90), 0), P, 40)
    tube('gpipe' + k, [(-1.15, 0, r - .01), (-1.15, 0, r + .08)], .009, m['brass'], P)
    # cradle and legs
    for px in (-1.7, -.3):
        for sd in (-1, 1):
            tube(f'leg{k}{px}{sd}', [(px, sd * .30, -.20), (px, sd * .34, -.45), (px, sd * .34, -AXZ + .07)], .021, m['paint'], P, 0)
            lathe(f'wheel{k}{px}{sd}', [(-.017, .0), (-.017, .045), (-.012, .05), (.012, .05), (.017, .045), (.017, 0)], m['rubber'], (px, sd * .34, -AXZ + .05), (0, 0, math.pi / 2), P, 32)
        tube(f'cross{k}{px}', [(px, -.34, -.62), (px, .34, -.62)], .016, m['paint'], P)
    for sd in (-1, 1): tube(f'rail{k}{sd}', [(-1.7, sd * .34, -.72), (-.3, sd * .34, -.72)], .016, m['paint'], P)
    # motor housing under foot end
    box('motor' + k, .46, .36, .30, m['steel'], (-1.55, 0, -.62), parent=P, bv=.02); lathe('pul' + k, [(-.02, .0), (-.02, .11), (.02, .11), (.02, 0)], m['iron'], (-1.55, -.205, -.60), (0, 0, math.pi / 2), P, 40)
    # headrest + pillow + sheet
    box('rest' + k, .36, .34, .018, m['paint'], (.20, 0, -.150), parent=P, bv=.005)
    for sd in (-1, 1): tube(f'arm{k}{sd}', [(.02, sd * .15, -.17), (.36, sd * .15, -.17)], .009, m['chrome'], P)
    pillow(k, P, m)
    # mirror on two arms
    MP = bpy.data.objects.new('mirrorP' + k, None); MP.parent = P; MP.location = (.24, 0, .46); MP.rotation_euler = (0, math.radians(mirror_tilt), 0); col().objects.link(MP)
    box('mframe' + k, .235, .345, .014, m['chrome'], (0, 0, .009), parent=MP, bv=.004); box('mglass' + k, .215, .325, .003, m['mirror'], (0, 0, -.0005), parent=MP, bv=0); g_ = bpy.data.objects['mglass' + k].data; g_.polygons.foreach_set('use_smooth', [False] * len(g_.polygons)); g_.update()
    for sd in (-1, 1): tube(f'marm{k}{sd}', [(.0, sd * .27, .27), (.10, sd * .24, .43), (.24, sd * .178, .46)], .007, m['chrome'], P)
    # foot: bellows + yoke
    H = bpy.data.objects.new('handle' + k, None); H.parent = P; H.location = (-TL - .50, 0, 0); col().objects.link(H)
    ny, nr = 9, 72; B = bellows_mesh(k, P, m)
    lathe('bplate' + k, [(.17, .0), (.17, .26), (.185, .265), (.20, .26), (.20, 0)], m['steel'], (0, 0, 0), parent=H, n=64)
    tube('rod' + k, [(.17, 0, 0), (.02, 0, 0)], .017, m['chrome'], H, 0)
    tube('yoke' + k, [(0.0, -.27, 0), (0.0, .27, 0)], .0165, m['wood'], H, 0)
    for sd in (-1, 1): lathe(f'cap{k}{sd}', [(-.012, 0), (-.012, .021), (.012, .021), (.012, 0)], m['brass'], (0, sd * .275, 0), (0, 0, math.pi / 2), H, 24)
    lathe('hub' + k, [(-.03, 0), (-.03, .03), (.03, .03), (.05, .02), (.05, 0)], m['brass'], parent=H, n=32)
    tube('crank' + k, [(.185, 0, -.24), (.32, 0, -.56)], .012, m['iron'], H, 0)
    # switch box on the tank flank, camera side
    box('swbox' + k, .13, .05, .17, m['black'], (-.72, -r - .022, -.12), parent=P, bv=.006); S = bpy.data.objects.new('switch' + k, None); S.parent = P; S.location = (-.72, -r - .05, -.12); col().objects.link(S)
    lathe('swb' + k, [(0, .016), (.012, .016), (.012, 0)], m['brass'], (0, 0, 0), (0, 0, -math.pi / 2), S, 24); tube('swl' + k, [(0, -.01, 0), (0, -.045, .0)], .006, m['brass'], S, 0); S.rotation_euler = (math.radians(-35), 0, 0)
    return dict(P=P, H=H, B=B, MP=MP, S=S)
def bellows_mesh(k, P, m):
    n, z = 72, 16; V, F = [], []
    for j in range(z + 1):
        t = j / z
        for i in range(n):
            a = 2 * math.pi * i / n; rr = (.345 * (1 - t) + .265 * t) + (.022 if j % 2 else -.012) * (0 if j in (0, z) else 1) + .004 * math.sin(a * 7 + j)
            V.append((-TL + .01 - t, rr * math.cos(a), rr * math.sin(a)))
    for j in range(z):
        for i in range(n): F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    o = ob('bellows' + k, mesh(V, F), m['leather'], parent=P); o.shape_key_add(name='Basis'); sk = o.shape_key_add(name='ext'); s0 = o.data.shape_keys.key_blocks[0]
    # Basis = length .20 ; ext = length .44
    for i in range(len(V)):
        t = (i // n) / z; s0.data[i].co = (-TL + .01 - t * .20, V[i][1], V[i][2]); q = .75 + .25 * abs(t - .5); sk.data[i].co = (-TL + .01 - t * .44, V[i][1] * (1 - .02 * (1 if (i // n) % 2 else 0)), V[i][2] * (1 - .02 * (1 if (i // n) % 2 else 0)))
    sub = o.modifiers.new('s', 'SUBSURF'); sub.levels = 0; sub.render_levels = 1; return o
def set_pump(L, u):
    """u in 0..1 : 0 pushed in (exhaled) , 1 pulled out (inhaled)"""
    L['H'].location.x = -TL - .37 - .24 * u; L['B'].data.shape_keys.key_blocks['ext'].value = u   # plate at handle+.17..+.20
def pillow(k, P, m):
    n = 40; V, F = [], []; rnd = np.random.RandomState(5 if k == 'A' else 8)
    ph = rnd.rand(6) * 6
    def h(u, v): e = (1 - abs(u) ** 5) * (1 - abs(v) ** 5); return max(0, e) ** .45
    for top in (1, -1):
        for i in range(n + 1):
            for j in range(n + 1):
                u, v = i / n * 2 - 1, j / n * 2 - 1; e = h(u, v); z = top * .042 * e
                if top == 1:
                    z -= .036 * math.exp(-((u + .1) / .42) ** 2 - (v / .42) ** 2)      # dent of the head
                    z += .004 * math.sin(u * 9 + 3 * v + ph[0]) * e + .003 * math.sin(v * 14 - u * 5 + ph[1]) * e
                V.append((.215 + u * .175, v * .21, -.105 + z))
    q = (n + 1) ** 2
    for t in range(2):
        for i in range(n):
            for j in range(n):
                a = t * q + i * (n + 1) + j; f = (a, a + 1, a + n + 2, a + n + 1); F.append(f if t else f[::-1])
    o = ob('pillow' + k, mesh(V, F), m['linen'], parent=P); w = o.modifiers.new('w', 'WELD'); w.merge_threshold = .0008; s = o.modifiers.new('s', 'SUBSURF'); s.levels = 0; s.render_levels = 1; return o

# ------------------------------------------------------------------ room
X0, X1, Y0, Y1, ZC = -6.2, 5.6, -2.3, 2.3, 3.1
WIN = [(-2.6, 1.15), (.35, 1.15), (3.3, 1.15)]
def room():
    m = mats(); f = mesh([(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], [(0, 1, 2, 3)]); ob('floor', f, m['floor']); ob('ceil', mesh([(X0, Y0, ZC), (X1, Y0, ZC), (X1, Y1, ZC), (X0, Y1, ZC)], [(3, 2, 1, 0)]), m['wall'])
    ob('wS', mesh([(X0, Y0, 0), (X1, Y0, 0), (X1, Y0, ZC), (X0, Y0, ZC)], [(3, 2, 1, 0)]), m['wall']); ob('wE', mesh([(X1, Y0, 0), (X1, Y1, 0), (X1, Y1, ZC), (X1, Y0, ZC)], [(3, 2, 1, 0)]), m['wall'])
    # west wall with door opening y -0.55..0.55 (h 2.15)
    dw, dh = .5, 2.12; V = [(X0, Y0, 0), (X0, -dw, 0), (X0, -dw, dh), (X0, dw, dh), (X0, dw, 0), (X0, Y1, 0), (X0, Y1, ZC), (X0, Y0, ZC), (X0, -dw, ZC), (X0, dw, ZC)]; ob('wW', mesh(V, [(0, 1, 8, 7), (4, 5, 6, 9), (2, 3, 9, 8)]), m['wall'])
    # north wall with windows
    ww, z0, z1 = 1.15, .95, 2.55; xs = [X0]
    for c, w in WIN: xs += [c - w / 2, c + w / 2]
    xs.append(X1); V, F = [], []
    def q(a, b, c, d): i = len(V); V.extend([(a, Y1, c), (b, Y1, c), (b, Y1, d), (a, Y1, d)]); F.append((i, i + 1, i + 2, i + 3))
    for i in range(len(xs) - 1):
        if i % 2 == 0: q(xs[i], xs[i + 1], 0, ZC)
        else: q(xs[i], xs[i + 1], 0, z0); q(xs[i], xs[i + 1], z1, ZC)
    ob('wN', mesh(V, F), m['wall'])
    for wi, (c, w) in enumerate(WIN):
        for (sx, sz, x, z) in [(w + .1, .07, c, z0 - .01), (w + .1, .07, c, z1 + .01), (.07, z1 - z0 + .1, c - w / 2, (z0 + z1) / 2), (.07, z1 - z0 + .1, c + w / 2, (z0 + z1) / 2), (.055, z1 - z0, c, (z0 + z1) / 2), (w, .035, c, z0 + (z1 - z0) * .36), (w, .035, c, z0 + (z1 - z0) * .70)]:
            box(f'wf{wi}', sx, .09, sz, m['paint'], (x, Y1 + .03, z), bv=.006)
        box(f'sill{wi}', w + .2, .22, .035, m['paint'], (c, Y1 - .04, z0 - .05), bv=.008)
        for (sx, sy, sz, x, y, z) in [(.02, .28, z1 - z0, c - w / 2, Y1 + .14, (z0 + z1) / 2), (.02, .28, z1 - z0, c + w / 2, Y1 + .14, (z0 + z1) / 2)]: box('rev', sx, sy, sz, m['wall'], (x, y, z), bv=0)
        ob(f'pane{wi}', mesh([(c - w / 2, Y1 + .05, z0), (c + w / 2, Y1 + .05, z0), (c + w / 2, Y1 + .05, z1), (c - w / 2, Y1 + .05, z1)], [(0, 1, 2, 3)]), frost())
        # snow on the outer sill and in pane corners
        snow_strip(c, w, z0, wi)
    # skirting, dado rail, picture rail
    for y in (Y0 + .012, Y1 - .012):
        if y < 0: box('skirt', X1 - X0, .024, .13, m['paint'], ((X0 + X1) / 2, y, .065), bv=.004)
        else: box('skirt', X1 - X0, .024, .13, m['paint'], ((X0 + X1) / 2, y, .065), bv=.004)
    box('skirtE', .024, Y1 - Y0, .13, m['paint'], (X1 - .012, 0, .065)); 
    for sy in (-1, 1): box('dj', .12, .09, dh, m['paint'], (X0, sy * (dw + .03), dh / 2)); 
    box('dt', .12, 2 * dw + .15, .09, m['paint'], (X0, 0, dh + .045))
    D = bpy.data.objects.new('door', None); D.location = (X0, -dw, 0); col().objects.link(D); box('doorleaf', .045, 2 * dw, dh, m['paint'], (0, dw, dh / 2), parent=D, bv=.004)
    for z in (.55, 1.5): box('dpan', .055, .62, .7 if z < 1 else .8, m['paint'], (0, dw, z), parent=D, bv=.012)
    lathe('knob', [(0, .012), (.03, .012), (.035, .026), (.06, .026), (.07, .015), (.07, 0)], m['brass'], (.02, 2 * dw - .09, 1.02), parent=D, n=32)
    # corridor behind the door
    box('corr', .02, 3, 3, m['wall'], (X0 - 1.6, 0, 1.5), bv=0)
    # radiator under window 1
    for wx in (.35,):
        for i in range(11): box('rad', .045, .13, .58, m['paint'], (wx - .42 + i * .084, Y1 - .15, .46), bv=.02)
        tube('radp', [(wx + .55, Y1 - .15, .22), (wx + .75, Y1 - .15, .22), (wx + .75, Y1 - .15, 0)], .014, m['paint'])
    # hanging bulb
    tube('cord', [(.0, -.35, ZC), (.0, -.35, 2.42)], .004, m['black'], n=0); lathe('rose', [(ZC - .03, 0), (ZC - .03, .05), (ZC, .055)], m['white'], (0, -.35, 0), axis='Z')
    lathe('shade', [(2.42, .03), (2.40, .06), (2.33, .16), (2.315, .205), (2.312, .205), (2.326, .158), (2.392, .055)], simple('shade', (.07, .11, .085), .3, Coat_Weight=.6), (0, -.35, 0), axis='Z', n=64)
    lathe('sock', [(2.42, .0), (2.42, .022), (2.36, .024), (2.355, .018)], m['brass'], (0, -.35, 0), axis='Z')
    b = lathe('bulb', [(2.358, .014), (2.34, .017), (2.315, .029), (2.292, .032), (2.27, .026), (2.258, .012), (2.256, 0)], m_emit('bulb', (1, .62, .30), 1.), (0, -.35, 0), axis='Z', n=32); b.visible_shadow = False
    # conduit along the wall
    tube('cond', [(X0 + .3, Y1 - .02, 2.75), (X1 - .3, Y1 - .02, 2.75)], .011, m['paint'], n=0)
    # table with kit by south wall
    table(-.35, -1.75, m)
    # chair
    chair(-1.02, -.98, m)
    # enamel sign / clock on west wall
    lathe('clock', [(.0, .0), (.0, .17), (.03, .175), (.05, .165), (.05, .155), (.035, .15), (.035, 0)], m['white'], (X0, 1.45, 2.1), n=64)
    for a, l in ((.6, .085), (2.9, .125)): box('ch', .003, .008, l, m['black'], (X0 + .04, 1.45 + math.sin(a) * l / 2, 2.1 + math.cos(a) * l / 2), (-a, 0, 0), bv=0)
def frost():
    m = bpy.data.materials.get('frost')
    if m: return m
    m = bpy.data.materials.new('frost'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links; o = N(nt, 'ShaderNodeOutputMaterial'); g = N(nt, 'ShaderNodeNewGeometry').outputs['Position']; s = sepz(nt, g)
    n = noise(nt, g, 14, 10, .78, .25); f = ramp(nt, math_(nt, 'ADD', n, math_(nt, 'MULTIPLY', math_(nt, 'SUBTRACT', 1.45, s[2]), .55)), BW(.50, .80)).outputs[0]
    t = N(nt, 'ShaderNodeBsdfTransparent'); d = N(nt, 'ShaderNodeBsdfTranslucent'); d.inputs[0].default_value = (.75, .8, .85, 1); gl = N(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .03
    a = N(nt, 'ShaderNodeMixShader'); L.new(math_(nt, 'MULTIPLY', f, .55), a.inputs[0]); L.new(t.outputs[0], a.inputs[1]); L.new(d.outputs[0], a.inputs[2]); b = N(nt, 'ShaderNodeMixShader'); b.inputs[0].default_value = .06; L.new(a.outputs[0], b.inputs[1]); L.new(gl.outputs[0], b.inputs[2]); L.new(b.outputs[0], o.inputs[0]); return m
def snow_strip(c, w, z0, seed):
    n = 60; V, F = [], []; rs = np.random.RandomState(seed); ph = rs.rand(4) * 6
    for i in range(n + 1):
        u = i / n; x = c - w / 2 + u * w; h = .05 + .035 * math.sin(u * 5 + ph[0]) + .015 * math.sin(u * 17 + ph[1]) + .06 * (abs(u - .5) * 2) ** 3
        V += [(x, Y1 + .075, z0), (x, Y1 + .08, z0 + h), (x, Y1 + .16, z0 + h * .7), (x, Y1 + .24, z0)]
    for i in range(n):
        for j in range(3): F.append((i * 4 + j, i * 4 + j + 1, i * 4 + 5 + j, i * 4 + 4 + j))
    m = bpy.data.materials.get('snow') or simple('snow', (.78, .82, .88), .7, Subsurface_Weight=.4, Subsurface_Scale=.02); ob('snow', mesh(V, F), m)
def table(x, y, m):
    box('ttop', 1.1, .52, .035, m['wood'], (x, y, .76)); 
    for sx in (-.48, .48):
        for sy in (-.2, .2): box('tl', .05, .05, .74, m['wood'], (x + sx, y + sy, .37))
    lathe('basin', [(.78, 0), (.78, .10), (.80, .13), (.86, .165), (.862, .172), (.855, .172), (.80, .14), (.79, 0)], m['white'], (x - .28, y, 0), axis='Z', n=64)
    lathe('btl', [(.778, 0), (.778, .034), (.88, .034), (.905, .014), (.94, .014), (.94, .017), (.955, .017), (.955, 0)], simple('brown', (.10, .035, .010), .08, Transmission_Weight=.6), (x + .10, y + .08, 0), axis='Z', n=40)
    for i in range(3): box('cloth', .24 - i * .005, .17, .014, m['linen'], (x + .34, y - .03, .787 + i * .0145), (0, 0, .06 * i), bv=.006)
def chair(x, y, m):
    C = bpy.data.objects.new('chair', None); C.location = (x, y, 0); C.rotation_euler = (0, 0, math.radians(62)); col().objects.link(C)
    box('cs', .40, .40, .03, m['wood'], (0, 0, .45), parent=C, bv=.01)
    for sx in (-.17, .17):
        for sy in (-.17, .17): box('cl', .034, .034, .45 if sx > 0 else .92, m['wood'], (sx, sy, .225 if sx > 0 else .46), parent=C, bv=.008)
    for z in (.62, .74, .86): box('cb', .02, .33, .05, m['wood'], (-.17, 0, z), parent=C, bv=.008)
    return C
def lantern(loc):
    """storm lantern; returns root empty"""
    m = mats(); P = bpy.data.objects.new('lantern', None); P.location = loc; col().objects.link(P)
    lathe('lbase', [(0, 0), (0, .068), (.008, .072), (.05, .07), (.062, .055), (.07, .032), (.085, .03), (.09, .045), (.094, .045), (.094, 0)], m['steel'], parent=P, axis='Z')
    g = lathe('lglass', [(.094, .036), (.12, .05), (.15, .053), (.18, .045), (.205, .034)], m['glass'], parent=P, axis='Z'); g.visible_shadow = False
    lathe('ltop', [(.205, .038), (.212, .044), (.225, .04), (.24, .028), (.265, .026), (.275, .034), (.285, .02), (.29, 0)], m['steel'], parent=P, axis='Z')
    for sd in (-1, 1): tube(f'lw{sd}', [(sd * .055, 0, .05), (sd * .078, 0, .10), (sd * .076, 0, .2), (sd * .035, 0, .25)], .0045, m['steel'], P)
    tube('lbail', [(-.075, 0, .2), (-.085, 0, .30), (0, 0, .37), (.085, 0, .30), (.075, 0, .2)], .002, m['steel'], P)
    fl = lathe('flame', [(.098, 0), (.10, .006), (.112, .0105), (.128, .008), (.146, .003), (.156, 0)], m_emit('flame', (1, .50, .16), 90), parent=P, axis='Z', n=20); fl.visible_shadow = False
    return P

# ------------------------------------------------------------------ lighting states
def lamp(name, typ, loc, e, c, size=.1, rot=None, target=None, **kw):
    l = bpy.data.lights.new(name, typ); l.energy = e; l.color = c
    if typ == 'AREA': l.shape = 'RECTANGLE'; l.size = size[0]; l.size_y = size[1]
    else: l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); o.location = loc; col().objects.link(o)
    if target is not None: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    for k, v in kw.items(): setattr(o, k, v)
    return o
def lights(state, lantern_loc=None):
    """state: evening | night | dawn | dawnlamp | dark"""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']
    sky = dict(evening=((.045, .075, .14), .55), night=((.030, .055, .105), .55), dark=((.030, .055, .105), .5), dawn=((.30, .42, .60), 1.0), dawnlamp=((.30, .42, .60), 1.0))[state]
    bg.inputs[0].default_value = (*sky[0], 1); bg.inputs[1].default_value = sky[1]
    we = dict(evening=5, night=5.5, dark=5, dawn=46, dawnlamp=46)[state]; wc = (.42, .62, 1.) if 'dawn' not in state else (.58, .74, 1.)
    for i, (c, ww) in enumerate(WIN):
        o = lamp(f'win{i}', 'AREA', (c, Y1 + .32, 1.85), we, wc, (1.1, 1.5), target=(c, 0, .9)); o.visible_camera = False; o.visible_glossy = False
    if state in ('evening', 'dawnlamp'):
        e = 62 if state == 'evening' else 30; lamp('bulbL', 'POINT', (0, -.35, 2.292), e, (1, .60, .29), .03); bpy.data.materials['bulb'].node_tree.nodes['Emission'].inputs[1].default_value = 60 if state == 'evening' else 40
    elif 'bulb' in bpy.data.materials: bpy.data.materials['bulb'].node_tree.nodes['Emission'].inputs[1].default_value = .002
    if lantern_loc is not None:
        lantern(lantern_loc)
        if state in ('night',): lamp('lanL', 'POINT', (lantern_loc[0], lantern_loc[1], lantern_loc[2] + .128), 17, (1, .56, .25), .022)
        elif 'flame' in bpy.data.materials: bpy.data.materials['flame'].node_tree.nodes['Emission'].inputs[1].default_value = 25; lamp('lanL', 'POINT', (lantern_loc[0], lantern_loc[1], lantern_loc[2] + .128), 2.0, (1, .56, .25), .022)
def fog(d=.012):
    m = bpy.data.materials.new('fog'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = N(nt, 'ShaderNodeOutputMaterial'); v = N(nt, 'ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = d; v.inputs['Anisotropy'].default_value = .35; nt.links.new(v.outputs[0], o.inputs[1])
    b = box('fogbox', X1 - X0 - .02, Y1 - Y0 - .02, ZC - .02, m, ((X0 + X1) / 2, 0, ZC / 2), bv=0); b.display_type = 'WIRE'; return b
