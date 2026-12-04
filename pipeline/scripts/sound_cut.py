"""Measure, trim and level the raw sounds. Writes game/assets/snd/*.wav (effects) and *.mp3 (ambience, music), snd.json, and a spectrogram sheet."""
import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image
SR = 44100; O = "game/assets/snd/"; os.makedirs(O, exist_ok=True); rep = {}
def load(p, ch=1): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, ch)
def env(x, ms=5): n = int(SR * ms / 1000); m = len(x) // n; return np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
db = lambda v: 20 * np.log10(max(v, 1e-6))
# loudness target (dBFS rms of the loudest 80 ms) ranks the mix the same way as the picture
LV = dict(bark=-21, step=-27, jump=-24, land=-25, throw=-20, catch=-13, pick=-19, miss=-21, hit=-17, bounce=-18, paint=-14, over=-18, yay_baker=-18, yay_granny=-18, yay_teen=-18, hmph=-25, wings=-24, moped=-31, bell=-31, car=-32, steam=-36)
def wav(p, x): subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", p], input=x.astype(np.float32).tobytes(), check=True)
def spec(x, w=180, h=90):
    n = 1024; hop = max(1, (len(x) - n) // w); f = np.array([np.abs(np.fft.rfft(x[i * hop:i * hop + n] * np.hanning(n))) if i * hop + n <= len(x) else np.zeros(n // 2 + 1) for i in range(w)]); f = 20 * np.log10(f + 1e-4)
    idx = np.geomspace(2, n // 2, h).astype(int); return Image.fromarray(np.clip((f[:, idx][:, ::-1].T + 60) * 2.6, 0, 255).astype(np.uint8))
sheet = []; used = {}
for p in sorted(glob.glob("renders/sound/raw/*.mp3")):
    k = os.path.basename(p)[:-4]; base = k.rsplit("_", 1)[0]
    if base in ("amb", "music"): continue
    x = load(p)[:, 0]; e = env(x); pk = e.max(); on = np.argmax(e > pk * .12); x = x[max(0, on * 220 - 180):]; e = env(x); pk = e.max()
    last = len(e) - np.argmax(e[::-1] > pk * .02); x = x[:min(len(x), (last + 4) * 220)]; e = env(x); t_pk = int(e.argmax()) * 5
    on_n = int(((e[1:] > pk * .35) & (e[:-1] <= pk * .35)).sum()); loud = max(np.sqrt((x[i:i + 3528] ** 2).mean()) for i in range(0, max(1, len(x) - 3528), 441)); g = 10 ** ((LV[base] - db(loud)) / 20); y = x * g; mx = np.abs(y).max()
    if mx > .89: y = np.tanh(y / mx * 1.1) / np.tanh(1.1) * .89
    f = min(len(y) // 4, int(.03 * SR)); y = y.copy(); y[-f:] *= np.linspace(1, 0, f); y[:88] *= np.linspace(0, 1, 88)
    if base == "steam":                                              # loopable: cross-fade the end into the start
        c = SR // 2; y[:c] = y[:c] * np.linspace(0, 1, c) + y[-c:] * np.linspace(1, 0, c); y = y[:-c]
    wav(O + k + ".wav", y); rep[k] = dict(ms=len(y) * 1000 // SR, peak_at=t_pk, onsets=on_n, raw=round(db(loud), 1), limited=bool(mx > .89)); used.setdefault(base, []).append(k); sheet.append((k, spec(y)))
for k, v in rep.items(): print(f"{k:12s}", v)
def bed(src, name, target):
    x = load(src, 2).astype(np.float32).copy(); m = x.mean(1); e = env(m, 50); act = np.where(e > e.max() * .03)[0]; x = x[act[0] * 2205:(act[-1] + 1) * 2205]; m = x.mean(1); e = env(m, 500); ed = 20 * np.log10(e)
    print(name, "sec %.1f" % (len(x) / SR), "level spread dB p5/50/95", np.percentile(ed, [5, 50, 95]).round(1), "quiet halves", (ed < np.median(ed) - 12).sum())
    onset = np.maximum(0, np.diff(env(m, 10))); ac = np.correlate(onset - onset.mean(), onset - onset.mean(), "full")[len(onset) - 1:]; lag = np.arange(30, 100); b = lag[ac[lag].argmax()]; print("  beat guess %.0f BPM, strength %.2f" % (6000 / b, ac[b] / ac[0]))
    return x, 6000 / b, target
for src, name in (("renders/sound/raw/amb_0.mp3", "el_amb0"), ("renders/sound/raw/amb_1.mp3", "el_amb1"), ("cloud-out/ltx_amb/ltx_amb.mp3", "ltx_amb"), ("cloud-out/ltx_music/ltx_music.mp3", "ltx_music"), ("renders/sound/raw/music_1.mp3", "music_1")):
    if os.path.exists(src): x, _, _ = bed(src, name, 0); sheet.append((name, spec(x.mean(1), 180)))
json.dump(used, open(O + "snd.json", "w")); W = 7 * 190; s = Image.new("L", (W, (len(sheet) // 7 + 1) * 110), 40)
from PIL import ImageDraw
d = ImageDraw.Draw(s)
for i, (k, im) in enumerate(sheet): s.paste(im, (i % 7 * 190, i // 7 * 110 + 14)); d.text((i % 7 * 190, i // 7 * 110), k, fill=255)
s.save("renders/sound/_spec.png")
# ---------- beds: loops cut before the 20.5 s dropout of the LTX tracks
def loopcut(src, dst, t0, t1, fade, target, beat=False, sr=32000):
    x = load(src, 2).copy(); a = int(t0 * SR); b = int(t1 * SR); f = int(fade * SR)
    if beat:                                                         # loop length that matches the music best
        m = x.mean(1); on = np.maximum(0, np.diff(env(m, 10))); best = (-1, 0); s0 = int(t0 * 100)
        for L in range(1000, int((t1 - t0 - fade) * 100)):
            w = 300; c = np.corrcoef(on[s0:s0 + w], on[s0 + L:s0 + L + w])[0, 1] if s0 + L + w < len(on) else -1
            if c > best[0]: best = (c, L)
        b = a + best[1] * 441 + f; print("music loop %.2f s, match %.2f" % (best[1] / 100, best[0]))
    y = x[a:b].copy(); k = np.linspace(0, 1, f)[:, None]; y[:f] = y[:f] * np.sqrt(k) + y[-f:] * np.sqrt(1 - k); y = y[:-f]
    e = np.sqrt((y.mean(1) ** 2).mean()); y *= 10 ** ((target - db(e)) / 20); mx = np.abs(y).max()
    if mx > .9: y *= .9 / mx
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-ar", str(sr), "-c:a", "pcm_s16le", O + dst], input=y.astype(np.float32).tobytes(), check=True); print(dst, "%.1f s" % (len(y) / SR), "rms %.1f" % (db(e) + target - db(e)), "seam jump %.4f" % np.abs(y[0] - y[-1]).max())
loopcut("cloud-out/ltx_amb/ltx_amb.mp3", "amb.wav", .5, 19.9, 2.0, -35)
loopcut("renders/sound/lyria/music_a.mp3", "music.wav", 1.0, 97.06, .06, -26, sr=24000)   # 2026-12-04 Lyria 3 Pro via Pika; its 48-bar section repeats at 96.0 s (onset match 0.95)
loopcut("cloud-out/city2_s5/city2_s5.mp3", "town.wav", .5, 19.5, 2.0, -38)                     # town life layer over the street bed
