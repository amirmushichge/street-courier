"""Recolour the cut-paper title (renders/title/title_d.png, one ink on cream) and show each colour as a poster plus the
lettering on the real title frame. python -I scripts/title_colours.py <frame.jpg>  -> previews/title/colour_*.jpg,
game/assets/title_<name>.png (lettering only, cream paper border, transparent)."""
import sys, os
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import mini_nd as nd
INKS = {"cobalt": (38, 72, 196), "tangerine": (247, 112, 28), "teal": (14, 122, 112)}
CREAM = np.array([255, 243, 222], np.float32)
a = np.asarray(Image.open("renders/title/title_d.png").convert("RGB")).astype(np.float32)
dark = a.sum(2) < 90; rows = np.where(~dark.all(1))[0]; cols = np.where(~dark.all(0))[0]
a = a[rows.min() + 8:rows.max() - 8, cols.min() + 8:cols.max() - 8]
bg = np.median(a[:20].reshape(-1, 3), 0); al = np.clip((np.sqrt(((a - bg) ** 2).sum(2)) - 25) / 60, 0, 1)
ink = al > .5; r = np.where(ink.any(1))[0]; g = np.diff(r); cut = r[np.argmax(g)] + 1               # lettering ends at the biggest gap
frame = Image.open(sys.argv[1]).convert("RGB")
for name, c in INKS.items():
    c = np.array(c, np.float32); poster = bg * (1 - al[..., None]) + c * al[..., None]
    L = al.copy(); L[cut:] = 0; ys, xs = np.where(L > .3); y0, y1, x0, x1 = ys.min() - 40, ys.max() + 40, xs.min() - 40, xs.max() + 40
    L = L[y0:y1, x0:x1]; rad = max(6, int(L.shape[0] * .018)); grow = nd.binary_dilation(L > .5, iterations=rad)
    soft = np.asarray(Image.fromarray((grow * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))) / 255
    rgb = CREAM * (1 - L[..., None]) + c * L[..., None]; A = np.maximum(L, soft)
    lett = Image.fromarray(np.dstack([rgb, A * 255]).clip(0, 255).astype(np.uint8), "RGBA"); lett.save(f"game/assets/title_{name}.png", optimize=True)
    g2 = frame.copy(); h = int(g2.height * .5); l2 = lett.resize((round(lett.width * h / lett.height), h), Image.LANCZOS)
    g2.paste(l2, (round(g2.width * .56 - l2.width / 2), round(g2.height * .05)), l2)
    P = Image.fromarray(poster.clip(0, 255).astype(np.uint8)); P = P.resize((round(P.width * 1080 / P.height), 1080), Image.LANCZOS)
    s = Image.new("RGB", (P.width + 1920 + 24, 1080), (20, 20, 20)); s.paste(P, (0, 0)); s.paste(g2.resize((1920, 1080)), (P.width + 24, 0))
    s.save(f"previews/title/colour_{name}.jpg", quality=90); print(name)
