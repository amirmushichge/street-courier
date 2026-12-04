"""Dog sprite sheets from the LTX takes on green (cloud-out/dog_<take>_t01): key the green, drop the dark specks LTX leaves on the
flat background (keep the biggest piece), crop all frames to one box and pack them. Writes game/assets/dog_<take>.png and dog.json.
Sizes are in hero heights: the standing dog is DOG_H tall."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mini_nd as nd
DOG_H, PX, STEP = 0.44, 300, 2          # every 2nd frame of 24 fps = 12 fps, 60 frames = the whole 5 s loop
meta = {}
def key(p):
    p = p.astype(np.float32); g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); al = np.clip(1 - (g - 18) / 40, 0, 1)
    p[..., 1] = np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2]) + 6)                        # no green fringe
    lab, n = nd.label(nd.binary_dilation(al > .5, iterations=3))
    if n > 1:
        sizes = [(lab == i).sum() for i in range(1, n + 1)]; al *= (lab == 1 + int(np.argmax(sizes)))
    return np.dstack([p, al * 255])
for take in ("idle", "bark"):
    v = f"cloud-out/dog_{take}_t01/dog_{take}_t01.mp4"; q = f"cloud-out/dog_{take}_t01/raw"; os.makedirs(q, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, q + "/%04d.png"], check=True)
    fr = [key(np.asarray(Image.open(f"{q}/{i:04d}.png").convert("RGB"))) for i in range(1, 121, STEP)]
    if take == "idle": ref = fr[0]
    ys, xs = np.where(ref[..., 3] > 128); h0 = ys.max() - ys.min(); base = ys.max(); ax = (xs.min() + xs.max()) / 2
    box = [10 ** 9, 10 ** 9, 0, 0]
    for f in fr:
        ys, xs = np.where(f[..., 3] > 20); box = [min(box[0], xs.min()), min(box[1], ys.min()), max(box[2], xs.max()), max(box[3], ys.max())]
    k = DOG_H * PX / h0; cw, ch = round((box[2] - box[0] + 1) * k), round((box[3] - box[1] + 1) * k); cols = 10
    sheet = Image.new("RGBA", (cols * cw, -(-len(fr) // cols) * ch))
    for i, f in enumerate(fr):
        c = f[box[1]:box[3] + 1, box[0]:box[2] + 1].copy(); c[..., :3] *= c[..., 3:] / 255       # premultiplied resize, clean edges
        im = np.asarray(Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), "RGBA").resize((cw, ch), Image.LANCZOS)).astype(np.float32)
        im[..., :3] = im[..., :3] / np.maximum(im[..., 3:], 1) * 255; sheet.paste(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGBA"), ((i % cols) * cw, i // cols * ch))
    sheet.save(f"game/assets/dog_{take}.png", optimize=True)
    meta[take] = {"w": cw, "h": ch, "n": len(fr), "cols": cols, "fps": 24 / STEP, "ax": (ax - box[0]) * k, "base": (base - box[1]) * k, "px": PX}
    print(take, cw, ch, len(fr), "loop gap %.1f" % np.abs(fr[-1][..., 3] - fr[0][..., 3]).mean())
json.dump(meta, open("game/assets/dog.json", "w"), indent=1)
