"""Reads the exported GLB (raw) and FBX (through Blender) the way an importer sees them -> parts json for test.luau"""
import json, struct, sys, os, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]
b = open(H+'/../models/VanguardSuit.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); parts = {}; tri = 0; worst = 0
for nd in j['nodes']:
    if 'mesh' not in nd: continue
    pr = j['meshes'][nd['mesh']]['primitives']; lo = np.min([j['accessors'][p['attributes']['POSITION']]['min'] for p in pr], 0); hi = np.max([j['accessors'][p['attributes']['POSITION']]['max'] for p in pr], 0); assert 'rotation' not in nd and 'scale' not in nd, nd
    parts[nd['name']] = dict(c=(np.array(nd.get('translation', [0, 0, 0]))+(lo+hi)/2).tolist(), z=(hi-lo).tolist()); t = sum(j['accessors'][p['indices']]['count']//3 for p in pr); tri += t; worst = max(worst, t); assert len(pr) == 1, (nd['name'], 'has several materials')
json.dump(parts, open(out+'_glb.json', 'w')); print('GLB', len(parts), 'meshes', tri, 'triangles, largest', worst, '| images', [(i['name'], i['mimeType']) for i in j['images']][:3], len(j['images']), '| materials', [m['name'] for m in j['materials']], '|', round(len(b)/1e6, 2), 'MB')
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=H+'/../models/VanguardSuit.fbx'); parts = {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH': continue
    v = np.array([o.matrix_world@k.co for k in o.data.vertices]); lo, hi = v.min(0), v.max(0); parts[o.name] = dict(c=((lo+hi)/2).tolist(), z=(hi-lo).tolist())
json.dump(parts, open(out+'_fbx.json', 'w')); print('FBX', len(parts), 'meshes, height', round(max(p['c'][2]+p['z'][2]/2 for p in parts.values())-min(p['c'][2]-p['z'][2]/2 for p in parts.values()), 3), 'units,', len(bpy.data.images), 'images')
