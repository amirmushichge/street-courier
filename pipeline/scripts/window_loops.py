"""Living windows: cut the window areas out of the LTX house takes (first frame = last frame, so they loop) into JPEG atlases.
Each patch is colour-matched to the painted house and feathered into it. Writes game/assets/win/*.jpg and win.json."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
L, OUT = 1.4, 160; O = "game/assets/win/"; os.makedirs(O, exist_ok=True)
w_ = lambda x, z, p=.0: (x - .28 - p, x + .28 + p, z - .0, z + .64)
TAKES = {"up": ((4.4, -.35, 7.4), {"gloves": (4.66, 6.54, .34, 1.0), "bakery": (9.66, 11.34, .34, 1.0), "w1": w_(8.0, L + .42), "w2": w_(11, L + .42), "w3": w_(7.9, .42)}),
         "flat": ((.2, -.35, 7.6), {"radio": (.56, 2.64, .34, 1.0), "w1": w_(4.2, L + .42), "w2": (7.22, 7.78, L + .42, L + 1.06)}),
         "cafe": ((4.9, -.12, 2.8), {"cafe": (5.26, 7.34, .34, 1.0)}), "clocks": ((3.65, -.12, 2.7), {"clocks": (4.06, 5.94, .34, 1.0)}),
         "down": ((.0, -.35, 7.2), {"w1": w_(.9, L + .42), "w2": w_(2.5, L + .42), "w3": w_(.8, .42), "w4": w_(2.8, .42)})}
tags = dict(a.split("=") for a in sys.argv[1:]); meta = {}; house = json.load(open("game/assets/block/block.json"))["houses"]
for n, ((cx0, cz0, cw), pat) in TAKES.items():
    tag = tags.get(n, "win_clocks_t02" if n == "clocks" else f"win_{n}_t01"); v = f"cloud-out/{tag}/{tag}.mp4"
    if not os.path.exists(v): continue
    q = f"cloud-out/{tag}/raw"; os.makedirs(q, exist_ok=True); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, q + "/%04d.png"], check=True)
    fr = [np.asarray(Image.open(f"{q}/{i + 1:04d}.png").convert("RGB")) for i in range(0, 120, 3)]        # uint8: 40 float frames do not fit
    if n == "clocks": fr = fr[:21] + fr[19:0:-1]                 # not pinned to its first frame: plays there and back (40 frames)
    H, W = fr[0].shape[:2]; px = W / cw; top = cz0 + cw * 9 / 16; hn = {"cafe": "flat", "clocks": "down"}.get(n, n); m = house[hn]; art = np.asarray(Image.open(f"game/assets/block/{hn}.png").convert("RGB")).astype(np.float32); meta.setdefault(hn, [])
    for k, (x0, x1, z0, z1) in pat.items():
        w, h = round((x1 - x0) * OUT), round((z1 - z0) * OUT); ax, ay = round((x0 - m["x0"]) * OUT), round((m["top"] - z1) * OUT); base = art[ay:ay + h, ax:ax + w]
        box = (round((x0 - cx0) * px), round((top - z1) * px), round((x1 - cx0) * px), round((top - z0) * px))
        cut = [np.asarray(Image.fromarray(f[box[1]:box[3], box[0]:box[2]]).resize((w, h), Image.LANCZOS)).astype(np.float32) for f in fr]
        d = base.mean((0, 1)) - cut[0].mean((0, 1)); yy, xx = np.mgrid[:h, :w]; fe = np.clip(np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]) / 7, 0, 1)[..., None]
        cols = 8; at = Image.new("RGB", (cols * w, 5 * h)); mv = 0
        for i, c in enumerate(cut):
            mv = max(mv, float(np.abs(c - cut[0]).mean())); at.paste(Image.fromarray(np.clip((c + d) * fe + base * (1 - fe), 0, 255).astype(np.uint8)), ((i % cols) * w, i // cols * h))
        if mv < 4: print("static, skipped", n, k); continue
        at.save(f"{O}{n}_{k}.jpg", quality=86); meta[hn].append({"k": f"{n}_{k}", "x": x0, "z": z1, "w": w, "h": h, "px": OUT, "cols": cols, "n": 40})
        print(n, k, w, h, "motion %.1f" % mv, "loop gap %.1f" % np.abs(cut[-1] - cut[0]).mean())
json.dump(meta, open(O + "win.json", "w"))
