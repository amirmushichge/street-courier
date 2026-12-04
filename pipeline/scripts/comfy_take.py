"""Run one LTX take on Comfy Cloud: style frame (first frame) + Blender depth video via Union Control IC-LoRA.

Flattened from Lightricks' LTX-2.5_ICLoRA_Union_Control_Distilled example (two stages: 960x544 -> 2x latent upscale 1920x1088).
Usage: python -I comfy_cloud_take.py --style <png> --depth <mp4> --prompt <txt> --tag <name> [--seed 42] [--model 2.5]
Key: user env var COMFY_CLOUD_API_KEY (read from HKCU\\Environment, never printed).
"""
import argparse, json, os, re, sys, time, uuid, urllib.request, urllib.error

BASE = "https://cloud.comfy.org"
ROOT = r"D:\40_AI\LTX\sprite-game"

def key():                                  # environment first; on Windows also the saved user variable
    if os.environ.get("COMFY_CLOUD_API_KEY"): return re.sub(r"[^\x21-\x7E]", "", os.environ["COMFY_CLOUD_API_KEY"])
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        v, _ = winreg.QueryValueEx(k, "COMFY_CLOUD_API_KEY")
    return re.sub(r"[^\x21-\x7E]", "", v)

KEY = key()

def req(method, path, data=None, headers=None, raw=False, timeout=120):
    h = {"X-API-Key": KEY}
    h.update(headers or {})
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            body = resp.read()
            return body if raw else json.loads(body or b"null")
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, path, e.read()[:800].decode("utf8", "replace"))
        raise

def upload(path):
    b = uuid.uuid4().hex
    name = os.path.basename(path)
    with open(path, "rb") as f:
        content = f.read()
    ctype = "video/mp4" if name.endswith(".mp4") else "image/png"
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{name}\"\r\nContent-Type: {ctype}\r\n\r\n").encode() + content + \
           (f"\r\n--{b}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput\r\n--{b}\r\nContent-Disposition: form-data; name=\"overwrite\"\r\n\r\ntrue\r\n--{b}--\r\n").encode()
    res = req("POST", "/api/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={b}"}, timeout=600)
    print("uploaded", name, "->", res)
    return res["name"] if not res.get("subfolder") else f"{res['subfolder']}/{res['name']}"

def workflow(style_name, depth_name, prompt, seed, frames=121, fps=24, end_name=None, end_strength=0.9, guide=1.0):
    S1 = "1.0, 0.99375, 0.9875, 0.98125, 0.975, 0.909375, 0.725, 0.421875, 0.0"
    S2 = "0.909375, 0.725, 0.421875, 0.0"
    n = lambda cls, **inp: {"class_type": cls, "inputs": inp}
    wf = {
        "1": n("VAELoader", vae_name="ltx-2.5-video-vae-bf16.safetensors"),
        "2": n("VAELoader", vae_name="ltx-2.5-audio-vae-bf16.safetensors"),
        "3": n("UNETLoader", unet_name="ltx-2.5-22b-distilled-transformer-bf16.safetensors", weight_dtype="default"),
        "4": n("LTXICLoRALoaderModelOnly", model=["3", 0], lora_name="ltx-2.3-22b-ic-lora-union-control-ref0.5.safetensors", strength_model=1.0),
        "5": n("LatentUpscaleModelLoader", model_name="ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors"),
        "6": n("CLIPLoader", clip_name="gemma4-12b-with-proj-ltx-2.5-bf16.safetensors", type="ltxv", device="default"),
        "7": n("CLIPTextEncode", text=prompt, clip=["6", 0]),
        "8": n("CLIPTextEncode", text="", clip=["6", 0]),
        "9": n("LTXVConditioning", positive=["7", 0], negative=["8", 0], frame_rate=float(fps)),
        "10": n("LoadImage", image=style_name),
        "11": n("ImageScale", image=["10", 0], upscale_method="lanczos", width=2048, height=1152, crop="center"),
        "12": n("LoadVideo", file=depth_name),
        "13": n("GetVideoComponents", video=["12", 0]),
        "14": n("ImageScale", image=["13", 0], upscale_method="bilinear", width=1024, height=576, crop="center"),
        "15": n("EmptyLTXVLatentVideo", width=1024, height=576, length=frames, batch_size=1),
        "16": n("LTXVImgToVideoInplace", vae=["1", 0], image=["11", 0], latent=["15", 0], strength=1.0, bypass=False),
        "17": n("LTXAddVideoICLoRAGuide", positive=["9", 0], negative=["9", 1], vae=["1", 0], latent=["16", 0], image=["14", 0],
                frame_idx=0, strength=guide, latent_downscale_factor=["4", 1], crop="disabled", use_tiled_encode=False, tile_size=256, tile_overlap=64),
        "18": n("LTXVEmptyLatentAudio", frames_number=frames, frame_rate=fps, batch_size=1, audio_vae=["2", 0]),
        "19": n("LTXVConcatAVLatent", video_latent=["17", 2], audio_latent=["18", 0]),
        "20": n("RandomNoise", noise_seed=seed),
        "21": n("CFGGuider", model=["4", 0], positive=["17", 0], negative=["17", 1], cfg=1.0),
        "22": n("KSamplerSelect", sampler_name="euler_ancestral"),
        "23": n("ManualSigmas", sigmas=S1),
        "24": n("SamplerCustomAdvanced", noise=["20", 0], guider=["21", 0], sampler=["22", 0], sigmas=["23", 0], latent_image=["19", 0]),
        "25": n("LTXVSeparateAVLatent", av_latent=["24", 0]),
        "26": n("LTXVCropGuides", positive=["17", 0], negative=["17", 1], latent=["25", 0]),
        "27": n("LTXVLatentUpsampler", samples=["26", 2], upscale_model=["5", 0], vae=["1", 0]),
        "28": n("LTXVImgToVideoInplace", vae=["1", 0], image=["11", 0], latent=["27", 0], strength=1.0, bypass=False),
        "29": n("LTXVConcatAVLatent", video_latent=["28", 0], audio_latent=["25", 1]),
        "30": n("RandomNoise", noise_seed=seed),
        "31": n("CFGGuider", model=["4", 0], positive=["26", 0], negative=["26", 1], cfg=1.0),
        "32": n("KSamplerSelect", sampler_name="euler_ancestral"),
        "33": n("ManualSigmas", sigmas=S2),
        "34": n("SamplerCustomAdvanced", noise=["30", 0], guider=["31", 0], sampler=["32", 0], sigmas=["33", 0], latent_image=["29", 0]),
        "35": n("LTXVSeparateAVLatent", av_latent=["34", 0]),
        "36": n("VAEDecodeTiled", samples=["35", 0], vae=["1", 0], tile_size=512, overlap=64, temporal_size=128, temporal_overlap=32),
        "37": n("VHS_VideoCombine", images=["36", 0], frame_rate=float(fps), loop_count=0, filename_prefix="sprite_take",
                format="video/h264-mp4", pix_fmt="yuv420p", crf=14, save_metadata=False, trim_to_audio=False, pingpong=False, save_output=True),
    }
    if end_name:   # second style frame pinned to the last frame (both stages), guides cropped before decode
        wf["40"] = n("LoadImage", image=end_name)
        wf["41"] = n("ImageScale", image=["40", 0], upscale_method="lanczos", width=2048, height=1152, crop="center")
        wf["42"] = n("LTXVAddGuide", positive=["17", 0], negative=["17", 1], vae=["1", 0], latent=["17", 2], image=["41", 0], frame_idx=-1, strength=end_strength)
        wf["19"]["inputs"]["video_latent"] = ["42", 2]
        wf["21"]["inputs"].update(positive=["42", 0], negative=["42", 1])
        wf["26"]["inputs"].update(positive=["42", 0], negative=["42", 1])
        wf["43"] = n("LTXVAddGuide", positive=["26", 0], negative=["26", 1], vae=["1", 0], latent=["28", 0], image=["41", 0], frame_idx=-1, strength=end_strength)
        wf["29"]["inputs"]["video_latent"] = ["43", 2]
        wf["31"]["inputs"].update(positive=["43", 0], negative=["43", 1])
        wf["44"] = n("LTXVCropGuides", positive=["43", 0], negative=["43", 1], latent=["35", 0])
        wf["36"]["inputs"]["samples"] = ["44", 2]
    return wf

def find_outputs(obj, acc):
    if isinstance(obj, dict):
        if "filename" in obj and obj.get("type") == "output" and str(obj.get("filename", "")).endswith((".mp4", ".webm", ".mov")):
            acc.append(obj)
        for v in obj.values():
            find_outputs(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            find_outputs(v, acc)
    return acc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", required=True); ap.add_argument("--depth", required=True)
    ap.add_argument("--prompt", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--end-style", default=None)
    ap.add_argument("--frames", type=int, default=121)
    ap.add_argument("--guide", type=float, default=1.0)
    a = ap.parse_args()
    out_dir = os.path.join(ROOT, "cloud-out", a.tag)
    os.makedirs(out_dir, exist_ok=True)
    prompt = open(a.prompt, encoding="utf8").read().strip()
    style_name = upload(a.style)
    depth_name = upload(a.depth)
    end_name = upload(a.end_style) if a.end_style else None
    wf = workflow(style_name, depth_name, prompt, a.seed, frames=a.frames, end_name=end_name, guide=a.guide)
    json.dump(wf, open(os.path.join(out_dir, "workflow_api.json"), "w", encoding="utf8"), indent=1)
    res = req("POST", "/api/prompt", json.dumps({"prompt": wf}).encode(), {"Content-Type": "application/json"})
    pid = res.get("prompt_id")
    print("submitted", pid, {k: v for k, v in res.items() if k != "prompt_id"})
    t0 = time.time()
    status = None
    while True:
        time.sleep(15)
        st = req("GET", f"/api/job/{pid}/status")
        status = st.get("status")
        print(f"{int(time.time()-t0)}s", status)
        if status in ("success", "completed", "error", "non_retryable_error", "lost", "cancelled", "failed"):
            break
    elapsed = int(time.time() - t0)
    hist = None
    for path in (f"/api/jobs/{pid}", f"/api/history_v2/{pid}"):
        try:
            hist = req("GET", path)
            if hist:
                break
        except Exception:
            pass
    json.dump({"prompt_id": pid, "status": status, "elapsed_s": elapsed, "seed": a.seed, "history": hist}, open(os.path.join(out_dir, "receipt.json"), "w", encoding="utf8"), indent=1)
    if status not in ("success", "completed"):
        print("FAILED", status, json.dumps(st)[:2000]); sys.exit(1)
    outs = find_outputs(hist, [])
    print("outputs", outs)
    for o in outs[:1]:
        q = f"/api/view?filename={urllib.parse.quote(o['filename'])}&subfolder={urllib.parse.quote(o.get('subfolder',''))}&type={o.get('type','output')}"
        r = urllib.request.Request(BASE + q, headers={"X-API-Key": KEY})
        opener = urllib.request.build_opener(NoRedirect())
        try:
            resp = opener.open(r, timeout=120); url = None; data = resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                url = e.headers["Location"]; data = urllib.request.urlopen(url, timeout=600).read()
            else:
                raise
        dst = os.path.join(out_dir, f"{a.tag}.mp4")
        open(dst, "wb").write(data)
        print("saved", dst, len(data), "bytes in", elapsed, "s")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kw):
        return None

import urllib.parse
if __name__ == "__main__":
    main()
