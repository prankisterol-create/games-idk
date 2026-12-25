"""Hard-surface plate kit.

Every armour plate is a height field over a 2D outline, wrapped onto a shell that fits an R6 limb.
Coordinates are Roblox limb-local studs: +X right, +Y up, -Z forward.
"""
import bpy, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from mathutils.geometry import delaunay_2d_cdt

# ---------------------------------------------------------------- shells
class Tube:
    """Rounded-square sleeve. u = arc length from the front centre (+u towards +X), v = height."""
    def __init__(s, a, b, n=6, bulge=None, xmin=-9, xmax=9, dv=.24):
        s.a, s.b, s.n, s.bulge, s.xmin, s.xmax = a, b, n, bulge, xmin, xmax
        t = np.linspace(0, 2*np.pi, 16001); sn, cs = np.sin(t), np.cos(t)
        c = np.c_[a*np.sign(sn)*np.abs(sn)**(2/n), -b*np.sign(cs)*np.abs(cs)**(2/n)]
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; s.L = d[-1]
        s.S = np.linspace(0, s.L, 4001); s.C = np.c_[np.interp(s.S, d, c[:, 0]), np.interp(s.S, d, c[:, 1])]
        g = np.gradient(s.C, axis=0); ang = np.unwrap(np.arctan2(g[:, 1], g[:, 0]))
        q = np.floor((ang-ang[0])/np.radians(13)) + 1e-9*0; cut = s.S[1:][np.diff(q) != 0]
        lines = [0.]
        for x in np.r_[cut, s.L]:
            gap = x-lines[-1]
            if gap < .02: continue
            k = int(np.ceil(gap/.3)); lines += list(lines[-1]+gap*np.arange(1, k+1)/k)
        base = np.array(lines[:-1]); s.us = np.sort(np.r_[base-s.L, base, base+s.L]); s.vs = np.arange(-2, 2, dv)+.013
    def raw(s, u, v):
        w = np.mod(u, s.L); x = np.interp(w, s.S, s.C[:, 0]); z = np.interp(w, s.S, s.C[:, 1])
        e = 1e-3; tx = np.interp(np.mod(u+e, s.L), s.S, s.C[:, 0])-np.interp(np.mod(u-e, s.L), s.S, s.C[:, 0]); tz = np.interp(np.mod(u+e, s.L), s.S, s.C[:, 1])-np.interp(np.mod(u-e, s.L), s.S, s.C[:, 1])
        n = np.c_[-tz*0+tz*-1*-1, tx*0, -tx]; n /= np.linalg.norm(n, axis=1)[:, None]+1e-12
        P = np.c_[x, v, z]
        return P + n*s.bulge(np.where(w > s.L/2, w-s.L, w), v)[:, None] if s.bulge else P
    def at(s, u, v, h):
        u, v = np.asarray(u, float), np.asarray(v, float); e = 2e-3
        du = s.raw(u+e, v)-s.raw(u-e, v); dv = s.raw(u, v+e)-s.raw(u, v-e); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12
        out = s.raw(u, v); flip = np.sign((n*(out*[1, 0, 1])).sum(1)); flip[flip == 0] = 1; P = out+n*flip[:, None]*np.asarray(h)[..., None]
        P[:, 0] = np.clip(P[:, 0], s.xmin, s.xmax); return P

class Dome:
    """Super-ellipsoid, addressed by projection. mode: front(x,y) top(x,z) right(z,y) fan(x, angle*.7) side(arc,y)"""
    def __init__(s, a, b, c, n1, n2, o=(0, 0, 0), mode='front', xmin=-9, xmax=9, step=.12, R=.7):
        s.p = (a, b, c, n1, n2); s.o = np.array(o, float); s.mode, s.xmin, s.xmax, s.R = mode, xmin, xmax, R
        s.us = np.arange(-4, 4, step)+.007; s.vs = np.arange(-4, 4, step)+.011
        if mode == 'side': s.t = Tube(a, b, n1); s.us = s.t.us
    def F(s, P):
        a, b, c, n1, n2 = s.p; q = np.abs(P/[a, c, b])+1e-9; return (q[:, 0]**n1+q[:, 2]**n1)**(n2/n1)+q[:, 1]**n2
    def raw(s, u, v):
        z = np.zeros_like(u); m = s.mode
        if m == 'front': o, d = np.c_[u, v, z], np.c_[z, z, z-1]
        elif m == 'top': o, d = np.c_[u, z, v], np.c_[z, z+1, z]
        elif m == 'right': o, d = np.c_[z, v, u], np.c_[z+1, z, z]
        elif m == 'fan': k = v/s.R; o, d = np.c_[u, z, z], np.c_[z, np.sin(k), -np.cos(k)]
        else: q = s.t.raw(u, z); o, d = np.c_[z, v, z], q/np.linalg.norm(q, axis=1)[:, None]
        lo, hi = np.zeros(len(u)), np.full(len(u), 3.)
        for _ in range(44): mid = (lo+hi)/2; f = s.F(o+d*mid[:, None]) > 1; hi = np.where(f, mid, hi); lo = np.where(f, lo, mid)
        return o+d*lo[:, None]
    def at(s, u, v, h):
        P = s.raw(np.asarray(u, float), np.asarray(v, float)); e = 1e-4; n = np.stack([s.F(P+np.eye(3)[k]*e)-s.F(P-np.eye(3)[k]*e) for k in range(3)], 1)
        n /= np.linalg.norm(n, axis=1)[:, None]+1e-12; P = P+n*np.asarray(h)[..., None]+s.o; P[:, 0] = np.clip(P[:, 0], s.xmin, s.xmax); return P

class Flat:
    def __init__(s, o, U, V): s.o, s.U, s.V = [np.array(k, float) for k in (o, U, V)]; s.N = np.cross(s.U, s.V); s.us = s.vs = np.arange(-4, 4, .5)+.013
    def at(s, u, v, h): u, v = np.asarray(u, float), np.asarray(v, float); return s.o+u[:, None]*s.U+v[:, None]*s.V+np.broadcast_to(np.asarray(h, float), u.shape)[:, None]*s.N

# ---------------------------------------------------------------- outline helpers
def ngon(c, r, n, rot=0., ry=None): t = np.arange(n)*2*np.pi/n+rot; return [(c[0]+r*np.cos(k), c[1]+(ry or r)*np.sin(k)) for k in t]
def ring(c, r0, r1, n, rot=0.): return Polygon(ngon(c, r1, n, rot), [ngon(c, r0, n, rot)])
def rect(x0, y0, x1, y1, c=0.): return [(x0+c, y0), (x1-c, y0), (x1, y0+c), (x1, y1-c), (x1-c, y1), (x0+c, y1), (x0, y1-c), (x0, y0+c)] if c else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def line(pts, w): return LineString(pts).buffer(w/2, cap_style='flat', join_style='mitre')
def inset(p, d): return Polygon(p).buffer(-d, join_style='mitre', mitre_limit=3)
def big(g): return max(g.geoms, key=lambda q: q.area) if isinstance(g, MultiPolygon) else g
def polys(g): return [] if g.is_empty else [q for q in getattr(g, 'geoms', [g]) if isinstance(q, Polygon) and q.area > 1e-5]
def slats(x0, y0, x1, y1, n, gap=.35, lean=0.):          # vent louvres
    h = (y1-y0)/n; return [[(x0, y0+h*k), (x1, y0+h*k+lean), (x1, y0+h*(k+1-gap)+lean), (x0, y0+h*(k+1-gap))] for k in range(n)]

# ---------------------------------------------------------------- mesh
class Mesh:
    def __init__(s): s.V, s.F, s.M, s.UV, s.x = [], [], [], [], 0.
    def add(s, V, F, M, UV, w):
        """UV: per-face lists in studs; the island is laid out to the right of the previous one"""
        o = len(s.V); s.V += [tuple(p) for p in V]; q = np.concatenate([np.asarray(k) for k in UV]); mn = q.min(0)
        for f, m, uv in zip(F, M, UV): s.F.append([o+i for i in f]); s.M.append(m); s.UV.append([(p[0]-mn[0]+s.x, p[1]-mn[1]) for p in np.asarray(uv)])
        s.x += (q.max(0)-mn)[0]+.05; return o
    def join(s, b): o = len(s.V); s.V += b.V; s.F += [[o+i for i in f] for f in b.F]; s.M += b.M; s.UV += [[(p[0]+s.x, p[1]) for p in q] for q in b.UV]; s.x += b.x+.05; return s
    def mirror(s): s.V = [(-x, y, z) for x, y, z in s.V]; s.F = [f[::-1] for f in s.F]; s.UV = [u[::-1] for u in s.UV]; return s

def loop_pts(r, us, vs, mx=.45):
    """ring -> vertices, subdivided wherever it crosses a shell grid line so it follows the curvature"""
    r = np.asarray(r)[:-1] if np.allclose(r[0], r[-1]) else np.asarray(r); out = []
    for p, q in zip(r, np.roll(r, -1, 0)):
        t = [0.]; d = q-p
        for G, k in ((us, 0), (vs, 1)):
            if abs(d[k]) > 1e-6 and (k == 0 or G is not None): t += [x for x in (G-p[k])/d[k] if 0 < x < 1]
        t = np.unique(np.round(t, 6)); L = np.hypot(*d); keep = [0.]
        for x in t[1:]:
            if (x-keep[-1])*L > .022 and (1-x)*L > .022: keep.append(x)
        keep.append(1.); fin = []
        for a, b in zip(keep[:-1], keep[1:]): n = max(1, int(np.ceil((b-a)*L/mx))); fin += list(a+(b-a)*np.arange(n)/n)
        out += [p+d*x for x in fin]
    return np.array(out)

def plate(shell, outline, h=.03, t=.05, bev=.018, feats=(), mat='red', edge=None, under='dark', holes=(), dense=True):
    """outline: 2D points. feats: dicts p=outline(s) h=+/-height b=bevel m=material"""
    P = Polygon(outline).buffer(0) if not isinstance(outline, Polygon) else outline
    for q in holes: P = P.difference(Polygon(q) if not isinstance(q, Polygon) else q)
    P = shapely.geometry.polygon.orient(big(P)); core = P.buffer(-bev, join_style='mitre', mitre_limit=2.5); safe = P.buffer(-bev*1.5, join_style='mitre')
    fs = []
    for f in feats:
        for q in (f['p'] if isinstance(f['p'], list) else [f['p']]):
            q = q if hasattr(q, 'geom_type') else Polygon(q)
            for g in polys(q.buffer(0).intersection(safe)): fs.append((g, f.get('h', .012), min(f.get('b', .01), .49*np.sqrt(g.area)), f.get('m', mat)))
    rings = []; lines = []
    def put(g):
        for q in polys(g):
            for r in [q.exterior, *q.interiors]:
                a = loop_pts(np.array(r.coords), shell.us, shell.vs if isinstance(shell, Dome) else None)
                if len(a) > 2: rings.append(a); lines.append(LineString(np.r_[a, a[:1]]))
    nb = 1+len(P.interiors); put(P); nb = len(rings); put(core)
    for g, _, b, _ in fs: put(g); put(g.buffer(-b, join_style='mitre', mitre_limit=2.5))
    x0, y0, x1, y1 = P.bounds; gu = shell.us[(shell.us > x0) & (shell.us < x1)]; gv = shell.vs[(shell.vs > y0) & (shell.vs < y1)]
    pts = np.array([(a, b) for a in gu for b in gv]).reshape(-1, 2)
    if len(pts): g = shapely.points(pts); ok = shapely.contains(P, g) & (shapely.distance(shapely.union_all(lines), g) > (.028 if dense else .05)); pts = pts[ok]
    verts, edges = [], []
    for r in rings: o = len(verts); n = len(r); verts += [tuple(k) for k in r]; edges += [(o+i, o+(i+1) % n) for i in range(n)]
    verts += [tuple(k) for k in pts]
    v2, _, fc, *_ = delaunay_2d_cdt(verts, edges, [], 0, 1e-5); v2 = np.array([(k[0], k[1]) for k in v2])
    tri = np.array([f for f in fc if len(f) == 3]); cen = v2[tri].mean(1); ok = shapely.contains(P, shapely.points(cen)); tri, cen = tri[ok], cen[ok]
    a, b, c = v2[tri[:, 0]], v2[tri[:, 1]], v2[tri[:, 2]]; ar = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]); tri = tri[np.abs(ar) > 1e-9]; cen = cen[np.abs(ar) > 1e-9]; ar = ar[np.abs(ar) > 1e-9]; tri[ar < 0] = tri[ar < 0][:, ::-1]
    g = shapely.points(v2); H = h+t-bev*.8*(1-np.minimum(shapely.distance(P.boundary, g)/bev, 1)); cg = shapely.points(cen); mm = np.full(len(tri), mat, object)
    if edge: mm[shapely.distance(P.boundary, cg) < bev] = edge
    for q, fh, fb, m in fs: ins = shapely.contains(q.buffer(1e-6), g); H = H+np.where(ins, fh*np.minimum(shapely.distance(q.boundary, g)/fb, 1), 0); mm[shapely.contains(q, cg)] = m
    M = Mesh(); used = np.unique(tri); re = -np.ones(len(v2), int); re[used] = np.arange(len(used)); top = shell.at(v2[used, 0], v2[used, 1], H[used])
    # orientation: make sure the front faces outwards
    q = shell.at(cen[:1, 0], cen[:1, 1], np.array([.0])); q2 = shell.at(cen[:1, 0], cen[:1, 1], np.array([.05])); f0 = top[re[tri[0]]]; s = np.dot(np.cross(f0[1]-f0[0], f0[2]-f0[0]), (q2-q)[0]); fl = s < 0
    T = tri[:, ::-1] if fl else tri; mir = -1 if fl else 1
    M.add(top, [list(re[k]) for k in T], list(mm), [v2[k]*[mir, 1] for k in T], 0)
    key = {(round(p[0], 4), round(p[1], 4)): i for i, p in enumerate(v2)}
    for r in rings[:nb]:                                  # rim walls
        n = len(r); d = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[r, r[:1]], axis=0).T))]; hi = shell.at(r[:, 0], r[:, 1], np.full(n, h+t-bev*.8)); lo = shell.at(r[:, 0], r[:, 1], np.full(n, h)); V = np.r_[hi, lo]
        F, U = [], []
        for i in range(n):
            j = (i+1) % n; w = t; f = [i, n+i, n+j, j]; u = [(d[i], w), (d[i], 0), (d[i+1], 0), (d[i+1], w)]
            if fl: f, u = f[::-1], u[::-1]
            F.append(f); U.append(u)
        cut = np.floor(d[:-1]/1.1).astype(int)            # short strips pack far better than one long ribbon
        for c in np.unique(cut): ix = np.where(cut == c)[0]; M.add(V, [F[i] for i in ix], [edge or mat]*len(ix), [[(x*.62, y*.62) for x, y in U[i]] for i in ix], 0)
    if under:                                             # back face, seen while a plate is swinging
        rr = rings[:nb]; vv, ee = [], []
        for r in rr: o = len(vv); n = len(r); vv += [tuple(k) for k in r]; ee += [(o+i, o+(i+1) % n) for i in range(n)]
        v3, _, fc, *_ = delaunay_2d_cdt(vv, ee, [], 0, 1e-5); v3 = np.array([(k[0], k[1]) for k in v3]); T3 = np.array([f for f in fc if len(f) == 3]); T3 = T3[shapely.contains(P, shapely.points(v3[T3].mean(1)))]
        a, b, c = v3[T3[:, 0]], v3[T3[:, 1]], v3[T3[:, 2]]; ar = (b[:, 0]-a[:, 0])*(c[:, 1]-a[:, 1])-(b[:, 1]-a[:, 1])*(c[:, 0]-a[:, 0]); T3 = T3[np.abs(ar) > 1e-9]; ar = ar[np.abs(ar) > 1e-9]
        T3[ar > 0] = T3[ar > 0][:, ::-1]; T3 = T3[:, ::-1] if fl else T3
        M.add(shell.at(v3[:, 0], v3[:, 1], np.full(len(v3), h)), [list(k) for k in T3], [under]*len(T3), [v3[k]*.3 for k in T3], 0)
    return weld(M)

def weld(M, tol=5e-5):
    V = np.array(M.V); k = np.round(V/tol).astype(np.int64); _, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); M.V = [tuple(p) for p in V[ix]]; F, MM, U = [], [], []
    for f, m, u in zip(M.F, M.M, M.UV):
        g = [int(inv[i]) for i in f]
        if len(set(g)) == len(g): F.append(g); MM.append(m); U.append(u)
    M.F, M.M, M.UV = F, MM, U; return M

def band(shell, prof, mats, ribs=0):
    """closed sleeve. prof: [(v,h)...] bottom to top; mats per span"""
    us = shell.us[(shell.us >= 0) & (shell.us < shell.L-1e-6)]; n = len(us); V, F, MM, U = [], [], [], []; w = 0.
    for v, h in prof: V.append(shell.at(us, np.full(n, v), np.full(n, h)))
    V = np.concatenate(V); e = np.r_[us, shell.L]; acc = np.r_[0, np.cumsum([np.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(prof[:-1], prof[1:])])]
    for k in range(len(prof)-1):
        for i in range(n): j = (i+1) % n; F.append([k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i]); MM.append(mats[k] if isinstance(mats, (list, tuple)) else mats); U.append([(e[i], acc[k]), (e[i+1], acc[k]), (e[i+1], acc[k+1]), (e[i], acc[k+1])])
    f0 = V[F[0]]; s = np.dot(np.cross(f0[1]-f0[0], f0[2]-f0[0]), f0[0]*[1, 0, 1])
    if s < 0: F = [f[::-1] for f in F]; U = [u[::-1] for u in U]
    M = Mesh(); M.add(V, F, MM, U, 0); return M

def cyl(p0, p1, r, n=10, mat='steel', bev=.012, prof=None, mats=None):
    """capped rod; prof optional [(t along, radius)...]"""
    p0, p1 = np.array(p0, float), np.array(p1, float); ax = p1-p0; L = np.linalg.norm(ax); ax /= L; a = np.cross(ax, [0, 1, 0] if abs(ax[1]) < .9 else [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(ax, a)
    prof = prof or [(0, r-bev), (bev/L, r), (1-bev/L, r), (1, r-bev)]; t = np.arange(n)*2*np.pi/n; V, F, MM, U = [], [], [], []
    for q, rr in prof: V += [p0+ax*L*q+rr*(np.cos(k)*a+np.sin(k)*b) for k in t]
    acc = np.r_[0, np.cumsum([np.hypot((y[0]-x[0])*L, y[1]-x[1]) for x, y in zip(prof[:-1], prof[1:])])]; c = 2*np.pi*max(x[1] for x in prof)/n
    for k in range(len(prof)-1):
        for i in range(n): j = (i+1) % n; F.append([k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i]); MM.append(mats[k] if mats else mat); U.append([(i*c, acc[k]), ((i+1)*c, acc[k]), ((i+1)*c, acc[k+1]), (i*c, acc[k+1])])
    M = Mesh(); M.add(V, F, MM, U, 0)
    for e, rv in ((0, True), (len(prof)-1, False)):
        rr = prof[e][1]; f = list(range(n)); f = f[::-1] if rv else f; W = V[e*n:(e+1)*n]; M.add(W, [f], [mats[-1] if mats else mat], [[(rr*np.cos(t[i]), rr*np.sin(t[i])) for i in f]], 0)
    return weld(M)
