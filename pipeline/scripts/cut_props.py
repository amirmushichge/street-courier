"""Key the obstacle kit (objects on flat green), split it into separate props, pack them into one PNG + JSON."""
import json, numpy as np
from PIL import Image, ImageFilter
R = r"D:\40_AI\LTX\sprite-game"
src = R + r"\renders\backdrop\kit_props_v2.png"
NAMES = ["chimney_short", "vent", "crates", "chimney_tall"]
rgb = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
spill = g - np.maximum(r, b)
al = np.clip(1 - (spill - 22) / (60 - 22), 0, 1)
rgb[..., 1] = np.minimum(g, np.maximum(r, b) + 6)
# edge colour from the solid neighbours
m = (al > 0.97).astype(np.float32)
blur = lambda a: np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))).astype(np.float32)
bm = blur(m * 255) / 255
bc = np.dstack([blur(rgb[..., k] * m) for k in range(3)]) / np.maximum(bm, 1e-3)[..., None]
edge = (m < 1) & (bm > 0.02); rgb[edge] = bc[edge]
al[al < 0.06] = 0
cols = (al > 0.5).sum(0) > 3
runs, start = [], None
for x, c in enumerate(list(cols) + [False]):
    if c and start is None: start = x
    if not c and start is not None:
        if x - start > 40: runs.append((start, x))
        start = None
print("columns", runs)
assert len(runs) == 4, runs
props, x_at = {}, 0
pieces = []
for name, (x0, x1) in zip(NAMES, runs):
    sub = al[:, x0:x1] > 0.5
    ys = np.where(sub.any(1))[0]; y0, y1 = ys.min(), ys.max() + 1
    pad = 4
    X0, X1, Y0, Y1 = max(0, x0 - pad), x1 + pad, max(0, y0 - pad), y1 + pad
    im = Image.fromarray(np.dstack([rgb[Y0:Y1, X0:X1], al[Y0:Y1, X0:X1] * 255]).clip(0, 255).astype(np.uint8), "RGBA")
    pieces.append((name, im, int(y1 - Y0)))
H = max(p[1].height for p in pieces)
sheet = Image.new("RGBA", (sum(p[1].width for p in pieces), H), (0, 0, 0, 0))
for name, im, base in pieces:
    sheet.paste(im, (x_at, H - im.height))
    props[name] = {"x": x_at, "y": H - im.height, "w": im.width, "h": im.height, "base": H - im.height + base}
    x_at += im.width
sheet.save(R + r"\game\assets\props.png", optimize=True)
json.dump(props, open(R + r"\game\assets\props.json", "w"), indent=1)
bg = Image.new("RGBA", sheet.size, (128, 128, 128, 255)); bg.alpha_composite(sheet); bg.convert("RGB").save(R + r"\previews\props_on_grey.png")
print(json.dumps(props))
