"""Sound effects and music through Sunra. python sunra_audio.py sfx|music  -> renders/sound/raw/*.mp3
Key: env SUNRA_KEY, passed in by the caller from the DPAPI file. Never printed."""
import concurrent.futures as cf, json, os, sys, time, urllib.request
K = os.environ["SUNRA_KEY"].strip(); API = "https://api.sunra.ai/v1"; OUT = "renders/sound/raw"; os.makedirs(OUT, exist_ok=True)
def call(m, u, b=None):
    r = urllib.request.Request(u, data=json.dumps(b).encode() if b is not None else None, method=m, headers={"Authorization": "Key " + K, "Content-Type": "application/json", "User-Agent": "game-tools/1.0"})
    try: return json.loads(urllib.request.urlopen(r, timeout=90).read())
    except urllib.error.HTTPError as e: raise RuntimeError(f"{e.code} {e.read()[:300]}")
def run(name, model, body):
    dst = f"{OUT}/{name}.mp3"
    if os.path.exists(dst): return name, "kept", 0
    q = call("POST", f"{API}/queue/{model}", body)["request_id"]
    for _ in range(120):
        time.sleep(2); s = call("GET", f"{API}/queue/requests/{q}/status")
        if s["status"] not in ("IN_QUEUE", "IN_PROGRESS"): break
    if not s.get("success", True): return name, "FAILED " + str(s.get("error")), 0
    r = call("GET", f"{API}/queue/requests/{q}"); u = (r.get("audio") or r["output"]["audio"])["url"]
    open(dst, "wb").write(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "game-tools/1.0"}), timeout=120).read())
    for _ in range(4):
        if s.get("billing"): break
        time.sleep(2); s = call("GET", f"{API}/queue/requests/{q}/status")
    return name, "ok", float((s.get("billing") or {}).get("amount") or 0)
DRY = " Close, dry, clean studio recording, no music, no background noise, no reverb."
SFX = {  # name: (seconds, takes, text)
 "step": (.5, 4, "One single light footstep of a soft rubber rain boot on a stone pavement, very short." + DRY),
 "jump": (.6, 2, "A light quick jump of a child in a raincoat: short cloth rustle and soft air whoosh, no voice." + DRY),
 "land": (.5, 2, "Two soft rubber boots landing lightly on stone, one short thump." + DRY),
 "throw": (.6, 2, "A quick soft overhand throw whoosh of a small cardboard box through the air." + DRY),
 "catch": (.6, 3, "A small cardboard parcel caught firmly in two hands, a satisfying short papery thump." + DRY),
 "pick": (.5, 2, "A bright tiny pop and light cardboard tap, a playful collect sound." + DRY),
 "miss": (.7, 2, "A small empty cardboard box falls on stone pavement and tumbles once." + DRY),
 "hit": (.7, 2, "A soft comedic body bump into a wooden crate, dull wooden knock and cloth, no voice." + DRY),
 "bounce": (.7, 2, "A springy canvas awning bounce, taut fabric trampoline boing, playful, short." + DRY),
 "paint": (2.4, 3, "A warm magical sweep: soft shimmering wind moves from left to right, tiny glass chimes blossom into a gentle bright glow. No drums, no voice."),
 "over": (1.6, 2, "A gentle sad wooden marimba phrase of three descending notes, soft, short ending."),
 "yay_baker": (.9, 2, "A jolly middle-aged man laughs a short warm happy 'ha ha', no words." + DRY),
 "yay_granny": (.9, 2, "A sweet old woman gives a short delighted 'ooh!', no words." + DRY),
 "yay_teen": (.9, 2, "A teenage boy gives a short cheerful 'woo!', no words." + DRY),
 "hmph": (.8, 2, "A grumpy short 'hmph' of an annoyed man, comic, no words." + DRY),
 "bark": (.9, 2, "A small happy terrier gives two short playful high barks, 'arf arf', friendly, not aggressive." + DRY),
 "wings": (1.3, 2, "A few city pigeons take off suddenly, flapping wings moving away." + DRY),
 "moped": (3, 1, "A small vintage motor scooter passes by slowly from left to right, soft putter, distant." + DRY),
 "bell": (.8, 1, "One gentle bicycle bell ring, distant." + DRY),
 "car": (3.5, 1, "One small old car passes by slowly on a wet street, soft engine and tyres, distant, moving from right to left." + DRY),
 "steam": (4, 1, "Continuous soft steam hiss from a street manhole, steady, quiet." + DRY),
 "amb": (22, 2, "Quiet morning ambience of an old European port city street after rain: soft distant city hum, a few far gulls, faint footsteps and distant cafe murmur, no cars close, no music, seamless loop."),
}
jobs = []
if "sfx" in sys.argv:
    for n, (d, k, t) in SFX.items():
        for i in range(k): jobs.append((f"{n}_{i}", "elevenlabs/sound-effects/text-to-sound-effects", {"text": t, "duration": d, "prompt_influence": .55, "output_format": "mp3_44100_192"}))
if "music" in sys.argv:
    jobs.append(("music_0", "elevenlabs/music-v2.5/text-to-music", {"force_instrumental": True, "music_length_ms": 59400, "output_format": "mp3_48000_192",
        "prompt": "Light, warm, playful instrumental loop for a casual game about a small courier running through an old European port town in the morning. Pizzicato strings, soft marimba, upright bass, brushed drums, a little accordion far away. 110 BPM, C major, steady running groove from the very first second, no intro, no build-up, no big ending, no vocals. Leaves space for sound effects: gentle dynamics, no sharp high lead melody."}))
tot = 0
with cf.ThreadPoolExecutor(5) as ex:
    for n, st, c in ex.map(lambda j: run(*j), jobs):
        tot += c
        if st != "ok" and st != "kept": print(n, st)
print(len(jobs), "jobs, charged $%.3f" % tot)
