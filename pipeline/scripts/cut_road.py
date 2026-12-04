"""Road strip with a 14-unit period: crop 14 of 15 units, cross-fade the last unit into the first. Painted if road.png exists, else grey."""
import os, numpy as np
from PIL import Image
R = "renders/block_v1/"; src = R + "painted/road.png" if os.path.exists(R + "painted/road.png") else R + "road_in.png"
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32); u = a.shape[1] / 15; n, f = round(14 * u), round(u)
t = a[:, :n].copy(); k = np.linspace(1, 0, f)[None, :, None]; t[:, :f] = a[:, n:n + f][:, :f] * k + t[:, :f] * (1 - k)
if "road_in" in src: t = t * np.array([.93, .95, 1.0]) + np.random.default_rng(1).normal(0, 2, t.shape[:2])[..., None]
Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)).resize((14 * 160, round(a.shape[0] * 160 / u)), Image.LANCZOS).save("game/assets/block/road.jpg", quality=88); print(src)
