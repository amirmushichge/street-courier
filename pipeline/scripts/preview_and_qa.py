"""Offline preview of the game loop (same maths as game/index.html) + style-frame vs sprite consistency sheet."""
import json, subprocess, numpy as np
from PIL import Image, ImageOps
R = r"D:\40_AI\LTX\sprite-game"
OUT = R + r"\previews"
meta = json.load(open(R + r"\game\assets\run_p30.json"))
sheet = Image.open(R + r"\game\assets\run_p30.png").convert("RGBA")
fw, fh, n = meta["w"], meta["h"], meta["frames"]
sprites = [sheet.crop((i*fw, 0, (i+1)*fw, fh)) for i in range(n)]

# ---------- consistency sheet: keyed style frame + all sprites at same height, on neutral grey
sf = np.asarray(Image.open(R + r"\styleframes\sf_courier_run.png").convert("RGB")).astype(np.int16)
r, g, b = sf[..., 0], sf[..., 1], sf[..., 2]
spill = g - np.maximum(r, b)
a = np.clip((60 - spill) / (60 - 22), 0, 1)
g2 = np.minimum(g, np.maximum(r, b) + 6)
rgba = np.dstack([r, g2, b, (a*255)]).clip(0, 255).astype(np.uint8)
sfi = Image.fromarray(rgba, "RGBA")
sfi = sfi.crop(sfi.getchannel("A").point(lambda v: 255 if v > 128 else 0).getbbox())
H = 420
def fit(im): return im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
items = [fit(sfi)] + [fit(s.crop(s.getchannel("A").getbbox())) for s in sprites]
gap = 28
W = sum(i.width for i in items) + gap * (len(items) + 1) + 40
canvas = Image.new("RGBA", (W, H + 2*gap), (196, 196, 194, 255))
x = gap
for k, im in enumerate(items):
    canvas.alpha_composite(im, (x, gap))
    x += im.width + gap + (40 if k == 0 else 0)
canvas.convert("RGB").save(OUT + r"\consistency_run_p30.png")

# ---------- preview video, 1280x720, 30 fps, 8 s
bd = Image.open(R + r"\game\assets\backdrop.jpg").convert("RGB")
VW, VH, FPS, SEC = 1280, 720, 30, 8
bs = VH / bd.height; bw = round(bd.width * bs)
bdr = bd.resize((bw, VH), Image.LANCZOS); bdm = ImageOps.mirror(bdr)
SPLIT, FEET, STRIDE = 0.52, 0.845, 1.65
heroH = VH * 0.30; s = heroH / fh
cycle = n / meta["fps"]; pxps = heroH * STRIDE / cycle
spr = [im.resize((round(fw*s), round(fh*s)), Image.LANCZOS) for im in sprites]
ground = VH * FEET
# contact shadow
sw = round(fw*s*0.84); sh = max(4, round(sw*0.16))
yy, xx = np.mgrid[0:sh, 0:sw]
d = np.sqrt(((xx-sw/2)/(sw/2))**2 + ((yy-sh/2)/(sh/2))**2)
shadow = Image.fromarray(np.dstack([np.full((sh, sw), 20), np.full((sh, sw), 24), np.full((sh, sw), 30), (np.clip(1-d, 0, 1)*0.38*255)]).astype(np.uint8), "RGBA")
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", OUT + r"\run_p30_preview.mp4"], stdin=subprocess.PIPE)
y0 = round(SPLIT * VH)
for f in range(FPS * SEC):
    t = f / FPS; scroll = pxps * t
    fr = Image.new("RGBA", (VW, VH))
    for (a0, a1, k) in ((0, y0, 0.22), (y0, VH, 1.0)):
        off = (scroll * k) % (2 * bw)
        i = -1
        while i * bw - off < VW:
            x = round(i * bw - off); src = bdm if (i % 2) else bdr
            fr.paste(src.crop((0, a0, bw, a1)), (x, a0)); i += 1
    fi = int(t * meta["fps"]) % n
    cxh = VW * 0.38
    fr.alpha_composite(shadow, (round(cxh - sw/2), round(ground - sh/2)))
    im = spr[fi]
    fr.alpha_composite(im, (round(cxh - im.width/2), round(ground - meta["baseline"]*s)))
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close(); ff.wait()
print("ok", OUT)
