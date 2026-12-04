"""Cut the street-life sheet and the vehicles. Flat green is measured per image, so any green works.
Writes game/assets/life/*.png and life.json: size in hero heights, anchor bottom centre unless noted."""
import json, os
import numpy as np
from PIL import Image
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini_nd as nd
O = "game/assets/life/"; os.makedirs(O, exist_ok=True); PX = 160; meta = {}
def key(path):
    p = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
    g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); bg = np.median(g[:40]); al = np.clip(1 - (g - bg * .16) / (bg * .42), 0, 1)
    out = p.copy(); out[..., 1] = np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2]) + 5)
    # soft edge pixels take the colour of the solid neighbour (no green or dark rim)
    m = (al > .97).astype(np.float32); bm = nd.gaussian_filter(m, 2.5); bc = np.dstack([nd.gaussian_filter(out[..., k] * m, 2.5) for k in range(3)]) / np.maximum(bm, 1e-3)[..., None]
    e = (m < 1) & (bm > .02); out[e] = bc[e]; return np.dstack([out, al * 255])
def save(a, name, size):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"); pre = np.asarray(im).astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    ch = [np.asarray(Image.fromarray(pre[..., i]).resize(size, Image.LANCZOS)) for i in range(4)]; al = np.clip(ch[3], 0, 255); rgb = np.dstack(ch[:3]) / np.maximum(al, 1)[..., None] * 255
    Image.fromarray(np.clip(np.dstack([rgb, al]), 0, 255).astype(np.uint8), "RGBA").save(O + name + ".png", optimize=True)
# ---- life sheet: connected pieces, read row by row
a = key("renders/life/life.png"); lab, n = nd.label(nd.binary_dilation(a[..., 3] > 60, iterations=9)); obs = []
for i, s in enumerate(nd.find_objects(lab), 1):
    sub = a[s].copy(); sub[..., 3] *= (lab[s] == i); ys, xs = np.where(sub[..., 3] > 30)
    if len(ys) < 1500: continue
    obs.append((s[0].start + ys.min(), s[0].start + ys.max(), s[1].start + xs.min(), sub[ys.min():ys.max() + 1, xs.min():xs.max() + 1]))
H = a.shape[0]; rows = [sorted([o for o in obs if lo <= (o[0] + o[1]) / 2 / H < hi], key=lambda o: o[2]) for lo, hi in ((0, .34), (.34, .59), (.59, 1))]
print([len(r) for r in rows])
N = [["pg_stand", "pg_peck", "pg_up", "pg_mid", "pg_down", "pg_glide"], ["news1", "news2", "news3", "leaf", "kite", "balloon", "plane"], ["rider_bike", "rider_scooter", "rider_skate"]]
pk = .17 / (rows[0][0][3].shape[0])                                        # standing pigeon = 0.17 hero heights
SZ = {"news1": .34, "news2": .3, "news3": .3, "leaf": .1, "kite": .5, "balloon": 1.0, "plane": .75, "rider_bike": 1.3, "rider_scooter": 1.28, "rider_skate": 1.15}   # heights
for r, names in zip(rows, N):
    for o, name in zip(r, names):
        h, w = o[3].shape[:2]; k = pk if name.startswith("pg_") else SZ[name] / h; px = PX * (2 if SZ.get(name, .2) < .6 else 1.1)
        save(o[3], name, (max(2, round(w * k * px)), max(2, round(h * k * px)))); meta[name] = {"w": w * k, "h": h * k}
# ---- vehicles: same frame as the clay layout, so positions are known
a = key("renders/life/cars.png"); F = 2752 / 14; V = [("icecream", 2.2), ("micro", 1.55), ("flower", 2.1), ("bus", 2.6), ("cabrio", 2.1), ("movers", 2.3)]
lab, n = nd.label(nd.binary_dilation(a[..., 3] > 60, iterations=12)); cars = {}
for i, (name, ln) in enumerate(V):
    ox, oz = -.6 + (i % 3) * 4.7, (3.2, -.6)[i // 3]; cx, cy = round((ox + ln * .75 + 1) * F), round((6.3125 - oz - .55) * F); l = np.bincount(lab[cy - 60:cy + 60, cx - 60:cx + 60].ravel(), minlength=n + 1); l[0] = 0; l = l.argmax()
    ys, xs = np.where((lab == l) & (a[..., 3] > 20)); y0, y1, x0, x1 = ys.min() - 2, ys.max() + 3, xs.min() - 2, xs.max() + 3; y0 = max(0, y0); x0 = max(0, x0); sub = a[y0:y1, x0:x1].copy(); sub[..., 3] *= (lab[y0:y1, x0:x1] == l)
    k = 1 / (F * 1.5); save(sub, name, (round((x1 - x0) * k * PX * 1.1), round((y1 - y0) * k * PX * 1.1)))
    cars[name] = {"x0": (x0 / F - 1 - ox) / 1.5, "top": (6.3125 - y0 / F - oz) / 1.5, "w": (x1 - x0) * k, "h": (y1 - y0) * k, "len": ln}
json.dump({"life": meta, "cars": cars}, open(O + "life.json", "w"), indent=1); print(json.dumps(cars))
s = Image.new("RGB", (1500, 760), (150, 160, 172)); x = y = rowh = 0
for n in list(meta) + list(cars):
    im = Image.open(O + n + ".png")
    if x + im.width > 1500: x, y, rowh = 0, y + rowh + 8, 0
    s.paste(im, (x, y), im); x += im.width + 8; rowh = max(rowh, im.height)
s.save("renders/life/_cut.png")
