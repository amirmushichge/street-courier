"""Cut the hero out of an LTX take on flat chroma green, pick the cleanest loop and pack a sprite sheet.

python make_sheet.py --video <mp4> --name run --period 20 --step 2 [--start auto|N] [--height 256] [--loop 1]
Writes game/assets/<name>.png (sheet, one row), game/assets/<name>.json, and a QA folder next to the video.
"""
import argparse, json, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageFilter

ROOT = r"D:\40_AI\LTX\sprite-game"
ap = argparse.ArgumentParser()
ap.add_argument("--video", required=True); ap.add_argument("--name", required=True)
ap.add_argument("--period", type=int, default=20); ap.add_argument("--step", type=int, default=2)
ap.add_argument("--start", default="auto"); ap.add_argument("--height", type=int, default=256)
ap.add_argument("--loop", type=int, default=1); ap.add_argument("--fps", type=float, default=12)
ap.add_argument("--depth", default=None, help="folder of depth PNGs (1-based, same timing) used as a dilated gate")
ap.add_argument("--skip", type=int, default=8, help="ignore the first N frames (style frame hand-off)")
ap.add_argument("--starts", default=None, help="comma list of allowed 0-based start frames (one-shot cycles)")
ap.add_argument("--ref", default=None, help="json of an existing sheet: reuse its video scale and ground line so all cycles match")
a = ap.parse_args()

qa = os.path.join(os.path.dirname(a.video), "qa_" + a.name)
raw = os.path.join(qa, "raw")
os.makedirs(raw, exist_ok=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a.video, os.path.join(raw, "%04d.png")], check=True)
files = sorted(os.listdir(raw))
frames = [np.asarray(Image.open(os.path.join(raw, f)).convert("RGB")) for f in files]   # uint8, converted on use
print("frames", len(frames), frames[0].shape)

def key(rgb):
    rgb = rgb.astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    spill = g - np.maximum(r, b)
    alpha = np.clip(1.0 - (spill - 22.0) / (60.0 - 22.0), 0.0, 1.0)
    out = rgb.copy()
    out[..., 1] = np.minimum(g, np.maximum(r, b) + 6.0)   # despill: green never exceeds the other channels
    return out, alpha

def shift_reduce(m, r, fn):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out = fn(out, np.roll(np.roll(m, dy, 0), dx, 1))
    return out

def depth_gate(i, al):
    """Blender silhouette of the same frame, dilated ~40 px at full res: everything outside is background."""
    d = np.asarray(Image.open(os.path.join(a.depth, f"{i + 1:04d}.png")).convert("L").resize((al.shape[1] // 4, al.shape[0] // 4)))
    m = shift_reduce(d > 5, 10, np.logical_or)
    g = np.repeat(np.repeat(m, 4, 0), 4, 1)[: al.shape[0], : al.shape[1]]
    return al * g

def gate(al):
    """Remove specks: open the hard mask at half resolution, dilate back, use as a gate on alpha."""
    m = (al > 0.5)[::2, ::2]
    m = shift_reduce(m, 3, np.logical_and)
    m = shift_reduce(m, 6, np.logical_or)
    g = np.repeat(np.repeat(m, 2, 0), 2, 1)[: al.shape[0], : al.shape[1]]
    return al * g

def decontaminate(rgb, al, r=4):
    """Soft edge pixels (half green, half hero) take the colour of the solid hero next to them: no pink/green fringe."""
    ys, xs = np.where(al > 0.02)
    if len(ys) == 0:
        return rgb
    y0, y1 = max(0, ys.min() - 2 * r), ys.max() + 2 * r + 1
    x0, x1 = max(0, xs.min() - 2 * r), xs.max() + 2 * r + 1
    c, m = rgb[y0:y1, x0:x1], (al[y0:y1, x0:x1] > 0.97).astype(np.float32)
    blur = lambda arr: np.asarray(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
    bm = blur(m * 255) / 255.0
    bc = np.dstack([blur(c[..., k] * m) for k in range(3)]) / np.maximum(bm, 1e-3)[..., None]
    edge = (m < 1) & (bm > 0.02)
    out = rgb.copy()
    out[y0:y1, x0:x1][edge] = bc[edge]
    return out

def sharp(i):
    f = frames[i].astype(np.float32).mean(-1)
    lap = np.abs(4 * f[1:-1, 1:-1] - f[:-2, 1:-1] - f[2:, 1:-1] - f[1:-1, :-2] - f[1:-1, 2:])
    m = (key(frames[i])[1] > 0.9)[1:-1, 1:-1]
    return float(lap[m].mean())

def small(i):
    f = frames[i]
    return np.asarray(Image.fromarray(f).resize((256, 144), Image.BILINEAR)).astype(np.float32)

# loop choice: a cycle [k, k+period) whose end matches its start best (k vs k+period)
n = len(frames)
cands = list(range(a.skip, n - a.period)) if a.start == "auto" else [int(a.start)]
if a.starts:
    cands = [int(v) for v in a.starts.split(",") if int(v) + a.period <= n]
SH = {i: sharp(i) for i in range(a.skip, n)}
scores = []
for k in cands:
    seam = np.abs(small(k) - small(k + a.period)).mean() if (a.loop and k + a.period < n) else 0.0
    sel = [SH[i] for i in range(k, k + a.period, a.step)]
    scores.append((seam - 0.6 * min(sel) - 0.3 * np.mean(sel), k))
scores.sort()
seam, k = scores[0]
print("best start", k, "seam", round(seam, 3), "next", [(round(s, 2), kk) for s, kk in scores[1:5]])

idx = list(range(k, k + a.period, a.step))
cut = []
for i in idx:
    rgb, al = key(frames[i])
    al = depth_gate(i, al) if a.depth else gate(al)
    rgb = decontaminate(rgb, al)
    cut.append((rgb, al))

# shared bounding box over the cycle (camera is locked, so a shared crop keeps the baseline)
mask = np.zeros(cut[0][1].shape, bool)
for _, al in cut:
    mask |= al > 0.5
ys, xs = np.where(mask)
pad = 12
VH, VW = mask.shape
if a.ref:
    ref = json.load(open(a.ref))
    scale, ground = ref["vscale"], ref["ground_y"]
else:
    ground = int(ys.max())
y0, x0 = max(0, ys.min() - pad), max(0, xs.min() - pad)
y1, x1 = min(VH, max(ys.max(), ground) + pad), min(VW, xs.max() + pad)
H = y1 - y0; W = x1 - x0
if not a.ref:
    scale = a.height / H
w = int(round(W * scale)); h = int(round(H * scale))
sheet = Image.new("RGBA", (w * len(cut), h), (0, 0, 0, 0))
for j, (rgb, al) in enumerate(cut):
    rgba = np.dstack([rgb, al * 255.0])[y0:y1, x0:x1]
    # kill specks: alpha below 0.06 -> 0
    rgba[..., 3][rgba[..., 3] < 15] = 0
    im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").resize((w, h), Image.LANCZOS)
    im.save(os.path.join(qa, f"sprite_{j:02d}.png"))
    sheet.paste(im, (j * w, 0))
os.makedirs(os.path.join(ROOT, "game", "assets"), exist_ok=True)
sheet.save(os.path.join(ROOT, "game", "assets", f"{a.name}.png"), optimize=True)
meta = {"name": a.name, "frames": len(cut), "w": w, "h": h, "fps": a.fps, "loop": bool(a.loop),
        "source": os.path.basename(a.video), "video_frames": idx, "seam": round(float(seam), 3),
        "baseline": round((ground - y0) * scale), "anchor_x": round((VW / 2 - x0) * scale),
        "vscale": scale, "ground_y": int(ground)}
json.dump(meta, open(os.path.join(ROOT, "game", "assets", f"{a.name}.json"), "w"), indent=1)
# QA: the cycle on a mid grey and on white
for bgc, tag in (((128, 128, 128, 255), "grey"), ((255, 255, 255, 255), "white")):
    bg = Image.new("RGBA", sheet.size, bgc)
    bg.alpha_composite(sheet)
    bg.convert("RGB").save(os.path.join(qa, f"sheet_on_{tag}.png"))
print(json.dumps(meta))
