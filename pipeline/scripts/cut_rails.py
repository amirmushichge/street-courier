"""Cut the stair railings out of the house pictures, so the game can draw them over the hero (the courier runs behind them).
Rail = every opaque pixel in a stair's columns that sits above the stone of the steps. Writes assets/toned/<house>[_grey]_rail.png."""
import sys
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8')
PX, X0 = 160, -0.25
STAIRS = {'up': [(1, 3.2), (5, 7.2)], 'down': [(3.5, 5.7), (7.6, 9.8)]}
ROOT = 'game/assets/toned/'
for house, spans in STAIRS.items():
    ref = np.array(Image.open(f'{ROOT}{house}.png').convert('RGBA')).astype(np.float32)
    stone = (ref[..., 3] > 200) & (ref[..., :3].mean(-1) > 120)     # found on the painted picture, where the rails are dark;
    for kind in ('', '_grey'):                                        # the grey picture has light rails and uses the same cut
        im = np.array(Image.open(f'{ROOT}{house}{kind}.png').convert('RGBA')).astype(np.float32)
        out = np.zeros_like(im)
        for s0, s1 in spans:
            c0, c1 = int((s0 - X0) * PX) - 12, int((s1 - X0) * PX) + 12
            for c in range(max(0, c0), min(im.shape[1], c1)):
                col = stone[:, c]; run = np.convolve(col, np.ones(6), 'valid') >= 6
                top = int(np.argmax(run)) if run.any() else im.shape[0]
                top = max(0, top - 1)
                out[:top, c] = im[:top, c]
        out[..., 3] *= (out[..., 3] > 8)
        Image.fromarray(out.astype(np.uint8)).save(f'{ROOT}{house}{kind}_rail.png')
        print(house + kind, int((out[..., 3] > 0).sum()), 'rail px')
