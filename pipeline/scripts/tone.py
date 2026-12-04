"""Visual hierarchy, done once offline so every browser shows the same: the play lane keeps full colour and sharpness,
everything else is pushed back. Reads game/assets, writes game/assets/toned (originals stay untouched).
  houses  a little hazed (the rewarded house shows its full colour for a moment in the game)
  front   cars muted, riders and walkers dark and soft, road darker below the kerb
  back    mid row and sky traffic hazed"""
import glob, os
import numpy as np
from PIL import Image, ImageFilter
A, O = "game/assets/", "game/assets/toned/"; os.makedirs(O + "win", exist_ok=True)
HAZE = np.array([206, 214, 224], np.float32)
SH_D, SH_L = np.array([62, 66, 112], np.float32), np.array([212, 220, 242], np.float32)   # morning shade: violet shadows, pale sky-blue lights
def tone(src, dst, sat=1, bright=1, con=1, haze=0, blur=0, keep_top=0, warm=0, shade=0):
    im = Image.open(src); rgba = im.mode == "RGBA"; a = np.asarray(im.convert("RGBA")).astype(np.float32)
    if blur:                                                  # premultiplied, so soft edges stay clean
        p = a.copy(); p[..., :3] *= p[..., 3:] / 255; p = np.dstack([np.asarray(Image.fromarray(p[..., i].astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))) for i in range(4)]).astype(np.float32)
        p[..., :3] = p[..., :3] / np.maximum(p[..., 3:], 1) * 255; a = p
    c = a[..., :3]; l = (c * [.3, .59, .11]).sum(-1, keepdims=True); n = l + (c - l) * sat; n = (n - 128) * con + 128; n = n * bright; n = n * (1 - haze) + HAZE * haze; n = n * [1 + .06 * warm, 1 + .01 * warm, 1 - .07 * warm]
    if shade: k = np.clip((n * [.3, .59, .11]).sum(-1, keepdims=True) / 255, 0, 1); n = n * (1 - shade) + (SH_D + (SH_L - SH_D) * k) * shade
    if keep_top: n[:keep_top] = (l + (c - l) * .8)[:keep_top] * 1.02
    a[..., :3] = np.clip(n, 0, 255); out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    if rgba: out.save(dst, optimize=True)
    else: out.convert("RGB").save(dst, quality=88)
HOUSE = dict(sat=.98, con=.98, haze=.03, warm=.5)      # morning sun: a touch warmer, almost no haze
for n in ("up", "flat", "down"): tone(A + f"block/{n}.png", O + f"{n}.png", **HOUSE); tone(A + f"block/{n}_grey.png", O + f"{n}_grey.png", con=.88, shade=.7)
for f in glob.glob(A + "win/*.jpg"): tone(f, O + "win/" + os.path.basename(f), **HOUSE)
tone(A + "block/road.jpg", O + "road.jpg", sat=.8, bright=.86, con=.84, keep_top=round(.495 * 160), warm=.7)
tone(A + "block/mid.png", O + "mid.png", sat=.95, con=.92, haze=.12, blur=1.0, warm=1)
for n in ("icecream", "micro", "flower", "bus", "cabrio", "movers"): tone(A + f"life/{n}.png", O + f"{n}.png", sat=.92, bright=.96, con=.95, warm=.4)      # their stories (flowers, sofa, surfboard) must read
for n in ("rider_bike", "rider_scooter", "rider_skate"): tone(A + f"life/{n}.png", O + f"{n}.png", sat=.5, bright=.62, con=.8, blur=1.3)
for n in ("lady", "gent", "kid"):
    for g in ("", "_grey"): tone(A + f"walk_{n}{g}.png", O + f"walk_{n}{g}.png", sat=.55, bright=.66, con=.8, blur=1, shade=.6 if g else 0)
for n in ("baker", "granny", "teen"):
    tone(A + f"res_{n}_grey.png", O + f"res_{n}_quiet.png", con=.62, bright=.9, haze=.12, shade=.6)      # customers who are not next
    tone(A + f"res_{n}_grey.png", O + f"res_{n}_grey.png", shade=.65)                                    # still in the shade, waiting for the sun
for n in ("plane", "balloon"): tone(A + f"life/{n}.png", O + f"{n}.png", sat=.5, con=.6, haze=.5, blur=.8)
for n in ("news1", "news2", "news3"): tone(A + f"life/{n}.png", O + f"{n}.png", bright=.75, con=.7)
print("toned", len(glob.glob(O + "**/*.*", recursive=True)))
