"""Lens glow on the rendered frames, then H.264 with the suit-up sound"""
import os, sys, glob, subprocess, numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter, zoom; from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('VG_WORK', H+'/../_work')+'/'; os.makedirs(W+'post', exist_ok=True)
def one(f):
    a = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)/255; l = a**2.2; cy = np.clip((l[..., 2]-.62)/.38, 0, 1)*np.clip(1.15-l[..., 0]*.55, 0, 1)      # cool light sources only, not paint highlights
    q = zoom(cy, .25, order=1); g = sum(gaussian_filter(q, s)*k for s, k in ((2, .55), (7, .55), (22, .7))); g = zoom(g, 4, order=1)[:a.shape[0], :a.shape[1]]; l = 1-(1-l)*np.exp(-g[..., None]*np.array([.16, .62, 1.05], np.float32))
    Image.fromarray((np.clip(l, 0, 1)**(1/2.2)*255+np.random.default_rng(int(os.path.basename(f)[:4])).normal(0, .8, a.shape)).clip(0, 255).round().astype(np.uint8)).save(W+'post/'+os.path.basename(f), compress_level=1)
if __name__ == '__main__':
    fr = sorted(glob.glob(W+'film/[0-9]*.png')); Pool(4).map(one, fr); out = H+'/../preview'; os.makedirs(out, exist_ok=True)
    subprocess.check_call(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', W+'post/%04d.png', '-i', H+'/../sounds/suit_up.ogg', '-filter_complex', '[1:a]adelay=1000|1000,apad[a]', '-map', '0:v', '-map', '[a]', '-t', str(len(fr)/24), '-c:v', 'libx264', '-crf', '17', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out+'/vanguard_suit_up.mp4']); print(len(fr), 'frames encoded')
