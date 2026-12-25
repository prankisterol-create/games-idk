"""VANGUARD power armour for Roblox R6: every plate, and how it unfolds from the wrist device."""
from kit import *

OFF = {'Right Arm': (1.5, 0, 0), 'Left Arm': (-1.5, 0, 0), 'Torso': (0, 0, 0), 'Right Leg': (.5, -2, 0), 'Left Leg': (-.5, -2, 0), 'Head': (0, 1.5, 0)}
PCS = []; Vv = np.array
def unit(v): return v/(np.linalg.norm(v)+1e-12)
def rot(ax, deg):
    a = np.radians(deg); x, y, z = unit(Vv(ax, float)); K = Vv([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K

def P(name, limb, m, t0, d=.62, slide=(0, 0, 0), sink=.12, flare=0, hinge=None, turn=0, ax=None, pv=None, s0=.88, always=False, glow=False, out=None):
    V = Vv(m.V); lo, hi = V.min(0), V.max(0); c = (lo+hi)/2
    o = unit(Vv(out, float)) if out is not None else unit(V.mean(0)*([1, 1, 1] if limb == 'Head' else [1, 0, 1]))
    if hinge:
        up = Vv([0, 1., 0]) if abs(o[1]) < .8 else Vv([0, 0, 1.]); tan = unit(np.cross(up, o)); key = {'top': up, 'bot': -up, 'left': -tan, 'right': tan}[hinge]
        k = V@key; pv = V[k > k.max()-.06*(k.max()-k.min())-1e-6].mean(0); ax = unit(np.cross(key, o))
        if ((rot(ax, 5)@(c-pv)-(c-pv))@o) < 0: ax = -ax
    PCS.append(dict(name=name, limb=limb, m=m, c=c, size=hi-lo, t0=t0, d=d, slide=Vv(slide, float), sink=-o*sink, flare=flare, turn=turn, ax=Vv(ax if ax is not None else (0, 1, 0), float), pv=Vv(pv if pv is not None else c, float), s0=s0, always=always, glow=glow)); return PCS[-1]
def mirror(p, name, limb, dt=0, **kw):
    import copy; m = Mesh(); m.V, m.F, m.M, m.UV, m.x = list(p['m'].V), [list(f) for f in p['m'].F], list(p['m'].M), [list(u) for u in p['m'].UV], p['m'].x; m.mirror(); f = Vv([-1, 1, 1.])
    q = dict(p); q.update(name=name, limb=limb, m=m, c=p['c']*f, slide=p['slide']*f, sink=p['sink']*f, pv=p['pv']*f, ax=p['ax']*[1, -1, -1], t0=p['t0']+dt); q.update({k: (Vv(v, float) if isinstance(v, tuple) else v) for k, v in kw.items()}); PCS.append(q); return q
def J(*ms): m = ms[0]; [m.join(k) for k in ms[1:]]; return m
def ribs(y0, y1, n, hi=.024, lo=.008):
    pr = [(y0, .0), (y0+.012, hi)]; mt = ['dark', 'steel']; e = (y1-y0-.1)/n; y = y0+.05
    for k in range(n): pr += [(y, hi), (y+.012, lo), (y+e*.36, lo), (y+e*.36+.012, hi)]; mt += ['black']*0+['dark', 'black', 'dark', 'dark']; y += e
    pr += [(y1-.012, hi), (y1, 0)]; return pr, (mt+['steel', 'dark'])[:len(pr)-1]
def bolt(c, r=.022): return dict(p=[ngon(c, r, 6)], h=-.012, b=.004, m='steel')
def bolts(*cs): return [bolt(c) for c in cs]
def groove(*pts, w=.022, h=-.016): return dict(p=line(pts, w), h=h, b=.007, m='dark')
def vents(x0, y0, x1, y1, n, lean=0.): return [dict(p=[[(x0-.02, y0-.02), (x1+.02, y0-.02+lean), (x1+.02, y1+.01+lean), (x0-.02, y1+.01)]], h=-.022, b=.008, m='black'), dict(p=slats(x0, y0, x1, y1, n, .42, lean), h=.020, b=.008, m='steel')]
def trim(outline, d0, d1, m='gold', h=.010): a = inset(outline, d0); return dict(p=[a.difference(a.buffer(-(d1-d0), join_style='mitre'))], h=h, b=.007, m=m)
def pad(pts, m='gold', h=.014, b=.012): return dict(p=[pts], h=h, b=b, m=m)
def mx(pts): return [(-x, y) for x, y in pts][::-1]
def sym(pts): return pts+[(-x, y) for x, y in pts[::-1] if abs(x) > 1e-6]

A = Tube(.575, .575, xmin=-.512)
CAP = lambda y, up: Flat((0, y, 0), (0, 0, 1) if up else (1, 0, 0), (1, 0, 0) if up else (0, 0, 1))   # flat plates that close the ends of a limb
RA = 'Right Arm'; UPA = (0, -.36, 0)

# ================================================================= THE DEVICE (always worn)
P('RA_D_cuff', RA, band(A, [(-.665, 0), (-.66, .045), (-.64, .066), (-.60, .066), (-.588, .046), (-.50, .046), (-.492, .034), (-.308, .034), (-.30, .046), (-.212, .046), (-.20, .066), (-.16, .066), (-.14, .045), (-.135, 0)], ['dark', 'gold', 'gold', 'gold', 'dark', 'dark', 'black', 'dark', 'dark', 'gold', 'gold', 'gold', 'dark']), 0, always=True, s0=1, sink=0)
q = [(.66, -.57), (1.42, -.57), (1.52, -.46), (1.52, -.34), (1.42, -.23), (.66, -.23), (.60, -.30), (.60, -.50)]
P('RA_D_side', RA, plate(A, q, h=.03, t=.034, feats=[trim(q, .03, .055), *vents(.78, -.48, 1.02, -.32, 4), groove((1.12, -.55), (1.12, -.25)), *bolts((1.40, -.40), (1.22, -.50), (1.22, -.30))]), 0, always=True, s0=1, sink=0)
DF = lambda z: Flat((0, -.40, -.57-z), (-1, 0, 0), (0, 1, 0)); oc = ngon((0, 0), .37, 8, np.pi/8)
P('RA_D_house', RA, J(plate(DF(.03), oc, h=.0, t=.085, bev=.026, holes=[ngon((0, 0), .205, 24)], mat='red', edge='red', feats=[dict(p=[ring((0, 0), .222, .262, 24)], h=.012, b=.008, m='gold'), *bolts(*ngon((0, 0), .305, 8, 0))], dense=False), plate(DF(.03), ngon((0, 0), .207, 24), h=0, t=.02, bev=.004, mat='black', under=None)), 0, always=True, s0=1, sink=0)
P('RA_D_cans', RA, J(*[cyl((x, -.60, -.625), (x, -.20, -.625), .055, 12, prof=[(0, .034), (.05, .05), (.16, .05), (.18, .038), (.30, .038), (.32, .052), (.68, .052), (.70, .038), (.82, .038), (.84, .05), (.95, .05), (1, .034)], mats=['gold', 'gold', 'gold', 'steel', 'dark', 'dark', 'dark', 'steel', 'gold', 'gold', 'gold']) for x in (-.445, .445)]), 0, always=True, s0=1, sink=0)
g = ring((0, 0), .142, .196, 36)
for k in range(6): a = k*np.pi/3; g = g.difference(Polygon(ngon((.196*np.cos(a), .196*np.sin(a)), .03, 4, a)))
P('RA_D_ring', RA, plate(DF(.035), g, h=.016, t=.05, bev=.010, mat='gold', feats=[dict(p=[ngon((.168*np.cos(k*np.pi/3+.52), .168*np.sin(k*np.pi/3+.52)), .013, 6) for k in range(6)], h=-.010, b=.003, m='dark')], dense=False), .10, 1.0, turn=-240, ax=(0, 0, -1), pv=(0, -.40, -.6), always=True, s0=1, sink=0)
P('RA_D_core_G', RA, J(plate(DF(.035), ngon((0, 0), .088, 6), h=.016, t=.046, bev=.014, mat='glow'), plate(DF(.035), ring((0, 0), .108, .124, 24), h=.016, t=.030, bev=.004, mat='glow')), .30, .45, sink=.075, always=True, s0=.7, glow=True, out=(0, 0, -1))
for k in range(6):                                        # iris shutters: closed at rest, retract under the housing
    a0 = k*np.pi/3; R = .192; blade = [(0, 0)]+[(R*np.cos(a0+t), R*np.sin(a0+t)) for t in np.linspace(.02, np.pi/3-.02, 6)]; am = a0+np.pi/6; dv = Vv([-np.cos(am), np.sin(am), 0])*.150
    m = plate(DF(.035), blade, h=.050, t=.020, bev=.010, mat='red2' if k % 2 else 'dark', feats=[groove((.07*np.cos(am), .07*np.sin(am)), (.17*np.cos(am), .17*np.sin(am)), w=.014, h=-.008)], dense=False); m.V = [tuple(Vv(p)+dv+[0, 0, .04]) for p in m.V]
    P(f'RA_D_iris{k+1}', RA, m, .03*k, .50, slide=-(rot((0, 0, -1), 22)@(dv+[0, 0, .04])), turn=22, ax=(0, 0, -1), pv=(0, -.40, -.6), always=True, s0=1, sink=0)

# ================================================================= ARM
def arm(L, tb, up):
    """tb: dict of start times. up: slide vector pointing back to where the plate comes from"""
    n = lambda k: L+'_'+k; lb = RA; S = Vv(up)
    P(n('b1'), lb, band(A, *ribs(-1.0, -.62, 3)), tb['b1'], .5, slide=-S*1.0 if up[1] < 0 else S, sink=0, s0=.93)
    P(n('b2'), lb, band(A, *ribs(-.19, .16, 3)), tb['b2'], .5, slide=S, sink=0, s0=.93)
    P(n('b3'), lb, band(A, *ribs(.12, .50, 3)), tb['b3'], .5, slide=S, sink=0, s0=.93)
    P(n('b4'), lb, J(band(A, *ribs(.46, 1.0, 4)), plate(CAP(1.0, 1), rect(-.578, -.508, .578, .578, .10), h=-.004, t=.018, bev=.008, mat='dark', under=None)), tb['b4'], .5, slide=S, sink=0, s0=.93)
    q = [(.60, -.74), (1.56, -.74), (1.70, -.62), (1.72, -.24), (1.56, -.02), (1.30, .06), (1.04, -.02), (.80, .02), (.60, -.10), (.70, -.28), (.70, -.54)]
    P(n('fo'), lb, plate(A, q, h=.072, t=.056, bev=.022, feats=[pad([(1.10, -.64), (1.52, -.64), (1.60, -.56), (1.60, -.26), (1.48, -.12), (1.30, -.06), (1.10, -.16)], 'red2', .016, .016), pad([(1.20, -.56), (1.48, -.56), (1.48, -.30), (1.34, -.18), (1.20, -.26)], 'gold', .012), *vents(.80, -.58, .98, -.24, 5, .03), groove((.82, -.14), (1.02, -.10), (1.02, -.66), (.76, -.66)), *bolts((1.54, -.68), (.68, -.68), (1.30, .0), (.70, -.08))]), tb['fo'], .72, slide=(-.18, 0, -.05), hinge='left', flare=82)
    q = [(1.80, -.72), (2.62, -.72), (2.70, -.60), (2.70, -.16), (2.50, -.02), (2.30, -.14), (1.94, -.14), (1.80, -.24)]
    P(n('fb'), lb, plate(A, q, h=.05, t=.054, bev=.022, feats=[pad([(1.96, -.62), (2.24, -.62), (2.24, -.24), (1.96, -.24)], 'dark', -.018, .01), pad([(2.03, -.60), (2.17, -.60), (2.17, -.27), (2.03, -.27)], 'steel', .024, .02), groove((2.34, -.70), (2.34, -.30), (2.50, -.16)), *vents(2.42, -.60, 2.60, -.36, 3), *bolts((1.88, -.66), (1.88, -.28), (2.60, -.18))]), tb['fb'], .66, slide=S*.6, hinge='left', flare=70)
    q = [(-.52, -.98), (.50, -.98), (.56, -.90), (.56, -.80), (.46, -.72), (-.52, -.72)]
    P(n('hf'), lb, plate(A, q, h=.03, t=.055, bev=.02, feats=[pad(rect(-.46+.245*k, -.96, -.25+.245*k, -.84, .02), 'gold', .02, .014) for k in range(4)]+[groove((-.5, -.80), (.52, -.80))]), tb['hf'], .55, slide=(0, .22, 0), hinge='top', flare=75)
    q = [(.62, -.98), (1.48, -.98), (1.54, -.90), (1.50, -.76), (1.30, -.70), (.78, -.70), (.60, -.78)]
    P(n('ho'), lb, plate(A, q, h=.03, t=.05, bev=.02, feats=[trim(q, .035, .06), groove((1.05, -.95), (1.05, -.73)), *bolts((.80, -.84), (1.30, -.84))]), tb['ho'], .55, slide=(0, .22, 0), hinge='top', flare=75)
    P(n('hb'), lb, plate(A, [(1.60, -.98), (2.62, -.98), (2.62, -.78), (2.50, -.70), (1.72, -.70), (1.60, -.80)], h=.03, t=.05, bev=.02, mat='red2', feats=[*vents(1.9, -.92, 2.3, -.78, 3), *bolts((1.74, -.88), (2.48, -.88))]), tb['hb'], .55, slide=(0, .22, 0), hinge='top', flare=70)
    PF = Flat((0, -1.0, 0), (1, 0, 0), (0, 0, 1)); q = rect(-.50, -.56, .56, .56, .13)
    P(n('palm'), lb, J(plate(PF, q, h=-.01, t=.05, bev=.02, mat='dark', holes=[ngon((.03, 0), .20, 20)], feats=[dict(p=[ring((.03, 0), .225, .275, 20)], h=.018, b=.008, m='gold'), *bolts((-.36, -.42), (.42, -.42), (-.36, .42), (.42, .42)), groove((-.30, .30), (.36, .30)), groove((-.30, -.30), (.36, -.30))], dense=False), plate(PF, ring((.03, 0), .06, .21, 20), h=-.01, t=.02, bev=.004, mat='steel', under=None)), tb['palm'], .5, slide=(0, .16, 0), sink=0, s0=.9)
    P(n('palm_G'), lb, J(plate(PF, ngon((.03, 0), .085, 12), h=0, t=.042, bev=.02, mat='glow'), plate(PF, ring((.03, 0), .13, .165, 20), h=0, t=.022, bev=.004, mat='glow')), tb['palm'], .5, slide=(0, .16, 0), sink=0, s0=.9, glow=True)
    P(n('el'), lb, J(plate(A, ngon((2.085, .02), .24, 8, np.pi/8), h=.05, t=.06, bev=.03, mat='gold', feats=[pad(ngon((2.085, .02), .12, 8, np.pi/8), 'dark', -.02, .012), pad(ngon((2.085, .02), .07, 6), 'steel', .03, .015)])), tb['el'], .5, slide=S*.8, sink=.2, s0=.7)
    P(n('ej'), lb, plate(A, ngon((1.04, .15), .135, 10), h=.055, t=.05, bev=.022, mat='gold', feats=[pad(ngon((1.04, .15), .082, 10), 'dark', -.018, .01), pad(ngon((1.04, .15), .045, 6), 'steel', .022, .01)]), tb['el']+.08, .5, slide=S*.8, sink=.2, s0=.7)
    q = [(-.52, .02), (.34, .02), (.46, .14), (.46, .40), (.34, .54), (-.52, .54)]
    P(n('bf'), lb, plate(A, q, h=.035, t=.05, bev=.02, mat='red2', feats=[pad([(-.18, .07), (.16, .07), (.22, .16), (.22, .40), (.14, .49), (-.18, .49)], 'red', .018, .016), groove((-.02, .10), (-.02, .46)), groove((-.5, .28), (-.22, .28)), groove((.25, .28), (.45, .28)), *bolts((-.34, .12), (-.34, .44), (.34, .14), (.34, .42))]), tb['bf'], .6, slide=S*.7, hinge='left', flare=55)
    q = [(.54, .22), (.80, .30), (1.04, .34), (1.30, .30), (1.56, .22), (1.72, .34), (1.72, .60), (.54, .60)]
    P(n('bo'), lb, plate(A, q, h=.045, t=.055, bev=.022, feats=[trim(q, .035, .062), groove((1.04, .36), (1.04, .58)), *vents(1.22, .42, 1.46, .54, 3), *vents(.62, .42, .86, .54, 3)]), tb['bo'], .6, slide=S*.8, hinge='bot' if up[1] < 0 else 'top', flare=60)
    P(n('bb'), lb, plate(A, [(1.80, .26), (2.62, .26), (2.62, .58), (1.80, .58)], h=.04, t=.05, bev=.02, mat='red2', feats=[groove((1.82, .42), (2.6, .42)), *bolts((1.9, .34), (2.5, .34), (1.9, .50), (2.5, .50))]), tb['bb'], .55, slide=S*.8, hinge='bot' if up[1] < 0 else 'top', flare=50)
    # layered pauldron
    a = dict(a=.68, b=.68, c=.78, n1=4.6, n2=2.7, o=(.05, .37, 0), xmin=-.505); D = Dome(mode='side', **a); Tq = Dome(mode='top', **a); h = D.t.L/2
    def lame(y0, y1, dip): return [(-.50, y0+.05), (.40, y0+.03), (h/2-.25, y0-dip), (h/2+.25, y0-dip), (h-.40, y0+.03), (h+.50, y0+.05), (h+.50, y1), (-.50, y1)]
    q = lame(-.10, .16, .13); P(n('p1'), lb, plate(D, q, h=.0, t=.045, bev=.02, mat='red', feats=[dict(p=line([(x, y+.055) for x, y in q[:6]], .035), h=.012, b=.008, m='gold'), *bolts((.0, .06), (h, .06), (h/2, .02))]), tb['p1'], .55, slide=(0, .26, 0), hinge='top', flare=48, sink=.10)
    q = lame(.12, .34, .08); P(n('p2'), lb, plate(D, q, h=.022, t=.045, bev=.02, mat='red2', feats=[dict(p=line([(x, y+.05) for x, y in q[:6]], .028), h=-.014, b=.008, m='dark')]), tb['p2'], .55, slide=(0, .22, 0), hinge='top', flare=44, sink=.10)
    q = lame(.30, .56, .05); P(n('p3'), lb, plate(D, q, h=.044, t=.045, bev=.02, mat='red', feats=[dict(p=line([(x, y+.055) for x, y in q[:6]], .035), h=.012, b=.008, m='gold'), *vents(h/2-.16, .36, h/2+.16, .48, 3)]), tb['p3'], .55, slide=(0, .20, 0), hinge='top', flare=40, sink=.10)
    q = [(-.505, -.46), (.30, -.50), (.52, -.32), (.60, 0), (.52, .32), (.30, .50), (-.505, .46)]
    P(n('p4'), lb, plate(Tq, q, h=.055, t=.055, bev=.026, feats=[pad([(-.46, -.12), (.40, -.10), (.48, 0), (.40, .10), (-.46, .12)], 'gold', .018, .014), groove((-.42, 0), (.34, 0)), groove((-.42, -.26), (.30, -.30), (.42, -.18)), groove((-.42, .26), (.30, .30), (.42, .18)), *bolts((-.36, -.38), (-.36, .38), (.24, -.40), (.24, .40))]), tb['p4'], .6, slide=(0, 0, 0), sink=.42, s0=.74, out=(0, 1, 0))
i0 = len(PCS)
arm('RA', dict(b1=.62, fo=.58, fb=.72, hf=.98, ho=1.06, hb=1.12, palm=1.18, b2=.86, b3=1.02, b4=1.18, el=1.14, bf=1.24, bo=1.32, bb=1.40, p4=1.52, p3=1.68, p2=1.78, p1=1.88), UPA)
i1 = len(PCS)
arm('tmp', dict(p4=2.95, b4=3.02, p3=3.10, p2=3.18, p1=3.26, b3=3.16, bf=3.30, bo=3.36, bb=3.42, b2=3.32, el=3.50, fo=3.62, fb=3.70, b1=3.72, hf=3.86, ho=3.92, hb=3.98, palm=4.04), (0, .36, 0))
P('tmp_b5', RA, band(A, *ribs(-.66, -.15, 4)), 3.46, .5, slide=(0, .34, 0), sink=0, s0=.93)
tmp = PCS[i1:]; del PCS[i1:]
for p in tmp: mirror(p, p['name'].replace('tmp', 'LA'), 'Left Arm')
q = [(-.60, -.74), (.52, -.74), (.52, -.60), (.44, -.46), (.44, -.26), (.24, -.02), (-.24, -.02), (-.44, -.18), (-.60, -.18)]   # shield emitter instead of the device
P('tmpff', RA, plate(A, q, h=.05, t=.055, bev=.022, feats=[pad([(-.28, -.66), (.28, -.66), (.34, -.54), (.34, -.30), (.18, -.12), (-.18, -.12), (-.34, -.30), (-.34, -.54)], 'red2', .016, .016), pad(ngon((0, -.42), .19, 6, np.pi/6), 'gold', .014), pad(ngon((0, -.42), .12, 6, np.pi/6), 'dark', -.02, .01), *bolts((-.50, -.66), (.42, -.66), (-.50, -.26))]), 3.56, .66, slide=(0, .3, 0), hinge='top', flare=62); t = PCS.pop(); mirror(t, 'LA_ff', 'Left Arm')
P('tmpg', RA, plate(A, ngon((0, -.42), .075, 6, np.pi/6), h=.07, t=.046, bev=.018, mat='glow'), 3.56, .66, slide=(0, .3, 0), sink=.12, glow=True); t2 = PCS.pop(); t2.update(ax=t['ax'], pv=t['pv'], flare=62, sink=t['sink']); mirror(t2, 'LA_ff_G', 'Left Arm')

# ================================================================= TORSO
sm = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
def chest(w, v): f = np.exp(-((v-.36)/.40)**2)*sm((1.12-np.abs(w))/.5)*.115; bk = np.exp(-((v-.44)/.42)**2)*sm((np.abs(w)-BK+1.35)/.5)*.075; return f+bk
BK = Tube(1.19, .575).L/2; T = Tube(1.19, .575, bulge=chest, xmin=-1.014, xmax=1.014); TP = Tube(1.17, .555, xmin=-1.012, xmax=1.012); C = T.L/2; TO = 'Torso'; X = (.55, 0, 0)
for k, (y0, y1, t0) in enumerate([(.42, 1.0, 1.98), (-.10, .46, 2.10), (-.60, -.06, 2.22), (-1.0, -.56, 2.34)]): P(f'T_b{k+1}', TO, J(band(TP, *ribs(y0, y1, 4, .020, .006)), *([plate(CAP(1.0, 1), rect(-.556, -1.008, .556, 1.008, .07), h=-.002, t=.016, bev=.008, mat='dark', under=None)] if k == 0 else [plate(CAP(-1.0, 0), rect(-1.008, -.556, 1.008, .556, .07), h=-.002, t=.012, bev=.006, mat='dark', under=None)] if k == 3 else [])), t0, .5, slide=(0, .34, 0) if k else (0, .1, 0), sink=0, s0=.93)
def two(nm, q, tR, tL, **kw):
    """right plate + mirrored left plate, both arriving from the armed side"""
    f = kw.pop('feats', []); mot = {k: kw.pop(k) for k in ('d', 'hinge', 'flare', 'sink', 's0', 'slide', 'glow', 'out') if k in kw}; sl = mot.pop('slide', X); r = P('T_'+nm+'R'+('_G' if mot.get('glow') else ''), TO, plate(kw.pop('sh', T), q, feats=f, **kw), tR, slide=sl, **mot); mirror(r, 'T_'+nm+'L'+('_G' if mot.get('glow') else ''), TO, tL-tR, slide=(.45, sl[1], sl[2])); return r
q = [(.18, .68), (.64, .77), (.96, .60), (1.20, .52), (1.22, .14), (.92, -.02), (.50, -.05), (.27, .05), (.36, .22), (.40, .36), (.34, .52)]
two('pec', q, 2.34, 2.62, h=.035, t=.07, bev=.03, d=.75, hinge='right', flare=74, feats=[pad([(.50, .56), (.68, .66), (.92, .52), (1.10, .45), (1.10, .24), (.86, .10), (.52, .06), (.42, .10), (.50, .28), (.52, .42)], 'red', .018, .02), groove((.30, .62), (.62, .71), (.94, .55), (1.18, .46)), groove((.56, .10), (.62, .30), (.92, .36), (1.08, .32)), pad([(.68, .14), (.84, .16), (1.02, .26), (.98, .30), (.72, .26)], 'gold', .012), *bolts((.30, .60), (.40, .02), (1.14, .20), (1.12, .48))])
q = [(.07, .66), (.22, .74), (.64, .84), (.98, .67), (1.22, .59), (1.22, .82), (.96, .99), (.34, .99), (.07, .84)]
two('col', q, 2.20, 2.72, h=.075, t=.05, bev=.022, mat='gold', d=.62, hinge='top', flare=58, feats=[groove((.12, .80), (.36, .92), (.92, .92), (1.14, .78)), pad([(.42, .83), (.64, .895), (.88, .80), (.86, .87), (.42, .88)], 'dark', -.014, .008), *bolts((.16, .74), (1.10, .72))])
TF = Flat((0, 1.0, 0), (0, 0, 1), (1, 0, 0))
two('trap', [(-.60, .34), (-.44, .50), (0, .60), (.44, .50), (.60, .34), (.62, .995), (-.62, .995)], 2.08, 2.80, sh=TF, h=.0, t=.055, bev=.022, d=.55, sink=.2, slide=(.3, 0, 0), out=(0, 1, 0), feats=[groove((-.5, .74), (.5, .74)), *vents(-.2, .80, .2, .92, 3), *bolts((-.48, .60), (.48, .60))])
q = [(.44, -.10), (.92, -.07), (1.20, .08), (1.76, .08), (1.76, -.40), (1.14, -.44), (.48, -.30)]
two('rib', q, 2.66, 2.86, h=.028, t=.05, bev=.02, mat='red2', d=.62, hinge='right', flare=52, feats=[*vents(.62, -.27, .98, -.14, 3, -.03), groove((1.10, -.40), (1.18, .02)), groove((1.24, -.10), (1.72, -.10)), groove((1.24, -.26), (1.72, -.26)), *bolts((.54, -.18), (1.30, .02))])
q = [(.48, -.35), (1.12, -.50), (1.76, -.46), (1.76, -.80), (1.0, -.80), (.52, -.70)]
two('obl', q, 2.92, 3.04, h=.036, t=.05, bev=.02, d=.6, hinge='right', flare=48, feats=[trim(q, .035, .060), groove((1.14, -.54), (1.10, -.76)), *bolts((.62, -.52), (1.62, -.64))])
two('hip', [(.74, -.76), (1.76, -.76), (1.76, -1.0), (.60, -1.0), (.62, -.88)], 3.18, 3.26, h=.05, t=.05, bev=.02, d=.55, hinge='top', flare=50, slide=(.2, .2, 0), feats=[pad([(.92, -.82), (1.40, -.82), (1.34, -.95), (.86, -.95)], 'gold', .014), *bolts((.74, -.90), (1.58, -.88))])
CF_ = Flat((0, .33, -.575-.115), (-1, 0, 0), (0, 1, 0)); hx = ngon((0, 0), .325, 6)
P('T_core', TO, J(plate(CF_, hx, h=-.05, t=.125, bev=.03, mat='gold', holes=[ngon((0, 0), .192, 24)], feats=[pad(ngon((.262*np.cos(a), .262*np.sin(a)), .034, 6), 'dark', -.016, .006) for a in np.arange(6)*np.pi/3]+[groove((.225*np.cos(a), .225*np.sin(a)), (.27*np.cos(a), .27*np.sin(a)), w=.03) for a in np.arange(6)*np.pi/3+np.pi/6], dense=False), plate(CF_, ngon((0, 0), .194, 24), h=-.05, t=.03, bev=.004, mat='black', under=None)), 2.50, .6, slide=(.1, 0, 0), sink=.3, s0=.7, out=(0, 0, -1))
g = ring((0, 0), .128, .184, 36)
for k in range(9): a = k*2*np.pi/9; g = g.difference(Polygon(ngon((.184*np.cos(a), .184*np.sin(a)), .024, 4, a)))
P('T_cring', TO, plate(CF_, g, h=-.02, t=.075, bev=.012, mat='steel', dense=False), 2.62, 1.1, slide=(0, 0, 0), sink=.3, turn=-300, ax=(0, 0, -1), pv=(0, .33, -.7), s0=.7, out=(0, 0, -1))
P('T_core_G', TO, J(plate(CF_, ngon((0, 0), .092, 6), h=-.02, t=.085, bev=.022, mat='glow'), plate(CF_, ring((0, 0), .106, .118, 24), h=-.02, t=.06, bev=.004, mat='glow')), 2.95, .5, sink=.12, s0=.5, glow=True, out=(0, 0, -1))
q = sym([(.0, .02), (.24, .02), (.40, -.10), (.40, -.24), (.0, -.34)][::-1])[:]
P('T_ab1', TO, plate(T, [(.0, -.34), (.40, -.24), (.40, -.10), (.24, .02), (-.24, .02), (-.40, -.10), (-.40, -.24)], h=.058, t=.05, bev=.02, mat='gold', feats=[pad([(0, -.27), (.30, -.20), (.30, -.11), (.18, -.04), (-.18, -.04), (-.30, -.11), (-.30, -.20)], 'dark', -.014, .01), *vents(-.16, -.21, .16, -.09, 3)]), 2.86, .5, slide=(0, .26, 0), hinge='top', flare=40)
for k, (y, t0) in enumerate([(-.24, 2.96), (-.47, 3.06)]): P(f'T_ab{k+2}', TO, plate(T, [(0, y-.33), (.43, y-.22), (.43, y), (0, y-.10), (-.43, y), (-.43, y-.22)], h=.044-.016*k, t=.048, bev=.02, feats=[groove((0, y-.12), (0, y-.31)), pad([(.09, y-.16), (.35, y-.10), (.35, y-.18), (.09, y-.25)], 'red2', .012), pad([(-.09, y-.25), (-.35, y-.18), (-.35, y-.10), (-.09, y-.16)], 'red2', .012)]), t0, .5, slide=(0, .26, 0), hinge='top', flare=40)
P('T_belt', TO, plate(T, [(-.56, -.76), (.56, -.76), (.64, -.86), (.54, -1.0), (-.54, -1.0), (-.64, -.86)], h=.046, t=.052, bev=.02, mat='dark', feats=[pad([(-.16, -.79), (.16, -.79), (.22, -.88), (.12, -.98), (-.12, -.98), (-.22, -.88)], 'gold', .024, .02), pad(rect(.30, -.95, .48, -.81, .02), 'red', .014), pad(rect(-.48, -.95, -.30, -.81, .02), 'red', .014), groove((-.08, -.88), (.08, -.88))]), 3.12, .5, slide=(0, .24, 0), hinge='top', flare=45)
G = Tube(.80, .70, n=3.6)
P('T_gorgF', TO, plate(G, [(0, .93), (.50, .99), (1.10, .99), (1.18, 1.16), (.62, 1.14), (.0, 1.03), (-.62, 1.14), (-1.18, 1.16), (-1.10, .99), (-.50, .99)], h=.0, t=.05, bev=.02, mat='red2', feats=[groove((.12, 1.0), (.60, 1.08), (1.08, 1.09)), groove((-.12, 1.0), (-.60, 1.08), (-1.08, 1.09))]), 3.22, .5, slide=(0, -.24, 0), sink=.08)
P('T_gorgB', TO, plate(G, [(G.L/2-1.05, .99), (G.L/2+1.05, .99), (G.L/2+1.08, 1.18), (G.L/2+.46, 1.32), (G.L/2-.46, 1.32), (G.L/2-1.08, 1.18)], h=.0, t=.05, bev=.02, mat='red2', feats=[pad([(G.L/2-.3, 1.10), (G.L/2+.3, 1.10), (G.L/2+.24, 1.26), (G.L/2-.24, 1.26)], 'gold', .012)]), 3.28, .5, slide=(0, -.28, 0), sink=.08)
# back (distance from the spine -> arc position)
bk = lambda pts: [(C-d, y) for d, y in pts]
nz = [(.40, .30), (.74, .30), (.80, .40), (.72, .58), (.42, .58), (.36, .48)]
q = [(.17, .82), (.60, .92), (.98, .78), (1.28, .62), (1.28, .16), (.86, .0), (.34, .06), (.17, .26)]
two('scap', bk(q), 2.26, 2.76, h=.035, t=.07, bev=.03, d=.7, hinge='left', flare=62, holes=[bk(nz)], feats=[dict(p=[inset(bk(nz), -.05).difference(inset(bk(nz), -.012))], h=.016, b=.010, m='gold'), groove(*bk([(.24, .74), (.60, .83), (.96, .70), (1.22, .55)])), groove(*bk([(.30, .16), (.86, .10), (1.20, .24)])), *bolts(*bk([(.26, .34), (1.18, .44), (.26, .66)]))])
two('noz', bk([(.38, .28), (.76, .28), (.82, .40), (.74, .60), (.40, .60), (.34, .48)]), 2.36, 2.86, h=.02, t=.03, bev=.01, mat='black', d=.6, feats=[dict(p=[bk(s)[::-1] for s in slats(.42, .32, .74, .56, 3, .45)], h=.036, b=.010, m='steel')])
two('noz2', bk([(.42, .33), (.74, .33), (.74, .55), (.42, .55)]), 2.36, 2.86, h=.03, t=.032, bev=.006, mat='glow', d=.6, glow=True)
q = [(.18, .06), (.80, -.05), (1.28, .11), (1.28, -.40), (1.10, -.78), (.62, -.80), (.18, -.70)]
two('lum', bk(q), 2.74, 2.94, h=.03, t=.05, bev=.022, mat='red2', d=.62, hinge='left', flare=50, feats=[trim(bk(q), .04, .065), groove(*bk([(.30, -.20), (.70, -.30), (1.18, -.22)])), *vents(C-.92, -.62, C-.56, -.46, 3), *bolts(*bk([(.30, -.58), (1.14, -.10)]))])
for k in range(5): y = .84-.36*k; P(f'T_sp{k+1}', TO, plate(T, [(C-.13, y-.16), (C-.09, y-.20), (C+.09, y-.20), (C+.13, y-.16), (C+.15, y+.10), (C, y+.15), (C-.15, y+.10)], h=.075, t=.055, bev=.024, mat='gold' if k % 2 == 0 else 'dark', feats=[pad(ngon((C, y-.02), .055, 6), 'steel' if k % 2 else 'dark', .012, .01)]), 2.56+.08*k, .45, slide=(0, .3, 0), sink=.16, s0=.8)
two('hipb', bk([(.0, -.80), (.70, -.84), (1.28, -.80), (1.28, -1.0), (.0, -1.0)]), 3.14, 3.22, h=.04, t=.05, bev=.02, d=.5, hinge='top', flare=45, slide=(.2, .2, 0), feats=[groove(*bk([(.10, -.92), (1.20, -.92)]))])

# ================================================================= LEGS
def toe(w, v): return .15*sm((-.60-v)/.22)*sm((.84-np.abs(w))/.42)
L = Tube(.58, .585, bulge=toe, xmin=-.508, dv=.13); LP = Tube(.57, .57, xmin=-.506); RL = 'Right Leg'; UP = (0, .34, 0); i0 = len(PCS)
for k, (y0, y1, t0) in enumerate([(.42, 1.0, 3.28), (-.02, .46, 3.46), (-.50, .02, 3.64), (-.98, -.46, 3.82)]): P(f'RL_b{k+1}', RL, J(band(LP, *ribs(y0, y1, 3, .020, .006)), *([plate(CAP(1.0, 1), rect(-.572, -.504, .572, .572, .10), h=-.004, t=.010, bev=.004, mat='dark', under=None)] if k == 0 else [])), t0, .48, slide=UP, sink=0, s0=.93)
q = [(-.50, .78), (.28, .88), (.54, .70), (.54, .32), (.30, .16), (-.26, .16), (-.50, .30)]
P('RL_th', RL, plate(L, q, h=.035, t=.06, bev=.026, feats=[pad([(-.32, .70), (.18, .77), (.36, .62), (.36, .38), (.20, .27), (-.18, .27), (-.32, .38)], 'red', .018, .02), groove((-.02, .30), (-.02, .74)), groove((-.46, .56), (-.35, .56)), *bolts((.44, .66), (-.40, .30), (.40, .34))]), 3.44, .65, slide=UP, hinge='top', flare=54)
q = [(.60, .92), (1.52, .92), (1.74, .72), (1.64, .26), (1.32, .10), (.92, .10), (.62, .26)]
P('RL_hip', RL, plate(L, q, h=.05, t=.06, bev=.026, feats=[trim(q, .045, .075), pad([(.84, .78), (1.36, .78), (1.44, .66), (1.36, .36), (1.12, .26), (.90, .36)], 'red2', .016, .018), *vents(.98, .46, 1.26, .66, 4), *bolts((.72, .84), (1.58, .70), (1.12, .18))]), 3.36, .68, slide=UP, hinge='top', flare=62)
P('RL_tb', RL, plate(L, [(1.80, .84), (2.64, .84), (2.64, .28), (2.40, .18), (2.04, .18), (1.80, .28)], h=.035, t=.05, bev=.022, mat='red2', feats=[groove((2.22, .22), (2.22, .80)), groove((1.84, .54), (2.60, .54)), *bolts((1.92, .74), (2.52, .74), (1.92, .36), (2.52, .36))]), 3.52, .6, slide=UP, hinge='top', flare=50)
P('RL_kn', RL, plate(L, [(-.30, .18), (0, .28), (.34, .18), (.42, .0), (.28, -.20), (0, -.28), (-.26, -.20), (-.38, .0)], h=.075, t=.065, bev=.032, mat='gold', feats=[pad([(-.17, .10), (0, .17), (.19, .10), (.24, 0), (.15, -.12), (0, -.17), (-.14, -.12), (-.21, 0)], 'gold', .026, .03), groove((-.36, 0), (-.23, 0)), groove((.26, 0), (.40, 0)), pad(ngon((.015, 0), .06, 6), 'dark', -.018, .012)]), 3.76, .55, slide=UP, sink=.18, hinge='top', flare=58)
P('RL_kw', RL, plate(L, ngon((1.06, .0), .17, 10), h=.055, t=.055, bev=.026, mat='gold', feats=[pad(ngon((1.06, 0), .105, 10), 'dark', -.02, .012), pad(ngon((1.06, 0), .06, 6), 'steel', .024, .014)]), 3.84, .5, slide=UP, sink=.2, s0=.7)
q = [(-.50, -.12), (-.24, -.22), (0, -.31), (.28, -.22), (.56, -.10), (.60, -.46), (.44, -.74), (-.38, -.74), (-.50, -.50)]
P('RL_sh', RL, plate(L, q, h=.045, t=.065, bev=.028, feats=[pad([(-.12, -.36), (.0, -.40), (.14, -.36), (.18, -.52), (.10, -.70), (-.08, -.70), (-.16, -.52)], 'gold', .022, .022), groove((-.44, -.24), (-.22, -.34), (-.26, -.54), (-.18, -.72)), groove((.50, -.22), (.26, -.34), (.30, -.54), (.22, -.72)), *bolts((-.38, -.50), (.46, -.50), (.44, -.26))]), 3.90, .65, slide=UP, hinge='top', flare=60)
q = [(.66, -.04), (.86, -.14), (1.06, -.21), (1.28, -.14), (1.52, -.04), (1.72, -.18), (1.66, -.64), (.72, -.64), (.66, -.44)]
P('RL_co', RL, plate(L, q, h=.035, t=.055, bev=.024, feats=[pad([(.84, -.28), (1.06, -.34), (1.30, -.28), (1.30, -.54), (.84, -.54)], 'red2', .016, .016), *vents(.94, -.50, 1.20, -.38, 3), groove((1.42, -.10), (1.42, -.60)), *bolts((.76, -.56), (1.58, -.22), (1.56, -.56))]), 3.98, .62, slide=UP, hinge='left', flare=62)
q = [(1.78, -.02), (2.66, -.02), (2.66, -.44), (2.50, -.62), (1.96, -.62), (1.78, -.46)]
P('RL_cb', RL, plate(L, q, h=.04, t=.06, bev=.026, feats=[pad([(1.96, -.14), (2.48, -.14), (2.44, -.46), (2.00, -.46)], 'dark', -.022, .012), dict(p=slats(2.02, -.44, 2.42, -.17, 3, .42), h=.03, b=.012, m='gold'), *bolts((1.88, -.10), (2.56, -.10), (2.22, -.55))]), 4.06, .62, slide=UP, hinge='top', flare=56)
P('RL_an', RL, band(L, [(-.80, 0), (-.79, .035), (-.765, .046), (-.715, .046), (-.69, .035), (-.68, 0)], ['dark', 'gold', 'gold', 'gold', 'dark']), 4.16, .45, slide=(0, .3, 0), sink=0, s0=.92)
q = [(-.50, -.985), (.52, -.985), (.60, -.84), (.42, -.76), (-.36, -.76), (-.50, -.82)]
P('RL_toe', RL, plate(L, q, h=.03, t=.055, bev=.024, feats=[pad([(-.40, -.965), (.42, -.965), (.36, -.87), (-.32, -.87)], 'gold', .016, .016), groove((-.46, -.82), (.52, -.82))]), 4.24, .55, slide=(0, .22, 0), hinge='top', flare=58)
q = [(.66, -.985), (1.50, -.985), (1.60, -.86), (1.40, -.76), (.82, -.76), (.66, -.84)]
P('RL_bo', RL, plate(L, q, h=.03, t=.05, bev=.022, mat='red', feats=[trim(q, .035, .06), *bolts((.84, -.88), (1.40, -.88))]), 4.32, .5, slide=(0, .22, 0), hinge='top', flare=55)
P('RL_bh', RL, plate(L, [(1.66, -.985), (2.66, -.985), (2.66, -.80), (2.50, -.72), (1.84, -.72), (1.66, -.82)], h=.03, t=.055, bev=.022, mat='red2', feats=[pad([(1.96, -.95), (2.36, -.95), (2.30, -.80), (2.02, -.80)], 'gold', .014)]), 4.38, .5, slide=(0, .22, 0), hinge='top', flare=55)
SF = Flat((0, -.975, 0), (1, 0, 0), (0, 0, 1)); q = [(-.50, -.70), (.30, -.76), (.54, -.60), (.56, .44), (.44, .56), (-.50, .56)]
P('RL_sole', RL, plate(SF, q, h=-.01, t=.035, bev=.012, mat='black', holes=[ngon((.02, .06), .20, 16)], feats=[dict(p=[ring((.02, .06), .22, .27, 16)], h=.006, b=.004, m='gold')]+[groove((-.42, z), (.46, z), w=.03, h=-.012) for z in (-.56, -.44, -.32, .40, .48)], dense=False), 4.44, .4, slide=(0, .14, 0), sink=0, s0=.92)
P('RL_sole_G', RL, plate(SF, ngon((.02, .06), .16, 12), h=-.01, t=.022, bev=.01, mat='glow'), 4.44, .4, slide=(0, .14, 0), sink=0, s0=.92, glow=True)
for p in PCS[i0:]: mirror(p, p['name'].replace('RL', 'LL'), 'Left Leg', .10)

# ================================================================= HELMET
H = dict(a=.67, b=.70, c=.76, n1=3.2, n2=3.1, o=(0, .03, .01)); Hf, Hs, Hr, Hn, Ht = [Dome(mode=m, **H) for m in ('front', 'side', 'right', 'fan', 'top')]; HD = 'Head'; hq = Hs.t.L; an = lambda deg: np.radians(deg)*.7
P('H_inB', HD, plate(Hs, rect(hq*.24, -.60, hq*.76, .63, .05), h=-.012, t=.018, bev=.006, mat='black', dense=False), 4.16, .5, slide=(0, -.5, 0), sink=.04, s0=.9)
P('H_inF', HD, plate(Hs, rect(-hq*.27, -.60, hq*.27, .63, .05), h=-.012, t=.018, bev=.006, mat='black', dense=False), 4.24, .5, slide=(0, -.6, 0), sink=.04, s0=.9)
P('H_inT', HD, plate(Ht, ngon((0, 0), .60, 16), h=-.012, t=.018, bev=.006, mat='black', dense=False), 4.34, .45, slide=(0, -.2, .3), sink=.1, s0=.8)
fan = dict(ax=(1, 0, 0), pv=(0, .03, .01), sink=.0, s0=.94)
def hood(k, a0, a1, w0, w1, h, t0, turn, mat='red', crest=True):
    q = [(-w0, an(a0)), (0, an(a0-3)), (w0, an(a0)), (w1, an(a1)), (0, an(a1)), (-w1, an(a1))]; ym, dy = (an(a0)+an(a1))/2, an(a1)-an(a0)
    P(f'H_l{k}', HD, plate(Hn, q, h=h, t=.045, bev=.022, mat=mat, feats=([pad([(-.07, an(a0)+.05), (.07, an(a0)+.05), (.07, an(a1)-.03), (-.07, an(a1)-.03)], 'gold', .02, .016)] if crest else [])+[groove((s*.17, an(a0)+.03), (s*.17, an(a1)-.03)) for s in (-1, 1)]+[groove((s*.24, ym), (s*(w0-.05), ym)) for s in (-1, 1)]), t0, .62, turn=turn, **fan)
hood(1, 174, 216, .56, .46, .000, 4.30, 38); hood(2, 134, 180, .57, .56, .014, 4.38, 78); hood(3, 92, 140, .57, .57, .028, 4.46, 118); hood(4, 40, 98, .47, .57, .042, 4.54, 160)
q = [(-.53, .30), (-.36, .47), (-.10, .56), (.30, .56), (.55, .34), (.59, -.18), (.38, -.54), (.02, -.52), (-.10, -.22), (-.42, -.10), (-.53, .04)]
r = P('H_sideR', HD, plate(Hr, q, h=.030, t=.045, bev=.022, holes=[ngon((.12, .04), .185, 16)], feats=[groove((-.42, .22), (-.20, .36), (.0, .40), (.30, .40), (.45, .24)), groove((-.30, -.02), (-.14, .06), (-.14, .22)), groove((.36, -.44), (.46, -.18), (.46, .10)), *bolts((-.44, .08), (.20, -.42), (.50, .24), (.0, .49))]), 4.62, .62, slide=(0, -.25, .25), hinge='right', flare=58, out=(1, 0, 0)); mirror(r, 'H_sideL', HD, .06)
r = P('H_earR', HD, cyl((.60, .07, .13), (.78, .07, .13), .18, 20, prof=[(0, .178), (.62, .178), (.72, .160), (.74, .150), (.66, .138), (.66, .088), (.92, .080), (1, .060)], mats=['gold', 'gold', 'gold', 'dark', 'black', 'steel', 'steel']), 4.80, .45, turn=-140, ax=(1, 0, 0), pv=(.7, .07, .13), sink=.2, s0=.8, out=(1, 0, 0)); mirror(r, 'H_earL', HD, .05, turn=140)
r = P('H_earR_G', HD, J(cyl((.70, .07, .13), (.738, .07, .13), .13, 20, 'glow', prof=[(0, .134), (1, .134)])), 4.80, .45, sink=.2, s0=.8, glow=True, out=(1, 0, 0)); mirror(r, 'H_earL_G', HD, .05)
q = [(.30, -.46), (.44, -.28), (.62, -.12), (.86, -.08), (1.16, -.24), (1.42, -.50), (1.26, -.61), (.36, -.61)]
r = P('H_jawR', HD, plate(Hs, q, h=.034, t=.05, bev=.022, mat='red2', feats=[trim(q, .035, .058), *vents(.74, -.50, .98, -.36, 3)]), 4.76, .55, slide=(0, -.2, .3), hinge='right', flare=62); mirror(r, 'H_jawL', HD, .06)
P('H_chin', HD, plate(Hs, [(-.30, -.46), (-.16, -.40), (.16, -.40), (.30, -.46), (.34, -.61), (-.34, -.61)], h=.050, t=.05, bev=.022, mat='dark', feats=[*vents(-.13, -.56, .13, -.45, 3), pad([(.20, -.47), (.27, -.50), (.29, -.57), (.20, -.57)], 'gold', .010, .008), pad([(-.29, -.57), (-.27, -.50), (-.20, -.47), (-.20, -.57)], 'gold', .010, .008)]), 4.90, .5, slide=(0, -.25, 0), hinge='bot', flare=40)
eye = [(.095, -.035), (.17, -.075), (.34, -.055), (.435, .035), (.445, .105), (.40, .11), (.21, .035)]
face = [(0, .36), (.16, .48), (.42, .43), (.55, .20), (.54, -.06), (.40, -.24), (.33, -.42), (.20, -.52), (0, -.55), (-.20, -.52), (-.33, -.42), (-.40, -.24), (-.54, -.06), (-.55, .20), (-.42, .43), (-.16, .48)]
ff = []
for s in (1, -1): f = (lambda pts: pts if s > 0 else mx(pts)); ff += [pad(f([(.09, .045), (.20, .10), (.40, .175), (.46, .19), (.40, .31), (.18, .33), (.07, .24)]), 'red', .020, .018), dict(p=line([(s*x, y) for x, y in [(.11, -.13), (.24, -.17), (.36, -.14), (.44, -.05)]], .02), h=-.016, b=.006, m='dark'), dict(p=line([(s*x, y) for x, y in [(.17, -.22), (.20, -.36), (.13, -.47)]], .02), h=-.016, b=.006, m='dark'), bolt((s*.34, -.27), .018)]
ff += [pad([(-.05, .02), (0, -.16), (.05, .02), (.035, .20), (0, .29), (-.035, .20)], 'gold', .026, .022), dict(p=line([(-.11, -.345), (0, -.36), (.11, -.345)], .024), h=-.020, b=.007, m='black'), dict(p=line([(-.08, -.43), (0, -.44), (.08, -.43)], .018), h=-.014, b=.006, m='dark')]
fm = dict(slide=(0, .22, 0), sink=.10, s0=.9)
r = P('H_face', HD, plate(Hf, face, h=.050, t=.055, bev=.026, mat='gold', holes=[eye, mx(eye)], feats=ff), 5.02, .62, hinge='top', flare=78, out=(0, 0, -1), **fm)
ex = [list(inset(e, -.02).exterior.coords)[:-1] for e in (eye, mx(eye))]; g = P('H_face_G', HD, J(*[plate(Hf, e, h=.046, t=.030, bev=.008, mat='glow') for e in ex]), 5.02, .62, glow=True, out=(0, 0, -1), **fm); g.update(ax=r['ax'], pv=r['pv'], flare=78)

TEND = max(p['t0']+p['d'] for p in PCS)
clamp = lambda x: min(max(x, 0.), 1.)
def pose(p, T):
    """limb-local motion of a plate at time T -> (visible, R, t, scale): v' = R(v*s about c) + t"""
    k = clamp((T-p['t0'])/p['d']); a = clamp(k/.62); a = a*a*(3-2*a); b = clamp((k-.30)/.45); b = 1-(1-b)**3; f = np.sin(np.pi*clamp((k-.22)/.66))
    z = clamp((k-.88)/.12); f = f*(1.-0*z)+.05*np.sin(np.pi*z); e = clamp(k/.5); s = p['s0']+(1-p['s0'])*(1-(1-e)**3)
    R = rot(p['ax'], p['flare']*f+p['turn']*(1-a)); return (k > 0 or p['always']), R, p['pv']-R@p['pv']+p['slide']*(1-a)+p['sink']*(1-b), s
if __name__ == '__main__':
    n = sum(len(p['m'].F) for p in PCS); tr = sum(sum(len(f)-2 for f in p['m'].F) for p in PCS); print(len(PCS), 'pieces', tr, 'triangles, max', max((sum(len(f)-2 for f in p['m'].F), p['name']) for p in PCS), 'time', round(TEND, 2))
    assert len({p['name'] for p in PCS}) == len(PCS)
