"""Synthesises suit_up / suit_down from the real plate timings in suit.json"""
import json, os, wave, subprocess, numpy as np
from scipy.signal import butter, sosfilt
H = os.path.dirname(os.path.abspath(__file__)); D = json.load(open(H+'/../models/suit.json')); SR = 48000; r = np.random.default_rng(4); OFF = D['off']
bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x); lp = lambda x, a: sosfilt(butter(2, a, 'low', fs=SR, output='sos'), x); tt = lambda d: np.arange(int(d*SR))/SR; nz = lambda d: r.normal(0, 1, int(d*SR)); nrm = lambda x: x/(np.abs(x).max()+1e-9)
def clank(size, bright=1.):
    d = .10+.25*size; t = tt(d); f0 = 2600/(1+5*size)*r.uniform(.85, 1.18); x = sum(np.sin(2*np.pi*f0*k*t+r.uniform(0, 6))*np.exp(-t*(16+9*k)/(.5+size))*a for k, a in ((1, 1), (1.51, .8), (2.23, .7*bright), (2.89, .5*bright), (3.93, .4*bright), (5.4, .25*bright)))
    tick = bp(nz(d), 1800, 9000)*np.exp(-t/.006); thud = np.sin(2*np.pi*(95-40*size)*t)*np.exp(-t/.05)*size*1.6; return nrm(nrm(x)*.6+nrm(tick)*.8+thud)
def servo(d, f0, f1): t = tt(d); f = f0+(f1-f0)*t/d+12*np.sin(2*np.pi*23*t); ph = 2*np.pi*np.cumsum(f)/SR; x = sum(np.sin(ph*k)/k**1.2 for k in (1, 2, 3, 5, 7)); return nrm(x+.8*bp(nz(d), 700, 4200))*np.sin(np.pi*np.clip(t/d, 0, 1))**.7
def rise(d, f0, f1): t = tt(d); q = t/d; ph = 2*np.pi*np.cumsum(f0*(f1/f0)**q)/SR; return nrm(sum(np.sin(ph*k)/k for k in (1, 2, 3, 4)))*np.minimum(q*4, 1)*np.minimum((1-q)*6, 1)
def make(rev):
    L = D['tend']; sp = 1.6 if rev else 1.; dur = L/sp+1.3; o = np.zeros((int(dur*SR), 2))
    def add(t, x, g, pan=0.): i = int(max(t, 0)*SR); x = x[:max(0, len(o)-i)]; o[i:i+len(x)] += np.c_[x*np.sqrt((1-pan)/2), x*np.sqrt((1+pan)/2)]*g
    at = lambda T: (L-T)/sp if rev else T; last = -1
    for p in sorted(D['p'], key=lambda p: at(p['t']+(0 if rev else p['d']*.88))):
        if p['gl']: continue
        T = at(p['t'] if rev else p['t']+p['d']*.88); size = min(1., (p['z'][0]*p['z'][1]*p['z'][2])**(1/3)/.9); pan = np.clip((OFF[p['l']][0]+p['c'][0])/2.6, -.75, .75); q = 1. if T-last > .035 else .45; last = T if q == 1. else last; add(T, clank(size*.8), (.12+.24*size)*q, pan)
        if p['d'] > .55 and r.random() < .7: add(at(p['t']+p['d']) if rev else p['t'], servo(p['d']/sp*.9, r.uniform(170, 260), r.uniform(320, 520)), .055, pan)
    if not rev:
        add(0, servo(.45, 300, 900), .16, .5); add(.28, rise(.8, 180, 760), .16, .5); add(2.75, rise(.6, 110, 440), .15); f = next(p for p in D['p'] if p['n'] == 'H_face'); e = f['t']+f['d']*.9; add(e, clank(1., .8), .75); t = tt(.5); add(e, np.sin(2*np.pi*(52*t+7*(1-np.exp(-t/.05))))*np.exp(-t/.13), .55); add(e+.10, rise(.9, 240, 980), .15); t = tt(1.1); add(e+.16, np.sin(2*np.pi*1480*t)*np.exp(-t/.3)*.6+np.sin(2*np.pi*2217*t)*np.exp(-t/.2)*.3, .07)
    else: add(0, rise(.5, 900, 260), .14); add(L/sp-.15, servo(.4, 800, 260), .16, .5); add(L/sp+.18, clank(.7), .4, .5)
    t = tt(dur); hum = lp(sum(np.sin(2*np.pi*55*k*t)/k for k in (1, 2, 3, 4)), 300)*np.clip(t/.6, 0, 1)*np.clip((dur-t)/1., 0, 1)*.018; o += hum[:len(o), None]; o[-int(.2*SR):] *= np.linspace(1, 0, int(.2*SR))[:, None]
    ir = np.exp(-tt(.5)/.09)*nz(.5); wet = np.stack([np.convolve(o[:, k], nrm(np.roll(ir, k*331)), 'full')[:len(o)] for k in (0, 1)], 1); o = o+wet/np.abs(wet).max()*.10; o = np.tanh(o*1.5); return o/np.abs(o).max()*.89
for n, rev in (('suit_up', 0), ('suit_down', 1)):
    x = make(rev); w = wave.open(f'{H}/{n}.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype('<i2').tobytes()); w.close()
    for e, c in (('ogg', ['-c:a', 'libvorbis', '-q:a', '5']), ('mp3', ['-b:a', '160k'])): subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-i', f'{H}/{n}.wav', *c, f'{H}/{n}.{e}'])
    print(n, round(len(x)/SR, 2), 's rms', round(20*np.log10(np.sqrt((x**2).mean())), 1), 'dB')
