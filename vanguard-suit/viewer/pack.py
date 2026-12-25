"""Collects everything the viewer page needs into viewer/dist (serve that folder). The model travels as base64 text so it also loads on shared links."""
import base64, json, os, shutil
H = os.path.dirname(os.path.abspath(__file__)); D = H+'/dist'; os.makedirs(D, exist_ok=True); b = open(H+'/../models/VanguardSuit.glb', 'rb').read()
json.dump({'glb': base64.b64encode(b).decode()}, open(D+'/model.json', 'w')); shutil.copy(H+'/index.html', D); shutil.copy(H+'/../models/suit.json', D)
for n in ('suit_up', 'suit_down'): shutil.copy(f'{H}/../sounds/{n}.mp3', D)
print({f: os.path.getsize(D+'/'+f) for f in sorted(os.listdir(D))})
