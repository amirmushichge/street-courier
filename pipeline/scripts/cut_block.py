"""Cut the block pieces for the game. Grey = Blender clay render (RGBA). Painted = Nano Banana repaint of the same frame, cut with
Blender's own alpha, so anything the painter added outside the layout (extra floors, walls) falls away.
python cut_block.py  -> game/assets/block/*.png|jpg + block.json (px per unit and offsets)"""
import json, os
import numpy as np
from PIL import Image
R = "renders/block_v1/"; O = "game/assets/block/"; os.makedirs(O, exist_ok=True)
PX = 2752 / 14; X0, ZT = -1, 6.3125; OUT = 160            # render px per unit, frame origin, output px per unit
meta = {"px": OUT, "houses": {}, "kit": {}, "people": {}}
def arr(p): return np.asarray(Image.open(p)).astype(np.float32)
def crop(a, x0, x1, z0, z1): return a[round((ZT - z1) * PX):round((ZT - z0) * PX), round((x0 - X0) * PX):round((x1 - X0) * PX)]
def save(a, path, k=OUT / PX):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA"); pre = np.asarray(im).astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    s = (round(im.width * k), round(im.height * k))
    ch = [np.asarray(Image.fromarray(pre[..., i]).resize(s, Image.LANCZOS)) for i in range(4)]          # premultiplied resize: no dark rims
    al = np.clip(ch[3], 0, 255); rgb = np.dstack(ch[:3]) / np.maximum(al, 1)[..., None] * 255
    Image.fromarray(np.clip(np.dstack([rgb, al]), 0, 255).astype(np.uint8), "RGBA").save(path, optimize=True); return s
def shift(clay, paint, m):                                 # painted image may sit a few px off
    e = lambda a: np.hypot(*np.gradient(a.mean(-1)))
    ec, ep, best = e(clay) * m, e(paint), (-1, 0, 0)
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            s = float((ec * np.roll(np.roll(ep, dy, 0), dx, 1)).sum())
            if s > best[0]: best = (s, dy, dx)
    return best[1:]
def painted(name, src):
    c, p = arr(R + name + ".png"), arr(src)[..., :3]
    dy, dx = shift(c[..., :3], p, c[..., 3] > 250); p = np.roll(np.roll(p, dy, 0), dx, 1); al = c[..., 3].copy()
    g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); solid = al > 250; inner = solid.copy()
    for _ in range(7): inner = inner & np.roll(inner, 1, 0) & np.roll(inner, -1, 0) & np.roll(inner, 1, 1) & np.roll(inner, -1, 1)
    rim = ~inner; al = np.where(rim, al * np.clip(1 - (g - 25) / 50, 0, 1), al); p[..., 1] = np.where(rim, np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2]) + 4), p[..., 1])
    print(name, "shift", dy, dx, "lost alpha %.2f%%" % (100 * (1 - al.sum() / c[..., 3].sum()))); return np.dstack([p, al])
for name, w in (("up", 12), ("flat", 10), ("down", 10)):
    box = (-.25, w + .25, -.02, 3.35); save(crop(arr(R + name + ".png"), *box), O + name + "_grey.png")
    src = R + "house_" + name + ".png"; has = os.path.exists(src)
    if has: save(crop(painted(name, src), *box), O + name + ".png")
    meta["houses"][name] = {"x0": box[0], "top": box[3], "w": box[1] - box[0], "h": box[3] - box[2], "painted": has}
def keyed(src, clay):                                       # painted kit: chroma key, so painted outlines may differ a little from the clay
    p, m = arr(src)[..., :3], clay[..., 3] > 40
    for _ in range(14): m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
    g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); al = np.clip(1 - (g - 12) / 34, 0, 1) * m * 255
    p[..., 1] = np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2]) + 6); return np.dstack([p, al])
kit = keyed(R + "painted/kit.png", arr(R + "kit.png"))
for i, (n, ln) in enumerate((("sedan", 2.0), ("van", 2.2), ("hatch", 1.8))):
    ox, sc = -.4 + i * 4.5, 1.55; x0, x1 = ox - .25, ox + (ln + .5) * sc
    save(crop(kit, x0, x1, 2.9, 5.6), O + n + ".png", OUT / PX / sc)
    meta["kit"][n] = {"x0": (x0 - ox) / sc, "top": (5.6 - 3.2) / sc, "w": (x1 - x0) / sc, "h": 2.7 / sc, "len": ln}
x = -.5
for n, w in (("awning", 1.4), ("stall", .75), ("crate", .55), ("scooter", .64), ("dog", .6), ("pot", .4), ("vent", .5)):
    ox = x + .2; x0, x1 = ox - .2, ox + w * 2 + .2; c = crop(kit, x0, x1, -.75, 1.6).copy()
    if n == "crate":                                       # fresh pale wood and a red-white tape, so it reads in front of brown shop windows
        c[..., :3] = np.clip(c[..., :3] * np.array([1.6, 1.5, 1.35]) + 14, 0, 255); ys, xs = np.where(c[..., 3] > 200); yy, xx = np.mgrid[:c.shape[0], :c.shape[1]]
        mid = (ys.min() + ys.max()) / 2; band = (abs(yy - mid) < 15) & (c[..., 3] > 200); red = ((xx + yy) // 18) % 2 == 0; shade = (c[..., :3].mean(-1, keepdims=True) / 190).clip(.8, 1.08)
        c[..., :3] = np.where(band[..., None], np.where(red[..., None], [208, 58, 44], [246, 243, 236]) * shade, c[..., :3])
    save(c, O + n + ".png", OUT / PX / 2)
    meta["kit"][n] = {"x0": (x0 - ox) / 2, "top": (1.6 + .7) / 2, "w": (x1 - x0) / 2, "h": 2.35 / 2}; x += w * 2 + .48
pp = arr(R + "people.png")
for i, n in enumerate(["wait", "reach", "cross"] + ["cheer%d" % k for k in range(5)]):
    save(crop(pp, i * 1.4 - .5, i * 1.4 + .5, -.05, 1.4), O + n + ".png"); meta["people"][n] = {"w": 1.0, "top": 1.4, "h": 1.45}
# mid row: the old painted brick houses, washed with haze so they stay behind the play area
nr = arr("game/assets/layer_near.png"); nr[..., :3] = nr[..., :3] * .5 + np.array([206, 212, 220]) * .5
Image.fromarray(nr.astype(np.uint8), "RGBA").save(O + "mid.png")
json.dump(meta, open(O + "block.json", "w"), indent=1)
