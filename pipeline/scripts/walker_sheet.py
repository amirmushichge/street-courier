"""Walker sheets: LTX take (painted) and clay (grey), 8 frames of one 32-frame step cycle. python walker_sheet.py lady gent kid"""
import os, sys
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resident_sheet.py"), encoding="utf-8").read().split("for who in sys.argv")[0]
exec(src)                                                   # shared constants and shrink()
FR = list(range(65, 97, 4))
for who in sys.argv[1:]:
    R = f"renders/walk_{who}"; q = f"cloud-out/walk_{who}_t01/raw"; os.makedirs(q, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"cloud-out/walk_{who}_t01/walk_{who}_t01.mp4", q + "/%04d.png"], check=True)
    clay = {f: np.asarray(Image.open(f"{R}/clay/{f:04d}.png").resize((2048, 1152), Image.LANCZOS)).astype(np.float32) for f in FR}; ltx = {}
    for f in FR:
        p = np.asarray(Image.open(f"{q}/{f:04d}.png").convert("RGB").resize((2048, 1152))).astype(np.float32); g = p[..., 1] - np.maximum(p[..., 0], p[..., 2]); al = np.clip(1 - (g - 20) / 38, 0, 1)
        gate = nd.binary_dilation(np.asarray(Image.fromarray((clay[f][..., 3] > 60).astype(np.uint8) * 255).resize((512, 288))) > 127, 14); al *= np.asarray(Image.fromarray(gate.astype(np.uint8) * 255).resize((2048, 1152))) > 127
        p[..., 1] = np.minimum(p[..., 1], np.maximum(p[..., 0], p[..., 2]) + 5); m = (al > .97).astype(np.float32); bm = nd.gaussian_filter(m, 4)
        bc = np.dstack([nd.gaussian_filter(p[..., k] * m, 4) for k in range(3)]) / np.maximum(bm, 1e-3)[..., None]; e = (m < 1) & (bm > .02); p[e] = bc[e]; ltx[f] = np.dstack([p, al * 255])
    u = np.zeros((1152, 2048), bool)
    for a in list(clay.values()) + list(ltx.values()): u |= a[..., 3] > 40
    ys, xs = np.where(u); x0, x1, y0 = xs.min() - 10, xs.max() + 10, ys.min() - 10; y1 = max(ys.max(), int(GROUND)) + 8; w, h = round((x1 - x0) * K), round((y1 - y0) * K)
    for name, s0 in (("", ltx), ("_grey", clay)):
        s = Image.new("RGBA", (w * 8, h))
        for i, f in enumerate(FR): s.paste(shrink(s0[f], x0, y0, x1, y1, w, h), (i * w, 0))
        s.save(f"game/assets/walk_{who}{name}.png", optimize=True)
    meta[who] = {"w": w, "h": h, "px": OUT_PX, "ax": (1024 - x0) * K, "base": (GROUND - y0) * K, "n": 8, "stride": json.load(open(R + "/walk.json"))["stride"] * 2048 / 3.5 / UNIT}; print(who, w, h, meta[who]["stride"])
json.dump(meta, open("game/assets/walkers.json", "w"))
