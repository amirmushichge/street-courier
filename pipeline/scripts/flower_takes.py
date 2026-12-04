"""Style frames for the flower takes: the same crops as the window takes (scripts/window_loops.py TAKES), cut from the painted houses.
The LTX take then gets this frame as first and last frame and the old static depth video, so the result loops and the house stays put.
Writes renders/win/style_<house>.png and renders/win/flowers_<house>.txt (prompt)."""
import json, os
from PIL import Image
CROPS = {"up": (4.4, -.35, 7.4), "flat": (.2, -.35, 7.6), "down": (.0, -.35, 7.2)}
WHAT = {"up": "the red and white geraniums in the window boxes and the potted flowers on the balcony",
        "flat": "the potted flowers on the balcony and the little plants on the window sills",
        "down": "the pink flowers in the window boxes"}
house = json.load(open("game/assets/block/block.json"))["houses"]; PX = 160
for n, (x0, z0, w) in CROPS.items():
    m = house[n]; src = Image.open(f"game/assets/block/{n}.png").convert("RGBA"); art = Image.new("RGBA", src.size, (200, 208, 218, 255)); art.alpha_composite(src); art = art.convert("RGB"); top = z0 + w * 9 / 16
    box = (round((x0 - m["x0"]) * PX), round((m["top"] - top) * PX), round((x0 + w - m["x0"]) * PX), round((m["top"] - z0) * PX))
    crop = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), (200, 208, 218)); crop.paste(art.crop((max(0, box[0]), max(0, box[1]), box[2], box[3])), (max(0, -box[0]), max(0, -box[1])))
    crop.save(f"renders/win/style_{n}.png")
    open(f"renders/win/flowers_{n}.txt", "w", encoding="utf8").write(
        f"A frontal view of an old town building on a breezy morning. {WHAT[n].capitalize()} sway gently in the breeze, their leaves flutter and a few petals drift down and float away. "
        "Behind the lit windows the curtains move softly in the breeze. The camera is completely locked off, frontal, no zoom, no pan, no change of light. "
        "The building, walls, window frames, doors, shutters, railings and shop windows stay exactly still and unchanged; only the flowers, leaves, petals and curtains move, gently, softly and clearly. "
        "Stylised 3D animated film look, crisp and clean, soft morning light.")
    print(n, crop.size)
