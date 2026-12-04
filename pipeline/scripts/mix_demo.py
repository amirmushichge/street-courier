"""Mix a captured run the way game/snd.js plays it. python mix_demo.py <log.json> <seconds> <out.wav> [music]"""
import json, subprocess, sys, numpy as np
SR = 44100; A = "game/assets/snd/"; L = json.load(open(sys.argv[1])); sec = float(sys.argv[2]); N = int(sec * SR); fx = np.zeros((N, 2)); bed = np.zeros((N, 2)); mus = np.zeros((N, 2)); gain = np.ones(N); c0 = L["c0"]
load = lambda f, ch: np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", A + f, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, ch)
def put(t, x, vol, pan):
    i = int((t - c0) * SR)
    if i < 0 or i >= N: return
    x = x[:N - i]; a = (pan + 1) * np.pi / 4; fx[i:i + len(x), 0] += x * vol * np.cos(a); fx[i:i + len(x), 1] += x * vol * np.sin(a)
last_land = -9; cnt = 0
for e in sorted(L["log"], key=lambda e: e["t"]):
    if "duck" in e:
        i = int((e["t"] - c0) * SR); t = np.arange(N - i) / SR; d = 1 + (e["duck"] - 1) * np.where(t < e["sec"], 1 - np.exp(-t / .08), np.exp(-(t - e["sec"]) / .5)); gain[i:] = np.minimum(gain[i:], d)
    elif "f" in e:
        t = np.arange(int(.6 * SR)) / SR; y = sum(a * np.minimum(1, t / .004) * np.exp(-t * 9 / d) * np.sin(2 * np.pi * e["f"] * m * t) for m, a, d in ((1, 1, .5), (3.93, .22, .12), (2, .18, .3))); put(e["t"], y, e["vol"], 0)
    else:
        if e["k"].startswith("land"): last_land = e["t"]
        if e["k"].startswith("step") and e["t"] - last_land < .16: continue
        x = load(e["k"] + ".wav", 1)[:, 0]; r = e.get("rate", 1); x = np.interp(np.arange(0, len(x) - 1, r), np.arange(len(x)), x); put(e["t"], x, e["vol"], e.get("pan", 0)); cnt += 1
for f, b, v in (("amb.wav", bed, .85), ("town.wav", bed, .9), ("music.wav", mus, .5)):
    x = load(f, 2); b[:] = np.tile(x, (N // len(x) + 1, 1))[:N] * v
m = fx + bed * gain[:, None] + (mus * gain[:, None] if "music" in sys.argv else 0); rms = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
print(cnt, "sounds; peak %.2f" % np.abs(m).max(), "rms fx %.1f bed %.1f music %.1f mix %.1f" % (rms(fx), rms(bed), rms(mus), rms(m)))
k = 1 if np.abs(m).max() <= .9 else .9 / np.abs(m).max(); g = k * 10 ** (4 / 20); m = np.tanh(m * g * .95) / .95
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", sys.argv[3]], input=np.clip(m, -.98, .98).astype(np.float32).tobytes(), check=True)
