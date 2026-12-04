"""Split the rooftop backdrop into parallax layers from three Nano Banana edits of the same frame.

S = sky only, F = far city (nearest brick row removed), N = near brick row (far skyline removed), L = full clean roof.
far alpha  = where F differs from S          (everything that is not sky in F)
near alpha = where N differs from both F and S (the brick row only: plaster buildings are in N and F alike)
Writes game/assets/layer_sky.jpg, layer_far.png, layer_near.png, layer_roof.jpg (1080 px tall) + layers.json.
"""
import json, numpy as np
from PIL import Image, ImageFilter
R = r"D:\40_AI\LTX\sprite-game"; B = R + r"\renders\backdrop"; OUT = R + r"\game\assets"
H = 1080
def load(n):
    im = Image.open(f"{B}\{n}.png").convert("RGB")
    return np.asarray(im.resize((round(im.width * H / im.height), H), Image.LANCZOS)).astype(np.float32)
L, S, F, N = load("bd_clean_roof"), load("layer_sky"), load("layer_far"), load("layer_near")
W = L.shape[1]
SPLIT = round(0.738 * H)            # parapet top: everything below belongs to the roof layer

def diff(a, b):
    d = np.abs(a - b).mean(-1)
    d = np.asarray(Image.fromarray(np.clip(d, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5))).astype(np.float32)
    return d
def ramp(d, lo, hi): return np.clip((d - lo) / (hi - lo), 0, 1)
def clean(a, r=2):
    im = Image.fromarray((a * 255).astype(np.uint8))
    im = im.filter(ImageFilter.MinFilter(2 * r + 1)).filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.GaussianBlur(0.8))
    return np.asarray(im).astype(np.float32) / 255

print("sky drift (mean |N-S| in top 15%):", round(float(np.abs(N[:H // 7] - S[:H // 7]).mean()), 2))
far_a = clean(ramp(diff(F, S), 6, 22))
near_a = clean(np.minimum(ramp(diff(N, F), 10, 30), ramp(diff(N, S), 10, 30)), 3)
far_a[SPLIT:] = 0; near_a[SPLIT:] = 0
# near row: fill enclosed holes (windows reflecting the sky match S) and drop faint leftovers above the roofs
from PIL import ImageDraw
solid = Image.fromarray(((near_a > 0.45) * 255).astype(np.uint8))
reach = solid.copy()
for x in range(0, W, 16):
    if reach.getpixel((x, 0)) == 0:
        ImageDraw.floodfill(reach, (x, 0), 128)
outside = np.asarray(reach) == 128
near_a = np.where(outside, 0.0, 1.0).astype(np.float32)
near_a = clean(near_a, 2)
# the hazy bottom of the far city must stay solid down to the parapet so no sky shows under the near row
rows = np.arange(H)[:, None]
far_a = np.maximum(far_a, np.clip((rows - (SPLIT - 90)) / 60, 0, 1) * (rows < SPLIT))
near_a[SPLIT - 6:SPLIT] = np.maximum(near_a[SPLIT - 6:SPLIT], near_a[SPLIT - 7:SPLIT - 6])  # sit on the parapet

def crossfade(rgb, a=None, frac=0.12):
    """Seamless horizontal tile: blend the last `frac` of the width over the first part."""
    o = int(W * frac); t = np.linspace(0, 1, o)[None, :, None]
    out = rgb[:, : W - o].copy(); out[:, :o] = rgb[:, W - o:] * (1 - t) + rgb[:, :o] * t
    if a is None: return out, None
    oa = a[:, : W - o].copy(); oa[:, :o] = a[:, W - o:] * (1 - t[..., 0]) + a[:, :o] * t[..., 0]
    return out, oa

def best_cuts(a):
    col = a.sum(0); q = W // 4
    return int(np.argmin(col[:q])), int(W - q + np.argmin(col[W - q:])), float(min(col[:q].min(), col[W - q:].min()))

meta = {"split": 0.738, "height": H}
sky = S[:SPLIT]                     # sky and far city tile mirrored: they move slowly, and a crossfade ghosts buildings
Image.fromarray(sky.clip(0, 255).astype(np.uint8)).save(OUT + r"\layer_sky.jpg", quality=90)
meta["sky"] = {"w": sky.shape[1], "mirror": True}
far, fa = F[:SPLIT], far_a[:SPLIT]
Image.fromarray(np.dstack([far, fa * 255]).clip(0, 255).astype(np.uint8), "RGBA").save(OUT + r"\layer_far.png", optimize=True)
meta["far"] = {"w": far.shape[1], "mirror": True}
x0, x1, m = best_cuts(near_a[:SPLIT])
print("near cut columns", x0, x1, "alpha sum at cut", round(m, 1))
near = np.dstack([N[:SPLIT, x0:x1], near_a[:SPLIT, x0:x1] * 255])
Image.fromarray(near.clip(0, 255).astype(np.uint8), "RGBA").save(OUT + r"\layer_near.png", optimize=True)
meta["near"] = {"w": x1 - x0, "cut_alpha": round(m, 1), "mirror": False}
roof, _ = crossfade(L[SPLIT:])
Image.fromarray(roof.clip(0, 255).astype(np.uint8)).save(OUT + r"\layer_roof.jpg", quality=92)
meta["roof"] = {"w": roof.shape[1], "h": roof.shape[0], "mirror": False}
json.dump(meta, open(OUT + r"\layers.json", "w"), indent=1)
# QA: layers over flat colours
qa = Image.new("RGB", (W, SPLIT * 2), (255, 0, 255))
qa.paste(Image.fromarray(np.dstack([far, fa * 255]).clip(0, 255).astype(np.uint8), "RGBA"), (0, 0), Image.fromarray((fa * 255).astype(np.uint8)))
nm = Image.fromarray(near.clip(0, 255).astype(np.uint8), "RGBA"); qa.paste(nm, (0, SPLIT), nm)
qa.save(R + r"\previews\_layers_qa.jpg", quality=85)
print(json.dumps(meta))
