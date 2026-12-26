"""Whole soundtrack: voices, machines, foley, wind, score. -> audio/mix.wav (48k stereo) + stems"""
import sys, os, math, subprocess, json
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
import timeline as T
from timeline import B, P, CUES
SR = 48000; A = T.ROOT + '/audio'; N = int(T.TOTAL / 24 * SR) + SR; rs = np.random.RandomState(7); nf = T.TOTAL
S = lambda f: int(f / 24 * SR)
def bp(x, lo=None, hi=None, o=2):
    if lo and hi: s = butter(o, [lo, hi], 'band', fs=SR, output='sos')
    elif lo: s = butter(o, lo, 'high', fs=SR, output='sos')
    else: s = butter(o, hi, 'low', fs=SR, output='sos')
    return sosfilt(s, x)
def pink(n):
    f = np.fft.rfftfreq(n, 1 / SR); X = np.fft.rfft(rs.randn(n)); X[1:] /= np.sqrt(f[1:] / 100 + .02); X[0] = 0; x = np.fft.irfft(X, n); return x / x.std()
def curve(pts, n=N):  # [(frame, value)] -> sample envelope
    fr, v = zip(*pts); return np.interp(np.arange(n) / SR * 24, fr, v)
def upf(a, n=N): return np.interp(np.arange(n) / SR * 24, np.arange(len(a)), a)
def add(bus, x, f, g=1., pan=0.):
    i = S(f); n = min(len(x), len(bus) - i); l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4); bus[i:i + n, 0] += x[:n] * g * l * 1.414; bus[i:i + n, 1] += x[:n] * g * r * 1.414
def adsr(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-np.maximum(0, t - a) / d)
def ir(t60, pre, hf, n=None, seed=1):
    r = np.random.RandomState(seed); n = int(t60 * 1.2 * SR); t = np.arange(n) / SR; o = []
    for c in range(2): x = r.randn(n) * 10 ** (-3 * t / t60); x = sosfilt(butter(1, hf, fs=SR, output='sos'), x); x[:int(pre * SR)] = 0; o.append(x / np.sqrt((x ** 2).sum()))
    return np.stack(o, 1)
def wet(bus, I): return np.stack([fftconvolve(bus[:, c], I[:, c])[:len(bus)] for c in (0, 1)], 1)
bus = lambda: np.zeros((N, 2))
# ------------------------------------------------ breathing curves (same law as the picture)
def pump_u(ph):
    ss = lambda t: t * t * (3 - 2 * t); ph %= 1.
    return ss(ph / .38) if ph < .38 else 1. if ph < .45 else 1 - ss(min(1, (ph - .45) / .48)) ** .85 if ph < .93 else 0.
def lung(f):
    u = pump_u(f % 90 / 90); s3 = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
    if f < T.POWER_CUT: return u, u
    if f < B(20): v = pump_u(T.POWER_CUT % 90 / 90) * (1 - s3(0, 70, f - T.POWER_CUT)); return v, v
    if f < B(22): return u, 0
    if f < B(25): return 0, u
    if f < B(39): return u, 0
    if f < B(43): return 0, 0
    if f < T.POWER_BACK: return 0, u
    return (u, u) if f < T.SWITCH else (0, u)
U = np.array([lung(f) for f in range(nf + 1)]); D = np.gradient(U, axis=0) * 24
# ------------------------------------------------ voices
def voices():
    dry = bus(); send = bus(); lev = dict(J=.105, E=.115, P=.115, M=.10); pan = dict(J=-.10, E=.05, P=0, M=.12)
    raw = {}
    for pid, f in CUES:
        fn, a, b, _ = P[pid]
        if fn not in raw: x, sr = sf.read(f'{A}/vo/{fn}.wav'); assert sr == SR; raw[fn] = x if x.ndim == 1 else x.mean(1)
        x = raw[fn][max(0, int((a - .035) * SR)):int((b + .06) * SR)].copy(); k = int(.02 * SR); x[:k] *= np.linspace(0, 1, k); x[-2 * k:] *= np.linspace(1, 0, 2 * k)
        if pid[0] == 'M':
            r = 1.17; sf.write(f'{A}/m_in.wav', x, SR); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/m_in.wav', '-af', f'asetrate={int(SR * r)},aresample={SR},atempo={1 / r:.5f}', f'{A}/m_out.wav'], check=True); x, _ = sf.read(f'{A}/m_out.wav')
        x = bp(x, 85); act = np.abs(x) > .1 * np.abs(x).max(); rms = np.sqrt((x[act] ** 2).mean()); g = lev[pid[0]] / rms
        if pid in ('J6h', 'J6i', 'J6j'): g *= {'J6h': .72, 'J6i': .55, 'J6j': .40}[pid]
        if pid in ('J6e', 'J6f', 'J6g', 'E6a', 'E5i', 'M1g'): g *= .85
        if pid in ('J3b', 'E3d'): g *= 1.25
        add(dry, x, f - .84, g, pan[pid[0]]); add(send, x, f - .84, g, pan[pid[0]])
    return dry + .20 * wet(send, ir(.55, .008, 3800))
def tone(f0, n, harm, seed=0): t = np.arange(n) / SR; return sum(a * np.sin(2 * np.pi * f0 * k * t + k * 1.7 + seed) for k, a in harm)
def machines():
    o = bus(); n = N
    on = curve([(0, 0), (30, 1), (T.POWER_CUT, 1), (T.POWER_CUT + 60, 0), (T.POWER_BACK, 0), (T.POWER_BACK + 26, 1), (nf, 1)]); onA = curve([(0, 0), (30, 1), (T.POWER_CUT, 1), (T.POWER_CUT + 60, 0), (T.POWER_BACK, 0), (T.POWER_BACK + 26, 1), (T.SWITCH, 1), (T.SWITCH + 55, 0), (nf, 0)])
    end = curve([(0, 1), (B(92, 50), 1), (B(93), 0), (nf, 0)])
    for j, (e, p, df) in enumerate(((onA, -.22, 0), (on, .22, 1.3))):
        ph = 2 * np.pi * np.cumsum((24.6 + df * .3) * np.clip(e, .0, 1) ** .7) / SR; load = 1 + .35 * np.abs(upf(D[:, j]))
        m = sum(a * np.sin(k * ph + k) for k, a in ((2, .5), (3, .22), (4, .35), (6, .13), (8, .10), (12, .05), (17, .02))) * .011 * load
        m += bp(rs.randn(n), 180, 900) * .0028 * (1 + .6 * np.sin(ph)) ; add(o, m * e ** 1.3 * end, 0, 1, p)
    for j, p in ((0, -.25), (1, .25)):                          # bellows: air in, air out, leather, valve
        d = upf(D[:, j]); hand = curve([(0, 0), (T.POWER_CUT, 0), (T.POWER_CUT + 1, 1), (T.POWER_BACK, 1), (T.POWER_BACK + 1, 0), (nf, 0)])
        inh = bp(rs.randn(n), 260, 1500) * np.clip(d, 0, 3) ** 1.2; exh = bp(rs.randn(n), 160, 800) * np.clip(-d, 0, 3) ** 1.2; low = bp(rs.randn(n), 35, 120) * np.abs(d) ** 1.1
        add(o, (inh * .013 + exh * .016 + low * .020) * end * (1 + .25 * hand), 0, 1, p)
        for b in range(0, nf // 90 + 1):
            if U[min(nf, b * 90 + 36), j] < .9: continue
            h = B(17, 50) < b * 90 < T.POWER_BACK
            if b * 90 > B(92): continue
            for off, g in ((0, .5), (37, 1.), (84, .8)):          # clack of the valve / yoke
                k = int(.16 * SR); c = bp(rs.randn(k), 300 if h else 700, 1600 if h else 3200) * adsr(k, .001, .016) + tone(92 if h else 140, k, ((1, 1),)) * adsr(k, .002, .03) * .8; add(o, c, b * 90 + off + rs.uniform(-.6, .6) * h, .030 * g * (1.5 if h else .55), p)
            if h:                                                # leather + wood creaks
                for off, dur in ((8, .55), (52, .8)):
                    k = int(dur * SR); t = np.arange(k) / SR; fr = rs.uniform(26, 40) * (1 + .5 * np.sin(np.pi * t / dur)); pul = (np.sin(2 * np.pi * np.cumsum(fr) / SR) > .93).astype(float) * rs.uniform(.5, 1, k); c = bp(bp(pul, 380, 1700), 300) * np.sin(np.pi * t / dur); add(o, c, b * 90 + off + rs.uniform(-3, 3), .045, p)
    return o + .22 * wet(o, ir(.8, .012, 2600, seed=3))
def foley():
    o = bus()
    def hit(f, lo, hi, d, g, pan=0, tn=None, a=.001):
        k = int((d * 7 + .03) * SR); x = bp(rs.randn(k), lo, hi) * adsr(k, a, d)
        if tn: x = x + sum(q * np.sin(2 * np.pi * h * np.arange(k) / SR) * adsr(k, a, dd) for h, q, dd in tn)
        add(o, x, f, g, pan)
    def step(f, g=.05, pan=0): hit(f, 60, 380, .035, g * 1.2, pan, ((74, 1.2, .05),)); hit(f + 2.2, 200, 1400, .018, g * .45, pan); rs.rand() < .4 and creak(f + 1, .3, g * .5, pan)
    def creak(f, dur, g, pan=0, f0=60):
        k = int(dur * SR); t = np.arange(k) / SR; fr = f0 * (1 + .6 * np.sin(2.2 * t / dur) + .15 * np.sin(23 * t)); x = (np.sin(2 * np.pi * np.cumsum(fr) / SR) > .9) * rs.uniform(.4, 1, k); add(o, bp(x.astype(float), 420, 2400) * np.sin(np.pi * t / dur) ** .6, f, g, pan)
    def breath(f, dur, g, lo=500, hi=2600, pan=0):
        k = int(dur * SR); t = np.arange(k) / k; add(o, bp(rs.randn(k), lo, hi) * np.sin(np.pi * t ** .7) ** 1.5, f, g, pan)
    # watch, close
    for i in range(int((490 - 330) / 24 * 5)): f = 330 + i * 4.8; e = min(1, (f - 330) / 40) * (1 if f < 470 else .4); hit(f, 2600, 9000, .004 if i % 2 else .003, .10 * e, .05, ((4100, .5, .006),))
    # wall clock, very low, carries the silences
    for i in range(int(nf / 24)):
        f = i * 24 + 5
        if f < B(92): hit(f, 900, 3200, .006, .010 if not B(48) < f < B(61) else .017, -.5, ((620, .6, .012),))
    c = T.POWER_CUT; hit(c, 120, 1400, .05, .16, .0, ((58, 1.5, .12),)); hit(c + 4, 200, 2400, .02, .07); hit(c + 5, 300, 2000, .02, .05)
    # match: drag then flare
    k = int(.34 * SR); add(o, bp(rs.randn(k), 1800, 7000) * np.linspace(.2, 1, k) ** 2 * (rs.rand(k) > .35), T.MATCH - 7, .06, -.1); k = int(1.3 * SR); add(o, bp(rs.randn(k), 500, 5200) * adsr(k, .04, .28), T.MATCH, .10, -.1); hit(T.MATCH + 26, 1800, 5200, .03, .05, -.1, ((2350, .8, .09), (3720, .4, .06)))
    for f, p in [(T.POWER_CUT + 34 + i * 9 + (i % 2), -.3 + .06 * i) for i in range(5)] + [(B(21, 66) + i * 7.5, -.2 + .1 * i) for i in range(4)] + [(B(24, 66) + i * 7.5, .2 - .1 * i) for i in range(4)] + [(B(39, 62) + i * 15, -.25 + .09 * i) for i in range(6)]: step(f, .065, p)
    creak(T.POWER_CUT + 26, .4, .10, -.3, 80); hit(T.POWER_CUT + 30, 150, 900, .04, .08, -.3)       # chair pushed back
    creak(B(39, 14), .3, .05); creak(B(39, 40), .35, .05)
    # effort and breath
    for b in range(20, 70):
        if 39 <= b < 43: continue
        g = .010 + .010 * min(1, (b - 20) / 40); g *= .55 if 52 <= b < 64 else 1; breath(b * 90 + 6, 1.0, g * .7, 700, 3000); breath(b * 90 + 44, 1.3, g, 350, 1700)
    for f in (B(20, 14), B(20, 62), B(21, 20), B(21, 74)): breath(f, .55, .035, 900, 4200, -.15)
    for f in (B(24, 10), B(24, 28)): breath(f, .5, .025, 1100, 4800, .15)
    # frog breathing: small swallowed gulps, thinning out
    f = B(39, 10); i = 0
    while f < B(51, 30):
        g = .030 * (1 if f < B(46) else max(.12, 1 - (f - B(46)) / 520)); hit(f, 250, 1100, .016, g, -.12, ((210 + 40 * (i % 3), .8, .03),)); breath(f + 2, .22, g * .45, 700, 2600, -.12); f += 30 if f < B(47) else 30 + (f - B(47)) * .06; i += 1
    pb = T.POWER_BACK; hit(pb, 150, 1800, .03, .13, .1, ((62, 1.2, .10),)); hit(pb + 3, 500, 3000, .012, .05); hit(B(70, 62) + 8, 150, 1200, .03, .045); breath(B(71, 5), 2.0, .03, 300, 1800); breath(B(68, 60), 1.4, .02, 350, 1700)
    # door
    hit(B(74) - 26, 300, 2600, .02, .10, -.35, ((180, .8, .05),)); creak(B(74) - 22, 1.1, .09, -.35, 44); hit(B(74) + 14, 60, 500, .06, .08, -.35)
    for i in range(3): step(B(73, 30) + i * 13, .035, -.45)
    for i in range(4): step(B(79, 52) + i * 19, .05, -.1)
    for i in range(2): step(B(82, 20) + i * 20, .035, -.1)
    s = T.SWITCH; hit(s, 900, 5200, .007, .26, 0, ((1250, .8, .012), (330, .9, .03))); hit(s + 1.5, 200, 1200, .03, .10, 0, ((95, 1, .06),))
    creak(B(83, 66), .7, .045, -.1, 50); hit(B(84, 6), 60, 420, .07, .07, -.1); breath(B(84, 20), 1.8, .018, 300, 1500)
    for f in (B(88, 86), B(89, 50), B(90, 10)): breath(f, 1.3, .015, 350, 1700)
    return o + .22 * wet(o, ir(.6, .009, 3600, seed=5))
def wind():
    o = bus()
    for c, sd in ((0, 0), (1, 5)):
        x = pink(N); t = np.arange(N) / SR; m = .55 + .25 * np.sin(2 * np.pi * t / 11.3 + sd) + .2 * np.sin(2 * np.pi * t / 6.1 + 2 * sd); a = bp(x, 90, 420) * m; b = bp(x, 480, 620, 2) * np.clip(m - .45, 0, 1) ** 2 * 3
        e = curve([(0, 0), (60, .9), (180, .7), (B(4), .45), (B(17), .45), (B(19), .9), (B(27), .7), (B(50), .55), (B(56), .4), (B(61), .35), (B(64), .8), (B(67), 1.), (B(68, 30), .6), (B(74) - 24, .5), (B(74) - 8, 2.4), (B(74, 50), 1.5), (B(76), .6), (B(83), .35), (B(90, 60), .35), (B(92, 70), 0), (nf, 0)]); o[:, c] = (a * .016 + b * .006) * e
    room = bp(pink(N), 40, 200) * .0035; o += (room * curve([(0, 0), (60, 1), (B(92, 70), 1), (B(93), 0), (nf, 0)]))[:, None]; return o
# ------------------------------------------------ score: one breath = one bar
def score():
    ev = []; BAR = 3.75
    prog = {41: 'x'}
    n = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
    def m(s): k = n[s[0]]; s2 = s[1:]; a = 0
    def mid(s):
        k = n[s[0]]; i = 1
        if s[1] in 'b#': k += -1 if s[1] == 'b' else 1; i = 2
        return k + 12 * (int(s[i:]) + 1)
    CH = dict(solo=(0, 42), cel=(1, 48), vla=(2, 48), vln=(3, 49), bas=(4, 43), hi=(5, 40))
    def nt(ch, s, bar, beat, dur, vel): t = (bar + beat / 4) * BAR; ev.append((t, 1, CH[ch][0], mid(s), vel)); ev.append((t + dur / 4 * BAR * .995, 0, CH[ch][0], mid(s), 0))
    # cue I, bars 0..9 = breaths 64..73
    def cue(b0, sect):
        for part, bar, beat, dur, s, v in sect: nt(part, s, b0 + bar, beat, dur, v)
    I = [('solo', 0, 0, 3, 'D3', 52), ('solo', 0, 3, 1, 'E3', 50), ('solo', 1, 0, 2.5, 'F3', 58), ('solo', 1, 2.5, 1.5, 'E3', 50), ('solo', 2, 0, 3, 'A3', 64), ('solo', 2, 3, 1, 'G3', 56), ('solo', 3, 0, 4, 'F3', 58),
         ('solo', 4, 0, 2, 'G3', 62), ('solo', 4, 2, 2, 'Bb3', 66), ('solo', 5, 0, 3, 'A3', 66), ('solo', 5, 3, 1, 'E3', 56), ('solo', 6, 0, 2, 'F3', 60), ('solo', 6, 2, 1, 'E3', 54), ('solo', 6, 3, 1, 'D3', 52), ('solo', 7, 0, 4, 'C#3', 54), ('solo', 8, 0, 6, 'D3', 48)]
    ch = [None, ('D2', 'A2', 'D3', 'F3'), ('Bb1', 'F2', 'D3', 'F3'), ('Bb1', 'F2', 'D3', 'Bb3'), ('G1', 'D2', 'Bb2', 'G3'), ('A1', 'E2', 'D3', 'A3'), ('Bb1', 'F2', 'D3', 'A3'), ('A1', 'E2', 'E3', 'G3'), ('D2', 'A2', 'D3', 'A3')]
    for b, c in enumerate(ch):
        if c:
            v = 34 + 5 * min(b, 5) - 6 * max(0, b - 6); I += [('bas', b, 0, 4, c[0], v), ('cel', b, 0, 4, c[1], v), ('vla', b, 0, 4, c[2], v), ('vln', b, 0, 4, c[3], v - 4)]
    I += [('hi', 4, 2, 2, 'D5', 40), ('hi', 5, 0, 4, 'E5', 44), ('hi', 6, 0, 2, 'D5', 42), ('hi', 6, 2, 2, 'F5', 44), ('hi', 7, 0, 4, 'E5', 40), ('hi', 8, 0, 5, 'A4', 34)]
    cue(64, I)
    # cue II: the same melody, half of it, alone (breaths 84..86)
    II = [('solo', 0, 0, 3, 'D3', 40), ('solo', 0, 3, 1, 'E3', 38), ('solo', 1, 0, 4, 'F3', 42), ('vla', 1, 0, 6, 'A2', 24), ('cel', 1, 0, 6, 'D2', 26), ('solo', 2, 0, 3, 'E3', 34)]; cue(84, II)
    # write midi by hand
    ev.sort(key=lambda e: (e[0], e[1])); tpq = 480; sec2t = lambda s: int(round(s * tpq * 2)); vlq = lambda v: bytes([0x80 | (v >> s & 127) for s in (21, 14, 7) if v >> s] + [v & 127]); tr = b''
    for c, pg in CH.values(): tr += b'\0' + bytes([0xC0 | c, pg]) + b'\0' + bytes([0xB0 | c, 91, 0]) + b'\0' + bytes([0xB0 | c, 93, 20])
    last = 0
    for t, on, c, k, v in ev: t = sec2t(t); tr += vlq(t - last) + bytes([(0x90 if on else 0x80) | c, k, v]); last = t
    tr += b'\0\xff\x2f\0'; open(f'{A}/score.mid', 'wb').write(b'MThd' + (6).to_bytes(4, 'big') + (0).to_bytes(2, 'big') + (1).to_bytes(2, 'big') + tpq.to_bytes(2, 'big') + b'MTrk' + len(tr).to_bytes(4, 'big') + tr)
    subprocess.run(['fluidsynth', '-ni', '-q', '-g', '.6', '-R', '0', '-r', str(SR), '-F', f'{A}/score_dry.wav', '/usr/share/sounds/sf2/FluidR3_GM.sf2', f'{A}/score.mid'], check=True)
    x, _ = sf.read(f'{A}/score_dry.wav'); o = bus(); k = min(len(x), N); o[:k] = x[:k, :2]; o = np.stack([bp(o[:, c], None, 5200) for c in (0, 1)], 1); o = o * .7 + .75 * wet(o, ir(2.6, .025, 2800, seed=9)); o /= np.abs(o).max(); return o * curve([(0, 1), (B(73), 1), (B(73, 60), 0), (B(83), 0), (B(83, 80), .8), (B(86), .8), (B(86, 40), 0), (nf, 0)])[:, None]
if __name__ == '__main__':
    st = {}
    for nme, fn, g in (('voix', voices, 1.), ('machines', machines, .8), ('bruitages', foley, 1.), ('vent', wind, 1.7), ('musique', score, .16)):
        st[nme] = fn() * g; print(nme, 'peak', round(float(np.abs(st[nme]).max()), 3), 'rms', round(float(20 * np.log10(np.sqrt((st[nme] ** 2).mean()) + 1e-9)), 1), flush=True)
    # duck beds a little under speech
    e = np.abs(st['voix']).max(1); k = int(.25 * SR); e = np.convolve(e, np.ones(k) / k, 'same') if False else sosfiltfilt(butter(1, 2.2, fs=SR, output='sos'), e); d = 1 - .42 * np.clip(e / .035, 0, 1)
    mix = st['voix'] + (st['machines'] + st['vent'] + st['bruitages'] * .5) * d[:, None] + st['bruitages'] * .5 + st['musique']
    g = 1.75; mix = np.tanh(mix * g * .9) / .9; mix[S(B(93)):] = 0; n = int(T.TOTAL / 24 * SR); mix = mix[:n]; sf.write(f'{A}/mix.wav', mix, SR, subtype='PCM_24'); print('mix peak', np.abs(mix).max(), len(mix) / SR)
    for k_, v in st.items(): sf.write(f'{A}/stem_{k_}.wav', (v[:n] * g).clip(-1, 1), SR, subtype='PCM_16')
