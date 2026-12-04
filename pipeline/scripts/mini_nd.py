import numpy as np
from PIL import Image, ImageFilter
def binary_dilation(m, iterations=1):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * iterations + 1))) > 127
def gaussian_filter(a, s):
    lo, hi = float(a.min()), float(a.max()); k = 255 / max(hi - lo, 1e-6)
    return np.asarray(Image.fromarray(((a - lo) * k).astype(np.uint8)).filter(ImageFilter.GaussianBlur(s))).astype(np.float32) / k + lo
def label(m):
    q = 4; h, w = m.shape; H, W = h // q, w // q; s = m[:H * q, :W * q].reshape(H, q, W, q).any((1, 3)); lab = np.zeros((H, W), int); n = 0
    for y, x in zip(*np.where(s)):
        if lab[y, x]: continue
        n += 1; st = [(y, x)]; lab[y, x] = n
        while st:
            cy, cx = st.pop()
            for a, b in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= a < H and 0 <= b < W and s[a, b] and not lab[a, b]: lab[a, b] = n; st.append((a, b))
    full = np.zeros(m.shape, int); full[:H * q, :W * q] = np.repeat(np.repeat(lab, q, 0), q, 1); return full, n
def find_objects(lab):
    out = []
    for i in range(1, lab.max() + 1):
        ys, xs = np.where(lab == i); out.append((slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)))
    return out
