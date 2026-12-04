"""Cut the cut-paper title (renders/title/title_d.png) into its paper letters, each with its own cream border, and pack
them into one atlas per ink colour. Writes game/assets/title/<ink>.png and title.json (pieces in lettering pixels)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mini_nd as nd
INKS = {"cobalt": (38, 72, 196), "tangerine": (247, 112, 28), "teal": (14, 122, 112), "red": (226, 73, 47)}
CREAM = np.array([255, 243, 222], np.float32); O = "game/assets/title/"; os.makedirs(O, exist_ok=True)
a = np.asarray(Image.open("renders/title/title_d.png").convert("RGB")).astype(np.float32)
dark = a.sum(2) < 90; rows = np.where(~dark.all(1))[0]; cols = np.where(~dark.all(0))[0]
a = a[rows.min() + 8:rows.max() - 8, cols.min() + 8:cols.max() - 8]
bg = np.median(a[:20].reshape(-1, 3), 0); al = np.clip((np.sqrt(((a - bg) ** 2).sum(2)) - 25) / 60, 0, 1)
ink = al > .5; r = np.where(ink.any(1))[0]; g = np.diff(r); al[r[np.argmax(g)] + 1:] = 0
ys, xs = np.where(al > .3); Y0, X0 = ys.min(), xs.min(); al = al[Y0:ys.max() + 1, X0:xs.max() + 1]
H, W = al.shape; pad = max(6, int(H * .018)); S = .5                       # atlas at half size: about 450 px tall lettering
lab, n = nd.label(al > .5); pieces = []
for i, sl in enumerate(nd.find_objects(lab), 1):
    if sl is None: continue
    m = lab[sl] == i
    if m.sum() < 400: continue
    y0, y1, x0, x1 = max(0, sl[0].start - pad - 3), min(H, sl[0].stop + pad + 3), max(0, sl[1].start - pad - 3), min(W, sl[1].stop + pad + 3)
    own = np.zeros((y1 - y0, x1 - x0), bool); own[sl[0].start - y0:sl[0].stop - y0, sl[1].start - x0:sl[1].stop - x0] = m
    L = al[y0:y1, x0:x1] * nd.binary_dilation(own, iterations=2)
    grow = nd.binary_dilation(own, iterations=pad); soft = np.asarray(Image.fromarray((grow * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))) / 255
    pieces.append(dict(x=int(x0), y=int(y0), w=int(x1 - x0), h=int(y1 - y0), L=L, A=np.maximum(L, soft)))
pieces.sort(key=lambda p: (p["x"] + p["w"] / 2))
cols_ = 6; cw = max(p["w"] for p in pieces); ch = max(p["h"] for p in pieces); meta = {"w": W, "h": H, "scale": S, "pieces": []}
for name, c in INKS.items():
    c = np.array(c, np.float32); at = np.zeros((int(-(-len(pieces) // cols_) * ch * S) + 2, int(cols_ * cw * S) + 2, 4), np.uint8)
    for j, p in enumerate(pieces):
        rgb = CREAM * (1 - p["L"][..., None]) + c * p["L"][..., None]; im = Image.fromarray(np.dstack([rgb, p["A"] * 255]).clip(0, 255).astype(np.uint8), "RGBA")
        w, h = max(1, round(p["w"] * S)), max(1, round(p["h"] * S)); ax, ay = int(j % cols_ * cw * S), int(j // cols_ * ch * S)
        at[ay:ay + h, ax:ax + w] = np.asarray(im.resize((w, h), Image.LANCZOS))
        if name == "cobalt": meta["pieces"].append({"x": p["x"], "y": p["y"], "w": p["w"], "h": p["h"], "ax": ax, "ay": ay, "aw": w, "ah": h})
    Image.fromarray(at, "RGBA").save(O + name + ".png", optimize=True)
json.dump(meta, open(O + "title.json", "w")); print(len(pieces), "pieces", W, H)
