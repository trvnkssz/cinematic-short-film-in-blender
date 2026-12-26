"""Character builder: MakeHuman (CC0) geometry -> film characters for Cycles."""
import bpy, os, sys, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.targetservice import TargetService
import bl_ext.user_default.mpfb as _m
DATA = os.path.join(os.path.dirname(_m.__file__), 'data')
T = os.path.join(DATA, 'targets'); TEX = os.path.join(DATA, 'textures')

UNITS = ['eye-left-closure','eye-right-closure','eye-left-slit','eye-right-slit','eye-left-opened-up','eye-right-opened-up',
 'eyebrows-left-down','eyebrows-right-down','eyebrows-left-inner-up','eyebrows-right-inner-up','eyebrows-left-up','eyebrows-right-up',
 'mouth-open','mouth-compression','mouth-corner-puller','mouth-depression','mouth-elevation','mouth-eversion','mouth-parling',
 'mouth-protusion','mouth-pursing','mouth-retraction','mouth-part-later','mouth-depression-retraction','mouth-upward-retraction',
 'nose-left-dilatation','nose-right-dilatation','neck-platysma']

def N(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k.startswith('i_'):
            n.inputs[k[2:].replace('_', ' ')].default_value = v
        else: setattr(n, k, v)
    return n

def ramp(nt, src, stops, interp='EASE'):
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.interpolation = interp
    el = r.color_ramp.elements
    while len(el) < len(stops): el.new(0.5)
    for e, (p, c) in zip(el, stops):
        e.position = p; e.color = c if len(c) == 4 else (*c, 1)
    nt.links.new(src, r.inputs[0]); return r

def mixc(nt, fac, a, b, mode='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = mode
    for s, v in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket): nt.links.new(v, s)
        else: s.default_value = v if not isinstance(v, tuple) else (*v, 1) if len(v) == 3 else v
    return m.outputs[2]

def math_(nt, op, a, b=0.0, clamp=False):
    m = nt.nodes.new('ShaderNodeMath'); m.operation = op; m.use_clamp = clamp
    for s, v in ((m.inputs[0], a), (m.inputs[1], b)):
        if isinstance(v, bpy.types.NodeSocket): nt.links.new(v, s)
        else: s.default_value = v
    return m.outputs[0]

def skin_material(name, base, flush, lips, pale=0.0, age=0.4, stubble=0.0, sss=0.0042, oily=0.42, scalpc=(.05,.03,.02)):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    p = nt.nodes['Principled BSDF']; L = nt.links
    uv = N(nt, 'ShaderNodeUVMap'); geo = N(nt, 'ShaderNodeAttribute', attribute_name='rest'); obj = geo.outputs['Vector']
    def mask(f):
        t = N(nt, 'ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f), check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'; L.new(uv.outputs[0], t.inputs[0]); return t.outputs[0]
    def noise(s, d=4, r=.55, dist=0):
        n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = d
        n.inputs['Roughness'].default_value = r; n.inputs['Distortion'].default_value = dist; L.new(obj, n.inputs['Vector']); return n.outputs[0]
    at = N(nt, 'ShaderNodeAttribute', attribute_name='skinmask'); sep = N(nt, 'ShaderNodeSeparateColor'); L.new(at.outputs['Color'], sep.inputs[0])
    red, dark, beard = sep.outputs
    # tonal breakup at three scales
    n1 = ramp(nt, noise(18, 3), [(.35, (0, 0, 0)), (.65, (1, 1, 1))]).outputs[0]
    n2 = ramp(nt, noise(110, 4, .6), [(.38, (0, 0, 0)), (.66, (1, 1, 1))]).outputs[0]
    n3 = ramp(nt, noise(420, 3, .6), [(.55, (0, 0, 0)), (.75, (1, 1, 1))]).outputs[0]
    b = Vector(base)
    c = mixc(nt, math_(nt, 'MULTIPLY', n1, .5), tuple(b), tuple(b * .84))
    c = mixc(nt, math_(nt, 'MULTIPLY', n2, .28), c, flush)
    c = mixc(nt, math_(nt, 'MULTIPLY', n3, .10 + age * .18), c, tuple(b * .5))
    c = mixc(nt, math_(nt, 'MULTIPLY', red, .62 * (1 - pale)), c, flush)
    c = mixc(nt, math_(nt, 'MULTIPLY', dark, .55), c, (b[0] * .45, b[1] * .33, b[2] * .36))
    if stubble:
        st = ramp(nt, noise(900, 2, .5), [(.42, (0, 0, 0)), (.6, (1, 1, 1))]).outputs[0]
        c = mixc(nt, math_(nt, 'MULTIPLY', math_(nt, 'MULTIPLY', beard, math_(nt, 'ADD', math_(nt,'MULTIPLY',st,.6), .4)), stubble), c, (.05, .04, .038))
    lipn = ramp(nt, noise(240, 3, .6), [(.3, (0, 0, 0)), (.7, (1, 1, 1))]).outputs[0]
    lc = mixc(nt, lipn, lips, tuple(Vector(lips) * .72))
    lm = math_(nt, 'MULTIPLY', ramp(nt, mask('mpfb_lips.jpg'), [(.15, (0, 0, 0)), (.95, (1, 1, 1))]).outputs[0], .72)
    c = mixc(nt, lm, c, lc)
    c = mixc(nt, math_(nt, 'MULTIPLY', N(nt, 'ShaderNodeAttribute', attribute_name='scalp').outputs['Fac'], .82), c, scalpc)
    c = mixc(nt, math_(nt, 'MULTIPLY', N(nt, 'ShaderNodeAttribute', attribute_name='lidm').outputs['Fac'], .72), c, (b[0] * .40, b[1] * .27, b[2] * .27))
    c = mixc(nt, mask('mpfb_inside-mouth.jpg'), c, (.10, .018, .016))
    L.new(c, p.inputs['Base Color'])
    p.inputs['Subsurface Weight'].default_value = 1.0 if sss else 0
    p.inputs['Subsurface Radius'].default_value = (.80, .36, .21)
    p.inputs['Subsurface Scale'].default_value = sss
    p.inputs['IOR'].default_value = 1.42
    rg = math_(nt, 'ADD', math_(nt, 'MULTIPLY', n2, .05), oily)
    rg = math_(nt, 'SUBTRACT', rg, math_(nt, 'MULTIPLY', lm, .16)); L.new(rg, p.inputs['Roughness'])
    # micro relief
    v = N(nt, 'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 620; L.new(obj, v.inputs['Vector'])
    pore = math_(nt, 'MULTIPLY', math_(nt, 'POWER', v.outputs[0], .6), .5)
    h = math_(nt, 'ADD', pore, math_(nt, 'MULTIPLY', noise(170, 5, .62, .4), .9 + age))
    h = math_(nt, 'ADD', h, math_(nt, 'MULTIPLY', noise(52, 3, .6), 1.2 * age))
    bp = N(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = .36; bp.inputs['Distance'].default_value = .0011
    L.new(h, bp.inputs['Height']); L.new(bp.outputs[0], p.inputs['Normal'])
    return m

def hair_material(name, col, rough=.32, rand=.25):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = N(nt, 'ShaderNodeOutputMaterial'); h = N(nt, 'ShaderNodeBsdfHairPrincipled'); h.parametrization = 'COLOR'
    h.inputs['Color'].default_value = (*col, 1); h.inputs['Roughness'].default_value = rough
    h.inputs['Radial Roughness'].default_value = .45
    for kk,vv in (('Random Color',rand),('Random Roughness',.2)):
        if kk in h.inputs: h.inputs[kk].default_value = vv
    i = N(nt, 'ShaderNodeHairInfo'); nt.links.new(i.outputs['Random'], h.inputs['Random'])
    nt.links.new(h.outputs[0], o.inputs[0]); return m

def eye_material(name, iris, dead=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; p = nt.nodes['Principled BSDF']
    at = N(nt, 'ShaderNodeAttribute', attribute_name='eyeuv'); sx = N(nt, 'ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sx.inputs[0])
    r, th = sx.outputs[0], sx.outputs[1]   # r: angular distance from pupil axis / 1rad , th: angle
    cv = N(nt, 'ShaderNodeCombineXYZ'); L.new(math_(nt, 'MULTIPLY', th, 9.0), cv.inputs[0]); L.new(math_(nt, 'MULTIPLY', r, 5.0), cv.inputs[1])
    n = N(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.4; n.inputs['Detail'].default_value = 5; L.new(cv.outputs[0], n.inputs[0])
    i = Vector(iris)
    fib = ramp(nt, n.outputs[0], [(.3, tuple(i * .35)), (.55, tuple(i)), (.72, tuple(i * 1.9))]).outputs[0]
    limb = ramp(nt, r, [(.17, (1, 1, 1)), (.30, (.75, .75, .75)), (.45, (.12, .12, .12))]).outputs[0]
    irisc = mixc(nt, 1.0, fib, limb, 'MULTIPLY')
    pup = ramp(nt, r, [(.150, (0, 0, 0)), (.175, (1, 1, 1))]).outputs[0]
    irisc = mixc(nt, 1.0, irisc, pup, 'MULTIPLY')
    vn = N(nt, 'ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 5; vn.inputs['Detail'].default_value = 8; vn.inputs['Distortion'].default_value = 2.5; L.new(cv.outputs[0], vn.inputs[0])
    vein = ramp(nt, vn.outputs[0], [(.47, (0, 0, 0)), (.5, (1, 1, 1)), (.53, (0, 0, 0))]).outputs[0]
    edge = ramp(nt, r, [(.5, (.05,) * 3), (1.1, (.85,) * 3)]).outputs[0]
    scl = mixc(nt, edge, (.60, .56, .51), (.46, .25, .20))
    scl = mixc(nt, math_(nt, 'MULTIPLY', vein, .22), scl, (.42, .07, .05))
    w = ramp(nt, r, [(.44, (0, 0, 0)), (.50, (1, 1, 1))]).outputs[0]
    L.new(mixc(nt, w, irisc, scl), p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = .35; p.inputs['Coat Weight'].default_value = 1; p.inputs['Coat Roughness'].default_value = .02
    p.inputs['Coat IOR'].default_value = 1.45
    p.inputs['Subsurface Weight'].default_value = .15; p.inputs['Subsurface Scale'].default_value = .003
    return m

def simple(name, col, rough=.4, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): p.inputs[k.replace('_', ' ')].default_value = v
    return m

class Char: pass

def build(name, macro, details, skin, hair, iris, seed=1, rig=True, head_only=False):
    rnd = random.Random(seed); rs = np.random.RandomState(seed)
    d = TargetService.get_default_macro_info_dict(); d.update(macro); d['race'] = dict(asian=0., caucasian=1., african=0.)
    b = HumanService.create_human(macro_detail_dict=d); b.name = name
    for k, w in details.items():
        folder, tn = k.split('/')
        for t in ([tn] if not tn.startswith('*') else ['l' + tn[1:], 'r' + tn[1:]]):
            TargetService.load_target(b, os.path.join(T, folder, t + '.target.gz'), weight=w)
    TargetService.bake_targets(b)
    C = Char(); C.body = b; C.name = name
    if rig:
        C.rig = HumanService.add_builtin_rig(b, 'default'); C.rig.name = name + '_rig'
    for u in UNITS:
        TargetService.load_target(b, os.path.join(T, 'expression/units/caucasian', u + '.target.gz'), weight=0.0, name=u)
    me = b.data; nv = len(me.vertices)
    co = np.empty(nv * 3); me.shape_keys.key_blocks[0].data.foreach_get('co', co); co = co.reshape(-1, 3)
    C.co = co
    grp = {g.name: g.index for g in b.vertex_groups}
    def gv(n):
        gi = grp[n]; return np.array([v.index for v in me.vertices if any(g.group == gi and g.weight > .5 for g in v.groups)], dtype=int)
    C.gv = gv
    vg_body = np.zeros(nv, bool); vg_body[gv('body')] = True
    leye, reye = gv('helper-l-eye'), gv('helper-r-eye')
    # ---- landmarks
    ec = [co[x].mean(0) for x in (leye, reye)]; er = [(np.ptp(co[x], axis=0).max() / 2) for x in (leye, reye)]
    C.eye_c, C.eye_r = ec, er
    mid = (ec[0] + ec[1]) / 2; ipd = np.linalg.norm(ec[0] - ec[1])
    lipm = None
    # units: everything relative to interpupillary distance
    rel = (co - mid) / ipd      # x lateral, y depth (front = -y), z up
    C.mid, C.ipd = mid, ipd
    fr = rel[:, 1] < 0.35
    G = lambda cx, cz, sx, sz: np.exp(-(((np.abs(rel[:, 0]) - cx) / sx) ** 2 + ((rel[:, 2] - cz) / sz) ** 2)) * fr
    red = np.clip(G(.72, -.62, .30, .26) * .8 + G(0, -.72, .20, .20) * .45 + G(0, -1.72, .25, .15) * .35 + G(.18,-.80,.1,.1)*.7, 0, 1)
    ear = np.exp(-(((np.abs(rel[:, 0]) - 1.22) / .22) ** 2 + ((rel[:, 2] + .35) / .5) ** 2)) * (np.abs(rel[:, 0]) > 1.02); red = np.clip(red + ear * .8, 0, 1)
    dark = np.clip(G(.46, -.24, .24, .09) * .8 + G(.30, -.08, .10, .14) * .7 + G(.5, .12, .28, .10) * .35, 0, 1)
    beard = np.clip((1 / (1 + np.exp((rel[:, 2] + 1.0) * 9)))  * (rel[:, 2] > -2.4) * (rel[:, 1] < 1.0) , 0, 1)
    beard = beard * (1 - np.exp(-((rel[:, 0] / .42) ** 2 + ((rel[:, 2] + 1.24) / .10) ** 2)))
    ca = me.color_attributes.new('skinmask', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.stack([red, dark, beard, np.ones(nv)], 1).ravel().astype('f'))
    ln = np.interp(rel[:, 1], [-.6, -.1, .35, .85, 1.25, 1.7, 2.8], [hair.get('front', .98) + .12, hair.get('front', .98), hair.get('temple', .5), .18, -.35, -1., -1.])
    sc = 1 / (1 + np.exp(-(rel[:, 2] - ln - .03) * 14)); sc *= 1 - np.clip(ear * 1.5, 0, 1)
    sa = me.attributes.new('scalp', 'FLOAT', 'POINT'); sa.data.foreach_set('value', sc.astype('f'))
    ra = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); ra.data.foreach_set('vector', co.ravel().astype('f'))
    me.materials.clear(); me.materials.append(skin_material(name + '_skin', scalpc=tuple(np.array(hair['color']) * .9), **skin))
    tm = simple(name + '_teeth', (.52, .47, .38), .25, Subsurface_Weight=.4, Subsurface_Scale=.003); me.materials.append(tm)
    tg = simple(name + '_tongue', (.28, .07, .06), .35, Subsurface_Weight=.5, Subsurface_Scale=.005); me.materials.append(tg)
    # keep body + teeth + tongue visible
    keep = vg_body.copy(); tset = np.zeros(nv, bool); toset = np.zeros(nv, bool)
    for n in grp:
        if n.startswith('helper') and 'teeth' in n: tset[gv(n)] = True
        if n.startswith('helper') and 'tongue' in n: toset[gv(n)] = True
    keep |= tset | toset
    if head_only: keep &= rel[:, 2] > -3.55 + .55 * np.clip(np.abs(rel[:, 0]) - .8, 0, 1)
    vis = b.vertex_groups.new(name='visible'); vis.add([int(i) for i in np.where(keep)[0]], 1, 'ADD')
    for md in b.modifiers:
        if md.type == 'MASK': md.vertex_group = 'visible'
    pl = me.polygons; mi = np.zeros(len(pl), int); lv = [tuple(p.vertices) for p in pl]
    for i, vs in enumerate(lv):
        if all(tset[v] for v in vs): mi[i] = 1
        elif all(toset[v] for v in vs): mi[i] = 2
    pl.foreach_set('material_index', mi.astype('i')); pl.foreach_set('use_smooth', np.ones(len(pl), bool))
    sub = b.modifiers.new('sub', 'SUBSURF'); sub.levels = 0; sub.render_levels = 2
    # ---- shape key deltas for binding
    kb = me.shape_keys.key_blocks; deltas = {}
    for u in UNITS:
        a = np.empty(nv * 3); kb[u].data.foreach_get('co', a); deltas[u] = a.reshape(-1, 3) - co
    C.deltas = deltas
    faces = [vs for vs in lv if all(vg_body[v] for v in vs)]
    headf = [vs for vs in faces if rel[vs[0], 2] > -2.6]
    bvh = BVHTree.FromPolygons([Vector(c) for c in co], headf); C.bvh = bvh; C.headf = headf; C.faces = faces
    fn = np.array([np.cross(co[f[2]] - co[f[0]], co[f[3 if len(f) > 3 else 1]] - co[f[1]]) for f in headf]); fa = np.linalg.norm(fn, axis=1); fn /= fa[:, None] + 1e-12
    if (fn[:, 1] * (rel[[f[0] for f in headf], 1])).sum() < 0: fn = -fn
    C.fn, C.fa = fn, fa
    hf = np.array([f if len(f) == 4 else (*f, f[2]) for f in headf])
    cen = rel[hf].mean(1)
    def sample(w, n):
        p = w * fa; idx = rs.choice(len(hf), n, p=p / p.sum()); u, v = rs.rand(n, 1), rs.rand(n, 1)
        q = co[hf[idx]]; pts = (q[:, 0] * (1 - u) + q[:, 1] * u) * (1 - v) + (q[:, 3] * (1 - u) + q[:, 2] * u) * v
        W = np.concatenate([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 1)
        return pts, fn[idx], hf[idx], W
    def curves(nm, strands, rad, mat, roots=None):
        """strands: (n, k, 3); roots:(vidx,W) for shape binding -> as ribbon mesh with shape keys, else hair curves"""
        n, k, _ = strands.shape
        cu = bpy.data.hair_curves.new(nm); cu.add_curves([k] * n)
        cu.position_data.foreach_set('vector', strands.reshape(-1, 3).astype('f').ravel())
        t = np.linspace(0, 1, k); rr = np.outer(rs.uniform(.7, 1.2, n), rad * (1 - .75 * t ** 2)); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', rr.ravel().astype('f'))
        o = bpy.data.objects.new(nm, cu); bpy.context.collection.objects.link(o); cu.materials.append(mat); return o
    def ribbons(nm, strands, rad, mat, roots):
        """3-sided tubes with shape keys following the face"""
        n, k, _ = strands.shape; t = np.linspace(0, 1, k)
        tan = np.gradient(strands, axis=1); tan /= np.linalg.norm(tan, axis=2, keepdims=True) + 1e-12
        up = np.array([.31, .52, .79]); s1 = np.cross(tan, up); s1 /= np.linalg.norm(s1, axis=2, keepdims=True) + 1e-12; s2 = np.cross(tan, s1)
        V = []; r = (rad * (1 - .85 * t))[None, :, None]
        for a in (0, 2.094, 4.189): V.append(strands + r * (math.cos(a) * s1 + math.sin(a) * s2))
        V = np.stack(V, 2).reshape(-1, 3)
        F = []
        for i in range(n):
            for j in range(k - 1):
                o0 = (i * k + j) * 3
                for a in range(3): F.append((o0 + a, o0 + (a + 1) % 3, o0 + 3 + (a + 1) % 3, o0 + 3 + a))
        m = bpy.data.meshes.new(nm); m.from_pydata(V.tolist(), [], F); m.materials.append(mat); o = bpy.data.objects.new(nm, m); bpy.context.collection.objects.link(o)
        m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); o.shape_key_add(name='Basis')
        vi, W = roots; W = np.asarray(W)
        for u in UNITS:
            dl = (deltas[u][vi] * W[:, :, None]).sum(1)
            if np.abs(dl).max() < 1e-6: continue
            sk = o.shape_key_add(name=u); sk.data.foreach_set('co', (V + np.repeat(dl, k * 3, 0)).ravel()); sk.value = 0
            dr = sk.driver_add('value').driver; dr.type = 'AVERAGE'; va = dr.variables.new(); va.targets[0].id_type = 'KEY'; va.targets[0].id = me.shape_keys
            va.targets[0].data_path = f'key_blocks["{u}"].value'
        return o
    C.sample, C.curves, C.ribbons, C.cen, C.rel = sample, curves, ribbons, cen, rel
    # ---- eyes
    C.eyes = []
    em = eye_material(name + '_eye', iris)
    for s, (c, r) in enumerate(zip(ec, er)):
        r = r * 1.0; V, F, A = [], [], []; nr, nt_ = 40, 48
        for i in range(nr + 1):
            a = (i / nr) ** 1.35 * math.pi
            bulge = 1 + .055 * max(0, 1 - (a / .52) ** 2)
            for j in range(nt_):
                th = 2 * math.pi * j / nt_
                V.append((math.sin(a) * math.cos(th) * r * bulge, -math.cos(a) * r * bulge, math.sin(a) * math.sin(th) * r * bulge)); A.append((a, th, 0))
        for i in range(nr):
            for j in range(nt_): F.append((i * nt_ + j, i * nt_ + (j + 1) % nt_, (i + 1) * nt_ + (j + 1) % nt_, (i + 1) * nt_ + j))
        m = bpy.data.meshes.new(f'{name}_eye{s}'); m.from_pydata(V, [], F); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
        if m.polygons[len(F) // 2].normal.dot(m.polygons[len(F) // 2].center) < 0: m.flip_normals()
        at = m.attributes.new('eyeuv', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', np.array(A, 'f').ravel()); m.materials.append(em)
        o = bpy.data.objects.new(f'{name}_eye{s}', m); o.location = c; bpy.context.collection.objects.link(o); C.eyes.append(o)
        dd = np.linalg.norm(co - np.array(c), axis=1) / r; g = b.vertex_groups.new(name=f'lid{s}'); g.add([int(i) for i in np.where(vg_body & (dd > .95) & (dd < 1.5) & (co[:, 1] < c[1] + .1 * r))[0]], 1, 'ADD')
        lm_ = me.attributes.get('lidm') or me.attributes.new('lidm', 'FLOAT', 'POINT'); ar = np.zeros(len(me.vertices), 'f'); lm_.data.foreach_get('value', ar); ar = np.maximum(ar, np.clip((1.42 - dd) / .3, 0, 1) * (co[:, 1] < c[1])); lm_.data.foreach_set('value', ar.astype('f'))
        w = b.modifiers.new(f'lidwrap{s}', 'SHRINKWRAP'); w.target = o; w.vertex_group = g.name; w.wrap_method = 'NEAREST_SURFACEPOINT'; w.wrap_mode = 'OUTSIDE'; w.offset = .00055
    # ---- brows
    hm = hair_material(name + '_hair', hair['color'], hair.get('rough', .32)); C.hairmat = hm
    bm = hair_material(name + '_brow', tuple(np.array(hair['color']) * hair.get('brow_dark', .9)), .4)
    w = np.exp(-(((cen[:, 2] - (.36 + hair.get('brow_z', 0)) - .10 * np.sin(np.clip((np.abs(cen[:, 0]) - .15) / .75, 0, 1) * math.pi * .8)) / hair.get('brow_w', .055)) ** 2)) * (np.abs(cen[:, 0]) > .17) * (np.abs(cen[:, 0]) < .88) * (cen[:, 1] < .6)
    nb = hair.get('brow_n', 620)
    P, Nn, vi, W = sample(w + 1e-9 * 0, nb * 3)
    rp = (P - mid) / ipd; ax = np.abs(rp[:, 0]); arc = .36 + hair.get('brow_z', 0) + .10 * np.sin(np.clip((ax - .15) / .75, 0, 1) * math.pi * .8)
    wid = hair.get('brow_w', .055) * np.clip(1.25 - 1.0 * np.clip((ax - .3) / .55, 0, 1), .25, 1.2)
    ok = (np.abs(rp[:, 2] - arc) < wid) & (ax > .19) & (ax < .86); P, Nn, vi, W = P[ok][:nb], Nn[ok][:nb], vi[ok][:nb], W[ok][:nb]
    sg = np.sign(P[:, :1]); rp = (P - mid) / ipd; f = np.clip((np.abs(rp[:, :1]) - .2) / .3, 0, 1)
    dirv = np.concatenate([sg * (.35 + .75 * f), np.zeros_like(sg), .95 - 1.05 * f], 1) + rs.normal(0, .16, P.shape); dirv -= (dirv * Nn).sum(1, keepdims=True) * Nn
    dirv /= np.linalg.norm(dirv, axis=1, keepdims=True); L = ipd * rs.uniform(.09, .16, (len(P), 1)); k = 5; t = np.linspace(0, 1, k)[None, :, None]
    S = P[:, None] + dirv[:, None] * L[:, None] * t + Nn[:, None] * L[:, None] * (.28 * t * (1 - .6 * t)) - Nn[:, None] * .0003
    C.brows = ribbons(name + '_brows', S, 5.5e-5 * hair.get('brow_r', 1), bm, (vi, W))
    # ---- lashes: grow from helper eyelash strips
    LS, LV, LW = [], [], []
    for gname in [g for g in grp if 'eyelashes' in g]:
        ids = gv(gname); side = ec[0] if co[ids, 0].mean() * ec[0][0] > 0 else ec[1]
        upper = co[ids, 2].mean() > side[2]
        ls = set(ids.tolist()); eds = {}
        for vs in lv:
            if all(v in ls for v in vs):
                # quads: root edge = the two verts nearest the eyeball centre
                dd = sorted(vs, key=lambda v: np.linalg.norm(co[v] - side)); eds[tuple(sorted(dd[:2]))] = dd
        for (a, bb), dd in eds.items():
            for _ in range(5 if upper else 3):
                q = rnd.random(); root = co[a] * (1 - q) + co[bb] * q; tipd = (co[dd[2]] + co[dd[3]] if len(dd) > 3 else co[dd[2]] * 2) / 2 - root
                tipd = tipd / (np.linalg.norm(tipd) + 1e-9); ln = ipd * (.13 if upper else .07) * rnd.uniform(.6, 1.05) * hair.get('lash', 1)
                tt = np.linspace(0, 1, 5)[:, None]; cv = np.array([0, 0, 1.0 if upper else -1.0])
                LS.append(root + tipd * ln * tt + cv * ln * .45 * tt ** 2 + rs.normal(0, .05, 3) * ln * tt); LV.append((a, bb)); LW.append((1 - q, q))
    if LS:
        C.lashes = ribbons(name + '_lashes', np.array(LS), 4.5e-5, bm, (np.array(LV), np.array(LW)))
    C.hairopts = hair
    if hair.get('style'): C.hair = STYLES[hair['style']](C, hair, rs)
    C.parts = [b] + C.eyes + [C.brows] + ([C.lashes] if LS else []) + ([C.hair] if hair.get('style') else [])
    bpy.context.view_layer.update()
    if rig:
        for o in C.parts[1:]:
            wm = o.matrix_world.copy(); o.parent = C.rig; o.parent_type = 'BONE'; o.parent_bone = 'head'
            bpy.context.view_layer.update(); o.matrix_world = wm
    return C

def _scalp(C, low_back=-1.15, front=.98, temple=.55):
    """scalp weight on head faces, hairline in ipd units"""
    c = C.cen; ax = np.abs(c[:, 0]); y = c[:, 1]
    # hairline height as function of depth: high in front, dropping at temples, behind ears to the nape
    line = np.interp(y, [-.6, -.1, .35, .85, 1.25, 1.7, 2.8], [front + .12, front, temple, .18, -.35, low_back, low_back])
    line = line + .10 * np.cos(ax * 3) * (y < .1)
    s = 1 / (1 + np.exp(-(c[:, 2] - line) * 26))
    earz = np.exp(-(((ax - 1.2) / .2) ** 2 + ((c[:, 2] + .3) / .45) ** 2 + ((y - 1.05) / .28) ** 2)); s = s * (1 - np.clip(earz * 1.6, 0, 1))
    return np.where(s < .03, 0, s)

def _push(C, S, off):
    """keep strand points outside the skull"""
    n, k, _ = S.shape; F = S.reshape(-1, 3)
    for i in range(len(F)):
        if i % k == 0: continue
        q = Vector(F[i]); loc, nn, idx, dist = C.bvh.find_nearest(q)
        if loc is None: continue
        no = Vector(C.fn[idx]); sd = (q - loc).dot(no); need = off * (1 + (i * 7919 % 97) / 60)
        if sd < need: F[i] = np.array(q + no * (need - sd))
    return F.reshape(n, k, 3)

def style_short(C, h, rs):
    """man / boy: short, combed to the side, natural clumping"""
    n = h.get('n', 14000); P, Nn, vi, W = C.sample(_scalp(C, h.get('low', -1.0), h.get('front', .98), h.get('temple', .5)), n); r = (P - C.mid) / C.ipd
    top = np.clip((r[:, 2:3] - .4) / .9, 0, 1); part = h.get('part', .45)
    side = np.where(r[:, :1] > part, 1., -1.)
    comb = np.concatenate([side * .9 * top, .55 * top * (r[:, 1:2] > .2) - .15 * top + .35 * (1 - top), -.95 * (1 - top) + .12 * top], 1)
    cl = np.floor(P / (C.ipd * .16)); hsh = np.sin((cl * [12.9, 78.2, 37.7]).sum(1)) * 43758.5; hsh -= np.floor(hsh)
    comb += np.stack([np.sin(hsh * 40), np.cos(hsh * 71), np.sin(hsh * 97)], 1) * h.get('mess', .25) + rs.normal(0, .07, P.shape)
    comb -= .85 * (comb * Nn).sum(1, keepdims=True) * Nn; comb /= np.linalg.norm(comb, axis=1, keepdims=True)
    L = C.ipd * (h.get('lt', .62) * top + h.get('ls', .22) * (1 - top)) * rs.uniform(.65, 1.1, (n, 1)); k = 7; t = np.linspace(0, 1, k)[None, :, None]
    S = P[:, None] + comb[:, None] * L[:, None] * t + Nn[:, None] * L[:, None] * (.62 * t * (1 - t * .55)) + np.array([0, 0, -1.]) * L[:, None] * .22 * t ** 2
    return C.curves(C.name + '_hair', _push(C, S, .0012), h.get('rad', 9e-5), C.hairmat)

def style_lying(C, h, rs):
    """woman lying on her back: long hair swept off the forehead, falling back over the pillow. 'down' is +y in rest space"""
    n = h.get('n', 16000); P, Nn, vi, W = C.sample(_scalp(C, -1.0, h.get('front', 1.0), .55), n); r = (P - C.mid) / C.ipd; k = 14
    cl = np.floor(P / (C.ipd * .15)); hs = np.sin((cl * [12.9, 78.2, 37.7]).sum(1)) * 43758.5; hs -= np.floor(hs)
    sg = np.where(r[:, 0] + rs.normal(0, .05, n) > h.get('part', .12), 1., -1.)
    S = np.zeros((n, k, 3)); S[:, 0] = P; q = P.copy(); L = C.ipd * h.get('len', 4.4) * rs.uniform(.6, 1.05, n) * (0.85 + .3 * hs); st = L / (k - 1)
    d = Nn * .45 + np.stack([sg * .55, .55 + 0 * sg, .55 * np.ones(n)], 1)
    ydn = C.mid[1] + C.ipd * h.get('pillow', 3.12)
    for i in range(1, k):
        tt = i / k; rr = (q - C.mid) / C.ipd
        g = np.stack([sg * (.55 + .5 * tt + .35 * np.sin(hs * 30)), np.full(n, 1.15), .55 - .9 * tt * np.sin(hs * 17 + 1) + .2 * np.sin(6 * tt + hs * 20)], 1)
        d = .62 * d + .38 * g + rs.normal(0, .035, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); q = q + d * st[:, None]
        lim = ydn - C.ipd * (.02 + .16 * hs * (1 - tt * .4)); hit = q[:, 1] > lim; q[hit, 1] = lim[hit]; d[hit, 1] = 0
        S[:, i] = q
        S[:, i - 1:i + 1] = _push(C, S[:, i - 1:i + 1].copy(), .0022); q = S[:, i].copy()
    return C.curves(C.name + '_hair', S, h.get('rad', 9e-5), C.hairmat)
STYLES = dict(short=style_short, lying=style_lying)

def pose_face(C, **kw):
    kb = C.body.data.shape_keys.key_blocks
    for k, v in kw.items(): kb[k.replace('_', '-')].value = v

def order_mods(C):
    b = C.body
    for n in ('lidwrap0', 'lidwrap1', 'sub'): b.modifiers.move(b.modifiers.find(n), len(b.modifiers) - 1)
def look(C, target):
    hb = C.rig.pose.bones['head']; R = (C.rig.matrix_world.to_3x3() @ hb.matrix.to_3x3() @ hb.bone.matrix_local.to_3x3().inverted()).normalized(); kb = C.body.data.shape_keys.key_blocks
    for e, sd in zip(C.eyes, ('left', 'right')):
        c = e.matrix_world.translation; q = R.inverted() @ (Vector(target) - c); dn = math.degrees(math.atan2(q.z, math.hypot(q.x, q.y))); ya = math.degrees(math.atan2(q.x, -q.y))
        # soft limits of a living eye, and the upper lid follows the gaze down
        dn = 24 * math.tanh(dn / 24) if dn < 0 else 20 * math.tanh(dn / 20); dn = max(dn, -17); ya = 28 * math.tanh(ya / 28); a, b = math.radians(dn), math.radians(ya); dv = R @ Vector((math.sin(b) * math.cos(a), -math.cos(b) * math.cos(a), math.sin(a)))
        k = kb[f'eye-{sd}-closure']; k.value = min(1, k.value + (1 - k.value) * .20 * max(0, -dn - 3) / 14)
        e.rotation_mode = 'QUATERNION'
        m = Vector((0, -1, 0)).rotation_difference(dv).to_matrix().to_4x4(); m.translation = c; e.matrix_world = m

CAST = {
 'emile': dict(macro=dict(gender=1., age=.60, muscle=.55, weight=.42, height=.55, proportions=.6),
   details={'head/head-age-incr': .35, 'head/head-rectangular': .45, 'nose/nose-hump-incr': .5, 'nose/nose-scale-vert-incr': .3, 'nose/nose-point-down': .2, 'cheek/*-cheek-volume-decr': .55, 'cheek/*-cheek-bones-incr': .35,
            'eyes/*-eye-bag-incr': .6, 'eyes/*-eye-scale-decr': .15, 'chin/chin-width-decr': .1, 'chin/chin-cleft-incr': .2, 'mouth/mouth-scale-vert-decr': .35, 'mouth/mouth-laugh-lines-in': .5, 'eyebrows/eyebrows-trans-down': .3, 'ears/*-ear-scale-incr': .2, 'forehead/forehead-temple-decr': .3},
   skin=dict(base=(.46, .275, .195), flush=(.42, .145, .105), lips=(.34, .135, .11), age=.8, stubble=.62, oily=.40),
   hair=dict(style='short', color=(.022, .013, .009), n=26000, lt=.80, ls=.30, mess=.32, brow_n=800, brow_w=.066, brow_z=-.03), iris=(.10, .062, .03), seed=3),
 'jeanne': dict(macro=dict(gender=0., age=.545, muscle=.4, weight=.36, height=.5, proportions=.75),
   details={'head/head-oval': .55, 'nose/nose-hump-incr': .15, 'nose/nose-scale-horiz-decr': .35, 'nose/nose-point-width-decr': .3, 'cheek/*-cheek-volume-decr': .4, 'cheek/*-cheek-bones-incr': .45, 'eyes/*-eye-bag-incr': .3, 'eyes/*-eye-scale-incr': .12,
            'mouth/mouth-lowerlip-volume-incr': .2, 'mouth/mouth-scale-horiz-incr': .15, 'chin/chin-width-decr': .25, 'eyebrows/eyebrows-angle-up': .15, 'neck/neck-scale-horiz-decr': .3},
   skin=dict(base=(.56, .375, .295), flush=(.50, .20, .16), lips=(.42, .16, .145), age=.35, pale=.25, oily=.42),
   hair=dict(style='lying', color=(.034, .016, .009), n=30000, brow_n=520, brow_w=.042, brow_r=.85, lash=1.1), iris=(.075, .105, .10), seed=11),
 'mathieu': dict(macro=dict(gender=.85, age=.19, muscle=.45, weight=.36, height=.5, proportions=.6),
   details={'nose/nose-point-up': .2, 'ears/*-ear-wing-incr': .35, 'cheek/*-cheek-volume-decr': .2, 'eyes/*-eye-bag-incr': .2},
   skin=dict(base=(.60, .405, .315), flush=(.55, .235, .185), lips=(.46, .19, .17), age=.0, pale=.1, oily=.45),
   hair=dict(style='short', color=(.115, .062, .030), n=26000, lt=1.0, ls=.52, mess=.5, brow_n=420, brow_w=.05, brow_r=.8, lash=1.05, front=.90, part=-.4), iris=(.10, .14, .17), seed=23),
 'perrin': dict(macro=dict(gender=0., age=.73, muscle=.45, weight=.5, height=.45, proportions=.4),
   details={'head/head-age-incr': .4, 'nose/nose-scale-horiz-incr': .2, 'eyes/*-eye-bag-incr': .6, 'chin/chin-width-incr': .2},
   skin=dict(base=(.52, .33, .25), flush=(.52, .17, .13), lips=(.36, .15, .13), age=.95, oily=.42),
   hair=dict(style='short', color=(.10, .08, .065), n=22000, lt=1.1, ls=.8, mess=.05, brow_n=360, brow_w=.045), iris=(.08, .06, .035), seed=31),
}
def cast(n, **over):
    c = {**CAST[n], **over}; C = build(n, c['macro'], c['details'], c['skin'], c['hair'], c['iris'], c['seed'], head_only=n in ('jeanne', 'mathieu')); order_mods(C); print([m.name for m in C.body.modifiers]); return C
