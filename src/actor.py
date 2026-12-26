"""Clothing + posing for full-body characters."""
import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
import setd
def dominant(C):
    me = C.body.data; bones = {b.name for b in C.rig.data.bones}; gi = {g.index: g.name for g in C.body.vertex_groups if g.name in bones}
    out = []
    for v in me.vertices:
        best, w = '', 0
        for g in v.groups:
            if g.group in gi and g.weight > w: best, w = gi[g.group], g.weight
        out.append(best)
    return out
def garment(C, name, sel, mat, off, smooth=6, fold=.004, fold_s=9., seed=0, thick=.004, extra=None, subs=2):
    me = C.body.data; co = C.co; sel = sel.copy(); bd = np.zeros(len(co), bool); bd[C.gv('body')] = True; adj = {}
    for f in C.faces:
        if bd[f[0]]:
            for a, b in zip(f, f[1:] + f[:1]): adj.setdefault(a, set()).add(b); adj.setdefault(b, set()).add(a)
    seen = set()
    for v0 in adj:                      # close small islands of unselected skin -> no holes in the cloth
        if sel[v0] or v0 in seen: continue
        comp, st = [v0], [v0]; seen.add(v0)
        while st:
            for q in adj[st.pop()]:
                if not sel[q] and q not in seen: seen.add(q); comp.append(q); st.append(q)
        if len(comp) < 90: sel[comp] = True; print('closed', name, len(comp))
    F = [f for f in C.faces if all(sel[v] for v in f)]; used = sorted({v for f in F for v in f}); mp = {v: i for i, v in enumerate(used)}
    V = co[used].copy(); FF = [tuple(mp[v] for v in f) for f in F]; n = len(V)
    nb = [set() for _ in range(n)]; ec = {}
    for f in FF:
        for a, b in zip(f, f[1:] + f[:1]): nb[a].add(b); nb[b].add(a); e = (min(a, b), max(a, b)); ec[e] = ec.get(e, 0) + 1
    border = np.zeros(n, bool)
    for (a, b), c in ec.items():
        if c == 1: border[a] = border[b] = True
    idx = [np.array(list(s)) for s in nb]
    def nrm(V):
        N = np.zeros_like(V)
        for f in FF: q = np.cross(V[f[2]] - V[f[0]], V[f[3 % len(f)]] - V[f[1]]); N[list(f)] += q
        return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
    N0 = nrm(V)
    for _ in range(smooth): V = np.array([V[i] if border[i] else V[i] * .5 + V[idx[i]].mean(0) * .5 for i in range(n)])
    bidx = [np.array([j for j in s if border[j] and ec.get((min(i, j), max(i, j)), 0) == 1]) if border[i] else None for i, s in enumerate(nb)]
    for _ in range(12): V = np.array([V[i] * .5 + V[bidx[i]].mean(0) * .5 if border[i] and len(bidx[i]) else V[i] for i in range(n)])
    N1 = nrm(V)
    if (N1 * N0).sum() < 0: N1 = -N1
    o_ = np.broadcast_to(off(V) if callable(off) else off, n); V = V + N1 * o_[:, None]
    if extra: V = extra(V, N1)
    m = bpy.data.meshes.new(name); m.from_pydata(V.tolist(), [], FF); m.materials.append(mat); m.polygons.foreach_set('use_smooth', np.ones(len(FF), bool)); o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    ra = m.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); ra.data.foreach_set('vector', V.ravel().astype('f'))
    bones = {b.name for b in C.rig.data.bones}; vg = {}
    for i, v in enumerate(used):
        for g in me.vertices[v].groups:
            nm = C.body.vertex_groups[g.group].name
            if nm in bones: vg.setdefault(nm, []).append((i, g.weight))
    for nm, l in vg.items():
        g = o.vertex_groups.new(name=nm)
        for i, w in l: g.add([i], w, 'REPLACE')
    o.parent = C.rig; a = o.modifiers.new('arm', 'ARMATURE'); a.object = C.rig
    sm = o.modifiers.new('sm', 'SMOOTH'); sm.factor = .5; sm.iterations = 7
    s = o.modifiers.new('sub', 'SUBSURF'); s.levels = 0; s.render_levels = subs
    if fold:
        for k, (sc, st) in enumerate(((1 / fold_s, fold), (1 / fold_s / 2.7, fold * .45))):
            t = bpy.data.textures.new(f'{name}f{k}', 'CLOUDS'); t.noise_scale = sc; t.noise_depth = 2; t.noise_type = 'SOFT_NOISE'
            d = o.modifiers.new(f'd{k}', 'DISPLACE'); d.texture = t; d.strength = st * 2.4; d.mid_level = .5; d.texture_coords = 'LOCAL'
    so = o.modifiers.new('sol', 'SOLIDIFY'); so.thickness = thick; so.offset = -1; so.use_rim = True
    # hide body under garment (shrink) -> mask via vertex group
    return o, used
def dress(C, style='emile'):
    dom = dominant(C); co = C.co; H = co[:, 2].max(); m = setd.mats(); z = co[:, 2]; C.dom = dom
    hand = np.array([d.startswith(('wrist', 'finger', 'metacarpal')) for d in dom]); arm = np.array([d.startswith(('upperarm', 'lowerarm', 'shoulder', 'clavicle')) for d in dom])
    head = np.array([d.startswith(('head', 'neck', 'jaw', 'eye', 'tongue', 'oris', 'orbicularis', 'levator', 'oculi', 'risorius', 'temporalis', 'special')) for d in dom]); leg = np.array([d.startswith(('upperleg', 'lowerleg')) for d in dom]); foot = np.array([d.startswith(('foot', 'toe')) for d in dom])
    neckb = C.mid[2] - C.ipd * 3.05; hip = H * .485; body = np.zeros(len(co), bool); body[C.gv('body')] = True
    rn = np.linalg.norm((co - np.array([0, C.mid[1] + C.ipd * 1.75, 0]))[:, :2], axis=1)
    lim = neckb + np.where(co[:, 1] < C.mid[1] + C.ipd * 1.75 - .02, -.004, .07)
    torso = ~hand & (~head | ((z < lim) & (rn > .052))) & ~leg & ~foot & body; neck_ok = (z < neckb - .005) | ((rn > .066) & (z < lim)) | arm
    sw = (torso | (leg & body & (z > hip - .06))) & (z > hip - .06) & neck_ok | (arm & body)
    if style == 'emile':
        k = setd.m_knit('knit', (.105, .092, .080)); S, u = garment(C, C.name + '_sweater', sw, k, lambda V: .013 + .012 * np.exp(-((V[:, 2] - H * .58) / .10) ** 2) * (np.abs(V[:, 0]) < .3), 10, .010, 9, thick=.006)
        shirt = setd.m_cloth('shirt', (.44, .43, .40), 1400, .9)
        r = np.linalg.norm((co - np.array([0, C.mid[1] + C.ipd * 1.75, 0]))[:, :2], axis=1); cs = body & (z > neckb - .06) & (z < np.maximum(lim - .02, neckb + .012)) & (r < .125)
        collar, _ = garment(C, C.name + '_collar', cs, k, .013, 8, .003, 12, thick=.007)
        C.garm = [S, collar]; tcol = (.055, .052, .055)
    else:
        k = snowy(setd.m_cloth('cape', (.030, .034, .055), 700, .95, sheen=.5)); S, u = garment(C, C.name + '_cape', sw, k, lambda V: .022 + .035 * np.clip((H * .8 - V[:, 2]) / .2, 0, 1), 60, .012, 6, thick=.005)
        r = np.linalg.norm((co - np.array([0, C.mid[1] + C.ipd * 1.75, 0]))[:, :2], axis=1); cs = body & (z > neckb - .035) & (z < neckb + .04) & (r < .095); wh = setd.m_cloth('white', (.62, .62, .60), 1200, .9)
        collar, _ = garment(C, C.name + '_collar', cs, wh, lambda V: .014, 4, .002, 12, thick=.003); C.garm = [S, collar]; tcol = (.035, .038, .055)
    tr = body & ~hand & ~arm & (z < hip + .09) & (z > .075) & ~foot
    T, _ = garment(C, C.name + '_trousers', tr, setd.m_cloth(C.name + 'tr', tcol, 800, .95), lambda V: .010 + .016 * np.clip((H * .45 - V[:, 2]) / .3, 0, 1), 8, .010, 8, thick=.004)
    bt, _ = garment(C, C.name + '_boots', body & (z < .17) & (foot | leg), setd.mats()['leather'], .020, 22, .001, 20, thick=.003); C.garm += [T, bt]
    vis = C.body.vertex_groups['visible']; hide = [int(i) for i in np.where((sw & (z < neckb - .02) & ~np.array([d.startswith('lowerarm02') for d in dom])) | (arm & ~np.array([d.startswith('lowerarm02') for d in dom])) | (z < hip + .06) & ~hand)[0]]; vis.remove(hide)
    return C
def snowy(m):
    nt = m.node_tree; L = nt.links; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); g = nt.nodes.new('ShaderNodeNewGeometry'); s = nt.nodes.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], s.inputs[0]); t = nt.nodes.new('ShaderNodeTexCoord')
    def nz(sc, d): n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = sc; n.inputs['Detail'].default_value = d; n.inputs['Roughness'].default_value = .75; L.new(t.outputs['Object'], n.inputs['Vector']); return n.outputs[0]
    def mt(op, a, b): n = nt.nodes.new('ShaderNodeMath'); n.operation = op; [L.new(v, n.inputs[i]) if hasattr(v, 'links') else setattr(n.inputs[i], 'default_value', v) for i, v in enumerate((a, b))]; return n.outputs[0]
    v = mt('ADD', mt('ADD', mt('MULTIPLY', s.outputs[2], .42), mt('MULTIPLY', nz(26, 4), .55)), mt('MULTIPLY', nz(420, 2), .55)); r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .79; r.color_ramp.elements[1].position = .90; L.new(v, r.inputs[0])
    old = p.inputs['Base Color'].links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(r.outputs[0], mx.inputs[0]); L.new(old, mx.inputs[6]); mx.inputs[7].default_value = (.78, .82, .88, 1); L.new(mx.outputs[2], p.inputs['Base Color']); return m
def pb(C, n): return C.rig.pose.bones[n]
def rot(C, bone, axis, deg):
    """rotate a pose bone about an armature-space axis (at rest orientation), composable"""
    b = pb(C, bone); b.rotation_mode = 'QUATERNION'; ax = b.bone.matrix_local.to_3x3().inverted() @ Vector(axis); b.rotation_quaternion = b.rotation_quaternion @ Quaternion(ax, math.radians(deg))
def clear(C):
    for b in C.rig.pose.bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
def ik(C, side, target_obj, pole=None, bone='lowerarm02', n=4, pole_angle=0):
    b = pb(C, f'{bone}.{side}'); c = b.constraints.new('IK'); c.target = target_obj; c.chain_count = n; c.use_tail = True; c.iterations = 80
    if pole: c.pole_target = pole; c.pole_angle = math.radians(pole_angle)
    return c
def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; o.empty_display_size = .03; bpy.context.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def curl(C, side, deg, thumb=20, spread=0):
    for f in range(2, 6):
        for j, k in ((1, .8), (2, 1.15), (3, .7)):
            b = pb(C, f'finger{f}-{j}.{side}'); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion((1, 0, 0), math.radians(deg * k))
    for j, k in ((1, .4), (2, 1.), (3, .8)):
        b = pb(C, f'finger1-{j}.{side}'); b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = Quaternion((1, 0, 0), math.radians(thumb * k))

def place(C, x, y, z=0, yaw=90):
    C.rig.location = (x, y, z); C.rig.rotation_euler = (0, 0, math.radians(yaw)); C.yaw = yaw
def hand_empty(C, side, name, loc, d1, n1, parent=None):
    """empty whose rotation puts the hand along d1 with the palm facing n1 (world)"""
    B = C.rig.data.bones; s = side; w = B[f'wrist.{s}']; rest = C.rig.matrix_world.to_3x3().normalized()
    d0 = (B[f'finger3-1.{s}'].head_local - w.head_local).normalized(); a = (B[f'finger2-1.{s}'].head_local - B[f'finger5-1.{s}'].head_local).normalized()
    n0 = d0.cross(a).normalized();
    if n0.z > 0: n0 = -n0            # rest palms face down-ish
    def fr(d, n): d = Vector(d).normalized(); n = (Vector(n) - d * Vector(n).dot(d)).normalized(); return Matrix((d, n, d.cross(n))).transposed()
    Q = fr(d1, n1) @ fr(d0, n0).inverted(); m = (Q @ w.matrix_local.to_3x3()).to_4x4(); m.translation = Vector(loc)
    e = empty(name, (0, 0, 0)); bpy.context.view_layer.update()
    if parent: e.parent = parent; e.matrix_parent_inverse = parent.matrix_world.inverted()
    e.matrix_world = m
    c = pb(C, f'wrist.{s}').constraints.new('COPY_ROTATION'); c.target = e; return e
def grip_handle(C, L, k, spread=.17):
    """both hands closed over the yoke of lung L"""
    bpy.context.view_layer.update(); h = L['H'].matrix_world.translation; C.gr = []
    for s, sy in (('L', 1), ('R', -1)):
        e = hand_empty(C, s, f'{C.name}_g{s}{k}', (h.x - .078, h.y + sy * spread, h.z + .045), (.93, -sy * .10, -.30), (.0, 0, -1), L['H'])
        ik(C, s, e); curl(C, s, 58, 34); C.gr.append(e)
def pump_pose(C, L, u, effort=1., x_off=-.60, head=0, headyaw=0, sag=0, wob=0):
    """u: 0 pushed, 1 pulled"""
    setd.set_pump(L, u); hx = L['P'].location.x + L['H'].location.x
    base = L['P'].location.x - setd.TL - .37
    lean = 27 - 17 * u + sag; keep = {b.name: 1 for b in ()}
    for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head', 'upperleg01.L', 'upperleg01.R', 'lowerleg01.L', 'lowerleg01.R', 'clavicle.L', 'clavicle.R'): pb(C, b).rotation_mode = 'QUATERNION'; pb(C, b).rotation_quaternion = (1, 0, 0, 0)
    for b, w in (('spine05', .30), ('spine04', .25), ('spine03', .2), ('spine02', .15), ('spine01', .10)): rot(C, b, (1, 0, 0), lean * w); rot(C, b, (0, 1, 0), wob * w)
    for b, w in (('neck01', .25), ('neck02', .25), ('head', .5)): rot(C, b, (1, 0, 0), (-lean * .55 + head) * w); rot(C, b, (0, 0, 1), headyaw * w)
    for s in 'LR': rot(C, 'clavicle.' + s, (0, 0, 1), (4 - 6 * u) * (1 if s == 'L' else -1))
    st = 15; rot(C, 'upperleg01.L', (1, 0, 0), -st - 4 * (1 - u)); rot(C, 'lowerleg01.L', (1, 0, 0), 9 + 6 * (1 - u)); rot(C, 'upperleg01.R', (1, 0, 0), st + 2 * u); rot(C, 'lowerleg01.R', (1, 0, 0), 7)
    C.rig.location.x = base + x_off - .10 * u; C.rig.location.z = -.022
def pump_u(ph):
    """ph 0..1 of the breathing cycle; inhale .0-.40, hold, exhale .46-.95"""
    ss = lambda t: t * t * (3 - 2 * t); ph %= 1.
    if ph < .38: return ss(ph / .38)
    if ph < .45: return 1.
    if ph < .93: return 1 - ss(min(1, (ph - .45) / .48)) ** .85
    return 0.

def lay(C, k):
    """lie patient C in lung k: neck through the collar, face up, crown toward +X"""
    B = Matrix(((0, 0, 1), (-1, 0, 0), (0, -1, 0)))   # local x->-y, y->-z, z->+x
    nk = Vector((0, C.mid[1] + C.ipd * 1.42, C.mid[2] - C.ipd * 2.62)); q = Vector((setd.LUNG[k] + .052, 0, setd.AXZ - .004)) - B @ nk
    m = B.to_4x4(); m.translation = q; C.rig.matrix_world = m; C.lay = k; bpy.context.view_layer.update()
def head_turn(C, yaw=0, pitch=0, roll=0):
    """yaw>0 toward local +x ; pitch>0 chin down"""
    for b, w in (('neck02', .25), ('neck03', .25), ('head', .5)):
        p = pb(C, b); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0)
        rot(C, b, (0, 0, 1), yaw * w); rot(C, b, (1, 0, 0), pitch * w); rot(C, b, (0, 1, 0), roll * w)
def headpos(C):
    bpy.context.view_layer.update(); a = C.eyes[0].matrix_world.translation; b = C.eyes[1].matrix_world.translation; return (a + b) / 2
