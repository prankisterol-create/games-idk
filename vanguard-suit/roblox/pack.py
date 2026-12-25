"""suit.json -> SuitData.luau, then lune builds VanguardSuit.rbxmx"""
import json, os, sys, subprocess
H = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(H+'/../models/suit.json'))
v = lambda x: '{'+', '.join('%g' % round(k, 5) for k in x)+'}'
with open(H+'/src/SuitData.luau', 'w') as f:
    f.write('-- Generated from the Blender build. n name, l limb, c centre, z size, t start, d duration, sl slide, sk sink, ax/pv hinge, fl flare, tn turn, s start scale, al always on, gl glows\nreturn {\n\tLength = %g,\n\tOffsets = {%s},\n\tPieces = {\n' % (round(d['tend'], 4), ', '.join('["%s"] = %s' % (k, v(o)) for k, o in d['off'].items())))
    for p in d['p']: f.write('\t\t{n="%s", l="%s", c=%s, z=%s, t=%g, d=%g, sl=%s, sk=%s, ax=%s, pv=%s, fl=%g, tn=%g, s=%g, al=%d, gl=%d},\n' % (p['n'], p['l'], v(p['c']), v(p['z']), p['t'], p['d'], v(p['sl']), v(p['sk']), v(p['ax']), v(p['pv']), p['fl'], p['tn'], p['s'], p['al'], p['gl']))
    f.write('\t},\n}\n')
subprocess.check_call([os.environ.get('LUNE', 'lune'), 'run', H+'/pack.luau'])
