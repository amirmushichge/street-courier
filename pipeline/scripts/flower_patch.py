"""Flowers that sway: the flower boxes are cut out of the painted houses, enlarged side by side on one frame, animated by one LTX take
(same first and last frame, so it loops; flat depth, nearly free guide), then cut back and laid over the house with feathered edges.
  python -I scripts/flower_patch.py prep   -> renders/flowers/sheet.png, prompt.txt
  python -I scripts/flower_patch.py cut    -> game/assets/win/fl_*.jpg, entries appended to win.json"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
PATCH = {"up": [(1246, 186, 1382, 264), (1726, 186, 1862, 264)], "down": [(118, 196, 246, 270), (374, 196, 502, 270)]}
SC, GAP, OUT = 3.4, 60, "renders/flowers/"; os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080; house = json.load(open("game/assets/block/block.json"))["houses"]
slots, x, y = [], GAP, 200
for n, l in PATCH.items():
    for b in l:
        w, h = round((b[2] - b[0]) * SC), round((b[3] - b[1]) * SC)
        if x + w > W - GAP: x, y = GAP, y + h + GAP
        slots.append((n, b, (x, y, w, h))); x += w + GAP
if sys.argv[1] == "prep":
    c = Image.new("RGB", (W, H), (176, 184, 196))
    for n, b, (x, y, w, h) in slots:
        src = Image.open(f"game/assets/block/{n}.png").convert("RGBA"); bg = Image.new("RGBA", src.size, (176, 184, 196, 255)); bg.alpha_composite(src)
        c.paste(bg.convert("RGB").crop(b).resize((w, h), Image.LANCZOS), (x, y))
    c.save(OUT + "sheet.png")
    open(OUT + "prompt.txt", "w", encoding="utf8").write(
        "Four separate window flower boxes on a town house wall, seen straight from the front, each in its own panel. On a windy sunny morning the red, white and pink "
        "geraniums and their green leaves sway clearly back and forth in the gusty breeze, bending, bouncing and fluttering, now and then a petal flips over. "
        "The camera is completely locked off, no zoom, no pan. The walls, window frames, sills, the planter boxes and the grey background stay exactly still; only the "
        "flowers and leaves move, continuously and clearly. Stylised 3D animated family film look, crisp and clean, warm light.")
    print(len(slots), "patches")
else:
    tag = sys.argv[2] if len(sys.argv) > 2 else "flowers_box_t01"; v = f"cloud-out/{tag}/{tag}.mp4"; q = f"cloud-out/{tag}/raw"; os.makedirs(q, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-vf", f"scale={W}:{H}", q + "/%04d.png"], check=True)
    fr = [np.asarray(Image.open(f"{q}/{i + 1:04d}.png").convert("RGB")) for i in range(0, 120, 3)]
    meta = json.load(open("game/assets/win/win.json"))
    for hn in meta: meta[hn] = [e for e in meta[hn] if not e["k"].startswith("fl_")]
    for j, (n, b, (x, y, w, h)) in enumerate(slots):
        m = house[n]; bw, bh = b[2] - b[0], b[3] - b[1]
        base = Image.open(f"game/assets/block/{n}.png").convert("RGBA"); bgc = Image.new("RGBA", base.size, (176, 184, 196, 255)); bgc.alpha_composite(base)
        base = np.asarray(bgc.convert("RGB").crop(b)).astype(np.float32)
        cut = [np.asarray(Image.fromarray(f[y:y + h, x:x + w]).resize((bw, bh), Image.LANCZOS)).astype(np.float32) for f in fr]
        d = base.mean((0, 1)) - cut[0].mean((0, 1)); yy, xx = np.mgrid[:bh, :bw]; fe = np.clip(np.minimum.reduce([xx, yy, bw - 1 - xx, bh - 1 - yy]) / 9, 0, 1)[..., None]
        cols = 8; at = Image.new("RGB", (cols * bw, 5 * bh)); mv = 0
        for i, c in enumerate(cut):
            mv = max(mv, float(np.abs(c - cut[0]).mean())); at.paste(Image.fromarray(np.clip((c + d) * fe + base * (1 - fe), 0, 255).astype(np.uint8)), ((i % cols) * bw, i // cols * bh))
        k = f"fl_{n}_{j}"; at.save(f"game/assets/win/{k}.jpg", quality=88)
        meta[n].append({"k": k, "x": round(m["x0"] + b[0] / 160, 4), "z": round(m["top"] - b[1] / 160, 4), "w": bw, "h": bh, "px": 160, "cols": cols, "n": 40})
        print(k, "motion %.1f" % mv, "loop gap %.1f" % np.abs(cut[-1] - cut[0]).mean())
    json.dump(meta, open("game/assets/win/win.json", "w"))
