"""Audio-only generation with LTX-2.5 on Comfy Cloud. python -I ltx_audio.py --prompt <txt> --tag <name> [--sec 20] [--seed 42]"""
import argparse, importlib.util, json, os, sys, time, urllib.parse, urllib.request, urllib.error
sp = importlib.util.spec_from_file_location("ct", r"D:/40_AI/LTX/sprite-game/scripts/comfy_take.py"); ct = importlib.util.module_from_spec(sp); sp.loader.exec_module(ct)
ap = argparse.ArgumentParser(); ap.add_argument("--prompt", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--sec", type=float, default=20); ap.add_argument("--seed", type=int, default=42); a = ap.parse_args()
n = lambda c, **i: {"class_type": c, "inputs": i}; fr = int(a.sec * 24 / 8) * 8 + 1
wf = {"2": n("VAELoader", vae_name="ltx-2.5-audio-vae-bf16.safetensors"), "3": n("UNETLoader", unet_name="ltx-2.5-22b-distilled-transformer-bf16.safetensors", weight_dtype="default"), "4": n("LTXVAudioOnlyModel", model=["3", 0]),
  "6": n("CLIPLoader", clip_name="gemma4-12b-with-proj-ltx-2.5-bf16.safetensors", type="ltxv", device="default"), "7": n("CLIPTextEncode", text=open(a.prompt, encoding="utf8").read().strip(), clip=["6", 0]), "8": n("CLIPTextEncode", text="", clip=["6", 0]),
  "9": n("LTXVConditioning", positive=["7", 0], negative=["8", 0], frame_rate=24.0), "18": n("LTXVEmptyLatentAudio", frames_number=fr, frame_rate=24, batch_size=1, audio_vae=["2", 0]), "17": n("LTXVAudioOnlyEmptyVideoLatent"),
  "19": n("LTXVConcatAVLatent", video_latent=["17", 0], audio_latent=["18", 0]), "20": n("RandomNoise", noise_seed=a.seed), "21": n("CFGGuider", model=["4", 0], positive=["9", 0], negative=["9", 1], cfg=1.0), "22": n("KSamplerSelect", sampler_name="euler_ancestral"),
  "23": n("ManualSigmas", sigmas="1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"), "24": n("SamplerCustomAdvanced", noise=["20", 0], guider=["21", 0], sampler=["22", 0], sigmas=["23", 0], latent_image=["19", 0]),
  "25": n("LTXVSeparateAVLatent", av_latent=["24", 0]), "26": n("LTXVAudioVAEDecode", samples=["25", 1], audio_vae=["2", 0]), "27": n("SaveAudioMP3", audio=["26", 0], filename_prefix="game_audio", quality="320k")}
out = os.path.join(ct.ROOT, "cloud-out", a.tag); os.makedirs(out, exist_ok=True); json.dump(wf, open(out + "/workflow_api.json", "w"), indent=1)
r = ct.req("POST", "/api/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"}); pid = r.get("prompt_id"); print("submitted", pid, r.get("node_errors")); t0 = time.time()
while True:
    time.sleep(8); st = ct.req("GET", f"/api/job/{pid}/status")
    if st.get("status") in ("success", "completed", "error", "non_retryable_error", "lost", "cancelled", "failed"): break
h = None
for p in (f"/api/jobs/{pid}", f"/api/history_v2/{pid}"):
    try:
        h = ct.req("GET", p)
        if h: break
    except Exception: pass
json.dump({"prompt_id": pid, "status": st.get("status"), "elapsed_s": int(time.time() - t0), "seed": a.seed, "history": h}, open(out + "/receipt.json", "w"), indent=1)
if st["status"] not in ("success", "completed"): print("FAILED", json.dumps(st)[:600], json.dumps(h)[:1500]); sys.exit(1)
acc = []
def find(o):
    if isinstance(o, dict):
        if str(o.get("filename", "")).endswith((".mp3", ".flac", ".wav", ".opus")): acc.append(o)
        [find(v) for v in o.values()]
    elif isinstance(o, list): [find(v) for v in o]
find(h); o = acc[0]; q = f"/api/view?filename={urllib.parse.quote(o['filename'])}&subfolder={urllib.parse.quote(o.get('subfolder',''))}&type={o.get('type','output')}"
try: d = urllib.request.build_opener(ct.NoRedirect()).open(urllib.request.Request(ct.BASE + q, headers={"X-API-Key": ct.KEY}), timeout=120).read()
except urllib.error.HTTPError as e:
    if e.code not in (301, 302, 303, 307, 308): raise
    d = urllib.request.urlopen(e.headers["Location"], timeout=300).read()
open(f"{out}/{a.tag}.mp3", "wb").write(d); print("saved", len(d), int(time.time() - t0), "s")
