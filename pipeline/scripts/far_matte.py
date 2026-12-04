"""Re-cut the far city layer so thin parts survive (crane jibs, cables, hooks, spires) and no light rim is left.

The first cut (build_layers.py) blurred the F-vs-S difference and ran a 5 px opening, which erased anything thinner
than 5 px, then defringe.py had to fight the sky baked into the edge. Here:
  1. hysteresis: weak difference pixels are kept only when they touch a strong one, so cables hanging off a crane stay
     and sky noise between two Nano Banana edits goes;
  2. alpha by un-mixing: a = how far F moved from the sky S toward the local solid colour, so a 1 px cable gets a
     partial alpha instead of a hard 0/1, and pixels lighter than the sky (the haze rim) get 0;
  3. colour by un-mixing: C = (F - (1-a) S) / a, with the local solid colour where a is small, so no sky is left in the
     edge and the layer sits clean on any sky offset.
The warm grade of the shipped layer (v1 -> v2) is re-applied as a per-channel curve measured from those two files.
python -I scripts/far_matte.py   (writes game/assets/layer_far.png, keeps the previous one as layer_far_v3_soft.png)
"""
import os, sys, shutil
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mini_nd as nd
R = r"D:\40_AI\LTX\sprite-game"; B = R + r"\renders\backdrop"; A = R + r"\game\assets"
H = 1080; SPLIT = round(0.738 * H)

def load(n):
    im = Image.open(f"{B}\\{n}.png").convert("RGB")
    return np.asarray(im.resize((round(im.width * H / im.height), H), Image.LANCZOS)).astype(np.float32)[:SPLIT]
F, S = load("layer_far"), load("layer_sky")
d = np.abs(F - S).mean(-1)

strong = d > 15
weak = d > 4.5
keep = nd.binary_propagation(strong, mask=weak) if hasattr(nd, "binary_propagation") else None
if keep is None:                                   # mini_nd fallback: grow strong inside weak until stable
    keep = strong.copy()
    for _ in range(200):
        g = nd.binary_dilation(keep, iterations=1) & weak
        if (g == keep).all(): break
        keep = g
# drop specks: kept blobs with no strong core bigger than a few pixels are noise
core = nd.binary_dilation(strong & (nd.gaussian_filter(strong.astype(np.float32), 1.0) > .3), iterations=1)
keep &= nd.binary_dilation(core, iterations=6) | (np.arange(SPLIT)[:, None] > SPLIT - 300)

# local solid colour: average of strong pixels nearby (wide fallback where the nearby core is thin)
def local_mean(mask, s):
    w = nd.gaussian_filter(mask.astype(np.float32), s)
    c = np.dstack([nd.gaussian_filter(F[..., k] * mask, s) for k in range(3)]) / np.maximum(w, 1e-4)[..., None]
    return c, w
solid = d > 22
c1, w1 = local_mean(solid, 2.5); c2, w2 = local_mean(solid, 8)
Fg = np.where((w1 > .05)[..., None], c1, c2)

v = Fg - S; vv = (v * v).sum(-1)
a = np.clip(((F - S) * v).sum(-1) / np.maximum(vv, 1), 0, 1)
a = np.where(vv < 64, np.clip((d - 6) / 12, 0, 1), a)          # solid colour too close to the sky: fall back to the ramp
a = np.where(d > 26, 1.0, a)                                     # clearly solid
a *= keep
# the hazy foot of the far city stays solid down to the parapet (same rule as build_layers.py)
rows = np.arange(SPLIT)[:, None]
a = np.maximum(a, np.clip((rows - (SPLIT - 90)) / 60, 0, 1))

aa = np.maximum(a, 1e-3)[..., None]
C = np.clip((F - (1 - aa) * S) / aa, 0, 255)
t = np.clip((a - .15) / .35, 0, 1)[..., None]                    # thin edge: lean on the local solid colour
C = C * t + Fg * (1 - t)
C = np.where((a >= .999)[..., None], F, C)

# warm grade of the shipped layer: per-channel curve v1 -> v2 on solid pixels
v1 = np.asarray(Image.open(A + r"\layer_far_v1.png")).astype(np.float32)
v2 = np.asarray(Image.open(A + r"\layer_far_v2_fringe.png")).astype(np.float32)
m = (v1[..., 3] > 250) & (v2[..., 3] > 250)
out = np.empty_like(C)
for k in range(3):
    x, y = v1[..., k][m], v2[..., k][m]
    lut = np.zeros(256, np.float32); cnt = np.bincount(x.astype(int), minlength=256)
    sums = np.bincount(x.astype(int), weights=y, minlength=256)
    have = cnt > 20; xs = np.nonzero(have)[0]
    lut = np.interp(np.arange(256), xs, sums[have] / cnt[have])
    out[..., k] = np.interp(C[..., k], np.arange(256), lut)

if not os.path.exists(A + r"\layer_far_v3_soft.png"):
    shutil.copy(A + r"\layer_far.png", A + r"\layer_far_v3_soft.png")
# clouds near the sun differ between the two edits too; they are soft by nature, so keep the old soft cut there
lum = lambda c: c @ np.array([.3, .59, .11], np.float32)
bright = (d > 8) & (lum(F) > lum(S) + 6) & (F.max(-1) - F.min(-1) < 40) & (F.min(-1) > 200)
lab = nd.label(bright); lab = lab[0] if isinstance(lab, tuple) else lab
sizes = np.bincount(lab.ravel()); sizes[0] = 0
cloud = np.isin(lab, np.nonzero(sizes > 5000)[0])                # big pale blobs are clouds; small ones are lit roofs
cloud = nd.gaussian_filter(nd.binary_dilation(cloud, iterations=10).astype(np.float32), 4)[..., None]
prev = np.asarray(Image.open(A + r"\layer_far_v3_soft.png")).astype(np.float32)
out = out * (1 - cloud) + prev[..., :3] * cloud; a = a * (1 - cloud[..., 0]) + prev[..., 3] / 255 * cloud[..., 0]
print("cloud px", int((cloud > .5).sum()))
Image.fromarray(np.dstack([out, a * 255]).clip(0, 255).astype(np.uint8), "RGBA").save(A + r"\layer_far.png", optimize=True)
print("kept px", int(keep.sum()), "alpha>0 px", int((a > 0).sum()), "old", int((v2[..., 3] > 0).sum()))
