"""Resident sheets: LTX take (painted) and Blender clay (grey) cut on the same frames, same crop, so one sweeps into the other.
python resident_sheet.py baker granny teen -> game/assets/res_<who>.png, res_<who>_grey.png, residents.json"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini_nd as nd
VS = 0.2598984771573604 * 2048 / 2048; OUT_PX = 160; UNIT = 256 / VS; K = OUT_PX / UNIT        # 1 game unit = 985 px of the 2048 frame
GROUND = 576 + .86 * 2048 / 3.5
CATCH, CHEER, WAIT, FIST = list(range(25, 41, 3)), list(range(89, 113, 3)), list(range(1, 25, 4)), list(range(201, 225, 3))
meta = {}
def shrink(a, x0, y0, x1, y1, w, h):
    im = Image.fromarray(np.clip(a[y0:y1, x0:x1], 0, 255).astype(np.uint8), "RGBA"); pre = np.asarray(im).astype(np.float32); pre[..., :3] *= pre[..., 3:] / 255
    ch = [np.asarray(Image.fromarray(pre[..., i]).resize((w, h), Image.LANCZOS)) for i in range(4)]; al = np.clip(ch[3], 0, 255); rgb = np.dstack(ch[:3]) / np.maximum(al, 1)[..., None] * 255
    return Image.fromarray(np.clip(np.dstack([rgb, al]), 0, 255).astype(np.uint8), "RGBA")
for who in sys.argv[1:]:
    R = f"renders/res_{who}"; v = f"cloud-out/res_{who}_t01/res_{who}_t01.mp4"; q = f"cloud-out/res_{who}_t01/raw"; os.makedirs(q, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", v, q + "/%04d.png"], check=True); hands = json.load(open(R + "/hands.json"))
    clay = {f: np.asarray(Image.open(f"{R}/clay/{f:04d}.png").resize((2048, 1152), Image.LANCZOS)).astype(np.float32) for f in WAIT + CATCH + CHEER + FIST}
    ltx = {}
    for f in CATCH + CHEER:
        p = np.asarray(Image.open(f"{q}/{f:04d}.png").convert("RGB").resize((2048, 1152))).astype(np.float32); g = p[..., 1] - np.maximum(p[..., 0], p[..., 2])
        al = np.clip(1 - (g - 20) / 38, 0, 1); gate = nd.binary_dilation(np.asarray(Image.fromarray((clay[f][..., 3] > 60).astype(np.uint8) * 255).resize((512, 288))) > 127, 9)
        al *= np.asarray(Image.fromarray(gate.astype(np.uint8) * 255).resize((2048, 1152))) > 127
        p[..., 1] = np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2]) + 5); m = (al > .97).astype(np.float32); bm = nd.gaussian_filter(m, 4)
        bc = np.dstack([nd.gaussian_filter(p[..., k] * m, 4) for k in range(3)]) / np.maximum(bm, 1e-3)[..., None]; e = (m < 1) & (bm > .02); p[e] = bc[e]; ltx[f] = np.dstack([p, al * 255])
    u = np.zeros((1152, 2048), bool)
    for a in list(clay.values()) + list(ltx.values()): u |= a[..., 3] > 40
    ys, xs = np.where(u); x0, x1, y0 = xs.min() - 10, xs.max() + 10, ys.min() - 10; y1 = max(ys.max(), int(GROUND)) + 8; w, h = round((x1 - x0) * K), round((y1 - y0) * K)
    for name, fr, src in (("", CATCH + CHEER, ltx), ("_grey", WAIT + CATCH + CHEER + FIST, clay)):
        s = Image.new("RGBA", (w * len(fr), h))
        for i, f in enumerate(fr): s.paste(shrink(src[f], x0, y0, x1, y1, w, h), (i * w, 0))
        s.save(f"game/assets/res_{who}{name}.png", optimize=True)
    px = lambda X, Z: [((1024 + X * 2048 / 3.5) - x0) * K, ((576 - (Z - .86) * 2048 / 3.5) - y0) * K]
    meta[who] = {"w": w, "h": h, "px": OUT_PX, "ax": (1024 - x0) * K, "base": (GROUND - y0) * K, "wait": len(WAIT), "catch": len(CATCH), "cheer": len(CHEER), "fist": len(FIST),
                 "hands": [px(*hands[str(f)]) for f in CATCH + CHEER]}
    print(who, w, h)
json.dump(meta, open("game/assets/residents.json", "w"))
