"""LTX greys the courier's hands on fast frames (the hand borrows the green around it). Tint low-saturation mid-grey pixels of the
upper body back to his skin colour. Touches nothing that is saturated (coat, box), near black (strap) or blue (trousers)."""
import sys, numpy as np
from PIL import Image
for n in sys.argv[1:]:
    p = f"game/assets/{n}.png"; a = np.asarray(Image.open(p)).astype(np.float32); r, g, b, al = (a[..., i] for i in range(4))
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b); lum = .3 * r + .59 * g + .11 * b; sat = (mx - mn) / np.maximum(mx, 1)
    yy = np.arange(a.shape[0])[:, None] / a.shape[0]
    k = np.clip((lum - 38) / 22, 0, 1) * np.clip((165 - lum) / 25, 0, 1) * np.clip((.36 - sat) / .14, 0, 1) * ((yy > .1) & (yy < .62)) * np.clip(1 - (b - r - 4) / 14, 0, 1)
    for i, t in enumerate((1.42, .98, .66)): a[..., i] = a[..., i] * (1 - k) + np.clip(lum * t, 0, 255) * k
    Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA").save(p, optimize=True); print(n, int((k * (al > 100) > .5).sum()))
