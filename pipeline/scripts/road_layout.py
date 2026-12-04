"""Grey layout of the road in the game's oblique projection: 15 x 8.37 units, period 14 units in x, z = 0 at the top edge."""
from PIL import Image, ImageDraw
W, H = 2752, 1536; U = W / 15; KY, SH = .55, .45; SS = 2
im = Image.new("RGB", (W * SS, H * SS), (128, 130, 134)); d = ImageDraw.Draw(im)
def P(x, z): return ((x - SH * z) * U * SS, z * KY * U * SS)
def quad(x0, z0, x1, z1, c): d.polygon([P(x0, z0), P(x1, z0), P(x1, z1), P(x0, z1)], fill=c)
A, B, ZB = -2, 26, 16
quad(A, 0, B, .9, (168, 170, 174)); quad(A, 3.45, B, ZB, (160, 162, 166))
for i in range(-2, 27):
    if i % 2 == 0: quad(i, 0, i + .03, .9, (140, 142, 147))
    if i % 2 == 0: quad(i, 3.6, i + .03, ZB, (138, 140, 145))
for z in (5, 6.5, 8, 9.5, 11, 12.5, 14): quad(A, z, B, z + .03, (138, 140, 145))
quad(A, .9, B, 1.03, (196, 198, 201)); quad(A, 3.42, B, 3.58, (196, 198, 201))
for k in range(-1, 8): quad(k * 3.5, 2.27, k * 3.5 + 1.2, 2.35, (205, 206, 208))
for k in range(0, 2): quad(k * 14 + 6, 1.45, k * 14 + 6.5, 1.95, (110, 112, 116))          # one manhole cover per period
im.resize((W, H), Image.LANCZOS).save("renders/block_v1/road_in.png"); print("ok")
