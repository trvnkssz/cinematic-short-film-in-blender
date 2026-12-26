import sys, math, os
import bpy, numpy as np
from mathutils import Vector, Matrix
import util, setd, chars, actor, timeline as TL
from actor import pump_u, rot, pb
VV = Vector; BT = 90
TR, SP = TL.mouth_tracks()
def ss(a, b, x): t = min(1, max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def hsh(n): x = math.sin(n * 127.1 + 311.7) * 43758.5453; return x - math.floor(x)
def sn(f, s, seed=0):      # smooth noise -1..1
    x = f / s + seed * 17.3; i = math.floor(x); t = x - i; t = t * t * (3 - 2 * t); return (hsh(i + seed * 91) * (1 - t) + hsh(i + 1 + seed * 91) * t) * 2 - 1
def lung_u(f):
    ph = (f % BT) / BT; u = pump_u(ph)
    if f < TL.POWER_CUT: return u, u
    if f < TL.B(20): v = pump_u((TL.POWER_CUT % BT) / BT) * (1 - ss(0, 70, f - TL.POWER_CUT)); return v, v
    if f < TL.B(22): return u, 0
    if f < TL.B(25): return 0, u
    if f < TL.B(39): return u, 0
    if f < TL.B(43): return 0, 0
    if f < TL.POWER_BACK: return 0, u
    if f < TL.SWITCH: return u, u
    return 0, u
def blink(f, seed, rate=80):
    v = 0
    for k in range(int(f // rate) - 1, int(f // rate) + 2):
        t0 = k * rate + hsh(k * 3.1 + seed) * rate * .75; d = f - t0
        if 0 <= d < 9: v = max(v, 1 - abs(d - 3.2) / 3.2 if d < 6.4 else 0)
    return max(0, v)
def face(C, f, mood=None, seed=1, lids=.18, sync=True, bl=True, gulp=0):
    """mood: dict of shape values (underscored names w/o side -> both sides)"""
    k = C.body.data.shape_keys.key_blocks; val = {n: 0. for n in chars.UNITS}
    for n, v in (mood or {}).items():
        n = n.replace('_', '-')
        if n in val: val[n] += v
        else:
            for s in ('left', 'right'):
                a, b = n.split('-', 1); val[f'{a}-{s}-{b}'] += v
    o, p, r, pr, c = TR[C.name][min(f, TL.TOTAL - 1)] if sync else (0,) * 5; sc = dict(jeanne=.80, emile=.9, mathieu=.8, perrin=.85)[C.name]
    val['mouth-open'] += o * sc * 1.05; val['mouth-pursing'] += p * .75; val['mouth-retraction'] += r * .55; val['mouth-protusion'] += pr * .7; val['mouth-compression'] += c * .55
    val['mouth-open'] += .035 * gulp
    b = blink(f, seed) if bl else 0; cl = min(1, lids + (1 - lids) * b)
    for s in ('left', 'right'): val[f'eye-{s}-closure'] = min(1, val[f'eye-{s}-closure'] + cl); val[f'eyebrows-{s}-inner-up'] += .06 * sn(f, 40, seed); val[f'eyebrows-{s}-down'] += .05 * b
    for n, v in val.items(): k[n].value = v
MOOD = dict(
 warm=dict(mouth_corner_puller=.28, eyebrows_inner_up=.15), smile=dict(mouth_corner_puller=.62, eye_slit=.35, eyebrows_up=.1), tender=dict(mouth_corner_puller=.14, eyebrows_inner_up=.35), fear=dict(eye_opened_up=.5, eyebrows_inner_up=.8, mouth_open=.10, mouth_depression=.2, nose_dilatation=.5),
 plain=dict(eyebrows_inner_up=.12), grave=dict(eyebrows_inner_up=.45, mouth_depression=.12, eyebrows_down=.1), strain=dict(eyebrows_down=.55, eye_slit=.35, nose_dilatation=.35, mouth_parling=.0, mouth_open=.07, eyebrows_inner_up=.3), desperate=dict(eyebrows_down=.35, eyebrows_inner_up=.75, mouth_depression=.3, eye_slit=.2, nose_dilatation=.4, mouth_open=.06),
 grief=dict(eyebrows_inner_up=1., eyebrows_down=.35, mouth_depression=.5, mouth_depression_retraction=.18, eye_slit=.4, mouth_open=.05, nose_dilatation=.3), hollow=dict(eyebrows_inner_up=.45, mouth_depression=.28, eye_slit=.12), weak=dict(eyebrows_inner_up=.3, mouth_open=.05), child=dict(eyebrows_inner_up=.25))
def mixm(a, b, t):
    a, b = MOOD[a], MOOD[b]; return {k: a.get(k, 0) * (1 - t) + b.get(k, 0) * t for k in set(a) | set(b)}

class Shot: pass
LAN_T = (-.35, -1.70, .78); LAN_A = (-3.02, -.12, 1.372); LAN_B = (1.40, -.12, 1.372); EB_X = .0
def world(state, lan, chars_='JMEP', tiltA=-43, tiltB=41):
    util.reset(); setd.M.clear(); setd.mats(); setd.room(); S = Shot(); S.A = setd.lung('A', tiltA); S.B = setd.lung('B', tiltB)
    if 'J' in chars_: S.J = chars.cast('jeanne'); actor.lay(S.J, 'A')
    if 'M' in chars_: S.M = chars.cast('mathieu'); actor.lay(S.M, 'B')
    if 'E' in chars_: S.E = chars.cast('emile'); actor.dress(S.E)
    setd.lights(state, lan); return S
def set_lungs(S, f): a, b = lung_u(f); setd.set_pump(S.A, a); setd.set_pump(S.B, b); return a, b
def upd(): bpy.context.view_layer.update()
def fill(loc, tgt, e, c, sz=.5): o = setd.lamp('fill', 'AREA', loc, e, c, (sz, sz), target=tgt); o.visible_glossy = True; return o
WARM, BLUE = (1, .66, .38), (.50, .68, 1.)
def patient(S, C, f, look, mood='plain', lids=.18, yaw=0, pitch=0, seed=1, ph_gain=1., eyes_n=1., **kw):
    u = lung_u(f)[0 if C.name == 'jeanne' else 1]
    actor.head_turn(C, yaw + 1.1 * sn(f, 70, seed), pitch - 1.3 * u * ph_gain + .8 * sn(f, 55, seed + 4), .8 * sn(f, 90, seed + 9)); m = MOOD[mood] if isinstance(mood, str) else mood
    m = dict(m); m['nose_dilatation'] = m.get('nose_dilatation', 0) + .35 * max(0, u - .2) * ph_gain; m['mouth_open'] = m.get('mouth_open', 0) + .045 * u * ph_gain
    face(C, f, m, seed, lids, **kw); upd(); t = VV(look); chars.look(C, t + .10 * eyes_n * VV((sn(f // 9 * 9, 27, seed), sn(f // 9 * 9, 31, seed + 3), 0)))
def seat(E, x, y, yaw, look=None):
    actor.clear(E); actor.place(E, x, y, -.435, yaw)
    for s, sg in (('L', 1), ('R', -1)):
        rot(E, 'upperleg01.' + s, (1, 0, 0), -80); rot(E, 'upperleg01.' + s, (0, 0, 1), -4 * sg); rot(E, 'lowerleg01.' + s, (1, 0, 0), 84)
        rot(E, 'upperarm01.' + s, (0, 1, 0), 34 * sg); rot(E, 'upperarm01.' + s, (1, 0, 0), 4); rot(E, 'lowerarm01.' + s, (1, 0, 0), -38); rot(E, 'lowerarm01.' + s, (0, 0, 1), -30 * sg); actor.curl(E, s, 28, 14)
def bend(E, spine=0, head=0, yaw=0, tilt=0, reset=True):
    for b, w in (('spine05', .1), ('spine04', .25), ('spine03', .25), ('spine02', .2), ('spine01', .2)):
        p = pb(E, b); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0); rot(E, b, (1, 0, 0), spine * w)
    for b, w in (('neck01', .25), ('neck02', .25), ('head', .5)):
        p = pb(E, b); p.rotation_mode = 'QUATERNION'; p.rotation_quaternion = (1, 0, 0, 0); rot(E, b, (0, 0, 1), yaw * w); rot(E, b, (1, 0, 0), head * w); rot(E, b, (0, 1, 0), tilt * w)
def grip(S, L, k): actor.place(S.E, L['P'].location.x - 3, 0); setd.set_pump(L, 0); upd(); actor.grip_handle(S.E, L, k)
def refl(cam_mirror_tilt, eye, mc):
    th = math.radians(cam_mirror_tilt); n = VV((-math.sin(th), 0, -math.cos(th))); d = (VV(mc) - VV(eye)).normalized(); return (d - 2 * d.dot(n) * n).normalized()

# ------------------------------------------------------------------ shots: return S with S.update(f)
def wide_eve():
    S = world('evening', LAN_T); seat(S.E, -1.02, -.98, 190); bpy.data.objects['lanL'].data.energy = 0; bpy.data.materials['flame'].node_tree.nodes['Emission'].inputs[1].default_value = 0
    util.cam((5.15, -1.80, 1.66), (-1.1, .12, 1.0), 30, None); h = actor.headpos(S.J); bl = bpy.data.objects['bulbL'].data; be = bpy.data.materials['bulb'].node_tree.nodes['Emission'].inputs[1]
    def u(f):
        set_lungs(S, f); bend(S.E, 14 + .8 * math.sin(f / 90 * 4.4), 12, 0); face(S.E, f, MOOD['warm'], 3); patient(S, S.J, f, h + VV((.3, -.5, 1))); patient(S, S.M, f, actor.headpos(S.M) + VV((-.3, 0, 1)), 'child', seed=5); chars.look(S.E, h)
        d = f - TL.POWER_CUT
        if d >= 0:
            g = (1 - ss(0, 40, d)) * (1 - .55 * (d % 11 in (3, 4)) * (d < 26)) if d > 6 else (.45 if d in (2, 3, 4) else .9); g = max(0, g); bl.energy = 62 * g ** 1.6; bl.color = (1, .60 * (.55 + .45 * g), .29 * g); be.default_value = 60 * g ** 1.6 + .002
    S.update = u; S.step = 6; S.loop = (180, 270); S.fast = (1610, 1660, 2); S.exp = 1.15; return S
def watch_obj(P, f0):
    m = setd.mats(); lathe, tube, box = setd.lathe, setd.tube, setd.box
    lathe('wcase', [(-.006, 0), (-.006, .018), (-.003, .0225), (.003, .0235), (.0055, .0225), (.006, .0208), (.0035, .0200)], m['brass'], parent=P, n=96, axis='Z'); dial = chars.simple('dial', (.60, .56, .46), .35); lathe('wdial', [(.0036, 0), (.0036, .0203)], dial, parent=P, n=64, axis='Z')
    lathe('wglass', [(.0062, .0), (.0060, .012), (.0055, .0205)], m['glass'], parent=P, n=64, axis='Z'); tube('wcrown', [(0, .0235, 0), (0, .0285, 0)], .0022, m['brass'], P, 0); lathe('wring', [(-.0006, .0036), (.0006, .0036), (.0006, .0045), (-.0006, .0045), (-.0006, .0036)], m['brass'], (0, .032, 0), parent=P, n=32, axis='Z')
    ink = m['black']; F = lambda a, r: (math.sin(a) * r, math.cos(a) * r, .00372)
    for i in range(60): a = i * math.pi / 30; box('tk', .00022 if i % 5 else .0005, .0010 if i % 5 else .0018, .00004, ink, F(a, .0192), (0, 0, -a), P, 0)
    for i, t in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
        if t == 'VI': continue
        c = bpy.data.curves.new('n', 'FONT'); c.body = t; c.size = .0040; c.align_x = 'CENTER'; c.align_y = 'CENTER'; o = bpy.data.objects.new('n', c); o.parent = P; o.location = F(i * math.pi / 6, .0158); o.rotation_euler = (0, 0, -i * math.pi / 6); o.data.materials.append(ink); bpy.context.collection.objects.link(o)
    hands = []
    for l, w, a, z in ((.0098, .0010, 21.1 / 12 * 2 * math.pi, .0040), (.0150, .0007, 8 / 60 * 2 * math.pi, .0043)): h = bpy.data.objects.new('hand', None); h.parent = P; h.rotation_euler = (0, 0, -a); bpy.context.collection.objects.link(h); box('hb', w, l, .00012, ink, (0, l * .42, z), parent=h, bv=0)
    sub = bpy.data.objects.new('sub', None); sub.parent = P; sub.location = (0, -.0098, 0); bpy.context.collection.objects.link(sub)
    for i in range(12): a = i * math.pi / 6; box('stk', .0002, .0008, .00004, ink, (math.sin(a) * .0048, math.cos(a) * .0048, .00372), (0, 0, -a), sub, 0)
    sh = bpy.data.objects.new('sech', None); sh.parent = sub; bpy.context.collection.objects.link(sh); box('sb', .00028, .0062, .0001, ink, (0, .0016, .0039), parent=sh, bv=0); return sh
def watch():
    S = world('evening', LAN_T, 'E'); E = S.E; actor.clear(E); seat(E, -1.02, -.98, 190); bpy.data.objects['lanL'].data.energy = 0; bpy.data.materials['flame'].node_tree.nodes['Emission'].inputs[1].default_value = 0; upd()
    w = VV((-1.00, -.52, .86)); d1, n1 = VV((-.35, .92, .10)), VV((.05, -.12, 1)); e = actor.hand_empty(E, 'L', 'we', w, d1, n1); actor.ik(E, 'L', e); actor.curl(E, 'L', 20, 8); upd()
    P = bpy.data.objects.new('watch', None); bpy.context.collection.objects.link(P); c = w + d1.normalized() * .070 + VV((0, 0, .034)); P.location = c; P.rotation_euler = (math.radians(9), math.radians(-6), math.radians(168)); P.scale = (1.12,) * 3; sh = watch_obj(P, 0)
    util.cam(c + VV((.13, -.17, .235)), c + VV((.004, .004, 0)), 70, 3.2, c); fill(c + VV((-.5, -.3, .8)), c, 3.2, (1, .66, .38), .25)
    def u(f): sh.rotation_euler = (0, 0, -(math.floor((f - 360) / 24 * 5) / 5 + 17) / 60 * 2 * math.pi)
    S.update = u; S.step = 5; S.hold = True; S.exp = .8; return S
def J_cu(state, lan, mood, look, lids, cam=((.10, -.66, .42), (-.012, 0, -.022), 74), exp=1., fills=(), yaw=-10, cs='J', gain=1., step=3, moodf=None, lidf=None, gulp=False):
    S = world(state, lan, cs); set_lungs(S, 0); h = actor.headpos(S.J); util.cam(h + VV(cam[0]), h + VV(cam[1]), cam[2], 2.8, h + VV((.0, -.02, .02)))
    if state == 'evening': bpy.data.objects['lanL'].data.energy = 0
    for a in fills: fill(h + VV(a[0]), h, a[1], a[2], a[3])
    def u(f):
        set_lungs(S, f); g = max(0, math.sin((f % 30) / 30 * 2 * math.pi)) if gulp else 0
        patient(S, S.J, f, h + VV(look(f) if callable(look) else look), moodf(f) if moodf else mood, lidf(f) if lidf else lids, yaw, seed=2, ph_gain=gain, gulp=g * 1.6)
    S.update = u; S.step = step; S.exp = exp + (.55 if state == 'dark' else 0); S.h = h; return S
def J_eve(): return J_cu('evening', LAN_T, 'tender', (.25, -.55, .75), .16, moodf=lambda f: mixm('tender', 'smile', ss(TL.B(9, 50), TL.B(10), f)) if f < TL.B(12) else mixm('tender', 'grave', .5 * ss(TL.B(15, 50), TL.B(16, 30), f)), exp=.55, fills=[((.2, -.9, .7), 1.4, (1, .66, .38), .35)])
def E_cu_seat():
    S = world('evening', LAN_T); E = S.E; seat(E, -1.02, -.98, 190); bpy.data.objects['lanL'].data.energy = 0; bend(E, 14, 6); h = actor.headpos(E); hj = actor.headpos(S.J); hm = actor.headpos(S.M)
    util.cam(h + VV((.46, .86, .03)), h + VV((.0, 0, -.045)), 66, 2.4, h + VV((0, .06, 0))); fill(h + VV((-.9, .5, .5)), h, 1.6, (1, .66, .38), .4)
    def u(f):
        set_lungs(S, f); w = ss(TL.B(5, 60), TL.B(5, 80), f) if f < TL.B(6) else 1.; t = ss(TL.B(13), TL.B(13, 12), f) * (1 - ss(TL.B(13, 24), TL.B(13, 36), f)) * (f < TL.B(14)); y = 26 * t
        bend(E, 14 + .5 * math.sin(f / 90 * 5), 6 + 1.2 * sn(f, 50, 2) + 4 * (1 - w), y + 1.5 * sn(f, 80, 7), 2 * sn(f, 95, 6)); m = MOOD['warm']
        if TL.B(9) <= f < TL.B(11): m = mixm('warm', 'smile', ss(TL.B(10), TL.B(10, 22), f))
        elif f >= TL.B(15): m = mixm('warm', 'grave', .6)
        face(E, f, m, 3, .14); upd(); chars.look(E, hj.lerp(hm, t) + .06 * VV((sn(f // 11 * 11, 25, 1), 0, sn(f // 11 * 11, 25, 2))))
    S.update = u; S.step = 3; S.exp = .75; return S
def M_cu(state, lan, mood, look, lids, exp, fills, cam=((.10, -.66, .42), (-.008, 0, -.020), 76), yaw=-8, pale=0, step=3, moodf=None):
    S = world(state, lan, 'M'); h = actor.headpos(S.M); util.cam(h + VV(cam[0]), h + VV(cam[1]), cam[2], 2.8, h + VV((0, -.02, .02)))
    if state == 'evening': bpy.data.objects['lanL'].data.energy = 0
    for a in fills: fill(h + VV(a[0]), h, a[1], a[2], a[3])
    if pale:
        nt = bpy.data.materials['mathieu_skin'].node_tree; p = nt.nodes['Principled BSDF']; s = p.inputs['Base Color'].links[0].from_socket; hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 1 - .55 * pale; hs.inputs['Value'].default_value = 1 - .05 * pale; nt.links.new(s, hs.inputs['Color'])
        nt.links.new(chars.mixc(nt, .5 * pale, hs.outputs[0], (.66, .74, .98), 'MULTIPLY'), p.inputs['Base Color'])
    def u(f): set_lungs(S, f); patient(S, S.M, f, h + VV(look(f) if callable(look) else look), moodf(f) if moodf else mood, lids, yaw, seed=5)
    S.update = u; S.step = step; S.exp = exp + (.5 if state == 'dark' else .3); S.h = h; return S
def M_eve(): return M_cu('evening', LAN_T, 'child', (-.55, -.15, .8), .10, .7, [((-.4, -.9, .7), 2.2, (1, .66, .38), .4)])
def M_gasp(): return M_cu('dark', LAN_T, 'fear', (-.35, -.1, .9), .0, 1.3, [((-.6, -.8, .3), .55, WARM, .3), ((.5, .7, .6), 1.6, BLUE, .6)])
def M_blue(): return M_cu('dark', LAN_T, 'weak', (-.1, -.2, .9), .55, 1.3, [((-.5, -.8, .35), .35, WARM, .3), ((.4, .7, .7), 2.0, BLUE, .6)], cam=((.03, -.62, .40), (-.03, 0, -.010), 82), pale=1)
def M_mirror(): return M_cu('dark', LAN_B, 'fear', (-.75, -.02, .62), .02, 1.2, [((-.9, -.55, .35), .9, WARM, .25), ((.5, .7, .6), 1.2, BLUE, .6)], cam=((.10, -.66, .30), (.01, 0, .02), 85), moodf=lambda f: mixm('child', 'grave', .5 + .5 * ss(TL.B(59, 20), TL.B(60), f)))
def M_end(): return M_cu('dawnlamp', None, 'tender', (-.35, -.45, .75), .12, .1, [((-.4, -.9, .7), 1.4, (1, .74, .5), .5)], moodf=lambda f: mixm('child', 'tender', .8))
def E_pump_cu(k, state, lan, cam, moodf, exp, headf=None, lookf=None, fills=(), step=3, lidf=None, cs='JE', L=None):
    S = world(state, lan, cs); L = S.A if k == 'A' else S.B; E = S.E; grip(S, L, k); x0 = L['P'].location.x - 2.95
    util.cam(VV((x0, 0, 0)) + VV(cam[0]), VV((x0, 0, 0)) + VV(cam[1]), cam[2], 2.6, VV((x0 + .30, 0, 1.58)))
    for a in fills: fill(VV((x0, 0, 0)) + VV(a[0]), VV((x0 + .25, 0, 1.6)), a[1], a[2], a[3])
    if 'J' in cs: patient(S, S.J, 0, actor.headpos(S.J) + VV((.2, 0, 1)), 'weak', .9, bl=False)
    def u(f):
        a, b = set_lungs(S, f); uu = a if k == 'A' else b; hy = headf(f) if headf else (0, 0); actor.pump_pose(E, L, uu, head=hy[1] + 2.5 * sn(f, 60, 3), headyaw=hy[0] + 2 * sn(f, 75, 5), wob=1.2 * sn(f, 110, 8)); set_lungs(S, f)
        m = moodf(f); m = dict(m); m['eye_slit'] = m.get('eye_slit', 0) + .15 * (1 - uu); m['mouth_open'] = m.get('mouth_open', 0) + .03 * uu; face(E, f, m, 3, lidf(f) if lidf else .16); upd(); chars.look(E, VV(lookf(f)) if lookf else VV((x0 + 2.4, -.05, 1.25)))
    S.update = u; S.step = step; S.exp = exp; return S
CAM_B = ((1.42, -.50, 1.60), (.27, .035, 1.555), 70)
def E_A(): return E_pump_cu('A', 'night', LAN_A, ((1.42, -.62, 1.62), (.27, -.02, 1.55), 62), lambda f: mixm('strain', 'desperate', ss(TL.B(31), TL.B(32), f)) if f < TL.B(34) else mixm('desperate', 'grief', .25 + .5 * ss(TL.B(37), TL.B(38), f)), .95, lookf=lambda f: (-1.2, 0, 1.10) if not TL.B(27) <= f < TL.B(27, 60) else (-2.2, -.9, 1.4), headf=lambda f: (0, 8))
def E_match():
    S = E_pump_cu('A', 'night', LAN_A, ((1.42, -.62, 1.62), (.27, -.02, 1.55), 62), lambda f: MOOD['fear'], .95); return S
def blinklid(f):   # long take: he shuts his eyes on the lines he can't bear
    v = .16
    for a, b in ((TL.B(47, 66), TL.B(48, 40)), (TL.B(55, 30), TL.B(56, 10)), (TL.B(58, 0), TL.B(58, 46)), (TL.B(62, 52), TL.B(63, 30))): v = max(v, .16 + .84 * ss(a, a + 9, f) * (1 - ss(b, b + 12, f)))
    return v
def mood_B(f):
    if f < TL.B(47): return MOOD['strain']
    if f < TL.B(49): return mixm('strain', 'grief', ss(TL.B(47, 60), TL.B(48, 20), f))
    if f < TL.B(56): return mixm('desperate', 'grief', .25 + .55 * ss(TL.B(52), TL.B(55, 30), f))
    if f < TL.B(61): return mixm('desperate', 'grief', .8 + .2 * ss(TL.B(57, 40), TL.B(58, 10), f))
    return mixm('hollow', 'grief', ss(TL.B(61, 50), TL.B(62, 60), f))
def E_B(): return E_pump_cu('B', 'night', LAN_B, CAM_B, mood_B, .85, lidf=blinklid, cs='JE', fills=[((1.1, -1.0, 1.75), .35, WARM, .4)],
    headf=lambda f: (-9 * ss(TL.B(51, 50), TL.B(51, 64), f) * (1 - ss(TL.B(51, 80), TL.B(52, 4), f)) + 5 * ss(TL.B(57, 0), TL.B(57, 20), f) * (1 - ss(TL.B(58), TL.B(58, 30), f)), 4 + 9 * ss(TL.B(55, 40), TL.B(56, 10), f) * (1 - ss(TL.B(57), TL.B(57, 14), f)) + 10 * ss(TL.B(62, 40), TL.B(63), f)),
    lookf=lambda f: (2.4, .5, 1.45) if TL.B(51, 40) <= f < TL.B(51, 82) else ((2.0, -.6, 1.15) if TL.B(52) <= f < TL.B(56) else (2.9, 0, 1.30)))
def E_dawn():
    S = E_pump_cu('B', 'dawnlamp', None, ((1.46, -.60, 1.58), (.24, .0, 1.50), 50), lambda f: MOOD['hollow'], .1, headf=lambda f: (0, 18 - 8 * ss(TL.POWER_BACK + 4, TL.POWER_BACK + 24, f)), lidf=lambda f: .5 - .3 * ss(TL.POWER_BACK + 2, TL.POWER_BACK + 10, f)); bl = bpy.data.objects['bulbL'].data; be = bpy.data.materials['bulb'].node_tree.nodes['Emission'].inputs[1]; u0 = S.update
    def u(f): u0(f); d = f - TL.POWER_BACK; g = 0 if d < 0 else (.25 if d < 3 else .05 if d < 6 else min(1, .3 + d / 22)); bl.energy = 30 * g; be.default_value = 40 * g + .002
    S.update = u; return S
def J_gasp(): return J_cu('dark', LAN_A, 'fear', (.2, -.3, .8), .02, exp=1.25, fills=[((-.75, -.75, .55), 1.0, WARM, .3), ((.4, .8, .5), 1.6, BLUE, .6)], gain=2.2, moodf=lambda f: mixm('fear', 'desperate', ss(TL.B(20, 40), TL.B(21), f)), lidf=lambda f: .02)
def J_night(): return J_cu('dark', LAN_A, 'grave', (-.5, -.25, .8), .24, exp=1.2, fills=[((-.75, -.80, .50), .85, WARM, .3), ((.4, .8, .5), 1.8, BLUE, .6)], moodf=lambda f: MOOD['grave'] if f < TL.B(33) else mixm('grave', 'tender', ss(TL.B(33), TL.B(36), f)))
def J_blue(): return J_cu('dark', LAN_B, 'tender', (.35, -.1, .85), .30, exp=1.35, fills=[((.95, -.55, .35), .40, WARM, .3), ((-.1, .8, .6), 2.4, BLUE, .7)], gain=0, gulp=True, step=2, cam=((.06, -.62, .46), (-.02, 0, -.020), 82), moodf=lambda f: mixm('weak', 'smile', .55 * ss(TL.B(47, 10), TL.B(47, 40), f)))
def two():
    S = world('night', LAN_B, 'JE'); grip(S, S.B, 'B'); h = actor.headpos(S.J); util.cam((-1.45, -.95, 1.05), (-.70, .10, 1.215), 27, 2.8, h + VV((-.02, -.05, 0))); fill(h + VV((-.4, .9, .6)), h, 2.6, BLUE, .7); fill(h + VV((-.2, -.9, .5)), h, .22, WARM, .4)
    def u(f): a, b = set_lungs(S, f); actor.pump_pose(S.E, S.B, b, head=2 * sn(f, 60, 3)); set_lungs(S, f); face(S.E, f, sync=False); patient(S, S.J, f, h + VV((.25, 0, 1)), 'weak', .3, -4, seed=2, ph_gain=0, gulp=max(0, math.sin((f % 30) / 30 * 6.283)) * 1.6)
    S.update = u; S.step = 3; S.exp = 1.0; return S
def J_mirror():
    S = world('dark', LAN_B, 'J'); h = actor.headpos(S.J); mc = bpy.data.objects['mglassA'].matrix_world.translation; r = refl(-43, h, mc); util.cam(mc + r * .95, mc + VV((0, 0, -.012)), 84, 3.2, focus=mc + (mc - (mc + r * .95)).normalized() * (h - mc).length); fill(h + VV((.8, -.5, .3)), h, .8, WARM, .3); fill(h + VV((-.1, .85, .45)), h, 2.2, BLUE, .7)
    def u(f): set_lungs(S, f); patient(S, S.J, f, mc + VV((0, .0, 0)), mixm('grave', 'tender', ss(TL.B(40), TL.B(41), f)), .16, 0, seed=2, ph_gain=0, gulp=max(0, math.sin((f % 30) / 30 * 6.283)) * 1.6, eyes_n=.25)
    S.update = u; S.step = 2; S.exp = 1.35; return S
def mirror_back():
    S = world('night', LAN_B, 'JE'); grip(S, S.B, 'B'); h = actor.headpos(S.J); mc = bpy.data.objects['mglassA'].matrix_world.translation; e = h + VV((.0, 0, .06)); util.cam(e, mc + VV((0, 0, 0)), 34, 4, focus=mc + (mc - e).normalized() * 1.3)
    for o in S.J.parts: o.visible_camera = False
    def u(f): a, b = set_lungs(S, f); actor.pump_pose(S.E, S.B, b, head=2 * sn(f, 60, 3)); set_lungs(S, f)
    S.update = u; S.step = 3; S.loop = (4410, 4500); S.exp = 1.2; return S
def E_side():
    S = world('dark', LAN_T, 'ME'); grip(S, S.B, 'B'); util.cam((.10, -2.1, 1.42), (.42, 0, 1.28), 34, 2.8, (.2, -.1, 1.4)); bpy.data.objects['lanL'].data.energy = 9; bpy.data.materials['flame'].node_tree.nodes['Emission'].inputs[1].default_value = 60
    def u(f): a, b = set_lungs(S, f); actor.pump_pose(S.E, S.B, b, head=-6 + 3 * sn(f, 30, 3), wob=2 * sn(f, 40, 8)); set_lungs(S, f); face(S.E, f, MOOD['desperate'], 3, sync=False); upd(); chars.look(S.E, (2.9, 0, 1.35))
    S.update = u; S.step = 3; S.loop = (1980, 2070); S.exp = 1.1; return S
def wide_pump_(k, lan, cam, exp, loop, state='night'):
    S = world(state, lan); L = S.A if k == 'A' else S.B; grip(S, L, k); util.cam(*cam, None)
    def u(f): a, b = set_lungs(S, f); actor.pump_pose(S.E, L, a if k == 'A' else b, head=2); set_lungs(S, f); face(S.E, f, MOOD['strain'], 3, sync=False); patient(S, S.J, f, actor.headpos(S.J) + VV((.2, 0, 1)), 'weak', .95 if k == 'B' else .3, bl=False, sync=False); patient(S, S.M, f, actor.headpos(S.M) + VV((0, 0, 1)), 'weak', .5, sync=False, bl=False)
    S.update = u; S.step = 5; S.loop = loop; S.exp = exp; return S
def wide_night(): return wide_pump_('A', LAN_A, ((3.0, -1.95, 1.75), (-2.3, .1, 1.0), 34), 1.1, (2250, 2340))
def wide_pump(): return wide_pump_('B', LAN_B, ((-5.3, -1.75, 1.80), (.4, .10, 1.02), 30), 1.1, (5760, 5850))
def hands():
    S = world('night', LAN_A, 'E'); grip(S, S.A, 'A'); util.cam((-3.62 + .22, -.80, 1.42), (-3.90 + .06, .0, 1.02), 55, 2.8, (-3.88, -.17, 1.03)); g0 = [e.location.copy() for e in S.E.gr]
    def u(f):
        set_lungs(S, TL.B(39) - 1); actor.pump_pose(S.E, S.A, 0, head=4); setd.set_pump(S.A, 0)
        for i, (s, d) in enumerate((('R', 14), ('L', 40))):
            t = ss(d, d + 18, f - TL.B(39)); v = ss(d + 12, d + 38, f - TL.B(39)); actor.curl(S.E, s, 58 - 48 * t, 34 - 26 * t); e = S.E.gr[1 if s == 'R' else 0]; e.location = g0[1 if s == 'R' else 0] + VV((-.16 * v, 0, .030 * t + .05 * v))
    S.update = u; S.step = 3; S.exp = 1.7; return S
def E_turn():
    S = world('night', LAN_B, 'E'); E = S.E; actor.clear(E); actor.place(E, .02, .02, 0, 262)
    for s, sg in (('L', 1), ('R', -1)): rot(E, 'upperarm01.' + s, (0, 1, 0), 38 * sg)
    bend(E, 4, 8); h = actor.headpos(E); util.cam(h + VV((-1.12, -.36, -.02)), h + VV((.02, 0, -.03)), 80, 2.6, h + VV((-.06, 0, 0))); fill(h + VV((-.7, -.9, .1)), h, .8, WARM, .4); fill(h + VV((-.6, .9, .5)), h, 1.7, BLUE, .6)
    mc = bpy.data.objects['mglassA'].matrix_world.translation
    def u(f): t = ss(TL.B(42, 32), TL.B(42, 78), f); set_lungs(S, f); bend(E, 4 + 2 * t, 8 + 6 * t, 62 * t + 1.2 * sn(f, 60, 2), 0); face(E, f, mixm('desperate', 'grief', .3 + .7 * ss(TL.B(41, 66), TL.B(42, 40), f)), 3, .16 + .84 * ss(TL.B(42, 18), TL.B(42, 30), f) * (1 - ss(TL.B(42, 60), TL.B(42, 72), f))); upd(); chars.look(E, mc.lerp(VV((2, .3, 1.2)), t) if t > .5 else mc)
    S.update = u; S.step = 3; S.exp = .95; return S
def window():
    S = world('dawn', None, ''); util.cam((1.35, .75, 1.52), (.42, 2.3, 1.62), 45, 2.8, (.35, 2.3, 1.7)); S.update = lambda f: set_lungs(S, f); S.step = 999; S.exp = .2; return S
def handle():
    S = world('dawnlamp', None, 'E'); grip(S, S.B, 'B'); util.cam((.86, -.86, 1.40), (.50, .0, 1.02), 46, 2.8, (.5, -.17, 1.03)); T0 = TL.B(70, 62)
    def u(f):
        a, b = set_lungs(S, f); v = ss(T0 + 14, T0 + 50, f); t = ss(T0, T0 + 18, f); actor.pump_pose(S.E, S.B, b if f < T0 + 14 else pump_u(((T0 + 14) % 90) / 90) * (1 - v) + .6 * v, head=4); hx = S.E.rig.location.x; set_lungs(S, f); upd(); bx = S.B['P'].location.x - setd.TL - .37
        for i, s in enumerate('LR'):
            actor.curl(S.E, s, 58 - 46 * t, 34 - 26 * t); e = S.E.gr[i]; e.parent = None; xh = S.B['P'].location.x + S.B['H'].location.x; fx = bx - .24 * pump_u(((T0 + 14) % 90) / 90); m = e.matrix_world.copy() if not hasattr(S, 'm' + s) else getattr(S, 'm' + s).copy(); setattr(S, 'm' + s, m.copy()); m.translation = VV(((xh if f < T0 + 14 else fx) - .078 - .20 * v, (.17 if s == 'L' else -.17) * (1 + .15 * v), 1.0 + .045 + .03 * t - .10 * v)); e.matrix_world = m
    S.update = u; S.step = 3; S.exp = .1; return S
def A_alone():
    S = world('dawnlamp', None, 'J'); h = actor.headpos(S.J); util.cam((-4.55, -1.62, 1.30), (-2.55, .0, .98), 40, 2.4, (-3.6, -.1, 1.0))
    def u(f): set_lungs(S, f); patient(S, S.J, 0, h + VV((0, 0, 1)), 'weak', 1., bl=False, ph_gain=0, sync=False); set_lungs(S, f)
    S.update = u; S.step = 3; S.loop = (6480, 6570); S.exp = .05; return S
def snow_on(o, n, zmin, size=.0035):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = ev.to_mesh(); rs = np.random.RandomState(4); c = [(ev.matrix_world @ p.center, (ev.matrix_world.to_3x3() @ p.normal)) for p in me.polygons]; c = [(a, b) for a, b in c if b.z > .35 and a.z > zmin]; m = bpy.data.materials.get('snow'); V, F = [], []
    for i in rs.choice(len(c), min(n, len(c) * 3)):
        a, b = c[i]; r = size * rs.uniform(.5, 1.6); a = a + VV(rs.normal(0, .008, 3)); k = len(V); V += [a + VV((r, 0, 0)), a + VV((0, r, 0)), a + VV((-r, 0, 0)), a + VV((0, -r, 0)), a + VV((0, 0, r)), a - VV((0, 0, r))]; F += [(k + p, k + q, k + 4) for p, q in ((0, 1), (1, 2), (2, 3), (3, 0))] + [(k + q, k + p, k + 5) for p, q in ((0, 1), (1, 2), (2, 3), (3, 0))]
    setd.ob('flakes', setd.mesh(V, F), m)
def door():
    S = world('dawnlamp', None, ''); C = S.P = chars.cast('perrin'); actor.dress(C, 'perrin'); actor.clear(C); actor.place(C, -5.72, .02, 0, 86); bpy.data.objects['door'].rotation_euler = (0, 0, math.radians(-104))
    for s, sg in (('L', 1), ('R', -1)): rot(C, 'upperarm01.' + s, (0, 1, 0), 40 * sg)
    bend(C, 2, 2); h = actor.headpos(C); util.cam(h + VV((1.85, -.55, -.02)), h + VV((0, .14, -.055)), 64, 2.4, h); fill(h + VV((1.1, -1.1, .4)), h, 3.0, (1, .76, .52), .5); fill(h + VV((.9, 1.2, .4)), h, 1.6, (.6, .76, 1), .7); upd()
    def u(f): set_lungs(S, f); bend(C, 2 + 1.2 * math.sin(f / 40), 2 + 5 * ss(TL.B(75, 50), TL.B(76, 10), f) + sn(f, 50, 2), -4 * ss(TL.B(74, 20), TL.B(74, 50), f) + 1.2 * sn(f, 60, 4)); face(C, f, mixm('plain', 'grief', .2 + .5 * ss(TL.B(74, 10), TL.B(75), f)), 8, .14); upd(); chars.look(C, (-1.3, 0, 1.15) if TL.B(74, 6) < f < TL.B(75, 40) else (.1, -.05, 1.55))
    S.update = u; S.step = 3; S.exp = .15; return S
def E_dawn2(): return E_free(('dawnlamp'), .02, 0, 90, ((1.25, -.42, .02), (.0, .03, -.03), 85), lambda f: mixm('hollow', 'grief', .25 + .35 * ss(TL.B(77, 50), TL.B(78), f)), .15, bendf=lambda f: (12, 10 - 3 * ss(TL.B(77, 30), TL.B(77, 56), f), 55 * ss(TL.B(78, 50), TL.B(79, 24), f)), lookf=lambda f, h: h + VV((1, .1 + 1.5 * ss(TL.B(78, 50), TL.B(79, 24), f), -.35)))
def E_free(state, x, y, yaw, cam, moodf, exp, bendf, lookf, fills=(), lidf=None, z=0, legs=None):
    S = world(state, None, 'JE'); E = S.E; actor.clear(E); actor.place(E, x, y, z, yaw); patient(S, S.J, 0, actor.headpos(S.J) + VV((0, 0, 1)), 'weak', 1., bl=False, ph_gain=0, sync=False)
    for s, sg in (('L', 1), ('R', -1)): rot(E, 'upperarm01.' + s, (0, 1, 0), 40 * sg); rot(E, 'lowerarm01.' + s, (1, 0, 0), 12); actor.curl(E, s, 30, 14)
    if legs: legs(E)
    b = bendf(TL.B(80)); bend(E, *b[:2], 0); h = actor.headpos(E); util.cam(h + VV(cam[0]), h + VV(cam[1]), cam[2], 2.6, h)
    for a in fills: fill(h + VV(a[0]), h, a[1], a[2], a[3])
    def u(f): set_lungs(S, f); q = bendf(f); bend(E, q[0] + .8 * math.sin(f / 24), q[1] + 1. * sn(f, 60, 3), q[2] + 1. * sn(f, 80, 5)); face(E, f, moodf(f), 3, lidf(f) if lidf else .3); upd(); chars.look(E, lookf(f, h))
    S.update = u; S.step = 4; S.exp = exp; return S
def E_look(): return E_free('dawnlamp', -.98, -.62, 196, ((.50, .74, -.30), (.0, 0, -.04), 75), lambda f: mixm('hollow', 'grief', .3 + .7 * ss(TL.B(81, 40), TL.B(82, 40), f)), .25, bendf=lambda f: (10, 30, 0), lookf=lambda f, h: VV((-1.2, 0, 1.08)), lidf=lambda f: .14, fills=[((-.5, .9, -.1), 1.0, (.62, .78, 1), .5)])
def wide_stand():
    S = E_free('dawnlamp', -.98, -.62, 196, ((0, 1, 0), (0, 0, 0), 50), lambda f: MOOD['hollow'], .05, bendf=lambda f: (10, 28, 0), lookf=lambda f, h: VV((-1.2, 0, 1.08))); bpy.data.objects.remove(bpy.context.scene.camera); util.cam((4.3, -1.75, 1.62), (-1.3, .05, .98), 38, None); m = chars.cast('mathieu'); actor.lay(m, 'B'); S.M = m; u0 = S.update; hm = actor.headpos(m)
    def u(f): u0(f); patient(S, m, f, hm + VV((-.5, 0, .8)), 'child', .15, seed=5, sync=False); set_lungs(S, f)
    S.update = u; S.step = 6; S.loop = (7200, 7290); return S
def floor_legs(E):
    for s, sg in (('L', 1), ('R', -1)): rot(E, 'upperleg01.' + s, (1, 0, 0), -112 if s == 'L' else -96); rot(E, 'lowerleg01.' + s, (1, 0, 0), 104 if s == 'L' else 70); rot(E, 'upperleg01.' + s, (0, 0, 1), 5 * sg); rot(E, 'lowerarm01.' + s, (1, 0, 0), -46); rot(E, 'upperarm01.' + s, (1, 0, 0), -24)
def E_sit(): return E_free('dawnlamp', -1.02, -.50, 38, ((.98, -.62, .10), (0, 0, -.03), 70), lambda f: mixm('hollow', 'grief', .55 + .45 * ss(TL.B(89, 30), TL.B(90, 10), f)), .3, bendf=lambda f: (16, 8, -10), lookf=lambda f, h: h + VV((1, -.8, -.42)), lidf=lambda f: .30 + .70 * ss(TL.B(89, 74), TL.B(90, 4), f), z=-.86, legs=floor_legs, fills=[((.5, -1.1, .5), 2.0, (1, .78, .56), .5)])
def wide_sit():
    S = E_free('dawnlamp', -1.02, -.50, 38, ((0, -1, 0), (0, 0, 0), 50), lambda f: MOOD['hollow'], .05, bendf=lambda f: (18, 26, -6), lookf=lambda f, h: h + VV((1, -.8, -.8)), z=-.86, legs=floor_legs); bpy.data.objects.remove(bpy.context.scene.camera); util.cam((4.1, -1.85, 1.25), (-1.1, .10, .82), 38, None); m = chars.cast('mathieu'); actor.lay(m, 'B'); hm = actor.headpos(m); u0 = S.update
    bpy.data.objects['chair'].location.x = -2.3
    def u(f): u0(f); patient(S, m, f, hm + VV((-.5, 0, .8)), 'child', .15, seed=5, sync=False); set_lungs(S, f)
    S.update = u; S.step = 6; S.loop = (7560, 7650); return S
def switch():
    S = world('dawnlamp', None, 'E'); E = S.E; actor.clear(E); sw = S.A['S'].matrix_world.translation.copy(); actor.place(E, sw.x + .18, sw.y - .52, 0, 190); upd(); util.cam(sw + VV((.42, -.44, .30)), sw + VV((.02, .0, -.005)), 60, 2.8, sw + VV((0, -.04, 0))); e = actor.hand_empty(E, 'R', 'sw', sw + VV((.075, -.155, .055)), (-.40, .82, -.30), (-.35, .1, -.93)); actor.ik(E, 'R', e); p0 = e.location.copy()
    def u(f):
        a, b = set_lungs(S, f); t = ss(TL.B(82, 60), TL.B(83, 4), f); k = ss(TL.SWITCH - 5, TL.SWITCH + 1, f); actor.curl(E, 'R', 38 + 6 * k, 22); e.location = p0 + VV((.05, -.11, .05)) * (1 - t) + VV((0, .0, -.028)) * k; S.A['S'].rotation_euler = (math.radians(-35 + 70 * k), 0, 0)
    S.update = u; S.step = 3; S.exp = 1.5; return S
SH = dict(wide_eve=wide_eve, watch=watch, E_eve=E_cu_seat, J_eve=J_eve, M_eve=M_eve, E_match=E_match, J_gasp=J_gasp, E_side=E_side, M_gasp=M_gasp, wide_night=wide_night, E_A=E_A, J_night=J_night, M_blue=M_blue, hands=hands, J_mirror=J_mirror, E_turn=E_turn, two=two, E_B=E_B, J_blue=J_blue,
 mirror_back=mirror_back, M_mirror=M_mirror, wide_pump=wide_pump, window=window, E_dawn=E_dawn, handle=handle, A_alone=A_alone, door=door, E_dawn2=E_dawn2, wide_stand=wide_stand, E_look=E_look, switch=switch, wide_sit=wide_sit, M_end=M_end, E_sit=E_sit)
if __name__ == '__main__':
    out = sys.argv[1]; w = int(sys.argv[2]); spp = int(sys.argv[3]); segs = {}
    for a, f, g in TL.segs(): segs.setdefault(a, []).append((f, g))
    for spec in sys.argv[4:]:
        n, _, fr = spec.partition('@')
        try:
            S = SH[n](); util.setup(w, round(w / 2.3885 / 2) * 2, spp, S.exp, noise=.06); R_ = os.environ.get('REG')
            if R_: a_ = [float(x) for x in R_.split(',')]; r_ = bpy.context.scene.render; r_.use_border = r_.use_crop_to_border = True; r_.border_min_x, r_.border_max_x, r_.border_min_y, r_.border_max_y = a_
            f0, g0 = segs[n][0]
            for f in ([int(x) for x in fr.split(',')] if fr else [(f0 + g0) // 2]): S.update(f); util.render(f'{out}/{n}_{f:05d}.png')
        except Exception:
            import traceback; traceback.print_exc()
