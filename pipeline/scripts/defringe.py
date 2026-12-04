"""Remove the light halo around matted background layers. The layers were cut from a near-white background, so the
soft edge pixels carry that white: un-mix it (F = (C - (1-a)*B) / a), then pull the alpha edge in a little and drop lone
specks. Thin parts (crane jibs, spires) survive because nothing depends on a solid interior.
python -I scripts/defringe.py <in.png> <out.png>"""
import sys, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mini_nd as nd
a = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float32); rgb, al = a[..., :3], a[..., 3] / 255
ring = (al > .03) & (al < .97)
B = np.percentile(rgb[(al > .03) & (al < .25)], 90, axis=0)                     # the matte's old background, seen through the thinnest edge
aa = np.maximum(al, .25)[..., None]; F = np.clip((rgb - (1 - aa) * B) / aa, 0, 255)
new = np.where(ring[..., None], F, rgb)
# a light rim baked into opaque pixels right at the edge: replace it with the colour just inside, where there is an inside
solid = (al > .97) & ~nd.binary_dilation(al < .5, iterations=3); w = nd.gaussian_filter(solid.astype(np.float32), 2.5)
inner = np.dstack([nd.gaussian_filter(new[..., k] * solid, 2.5) for k in range(3)]) / np.maximum(w, 1e-4)[..., None]
lum = lambda c: c @ np.array([.3, .59, .11], np.float32)
rim = nd.binary_dilation(al < .5, iterations=3) & (al >= .5) & (w > .08) & (lum(new) > lum(inner) + 10)
new[rim] = inner[rim]; print("rim pixels fixed", int(rim.sum()))
al2 = np.clip((al - .2) / .8, 0, 1); al2[nd.gaussian_filter(al2, 2.0) < .12] = 0
Image.fromarray(np.clip(np.dstack([new, al2 * 255]), 0, 255).astype(np.uint8), "RGBA").save(sys.argv[2], optimize=True)
print(os.path.basename(sys.argv[1]), "matte bg", B.round(), "edge brightness before %.0f after %.0f" % (rgb[ring].mean(), new[ring].mean()))
