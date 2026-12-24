"""렌더 → 빛 번짐 합성 → 자르기 → webp"""
import sys, glob, os
import numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
def combine(f):
    a = Image.open(f).convert('RGBA'); h = f.replace('.png', '.halo.png')
    if not os.path.exists(h): return a
    e = Image.open(h).convert('RGBA'); black = Image.new('RGBA', e.size, (0, 0, 0, 255)); e = Image.alpha_composite(black, e).convert('RGB')
    w = e.size[0]
    acc = sum(np.asarray(e.filter(ImageFilter.GaussianBlur(w * k)), float) / 255 * g for k, g in ((.012, .7), (.035, .9), (.08, 1.0)))
    al = np.clip(acc.max(-1), 0, .85); col = acc / np.maximum(acc.max(-1, keepdims=True), 1e-4)
    A = np.asarray(a, float) / 255; aa = A[..., 3:]; o = aa + al[..., None] * (1 - aa)
    rgb = A[..., :3] * aa + col * al[..., None] * (1 - aa) + np.clip(acc, 0, 1) * .18 * aa
    res = np.concatenate([np.clip(rgb / np.maximum(o, 1e-4), 0, 1), o], -1)
    # 가장자리 사각형이 보이지 않게
    y, x = np.mgrid[0:w, 0:w] / (w - 1); edge = np.clip(np.minimum.reduce([x, y, 1 - x, 1 - y]) * 12, 0, 1); res[..., 3] = np.where(aa[..., 0] > .02, res[..., 3], res[..., 3] * edge)
    return Image.fromarray((res * 255).round().astype('uint8'), 'RGBA')
def crop(im, pad=.06, size=420):
    a = np.asarray(im)[..., 3] > 110; ys, xs = np.where(a); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    r = max(np.ptp(xs), np.ptp(ys)) / 2 * (1 + 2 * pad); return im.crop([round(v) for v in (cx - r, cy - r, cx + r, cy + r)]).resize((size, size), Image.LANCZOS)
os.makedirs(out, exist_ok=True)
fs = [f for f in sorted(glob.glob(src + '/*.png')) if not f.endswith('.halo.png')]
for f in fs:
    n = os.path.basename(f)[:-4]
    if n.startswith('loop-'): continue
    im = combine(f); im = im if n == 'mascot' else crop(im, .12 if n in ('solo','group','invite','share','note-mine','note-found') else .03); im.save(f'{out}/{n}.webp', quality=86, method=6)
loop = [combine(f) for f in fs if os.path.basename(f).startswith('loop-')]
if loop:
    loop[0].save(f'{out}/mascot-loop.webp', save_all=True, append_images=loop[1:], duration=62, loop=0, quality=72, method=4); loop[0].save(f'{out}/mascot.webp', quality=86, method=6)
for f in sorted(glob.glob(out + '/*')): print(os.path.basename(f), os.path.getsize(f) // 1024, 'KB')
