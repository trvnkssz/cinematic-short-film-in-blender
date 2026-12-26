"""Master timeline. 24 fps. BEAT = one breath = 90 frames = 3.75 s (16 per minute)."""
import json, os, re, math
import numpy as np
FPS, BEAT = 24, 90
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = lambda b, f=0: b * BEAT + f
# phrase library : id -> (file, t0, t1, subtitle)
P = dict(
 J1a=('J1', .16, 2.05, 'Tu comptes encore.'), J1b=('J1', 2.30, 4.22, 'Toi aussi, tu retardais.'), J1c=('J1', 4.45, 6.12, 'Une heure. À la gare.'), J1e=('J1', 6.20, 7.15, 'Sous la pluie.'), J1f=('J1', 7.33, 8.88, "J'avais payé mon billet."),
 J2a=('J2', .16, 1.45, "On avale l'air."), J2b=('J2', 1.65, 3.66, 'Par gorgées. Sans la machine.'), J2d=('J2', 3.88, 4.72, 'Bien sûr.'),
 J3a=('J3', .0, 1.36, 'Le petit.'), J3b=('J3', 1.48, 3.12, 'Émile. Le petit !'),
 J4a=('J4', .84, 1.70, 'Quand ?'), J4b=('J4', 2.05, 3.98, 'Six heures, Émile.'), J4d=('J4', 4.20, 6.72, 'Regarde ses lèvres.'), J4f=('J4', 7.08, 7.60, 'Non.'), J4g=('J4', 7.88, 10.64, 'Tu fais deux moitiés.'),
 J5a=('J5', .22, 2.0, "J'ai la grenouille."), J5b=('J5', 2.13, 3.16, 'Toute la nuit.'), J5c=('J5', 3.32, 3.88, 'Va.'), J5d=('J5', 3.97, 5.08, 'Ne te retourne pas.'), J5e=('J5', 5.17, 6.80, 'Tu perdrais le compte.'),
 J6a=('J6', .24, .95, 'Un.'), J6b=('J6', 1.08, 1.98, 'Deux.'), J6c=('J6', 2.12, 2.76, 'Un.'), J6d=('J6', 2.84, 3.62, 'Deux.'), J6e=('J6', 3.80, 4.80, 'À la gare…'), J6f=('J6', 4.92, 6.08, "Je t'aurais attendu…"), J6g=('J6', 6.12, 7.1, 'plus longtemps.'),
 J6h=('J6', 7.50, 8.22, 'Un.'), J6i=('J6', 8.36, 9.08, 'Deux.'), J6j=('J6', 9.16, 9.52, 'Un…'),
 E1a=('E1', .22, 1.48, 'Seize par minute.'), E1b=('E1', 1.65, 3.08, 'Ta machine retarde.'), E1c=('E1', 3.25, 4.12, 'Une fois.'), E1d=('E1', 4.29, 5.60, "Et tu m'as attendu."), E1e=('E1', 5.80, 6.72, 'La grenouille ?'), E1f=('E1', 6.85, 7.92, 'Et tu y arrives ?'),
 E3a=('E3', .23, 3.42, 'Perrin est descendue au village.\nElle ramène du monde.'), E3b=('E3', 3.56, 4.38, "À l'aube."), E3c=('E3', 4.52, 5.58, 'Je peux faire les deux.'), E3d=('E3', 5.74, 7.2, 'Je peux faire les deux !'),
 E4a=('E4', .15, 1.2, 'Toute la nuit ?'), E4b=('E4', 1.64, 2.69, 'Jeanne…'), E4c=('E4', 2.70, 3.52, 'Parle-moi.'),
 E5a=('E5', .23, 1.96, "J'étais pas en retard, tu sais."), E5b=('E5', 2.12, 3.02, 'À la gare.'), E5c=('E5', 3.17, 4.06, "J'étais là."), E5d=('E5', 4.06, 5.34, "Sur le quai d'en face."), E5e=('E5', 5.48, 6.94, "Je t'ai regardée m'attendre."), E5f=('E5', 6.94, 7.97, 'Une heure.'), E5g=('E5', 7.97, 9.42, "J'osais pas traverser."),
 E5h=('E5', 9.67, 11.26, 'Dis quelque chose, Jeanne.'), E5i=('E5', 11.26, 12.24, 'Elle dort.'), E5j=('E5', 12.45, 13.2, 'Un.'), E5k=('E5', 13.32, 14.31, 'Deux.'), E5l=('E5', 14.31, 15.03, 'Un.'), E5m=('E5', 15.03, 15.52, 'Deux.'),
 E6a=('E6', 1.62, 2.56, 'Je sais.'),
 P1a=('P1', .14, 1.08, 'Émile…'), P1b=('P1', 1.25, 2.3, 'La grenouille…'), P1c=('P1', 2.45, 4.72, "Elle n'a jamais tenu\nplus de trois minutes."),
 M1a=('M1', .15, 1.2, 'Madame Jeanne ?'), M1b=('M1', 1.50, 3.62, 'Vous faites encore la grenouille ?'), M1d=('M1', 4.06, 5.84, "J'ai vu tout noir."), M1f=('M1', 5.97, 6.88, 'Monsieur…'), M1g=('M1', 7.01, 8.16, 'Elle compte plus.'), M1h=('M1', 8.38, 9.48, 'Monsieur Émile…'), M1i=('M1', 9.57, 10.61, 'Je peux compter…'), M1j=('M1', 10.60, 11.28, 'si vous voulez.'))
WHO = dict(J='jeanne', E='emile', P='perrin', M='mathieu')
CUES = [('J1a', B(4, 40)), ('E1a', B(5, 8)), ('E1b', B(5, 50)), ('J1b', B(6, 40)), ('E1c', B(7, 6)), ('J1c', B(7, 42)), ('J1e', B(8, 44)), ('E1d', B(9, 2)), ('J1f', B(9, 44)),
 ('M1a', B(11, 42)), ('M1b', B(12, 40)), ('E1e', B(13, 10)), ('J2a', B(13, 46)), ('J2b', B(14, 40)), ('E1f', B(15, 10)), ('J2d', B(16, 46)),
 ('J3a', B(20, 34)), ('J3b', B(21, 42)), ('M1d', B(24, 42)),
 ('E3a', B(27, 6)), ('J4a', B(28, 42)), ('E3b', B(29, 8)), ('J4b', B(29, 42)), ('E3c', B(30, 6)), ('J4d', B(30, 40)), ('E3d', B(32, 4)), ('J4f', B(32, 48)), ('J4g', B(33, 40)),
 ('J5a', B(35, 42)), ('E4a', B(36, 8)), ('J5b', B(36, 46)), ('E4b', B(37, 56)), ('J5c', B(38, 44)), ('J5d', B(40, 34)), ('J5e', B(41, 12)),
 ('J6a', B(43, 6)), ('J6b', B(43, 48)), ('J6c', B(44, 6)), ('J6d', B(44, 48)), ('E4c', B(45, 22)), ('J6e', B(46, 12)), ('J6f', B(46, 54)), ('J6g', B(47, 14)),
 ('J6h', B(49, 6)), ('J6i', B(49, 48)), ('J6j', B(50, 8)),
 ('E5a', B(52, 8)), ('E5b', B(52, 62)), ('E5c', B(53, 14)), ('E5d', B(53, 40)), ('E5e', B(54, 14)), ('E5f', B(54, 60)), ('E5g', B(55, 24)), ('E5h', B(57, 12)),
 ('M1f', B(59, 42)), ('M1g', B(60, 42)), ('E5i', B(61, 26)), ('E5j', B(62, 6)), ('E5k', B(62, 48)), ('E5l', B(63, 6)), ('E5m', B(63, 50)),
 ('P1a', B(74, 58)), ('P1b', B(75, 18)), ('P1c', B(75, 56)), ('E6a', B(77, 58)), ('M1h', B(86, 42)), ('M1i', B(87, 42)), ('M1j', B(88, 44))]
# cut list: (shot id, first frame). each runs until the next one.
CUTS = [('black0', 0), ('wide_eve', B(2)), ('watch', B(4)), ('E_eve', B(5, 40)), ('J_eve', B(6, 18)), ('E_eve', B(7)), ('J_eve', B(7, 34)), ('E_eve', B(8, 86)), ('J_eve', B(9, 38)), ('E_eve', B(10, 4)), ('M_eve', B(11, 10)),
 ('E_eve', B(13)), ('J_eve', B(13, 38)), ('E_eve', B(15)), ('J_eve', B(15, 44)), ('wide_eve', B(17, 30)), ('E_match', B(19, 14)), ('J_gasp', B(20)), ('E_side', B(22)), ('M_gasp', B(24)), ('wide_night', B(25)), ('E_A', B(27)),
 ('J_night', B(28, 20)), ('E_A', B(29, 2)), ('J_night', B(29, 34)), ('E_A', B(30, 2)), ('J_night', B(30, 34)), ('M_blue', B(31, 24)), ('E_A', B(32)), ('J_night', B(32, 42)), ('E_A', B(34, 16)), ('J_night', B(35, 24)), ('E_A', B(36, 2)), ('J_night', B(36, 38)),
 ('E_A', B(37)), ('J_night', B(38, 24)), ('hands', B(39)), ('J_mirror', B(40)), ('E_turn', B(41, 66)), ('two', B(43)), ('E_B', B(45)), ('J_blue', B(46)), ('E_B', B(47, 58)), ('mirror_back', B(49)), ('E_B', B(51, 40)), ('M_mirror', B(59, 10)),
 ('E_B', B(61)), ('wide_pump', B(64)), ('window', B(67)), ('E_dawn', B(68, 30)), ('handle', B(70, 40)), ('A_alone', B(72)), ('door', B(74)), ('E_dawn2', B(76, 34)), ('wide_stand', B(79, 40)), ('E_look', B(81, 20)), ('switch', B(82, 60)), ('wide_sit', B(83, 50)),
 ('M_end', B(86, 10)), ('E_sit', B(89, 14)), ('black1', B(90, 60)), ('credits', B(93)), ('END', B(93) + 24 * 24)]
POWER_CUT, MATCH, POWER_BACK, SWITCH = B(17, 58), B(19, 6), B(70, 0), B(83, 14)
TOTAL = CUTS[-1][1]
def words(pid):
    f, a, b, _ = P[pid]; return [w for w in json.load(open(f'{ROOT}/audio/vo/{f}.json')) if '[' not in w['text'] and ']' not in w['text'] and w['start'] >= a - .06 and w['start'] < b - .02 and re.search(r'\w', w['text'])]
V = dict(a=(.62, 0, .10, 0, 0), e=(.30, 0, .22, 0, 0), i=(.16, 0, .42, 0, 0), o=(.34, .55, 0, .15, 0), u=(.14, .85, 0, .45, 0), an=(.50, .12, 0, 0, 0), m=(0, 0, 0, 0, .9), f=(.08, 0, .1, 0, .35), ch=(.12, .4, 0, .5, 0), c=(.17, 0, .08, 0, 0), l=(.26, 0, .08, 0, 0))   # open, purse, retract, protrude, compress
def visemes(w):
    w = re.sub(r"[^a-zàâäéèêëîïôöùûüç']", '', w.lower()); out = []; i = 0
    tab = [('eau', 'o'), ('oui', 'u'), ('ouille', 'u'), ('ou', 'u'), ('oi', 'a'), ('ien', 'e'), ('ai', 'e'), ('au', 'o'), ('on', 'o'), ('om', 'o'), ('an', 'an'), ('en', 'an'), ('un', 'e'), ('in', 'e'), ('eu', 'u'), ('ch', 'ch'), ('qu', 'c'), ('gn', 'c'), ('ill', 'i')]
    while i < len(w):
        for k, v in tab:
            if w.startswith(k, i) and not (k in ('an', 'en', 'on', 'un', 'in', 'om') and i + 2 < len(w) and w[i + 2] in 'aeiouyéèên'): out.append(v); i += len(k); break
        else:
            c = w[i]; i += 1
            if c in 'aàâ': out.append('a')
            elif c in 'éèêë': out.append('e')
            elif c == 'e': out.append('e' if i < len(w) and i > 1 else 'c') if i < len(w) or len(w) < 3 else None
            elif c in 'iîïy': out.append('i')
            elif c in 'oô': out.append('o')
            elif c in 'uùûü': out.append('u')
            elif c in 'mbp': out.append('m')
            elif c in 'fv': out.append('f')
            elif c in 'jg': out.append('ch' if c == 'j' else 'c')
            elif c in 'lnr': out.append('l')
            elif c in "'h": pass
            else: out.append('c')
    while len(out) > 2 and out[-1] in ('c',): out.pop()
    return out or ['e']
def mouth_tracks():
    """who -> array (TOTAL, 5) + speaking mask"""
    from scipy.ndimage import gaussian_filter1d
    tr = {w: np.zeros((TOTAL, 5)) for w in WHO.values()}; sp = {w: np.zeros(TOTAL, bool) for w in WHO.values()}; sub = 10
    for pid, f0 in CUES:
        who = WHO[pid[0]]; a, b = P[pid][1:3]; n = int((b - a) * FPS * sub) + 8 * sub; x = np.zeros((n, 5))
        for w in words(pid):
            vs = visemes(w['text']); s, e = w['start'] - a, min(w['end'], b) - a; e = min(e, s + .13 * len(vs) + .12)
            t = np.linspace(s, e, len(vs) + 1)
            for k, v in enumerate(vs): i0, i1 = int(max(0, t[k]) * FPS * sub) + 2 * sub, int(t[k + 1] * FPS * sub) + 2 * sub; x[i0:i1 + 1] = V[v]
        x = gaussian_filter1d(x, .95 * sub, axis=0); x = x[::sub]; i = f0 - 3; m = min(len(x), TOTAL - i); tr[who][i:i + m] = np.maximum(tr[who][i:i + m], x[:m]); sp[who][max(0, f0 - 3):f0 + int((b - a) * FPS) + 5] = True
    return tr, sp
def segs(): return [(a, f, CUTS[i + 1][1]) for i, (a, f) in enumerate(CUTS[:-1])]
if __name__ == '__main__':
    print('TOTAL', TOTAL, TOTAL / 24); d = {}
    for a, f, g in segs(): d.setdefault(a, []).append((f, g))
    for k, v in d.items(): print(f'{k:12s} {sum(g - f for f, g in v):5d}f', v)
    for pid, f in CUES: print(pid, [w['text'] for w in words(pid)], [visemes(w['text']) for w in words(pid)][:2]) if pid in ('J1a', 'E3a', 'E5a', 'M1b', 'J4b') else None
    tr, sp = mouth_tracks(); print({k: int(v.sum()) for k, v in sp.items()})
