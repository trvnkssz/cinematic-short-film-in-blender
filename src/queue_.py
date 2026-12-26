"""Render queue: python src/queue_.py plan | work ID  (resumable; frames in render/<shot>/<frame>.png, 16 bit)"""
import sys, os, json, time
import timeline as TL
R = TL.ROOT + '/render'; W, H, SPP = int(os.environ.get('RW', 960)), int(os.environ.get('RH', 402)), int(os.environ.get('RS', 5))
LOOP = dict(E_side=(1980, 2070, 6), wide_night=(2250, 2340, 9), mirror_back=(4410, 4500, 9), wide_pump=(5760, 5850, 9), A_alone=(6480, 6570, 9), wide_stand=(7200, 7290, 18), wide_sit=(7560, 7650, 18))
STEP = dict(E_A=7, E_match=7, E_B=7, J_gasp=6, E_dawn=7, handle=5, switch=4, hands=5, E_turn=6, watch=5, J_blue=7, J_mirror=8, two=9, door=9, E_dawn2=10, E_look=13, E_sit=12)
SEED = dict(E=3, J=2, M=5, d=8); WHO = dict(E='emile', J='jeanne', M='mathieu', d='perrin')
def keys(n, a, b, sp, q=1.):
    if n in ('window',): return [a]
    if n in LOOP: l0, l1, s = LOOP[n]; return list(range(l0, l1, s))
    if n == 'wide_eve': return list(range(180, 270, 9)) if a < 1000 else sorted(set(list(range(1588, 1632, 3)) + [1640, 1655, 1680, 1723]))
    cu = n[0] in 'EJM' or n == 'door'; w = WHO.get(n[0]) if cu else None; K = {a, b - 1}; f = a; s = round(STEP.get(n, 11) * q)
    while f < b: K.add(f); f += (4 if q == 1 else 5) if w and sp[w][min(f + 2, len(sp[w]) - 1)] and n != 'E_turn' else s
    if cu and n not in ('E_look',):
        from shots import hsh
        sd = SEED[n[0]]
        for k in range(a // 80 - 1, b // 80 + 2):
            t0 = k * 80 + hsh(k * 3.1 + sd) * 60; [K.add(int(t0) + d) for d in (0, 3, 7) if a <= int(t0) + d < b]
    K = sorted(K); o = [K[0]]
    for x in K[1:]:
        if x - o[-1] >= 2 or x == b - 1: o.append(x)
    return o
def plan(q=1.):
    tr, sp = TL.mouth_tracks(); d = {}
    for n, a, b in TL.segs():
        if n.startswith('black') or n == 'credits': continue
        d.setdefault(n, set()).update(keys(n, a, b, sp, q))
    return {k: sorted(v) for k, v in d.items()}
if __name__ == '__main__':
    P = plan(); PA = plan(1.8)
    if sys.argv[1] == 'plan': print({k: len(v) for k, v in PA.items()}, sum(map(len, P.values())), sum(map(len, PA.values()))); sys.exit()
    import bpy, util, shots, traceback; os.makedirs(R + '/lock', exist_ok=True); only = sys.argv[3:] 
    def ch(P, t): return [(n, fr[i::max(1, round(len(fr) / 40))], f'{t}{i}') for n, fr in P.items() for i in range(max(1, round(len(fr) / 40)))]
    order = 'wide_eve J_eve E_B J_night J_mirror door E_dawn2'.split(); P0 = {n: sorted(set(fr[::3] + fr[-1:])) for n, fr in PA.items()}
    jobs = sorted(ch(P0, 'p'), key=lambda j: j[2]) + sorted(ch(PA, 'a'), key=lambda j: (order.index(j[0]) if j[0] in order else 9, j[2])) + ch(P, 'b')
    if only: NT = int(os.environ.get('NT', 1)); jobs = [(n, fr[len(fr) // 2:len(fr) // 2 + NT], 't') for n, fr in P.items() if n in only]
    for n, fr, i in jobs:
        fr = [f for f in fr if not os.path.exists(f'{R}/{n}/{f:05d}.png')]
        if not fr: continue
        try: os.mkdir(f'{R}/lock/{n}_{i}')
        except FileExistsError: continue
        try:
            t = time.time(); S = shots.SH[n](); util.setup(W, H, SPP, S.exp, noise=.08); s = bpy.context.scene; s.render.image_settings.color_depth = '16'; s.render.threads_mode = 'FIXED'; s.render.threads = 1; c = s.cycles; c.use_adaptive_sampling = False; c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transmission_bounces = 3; print('SETUP', n, round(time.time() - t, 1), flush=True)
            for f in fr: S.update(f); p = f'{R}/{n}/{f:05d}.png'; util.render(p[:-4] + '.tmp.png'); os.rename(p[:-4] + '.tmp.png', p)
        except Exception: traceback.print_exc()
        if only: os.rmdir(f'{R}/lock/{n}_{i}')
    print('WORKER DONE', flush=True)
