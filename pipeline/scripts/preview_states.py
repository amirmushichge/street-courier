"""Offline 10 s preview of idle -> run -> jump -> run -> hit -> run, same rules as game/index.html."""
import json, subprocess, numpy as np
from PIL import Image, ImageOps
R = r"D:\40_AI\LTX\sprite-game"; AS = R + r"\game\assets"
def load(n):
    m = json.load(open(f"{AS}\{n}.json")); sh = Image.open(f"{AS}\{n}.png").convert("RGBA")
    m["fr"] = [sh.crop((i*m["w"], 0, (i+1)*m["w"], m["h"])) for i in range(m["frames"])]; return m
A = {"run": load("run_p30"), "idle": load("idle"), "jump": load("jump"), "hit": load("hit")}
VW, VH, FPS, SEC = 1280, 720, 30, 10
bd = Image.open(AS + r"\backdrop.jpg").convert("RGB"); bw = round(bd.width * VH / bd.height)
bdr = bd.resize((bw, VH), Image.LANCZOS); bdm = ImageOps.mirror(bdr)
run = A["run"]; heroH = VH * 0.30; s = heroH / run["h"]; ground = VH * 0.845; y0 = round(0.52 * VH)
cache = {}
def spr(k, i):
    if (k, i) not in cache:
        im = A[k]["fr"][i]; cache[(k, i)] = im.resize((round(im.width*s), round(im.height*s)), Image.LANCZOS)
    return cache[(k, i)]
EVENTS = {1.6: "press", 3.6: "press", 6.4: "hit"}
GRAV, JV, STRIDE = 3.2, 1.55, 1.65
state, stT, wk, scroll, jy, vy, landT = "idle", 0, 0, 0, 0, 0, -1
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{VW}x{VH}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", R + r"\previews\all_cycles_preview.mp4"], stdin=subprocess.PIPE)
dt = 1 / FPS
for f in range(FPS * SEC):
    t = f * dt
    for et, ev in EVENTS.items():
        if abs(t - et) < dt / 2:
            if ev == "press" and state == "idle": state, stT = "run", 0
            elif ev == "press" and state == "run": state, stT, vy, jy, landT = "jump", 0, JV, 0, -1
            elif ev == "hit" and state == "run": state, stT = "hit", 0
    stT += dt
    tgt = 0 if state == "idle" else 0.25 if state == "hit" else 1
    wk += (tgt - wk) * min(1, dt * (3 if tgt > wk else 6))
    scroll += wk * heroH * STRIDE / (run["frames"] / run["fps"]) * dt
    k, fi = "run", 0
    if state == "idle": k = "idle"; fi = int(stT * 8) % 12
    elif state == "run": fi = int(stT * 12) % 10
    elif state == "hit":
        k = "hit"; fi = int(stT * 12)
        if fi >= 8: state, stT, k, fi = "run", 0, "run", 0
    elif state == "jump":
        k = "jump"
        if landT < 0:
            vy -= GRAV * dt; jy += vy * dt
            if jy <= 0 and vy < 0: jy, landT = 0, 0
            kk = max(0, min(1, (JV - vy) / (2 * JV)))
            fi = 2 if stT < 0.08 else 3 + min(4, int(kk * 5))
        else:
            landT += dt; fi = 8 + int(landT * 12)
            if fi > 9: state, stT, k, fi = "run", 0, "run", 0
    fr = Image.new("RGBA", (VW, VH))
    for (a0, a1, kk) in ((0, y0, 0.22), (y0, VH, 1.0)):
        off = (scroll * kk) % (2 * bw); i = -1
        while i * bw - off < VW:
            fr.paste((bdm if i % 2 else bdr).crop((0, a0, bw, a1)), (round(i * bw - off), a0)); i += 1
    hx = VW * 0.38; lift = jy * heroH
    shk = max(0.35, 1 - jy * 0.9); sw = round(heroH * 0.52 * shk); shh = max(4, round(sw * 0.16))
    yy, xx = np.mgrid[0:shh, 0:sw]; d = np.sqrt(((xx - sw/2)/(sw/2))**2 + ((yy - shh/2)/(shh/2))**2)
    sh_im = Image.fromarray(np.dstack([np.full((shh, sw), 20), np.full((shh, sw), 24), np.full((shh, sw), 30), np.clip(1 - d, 0, 1) * 0.38 * shk * 255]).astype(np.uint8), "RGBA")
    fr.alpha_composite(sh_im, (round(hx - sw/2), round(ground - shh/2)))
    m = A[k]; im = spr(k, fi)
    fr.alpha_composite(im, (round(hx - m["anchor_x"] * s), round(ground - m["baseline"] * s - lift)))
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close(); ff.wait(); print("ok")
