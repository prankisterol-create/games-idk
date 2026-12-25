"""finish.py export | film | frames A B : exports the game files, builds the animated .blend, renders the preview"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suit import *; import bpy, mathutils
H = os.path.dirname(os.path.abspath(__file__)); OUT = H+'/../models/'; SCR = os.environ.get('VG_WORK', H+'/../_work')+'/'; B = Vv([[-1, 0, 0], [0, 0, 1], [0, 1, 0.]]); FPS = 24
def export():
    bpy.ops.wm.open_mainfile(filepath=SCR+'base.blend'); bpy.ops.object.select_all(action='SELECT')
    for i in bpy.data.images: i.filepath_raw = os.path.realpath(f'{OUT}textures/{i.name}.png')          # absolute, so the FBX exporter can embed them
    bpy.ops.export_scene.gltf(filepath=OUT+'VanguardSuit.glb', export_format='GLB', use_selection=True, export_image_format='JPEG', export_image_quality=92, export_animations=False, export_yup=True)
    bpy.ops.export_scene.fbx(filepath=OUT+'VanguardSuit.fbx', use_selection=True, object_types={'MESH'}, global_scale=1, apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, mesh_smooth_type='OFF', path_mode='COPY', embed_textures=True, bake_anim=False)
def M4(R, t, s=1.): m = np.eye(4); m[:3, :3] = R*s; m[:3, 3] = t; return m
ease = lambda x: (lambda t: t*t*t*(t*(6*t-15)+10))(min(max(x, 0.), 1.))
START = 1.0                                               # film second at which the device fires
def limbs(t):
    """limb-space -> world (Roblox axes) at film time t"""
    T = t-START; w = ease(1-(T-2.0)/.8); w = max(w, 0); end = ease((T-5.2)/1.2); br = np.sin(t*1.9)*.8; d = {}
    d['Torso'] = M4(np.eye(3), (0, 0, 0)); d['Head'] = M4(rot((0, 1, 0), 10*w-4*end), OFF['Head'])@M4(rot((1, 0, 0), -14*w+4*end), (0, 0, 0))
    def j(limb, piv, R): o = Vv(OFF[limb]); piv = Vv(piv, float); d[limb] = M4(R, piv-R@(piv-o)) if False else M4(R, piv+R@(o-piv))
    j('Right Arm', (1, .5, 0), rot((0, 1, 0), 0)@rot((1, 0, 0), 84*w-10*end+br*(1-w))@rot((0, 1, 0), 0)@rot((0, 0, 1), 7*end)); j('Left Arm', (-1, .5, 0), rot((1, 0, 0), -10*w+12*end-br)@rot((0, 0, 1), -7*end))
    j('Right Leg', (.5, -1, 0), rot((1, 0, 0), -7*end)); j('Left Leg', (-.5, -1, 0), rot((1, 0, 0), 8*end)); return d
def mat(n, c, ro, me=0., em=None, st=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = ro; b.inputs['Metallic'].default_value = me
    if em: b.inputs['Emission Color'].default_value = (*em, 1); b.inputs['Emission Strength'].default_value = st
    return m
def box(n, V, F, m, par=None, smooth=False):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(B@Vv(v, float)) for v in V], [], F); me.materials.append(m); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); o.parent = par
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(F)); me.set_sharp_from_angle(angle=.7)
    return o
def bevel(o, w=.045): k = o.modifiers.new('b', 'BEVEL'); k.width = w; k.segments = 3; k = o.modifiers.new('n', 'WEIGHTED_NORMAL'); o.data.polygons.foreach_set('use_smooth', [True]*len(o.data.polygons)); return o
def cam_at(t):
    """(eye, target, lens) keyframes, eased"""
    K = [(0.0, (2.75, 3.75, -3.9), (1.46, .98, -.98), 70), (1.6, (2.35, 3.55, -3.35), (1.46, 1.0, -.95), 70), (2.6, (4.3, 2.5, -5.4), (1.25, .6, -.55), 50), (3.7, (4.6, 1.5, -8.8), (.25, .05, 0), 46), (5.4, (-3.4, .4, -10.6), (0, -.45, 0), 46), (6.15, (-1.5, 1.75, -5.4), (0, 1.35, 0), 60), (7.1, (-.9, 1.5, -4.7), (0, 1.38, 0), 62), (8.3, (3.2, -.7, -10.8), (0, -.55, 0), 46), (10.0, (5.6, -.2, -9.8), (0, -.55, 0), 46)]
    for a, b in zip(K[:-1], K[1:]):
        if t <= b[0]: q = min(max((t-a[0])/(b[0]-a[0]), 0), 1); q = q*q*(3-2*q); f = lambda i: Vv(a[i], float)*(1-q)+Vv(b[i], float)*q; return f(1), f(2), a[3]*(1-q)+b[3]*q
    return Vv(K[-1][1], float), Vv(K[-1][2], float), K[-1][3]
LEN = 10.0
def film():
    bpy.ops.wm.open_mainfile(filepath=SCR+'base.blend'); sc = bpy.context.scene; sc.render.fps = FPS; N = int(LEN*FPS); sc.frame_start, sc.frame_end = 1, N; col = sc.collection
    emp = {}
    for l in OFF: e = bpy.data.objects.new('LIMB_'+l.replace(' ', '_'), None); e.empty_display_size = .3; col.objects.link(e); e.rotation_mode = 'QUATERNION'; emp[l] = e
    B4 = np.eye(4); B4[:3, :3] = B
    for f in range(1, N+1):
        for l, m in limbs((f-1)/FPS).items(): L_, q, _ = mathutils.Matrix(B4@m@B4.T).decompose(); e = emp[l]; e.location, e.rotation_quaternion = L_, q; e.keyframe_insert('location', frame=f); e.keyframe_insert('rotation_quaternion', frame=f)
    for p in PCS:
        o = bpy.data.objects[p['name']]; o.parent = emp[p['limb']]; o.rotation_mode = 'QUATERNION'; last = None; f0, f1 = int((START+p['t0'])*FPS), int(np.ceil((START+p['t0']+p['d'])*FPS))+1
        for f in sorted({1, *range(max(1, f0), min(N, f1)+1)}):
            vis, R, t, s = pose(p, (f-1)/FPS-START); L_, q, _ = mathutils.Matrix(B4@M4(R, R@p['c']+t)@B4.T).decompose(); o.location, o.rotation_quaternion, o.scale = L_, q, (s,)*3; [o.keyframe_insert(k, frame=f) for k in ('location', 'rotation_quaternion', 'scale')]
            if vis != last: o.hide_render = o.hide_viewport = not vis; o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f); last = vis
    # glow powers up
    base = bpy.data.materials['VG_Glow']; g = base.node_tree.nodes['Principled BSDF']; g.inputs['Base Color'].default_value = (.03, .10, .14, 1); g.inputs['Emission Color'].default_value = (.07, .50, 1, 1)
    for p in PCS:
        if not p['glow']: continue
        o = bpy.data.objects[p['name']]; m = base.copy(); m.name = 'Glow_'+p['name']; o.data.materials[0] = m; s = m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; hot = 9 if 'face' in p['name'] else 6.5; e = START+p['t0']+p['d']
        seq = [(e-.12, .0), (e+.18, hot)] if 'face' not in p['name'] else [(e-.10, 0), (e-.02, hot), (e+.05, .5), (e+.12, hot*.8), (e+.18, 1.), (e+.26, hot*1.5), (e+.7, hot)]
        for t, v in [(0, 0.)]+seq: s.default_value = v; s.keyframe_insert('default_value', frame=max(1, t*FPS+1))
    # R6 dummy
    skin, shirt, pants = mat('skin', (.80, .56, .10), .55), mat('shirt', (.012, .10, .42), .55), mat('pants', (.13, .26, .05), .55); ink = mat('ink', (.01, .01, .01), .5)
    for l in OFF:
        if l == 'Head': n = 40; pr = [(-.6, 0), (-.6, .40), (-.575, .48), (-.5, .555), (-.38, .60), (.38, .60), (.5, .555), (.575, .48), (.6, .40), (.6, 0)]; box('R6_Head', [(r*np.cos(k*2*np.pi/n), y, r*np.sin(k*2*np.pi/n)) for y, r in pr for k in range(n)], [(j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k) for j in range(len(pr)-1) for k in range(n)], skin, emp[l], True); continue
        s = (2, 2, 1) if l == 'Torso' else (1, 2, 1); V = [(x*s[0]/2*.985, y*s[1]/2*.985, z*s[2]/2*.985) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]; bevel(box('R6_'+l.replace(' ', '_'), V, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], shirt if l == 'Torso' else pants if 'Leg' in l else skin, emp[l]))
    fc = lambda x, y, r=.606: (r*np.sin(x/r), y, -r*np.cos(x/r)); strip = lambda pts, w: ([fc(x+dx, y+dy) for (x, y), (dx, dy) in zip(pts, w)]+[fc(x-dx, y-dy) for (x, y), (dx, dy) in zip(pts, w)], [(i, i+1, len(pts)+i+1, len(pts)+i) for i in range(len(pts)-1)])
    a = np.linspace(-1, 1, 17); V, F = strip([(.26*k, -.10-.13*(1-k*k)) for k in a], [(0, .012+.016*(1-k*k)) for k in a]); box('R6_smile', V, F, ink, emp['Head'])
    for sx in (-.16, .16): k = np.linspace(0, 2*np.pi, 21)[:-1]; box('R6_eye', [fc(sx+.045*np.cos(q), .13+.085*np.sin(q)) for q in k], [tuple(range(20))], ink, emp['Head'])
    # stage
    n = 96; disc = lambda r0, r1, y, m, nm: box(nm, [(r*np.cos(k*2*np.pi/n), y, r*np.sin(k*2*np.pi/n)) for r in (r0, r1) for k in range(n)], [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], m)
    floor = mat('floor', (.020, .022, .026), .34, .0); t = floor.node_tree; ns = t.nodes.new('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.7; ns.inputs['Detail'].default_value = 8; mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = .16; mr.inputs[4].default_value = .52; tc = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(tc.outputs['Position'], ns.inputs['Vector']); t.links.new(ns.outputs[0], mr.inputs[0]); t.links.new(mr.outputs[0], t.nodes['Principled BSDF'].inputs['Roughness'])
    g = 60; box('floor', [(-g, -3.16, -g), (g, -3.16, -g), (g, -3.16, g), (-g, -3.16, g)], [(0, 1, 2, 3)], floor); plat = mat('plat', (.05, .054, .062), .38, .8); disc(0.001, 2.5, -3.0, plat, 'plat'); box('plats', [(r*np.cos(k*2*np.pi/n), y, r*np.sin(k*2*np.pi/n)) for r, y in ((2.5, -3.0), (2.62, -3.16)) for k in range(n)], [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], plat)
    cy = mat('ringlight', (0, 0, 0), .5, 0, (.25, .72, 1), 5); disc(2.18, 2.23, -2.996, cy, 'ring1'); disc(2.72, 2.76, -3.155, cy, 'ring2'); warm = mat('strip', (0, 0, 0), .5, 0, (1, .50, .20), 6); cool = mat('strip2', (0, 0, 0), .5, 0, (.35, .62, 1), 5); wall = mat('wall', (.018, .020, .025), .55)
    for k in range(-4, 5): x = k*3.4; bevel(box('pillar', [(x+a*.62, y, 13+c*.5) for a in (-1, 1) for y in (-3.16, 9) for c in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], wall), .1); box('strip', [(x+1.62, -2.6, 13.2), (x+1.78, -2.6, 13.2), (x+1.78, 6.2, 13.2), (x+1.62, 6.2, 13.2)], [(0, 1, 2, 3)], warm if k % 2 else cool)
    box('back', [(-40, -3.2, 13.6), (40, -3.2, 13.6), (40, 14, 13.6), (-40, 14, 13.6)], [(0, 1, 2, 3)], wall)
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.035, .045, .065, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
    for loc, at, en, sx, sy, cl in (((5.5, 6.5, -7), (0, 0, 0), 900, 3.2, 3.2, (1, .93, .85)), ((-7, 3.5, -5), (0, 0, 0), 420, 2, 5, (.62, .80, 1)), ((4.5, 5, 6.5), (0, .3, 0), 900, 1.6, 5, (1, .62, .32)), ((-5, 5, 6), (0, .3, 0), 900, 1.6, 5, (.42, .68, 1)), ((0, 9, -1), (0, 0, 0), 350, 6, 1.2, (1, 1, 1)), ((0, -1.6, -9), (0, -.6, 0), 130, 5, 1, (.9, .95, 1))):
        l = bpy.data.lights.new('key', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, en, cl; o = bpy.data.objects.new('key', l); o.location = B@Vv(loc, float); o.rotation_euler = (mathutils.Vector(B@Vv(at, float))-o.location).to_track_quat('-Z', 'Y').to_euler(); col.objects.link(o); o.visible_camera = False
    c = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', c); col.objects.link(co); sc.camera = co; co.rotation_mode = 'QUATERNION'; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; c.dof.use_dof = True; c.dof.aperture_fstop = 5.6
    for f in range(1, N+1):
        e, a, ln = cam_at((f-1)/FPS); e, a = mathutils.Vector(B@e), mathutils.Vector(B@a); co.location = e; co.rotation_quaternion = (a-e).to_track_quat('-Z', 'Y'); c.lens = ln; c.dof.focus_distance = (a-e).length-.55
        co.keyframe_insert('location', frame=f); co.keyframe_insert('rotation_quaternion', frame=f); c.keyframe_insert('lens', frame=f); c.dof.keyframe_insert('focus_distance', frame=f)
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 720, 1280; sc.cycles.samples = 18; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .05; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 1; sc.cycles.glossy_bounces = 3; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = 4; r.use_persistent_data = True; r.use_motion_blur = False
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items] else sc.view_settings.look; sc.view_settings.exposure = .25
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT+'VanguardSuit.blend', compress=True)
def frames(a, b, step=1, scale=100):
    import time; bpy.ops.wm.open_mainfile(filepath=OUT+'VanguardSuit.blend'); sc = bpy.context.scene; os.makedirs(SCR+'film', exist_ok=True); sc.render.resolution_percentage = scale; sc.cycles.samples = 10; sc.cycles.diffuse_bounces = 1; sc.cycles.max_bounces = 4
    for f in range(a, b+1, step):
        t = time.time(); sc.frame_set(f); sc.render.filepath = SCR+f'film/{f:04d}.png'; bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time()-t, 1), flush=True)
if __name__ == '__main__':
    k = sys.argv[1]
    if k == 'export': export()
    elif k == 'film': film()
    else: frames(*map(int, sys.argv[2:]))
