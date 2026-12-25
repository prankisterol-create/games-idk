"""Builds every plate as a Blender object, packs UVs into 4 atlases, bakes PBR textures, exports GLB / FBX / JSON / .blend"""
import sys, os, re, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suit import *; import bpy, mathutils
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'models'); os.makedirs(OUT, exist_ok=True); WORK = os.environ.get('VG_WORK', OUT+'/../_work'); os.makedirs(WORK, exist_ok=True); RES = int(os.environ.get('RES', 1024)); SPP = int(os.environ.get('SPP', 24))
B = Vv([[-1, 0, 0], [0, 0, 1], [0, 1, 0.]]); FPS = 30
ATL = lambda p: {'Right Arm': 'Arms', 'Left Arm': 'Arms', 'Torso': 'Torso', 'Head': 'Helmet'}.get(p['limb'], 'Legs')
twin = lambda n: {'LA': 'RA', 'LL': 'RL'}.get(n[:2], '--')+n[2:]        # mirrored limbs reuse the baked texture of their twin

def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.render.fps = FPS; return s
def mesh_of(p, name, mat_of):
    V = (Vv(p['m'].V)-p['c'])@B.T; F, M, U = p['m'].F, p['m'].M, p['m'].UV
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); nm = {k: mat_of(k).name for k in sorted(set(M))}; slot = {n: i for i, n in enumerate(dict.fromkeys(nm.values()))}; [me.materials.append(bpy.data.materials[n]) for n in slot]     # one slot per material: importers split meshes by slot
    me.polygons.foreach_set('material_index', [slot[nm[k]] for k in M]); k = .36 if re.search(r'_(b\d|in[BFT]|an)$', name) else 2.2 if re.search(r'_D_(house|ring|iris|cans)', name) else 1.45 if name in ('H_face', 'T_core', 'T_cring', 'RA_D_side') else .75 if name.endswith(('cuff', 'sole')) else 1.; uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.concatenate([np.asarray(u, float).reshape(-1, 2) for u in U]).ravel()*k)
    me.polygons.foreach_set('use_smooth', [True]*len(F)); me.set_sharp_from_angle(angle=np.radians(38)); return me

# ------------------------------------------------------------------ procedural source materials (only used for baking)
LOOK = dict(red=((.45, .012, .009), .29, .82), red2=((.19, .007, .008), .35, .84), gold=((.74, .37, .075), .27, 1.), dark=((.040, .045, .054), .44, .85), steel=((.42, .44, .47), .30, 1.), black=((.010, .010, .012), .62, .25))
def source(kind, atlas, imgs):
    m = bpy.data.materials.new(f'src_{kind}_{atlas}'); m.use_nodes = True; t = m.node_tree; N, Lk = t.nodes, t.links; N.clear()
    def nd(ty, **kw):
        n = N.new('ShaderNode'+ty)
        for k, v in kw.items():
            if k.startswith('i_'): n.inputs[k[2:].replace('_', ' ')].default_value = v
            else: setattr(n, k, v)
        return n
    def mth(op, a, b=None, c=None, clamp=False):
        n = N.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((a, b, c)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: Lk.new(x, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, b):
        n = N.new('ShaderNodeMix'); n.data_type = 'RGBA'
        for i, x in ((0, f), (6, a), (7, b)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            elif isinstance(x, tuple): n.inputs[i].default_value = (*x, 1)
            else: Lk.new(x, n.inputs[i])
        return n.outputs[2]
    def ramp(x, a, b): n = N.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; Lk.new(x, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return n.outputs[0]
    geo = N.new('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
    def noise(scale, detail=4, rough=.6, vec=None, st=None):
        n = nd('TexNoise', i_Scale=scale, i_Detail=detail, i_Roughness=rough); v = vec or pos
        if st: mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = st; Lk.new(v, mp.inputs[0]); v = mp.outputs[0]
        Lk.new(v, n.inputs['Vector']); return n.outputs[0]
    col, ro, me = LOOK[kind]; painted = kind in ('red', 'red2', 'dark')
    bev = nd('Bevel', samples=6); bev.inputs['Radius'].default_value = .016; dp = N.new('ShaderNodeVectorMath'); dp.operation = 'DOT_PRODUCT'; Lk.new(bev.outputs[0], dp.inputs[0]); Lk.new(geo.outputs['True Normal'], dp.inputs[1])
    ao = nd('AmbientOcclusion', samples=6); ao.inputs['Distance'].default_value = .10; ao2 = nd('AmbientOcclusion', samples=6); ao2.inputs['Distance'].default_value = .5
    edge = mth('MULTIPLY', ramp(mth('SUBTRACT', 1., dp.outputs['Value']), .015, .16), ramp(ao.outputs['AO'], .62, .92))          # exposed edges only
    big_, fine = noise(3.2, 5), noise(26, 5, .7); wear = mth('MULTIPLY', edge, ramp(mth('ADD', big_, mth('MULTIPLY', fine, .55)), .70, .92), clamp=True)
    v = nd('TexVoronoi', feature='DISTANCE_TO_EDGE', i_Scale=5.5); dist = N.new('ShaderNodeVectorMath'); dist.operation = 'ADD'; w = N.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 9; Lk.new(pos, w.inputs['Vector']); sc_ = N.new('ShaderNodeVectorMath'); sc_.operation = 'SCALE'; sc_.inputs['Scale'].default_value = .16; Lk.new(w.outputs[1], sc_.inputs[0]); Lk.new(pos, dist.inputs[0]); Lk.new(sc_.outputs[0], dist.inputs[1]); Lk.new(dist.outputs[0], v.inputs['Vector'])
    scr = mth('MULTIPLY', mth('SUBTRACT', 1., ramp(v.outputs[0], .0, .006)), ramp(noise(2.6, 2), .56, .70), clamp=True)
    streak = noise(3.0, 6, .75, st=(16., 16., 1.)); grime = mth('MULTIPLY', mth('SUBTRACT', 1., ramp(ao.outputs['AO'], .25, .95)), ramp(mth('ADD', noise(7, 5), .18), .40, .72), clamp=True)
    c = mix(mth('MULTIPLY', ramp(big_, .3, .7), .30), col, tuple(x*.62 for x in col)); c = mix(mth('MULTIPLY', ramp(streak, .52, .78), .16), c, tuple(min(1, x*1.5+.012) for x in col))
    if painted: c = mix(mth('MULTIPLY', wear, .92), c, (.40, .37, .34)); c = mix(mth('MULTIPLY', scr, .55), c, (.33, .29, .27))
    else: c = mix(mth('MULTIPLY', wear, .5), c, tuple(min(1, x*1.35+.03) for x in col))
    c = mix(mth('MULTIPLY', grime, .72), c, (.012, .010, .009)); c = mix(mth('MULTIPLY', mth('SUBTRACT', 1., ramp(ao2.outputs['AO'], .1, .9)), .42), c, tuple(x*.25 for x in col))
    r_ = mth('ADD', mth('ADD', ro, mth('MULTIPLY', mth('SUBTRACT', fine, .5), .16)), mth('ADD', mth('MULTIPLY', grime, .32), mth('SUBTRACT', mth('MULTIPLY', scr, .10), mth('MULTIPLY', wear, .06))), clamp=True); m_ = mth('SUBTRACT', me, mth('MULTIPLY', grime, .55), clamp=True)
    cmb = N.new('ShaderNodeCombineColor'); cmb.inputs[0].default_value = 1.; Lk.new(ao2.outputs['AO'], cmb.inputs[0]); Lk.new(r_, cmb.inputs[1]); Lk.new(m_, cmb.inputs[2])
    em = N.new('ShaderNodeEmission'); em.name = 'EM'; out = N.new('ShaderNodeOutputMaterial'); bs = N.new('ShaderNodeBsdfPrincipled'); bs.name = 'BS'
    hgt = mth('ADD', mth('MULTIPLY', noise(60, 3, .6), .22), mth('ADD', mth('MULTIPLY', scr, -.8), mth('MULTIPLY', wear, -.45))); bmp = N.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = .30; bmp.inputs['Distance'].default_value = .004; Lk.new(hgt, bmp.inputs['Height']); b2 = nd('Bevel', samples=8); b2.inputs['Radius'].default_value = .009; Lk.new(b2.outputs[0], bmp.inputs['Normal']); Lk.new(bmp.outputs[0], bs.inputs['Normal'])
    im = N.new('ShaderNodeTexImage'); im.name = 'IM'; N.active = im; im.select = True; m['c'], m['atl'], m['kind'] = c.node.name, atlas, kind; m['orm'] = cmb.name; return m

def bake(sc, objs, imgs):
    sc.render.bake.margin = 6; sc.render.bake.margin_type = 'EXTEND';  sc.cycles.use_denoising = False; sc.world = bpy.data.worlds.new('w')
    src = [m for m in bpy.data.materials if m.name.startswith('src_')]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]
    for ch in ('Color', 'ORM', 'Normal'):
        t0 = time.time(); sc.cycles.samples = SPP if ch != 'Normal' else max(4, SPP//3)
        for m in src:
            t = m.node_tree; N = t.nodes; N['IM'].image = imgs[m['atl'], ch]; N.active = N['IM']; out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
            if ch == 'Normal': t.links.new(N['BS'].outputs[0], out.inputs[0])
            else: s = N[m['c']].outputs[2] if ch == 'Color' else N[m['orm']].outputs[0]; t.links.new(s, N['EM'].inputs[0]); t.links.new(N['EM'].outputs[0], out.inputs[0])
        bpy.ops.object.bake(type='NORMAL' if ch == 'Normal' else 'EMIT', use_clear=True, margin=6); print('baked', ch, round(time.time()-t0, 1), flush=True)

def final_mat(a, imgs, d):
    m = bpy.data.materials.new('VG_'+a); m.use_nodes = True; t = m.node_tree; N = t.nodes; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = 1
    def tex(ch, cs): n = N.new('ShaderNodeTexImage'); n.image = imgs[a, ch]; n.image.colorspace_settings.name = cs; return n
    t.links.new(tex('Color', 'sRGB').outputs[0], b.inputs['Base Color']); o = tex('ORM', 'Non-Color'); s = N.new('ShaderNodeSeparateColor'); t.links.new(o.outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness']); t.links.new(s.outputs[2], b.inputs['Metallic'])
    n = N.new('ShaderNodeNormalMap'); t.links.new(tex('Normal', 'Non-Color').outputs[0], n.inputs['Color']); t.links.new(n.outputs[0], b.inputs['Normal']); return m

def main():
    T0 = time.time(); sc = clean(); imgs = {}
    for a in ('Arms', 'Torso', 'Legs', 'Helmet'):
        for ch in ('Color', 'ORM', 'Normal'): i = bpy.data.images.new(f'VG_{a}_{ch}', RES, RES, float_buffer=False); i.colorspace_settings.name = 'sRGB' if ch == 'Color' else 'Non-Color'; imgs[a, ch] = i
    names = {p['name'] for p in PCS}; src = {}; objs = {}; col = sc.collection
    glow = bpy.data.materials.new('VG_Glow'); glow.use_nodes = True; g = glow.node_tree.nodes['Principled BSDF']; g.inputs['Base Color'].default_value = (.55, .9, 1, 1); g.inputs['Emission Color'].default_value = (.28, .78, 1, 1); g.inputs['Emission Strength'].default_value = 6
    for p in PCS:
        a = ATL(p); mo = (lambda k: glow) if p['glow'] else (lambda k: src[k, a] if (k, a) in src else src.setdefault((k, a), source(k, a, imgs))); o = bpy.data.objects.new(p['name'], mesh_of(p, p['name'], mo)); o.location = B@(p['c']+OFF[p['limb']]); col.objects.link(o); objs[p['name']] = o
    # ---- UV packing, one atlas per region, twins share
    for a in ('Arms', 'Torso', 'Legs', 'Helmet'):
        grp = [objs[p['name']] for p in PCS if ATL(p) == a and not p['glow'] and twin(p['name']) not in names]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in grp]; bpy.context.view_layer.objects.active = grp[0]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', scale=True, margin_method='SCALED', margin=.0045, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
        ar = sum(abs(sum(u[i][0]*u[(i+1) % len(u)][1]-u[(i+1) % len(u)][0]*u[i][1] for i in range(len(u)))/2) for o in grp for q in o.data.polygons for u in [[tuple(o.data.uv_layers[0].data[l].uv) for l in q.loop_indices]]); mxu = max(max(d.uv) for o in grp for d in o.data.uv_layers[0].data); print('packed', a, len(grp), 'pieces, atlas use', round(ar*100), '% max uv', round(mxu, 3), flush=True)
    for p in PCS:                                         # mirrored twin: same faces, reversed winding
        t = twin(p['name'])
        if t in names and not p['glow']:
            A_, B_ = objs[t].data, objs[p['name']].data; ua, ub = A_.uv_layers[0].data, B_.uv_layers[0].data; assert len(A_.polygons) == len(B_.polygons)
            for f, h_ in zip(A_.polygons, B_.polygons):
                for l0, l1 in zip(f.loop_indices, reversed(h_.loop_indices)): ub[l1].uv = ua[l0].uv
    bl = [objs[p['name']] for p in PCS if not p['glow'] and twin(p['name']) not in names]; print('setup', round(time.time()-T0, 1), flush=True)
    jn = []                                               # bake one joined copy per atlas: far less scene set-up than piece by piece
    for a in ('Arms', 'Torso', 'Legs', 'Helmet'):
        cp = []
        for o in bl:
            if ATL(next(p for p in PCS if p['name'] == o.name)) == a: c = o.copy(); c.data = o.data.copy(); col.objects.link(c); cp.append(c); o.hide_render = True
        bpy.ops.object.select_all(action='DESELECT'); [c.select_set(True) for c in cp]; bpy.context.view_layer.objects.active = cp[0]; bpy.ops.object.join(); jn.append(bpy.context.view_layer.objects.active)
    bake(sc, jn, imgs); [bpy.data.objects.remove(o) for o in jn]
    for o in bl: o.hide_render = False
    os.makedirs(OUT+'/textures', exist_ok=True)
    for (a, ch), i in imgs.items(): i.filepath_raw = f'{OUT}/textures/VG_{a}_{ch}.png'; i.file_format = 'PNG'; i.save()
    fm = {a: final_mat(a, imgs, OUT) for a in ('Arms', 'Torso', 'Legs', 'Helmet')}
    for p in PCS:
        if p['glow']: continue
        me = objs[p['name']].data; me.polygons.foreach_set('material_index', [0]*len(me.polygons)); me.materials.clear(); me.materials.append(fm[ATL(p)])
    for m in [m for m in bpy.data.materials if m.name.startswith('src_')]: bpy.data.materials.remove(m)
    json.dump(dict(off=OFF, tend=TEND, p=[dict(n=p['name'], l=p['limb'], c=p['c'].round(5).tolist(), z=p['size'].round(5).tolist(), t=round(p['t0'], 3), d=p['d'], sl=p['slide'].round(4).tolist(), sk=p['sink'].round(4).tolist(), ax=p['ax'].round(5).tolist(), pv=p['pv'].round(5).tolist(), fl=p['flare'], tn=p['turn'], s=p['s0'], al=int(p['always']), gl=int(p['glow'])) for p in PCS]), open(OUT+'/suit.json', 'w'))
    bpy.ops.wm.save_as_mainfile(filepath=WORK+'/base.blend', compress=True); print('done', round(time.time()-T0, 1))
if __name__ == '__main__': main()
