"""Grey clay layout of one street block, in game units (1 = hero height). Frontal orthographic camera.

blender -b -P block.py -- --what up|flat|down|kit|people --out <dir>
Writes <out>/<what>.png with transparent background. That RGBA is the grey version in the game; on flat green it is the
Nano Banana input. Frame: 14 x 7.8125 units at 2752x1536 (196.57 px per unit), world x from -1 to 13, z from -1.5 to 6.3125.
"""
import bpy, math, os, sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:]
arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
WHAT, OUT = arg("--what", "up"), arg("--out", "D:/40_AI/LTX/sprite-game/renders/block_v1")
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
L = 1.4

def mat(v, c=None):
    m = bpy.data.materials.new("m"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*(c or (v, v, v)), 1); b.inputs["Roughness"].default_value = 0.75
    return m
WALL, TRIM, DARK, MID, LIGHT = mat(.42), mat(.62), mat(.14), mat(.28), mat(.7)

def mesh(name, verts, faces, m, bevel=0.0, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.materials.append(m)
    o = bpy.data.objects.new(name, me); S.collection.objects.link(o)
    if bevel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bevel; b.segments = 3
    if smooth:
        for p in me.polygons: p.use_smooth = True
    return o
def box(x0, x1, z0, z1, y0=0.0, y1=0.3, m=WALL, bevel=0.015):     # y0 = front (towards the camera is negative y)
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    return mesh("box", v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m, bevel)
def cyl(a, b, r, m=MID, n=20, r1=None):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r1 is None else r1, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_mode = "QUATERNION"; o.rotation_quaternion = d.to_track_quat("Z", "Y"); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o
def ball(c, r, m=MID, s=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=r, location=c)
    o = bpy.context.object; o.scale = s; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o
def prism(pts, y0, y1, m, bevel=0.012):                           # polygon in xz, extruded in y
    n = len(pts)
    v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return mesh("prism", v, f, m, bevel)

# ---------------- facade parts ----------------
def window(x, z, w=0.56, h=0.64, shutters=False, flowers=False):
    box(x - w / 2 - .06, x + w / 2 + .06, z - .05, z + h + .07, -.05, .05, TRIM)
    for sx in (-1, 1):
        a = x + (0 if sx > 0 else -w / 2) + .02 * (sx > 0); box(min(a, a + w / 2 - .03), max(a, a + w / 2 - .03), z + .02, z + h - .02, -.056, 0, DARK, 0)
    box(x - w / 2 - .12, x + w / 2 + .12, z - .1, z - .04, -.13, .05, LIGHT)
    if shutters:
        for sx in (-1, 1): box(x + sx * (w / 2 + .2) - .11, x + sx * (w / 2 + .2) + .11, z - .02, z + h + .02, -.07, 0, MID)
    if flowers:
        box(x - w / 2, x + w / 2, z - .04, z + .08, -.22, -.06, MID)
        for i in range(5): ball((x - w / 2 + .07 + i * (w - .14) / 4, -.15, z + .13), .08, TRIM)
def door(x, w=0.56, h=1.08):
    box(x - w / 2 - .08, x + w / 2 + .08, 0, h + .1, -.06, .05, TRIM); box(x - w / 2, x + w / 2, .05, h, -.066, 0, MID)
    box(x - w / 2 + .08, x + w / 2 - .08, .62, h - .1, -.07, 0, DARK, 0); ball((x + w / 2 - .09, -.1, .5), .03, LIGHT)
def shop(x0, x1):
    box(x0, x1, .05, 1.16, -.06, .05, TRIM); n = max(2, round((x1 - x0) / .7)); st = (x1 - x0 - .1) / n
    for i in range(n): box(x0 + .05 + i * st + .03, x0 + .05 + (i + 1) * st - .03, .34, 1.0, -.066, 0, DARK, 0)
    box(x0 - .05, x1 + .05, 1.04, 1.2, -.12, 0, MID)
def lamp(x, z):
    cyl((x, 0, z), (x, -.25, z + .06), .018, DARK); cyl((x, -.25, z + .05), (x, -.25, z - .12), .05, LIGHT, r1=.075)
def pipe(x, z0, z1):
    cyl((x, -.06, z0), (x, -.06, z1), .035, MID)
    for z in (z0 + .3, (z0 + z1) / 2, z1 - .3): box(x - .06, x + .06, z - .02, z + .02, -.1, 0, MID, 0)
def body(a, b, h):
    box(a, b, 0, h - .1, 0, 2, WALL, .01); box(a - .04, b + .04, h - .12, h, -.1, 2, TRIM)        # flat walkable top
    box(a, b, 0, .16, -.04, 0.1, MID)
def balcony(a, b):
    box(a, b, L - .1, L, -.24, 0, TRIM)
    for x in [a + .35 + i * 1.4 for i in range(int((b - a - .4) / 1.4) + 1)]: prism([(x - .05, L - .1), (x + .05, L - .1), (x + .05, L - .34), (x - .05, L - .22)], -.18, 0, MID)
    cyl((a + .03, -.02, L + .4), (b - .03, -.02, L + .4), .02, DARK)
    n = int((b - a) / .35)
    for i in range(n + 1): x = a + .03 + i * (b - a - .06) / n; cyl((x, -.02, L), (x, -.02, L + .4), .01, DARK, 8)
def stairs(x0, z0, x1, z1, y0=-.3, y1=.1):
    n, up = 8, z1 > z0; lo = min(z0, z1); w = (x1 - x0) / n; pts = [(x0, lo)]
    for i in range(n):
        t = z0 + (z1 - z0) * ((i + .75) if up else (i + .25)) / n; pts += [(x0 + i * w, t), (x0 + (i + 1) * w, t)]
    pts.append((x1, lo)); prism(pts, y0, y1, TRIM, .006)
    for i in range(n):
        t = z0 + (z1 - z0) * ((i + .75) if up else (i + .25)) / n
        box(x0 + i * w - .02, x0 + (i + 1) * w + .02, t - .05, t, y0 - .04, y1, LIGHT, .008)
    hi = x1 if up else x0; s = -1 if up else 1                                                    # arched cellar door in the flank
    cx = hi + s * .45; box(cx - .2, cx + .2, lo, lo + .6, y0 - .03, y0, MID); cyl((cx, y0 - .024, lo + .6), (cx, y0 + .02, lo + .6), .2, MID, 32)
    cyl((x0, y1, z0 + .42), (x1, y1, z1 + .42), .02, DARK)
    for i in range(n + 1):
        k = i / n; cyl((x0 + (x1 - x0) * k, y1, z0 + (z1 - z0) * k), (x0 + (x1 - x0) * k, y1, z0 + (z1 - z0) * k + .42), .01, DARK, 8)

def up():
    body(3.2, 7.2, L); body(7.2, 12, 2 * L); stairs(1, 0, 3.2, L); stairs(5, L, 7.2, 2 * L); balcony(7.2, 12)
    door(3.9); shop(4.6, 6.6); window(7.9, .42); door(8.9); shop(9.6, 11.4); lamp(8.4, 1.0); lamp(4.25, 1.05)
    window(8.0, L + .42, shutters=True, flowers=True); window(9.5, L + .42, shutters=True); window(11, L + .42, shutters=True, flowers=True); pipe(11.8, 0, 2.6); pipe(7.05, 0, L - .15)
def flat():
    body(0, 10, 2 * L); balcony(0, 10)
    shop(.5, 2.7); door(3.3); window(4.3, .42, flowers=True); shop(5.2, 7.4); door(8.1); window(9.2, .42); lamp(3.8, 1.05); lamp(7.7, 1.05)
    for i, x in enumerate((.9, 2.55, 4.2, 5.85, 7.5, 9.1)): window(x, L + .42, shutters=i % 2 == 0, flowers=i in (1, 4))
    pipe(.12, 0, 2.6); pipe(9.85, 0, 2.6)
def down():
    body(0, 3.5, 2 * L); body(3.5, 7.6, L); stairs(3.5, 2 * L, 5.7, L); stairs(7.6, L, 9.8, 0); balcony(0, 3.5)
    window(.8, .42, shutters=True); door(1.8); window(2.8, .42, shutters=True); window(.9, L + .42, flowers=True); window(2.5, L + .42, flowers=True)
    shop(4.0, 6.0); door(6.7); lamp(6.25, 1.05); pipe(3.35, 0, 2.6)

# ---------------- kit: cars in the road's oblique projection, props from the side ----------------
KY, SH = .55, .45
def sheared(objs, ox, oz, sc):
    m = Matrix(((1, SH, 0, 0), (0, 1, 0, 0), (0, KY, 1, 0), (0, 0, 0, 1)))                       # y grows away: right and up
    bpy.context.view_layer.update()
    for o in objs:
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().copy(); me.transform(Matrix.Translation((ox, 0, oz)) @ Matrix.Scale(sc, 4) @ m @ o.matrix_world)
        n = bpy.data.objects.new("car", me); S.collection.objects.link(n)
    for o in objs: bpy.data.objects.remove(o)
def new(fn):
    old = set(S.objects); fn(); return [o for o in S.objects if o not in old]
def car(van=False, ln=2.0):
    d = .72
    if van:
        prism([(0, .1), (ln, .1), (ln, .42), (ln - .12, .5), (ln - .42, .86), (.04, .86), (0, .8)], 0, d, TRIM, .05)
        prism([(ln - .2, .5), (ln - .43, .8), (ln - .72, .8), (ln - .72, .5)], -.006, d, DARK, .01)
    else:
        prism([(0, .12), (ln, .12), (ln, .36), (ln - .06, .42), (ln * .74, .46), (.06, .46), (0, .4)], 0, d, TRIM, .05)
        prism([(.2, .44), (ln * .76, .44), (ln * .62, .72), (.42, .72)], .05, d - .05, LIGHT, .04)
        prism([(.36, .47), (ln * .44, .47), (ln * .44, .68), (.5, .68)], .03, .1, DARK, .01); prism([(ln * .47, .47), (ln * .7, .47), (ln * .6, .68), (ln * .47, .68)], .03, .1, DARK, .01)
    for k in (.21, .79):
        cyl((ln * k, -.03, .16), (ln * k, .14, .16), .16, DARK, 32); cyl((ln * k, -.045, .16), (ln * k, 0, .16), .08, LIGHT, 24)
    box(ln - .03, ln + .02, .26, .34, .08, .2, LIGHT); box(ln - .03, ln + .02, .26, .34, d - .2, d - .08, LIGHT); box(-.03, ln + .03, .12, .19, .02, d - .02, MID)
# second set: six characterful vehicles, all facing right, built at depth d with the road's shear
def wheels(ln, d, xs, rad=.16):
    for k in xs:
        for y0, y1 in ((-.03, .14),): cyl((k, y0, rad), (k, y1, rad), rad, DARK, 32); cyl((k, y0 - .015, rad), (k, 0, rad), rad * .5, LIGHT, 24)
def lamps(x, z, d):
    for y in (.12, d - .12): ball((x, y, z), .065, LIGHT)
def v_icecream(ln=2.2, d=.78):
    prism([(0, .14), (ln, .14), (ln, .5), (ln - .1, .58), (ln - .3, .9), (.05, .9), (0, .84)], 0, d, TRIM, .07); prism([(ln - .16, .56), (ln - .33, .84), (ln - .6, .84), (ln - .6, .56)], -.006, d, DARK, .01)
    box(.45, 1.25, .48, .8, -.012, 0, DARK, 0); prism([(.4, .82), (1.3, .82), (1.3, .74), (.4, .74)], -.24, 0, LIGHT, .01); box(.42, 1.28, .44, .48, -.1, 0, LIGHT)
    cyl((.85, d / 2, .88), (.85, d / 2, 1.12), .03, LIGHT, 24, .13); ball((.85, d / 2, 1.17), .14, LIGHT); ball((.88, d / 2, 1.3), .1, TRIM); ball((.9, d / 2, 1.4), .045, MID)
    wheels(ln, d, (.42, ln - .45)); lamps(ln - .02, .38, d); box(-.03, ln + .04, .14, .2, .02, d - .02, MID)
def v_micro(ln=1.55, d=.72):
    prism([(.04, .16), (ln - .04, .16), (ln, .34), (ln - .12, .5), (ln - .38, .56), (ln - .58, .84), (.36, .86), (.1, .62), (0, .4)], 0, d, TRIM, .12)
    prism([(ln - .46, .56), (ln - .64, .78), (.84, .78), (.84, .56)], -.006, d, DARK, .02); prism([(.76, .56), (.76, .78), (.44, .78), (.28, .56)], -.006, d, DARK, .02)
    for x in (.4, .9): cyl((x, .06, .9), (x, d - .06, .9), .015, DARK)
    box(.3, .72, .9, 1.06, .1, .5, MID, .04); box(.46, .96, 1.06, 1.18, .16, .56, LIGHT, .04); box(.76, 1.0, .9, 1.04, .12, .44, DARK, .03)
    wheels(ln, d, (.34, ln - .36), .17); lamps(ln - .06, .4, d); cyl((1.1, -.02, .6), (1.1, -.08, .62), .04, LIGHT)
def v_flower(ln=2.1, d=.74):
    prism([(0, .16), (ln, .16), (ln, .4), (ln - .08, .48), (ln - .34, .52), (1.3, .52), (1.3, .44), (0, .44)], 0, d, TRIM, .05); prism([(1.26, .5), (ln - .34, .5), (ln - .5, .84), (1.3, .86)], .02, d - .02, TRIM, .07); prism([(1.42, .54), (ln - .42, .54), (ln - .54, .78), (1.42, .78)], 0, .1, DARK, .02)
    box(.02, 1.22, .42, .56, 0, .04, MID); box(.02, 1.22, .42, .56, d - .04, d, MID); box(0, .05, .42, .56, 0, d, MID)
    import random; R = random.Random(3)
    for i in range(22): ball((.14 + R.random() * .98, .08 + R.random() * (d - .16), .56 + R.random() * .2), .08 + R.random() * .05, (TRIM, LIGHT, MID)[i % 3])
    wheels(ln, d, (.36, ln - .42)); lamps(ln - .02, .36, d); box(-.03, ln + .04, .14, .2, .02, d - .02, MID)
def v_bus(ln=2.6, d=.82):
    prism([(0, .14), (ln, .14), (ln + .02, .5), (ln - .1, .98), (.08, .98), (0, .9)], 0, d, TRIM, .09)
    for i in range(5): box(.18 + i * .42, .52 + i * .42, .56, .86, -.012, 0, DARK, 0)
    prism([(ln + .03, .54), (ln - .06, .88), (ln - .07, .88), (ln - .01, .54)], .08, d - .08, DARK, 0); box(0, ln, .44, .5, -.014, 0, LIGHT, 0)
    for x in (.2, 2.3): cyl((x, .1, 1.0), (x, d - .1, 1.0), .015, DARK)
    box(.4, .9, 1.0, 1.1, .15, .6, MID, .03); prism([(1.0, 1.0), (2.1, 1.0), (1.95, 1.06), (1.1, 1.06)], .25, .55, LIGHT, .03)
    wheels(ln, d, (.5, ln - .5)); lamps(ln + .02, .34, d)
def v_cabrio(ln=2.1, d=.74):
    prism([(0, .16), (ln, .16), (ln + .02, .32), (ln - .1, .44), (1.42, .5), (.5, .5), (.1, .46), (0, .34)], 0, d, TRIM, .08); box(.55, 1.36, .46, .52, .08, d - .08, DARK, .02)
    prism([(1.4, .5), (1.28, .78), (1.25, .78), (1.36, .5)], .06, d - .06, DARK, .005); box(.6, .7, .5, .74, .12, d - .12, MID, .05)
    ball((.95, .24, .72), .13, LIGHT); cyl((.95, .24, .46), (.95, .24, .62), .12, MID); ball((.98, .22, .8), .12, DARK, (1, 1, .6))
    ball((1.0, .54, .68), .12, TRIM); ball((1.1, .52, .64), .06, TRIM); cyl((.98, .54, .46), (.98, .54, .62), .1, TRIM); ball((.94, .5, .7), .05, DARK, (.6, .6, 1.4))
    cyl((.1, .37, .5), (.02, .37, .56), .14, MID, 32); wheels(ln, d, (.4, ln - .42), .17); lamps(ln - .02, .36, d)
def v_movers(ln=2.3, d=.78):
    prism([(0, .16), (ln, .16), (ln, .4), (ln - .06, .46), (1.58, .46), (1.58, .4), (0, .4)], 0, d, TRIM, .04); prism([(1.56, .42), (ln, .42), (ln - .02, .56), (ln - .2, .9), (1.6, .9)], 0, d, TRIM, .07); prism([(ln - .12, .54), (ln - .26, .84), (1.76, .84), (1.76, .54)], -.006, d, DARK, .01)
    box(.1, 1.0, .42, .58, .12, .62, MID, .06); box(.1, 1.0, .56, .86, .48, .64, MID, .06); box(.06, .2, .5, .72, .12, .62, MID, .05); box(.94, 1.08, .5, .72, .12, .62, MID, .05)
    cyl((1.28, .3, .4), (1.28, .3, 1.1), .02, DARK); cyl((1.28, .3, 1.0), (1.28, .3, 1.22), .18, LIGHT, 28, .1); ball((1.32, .6, .6), .14, LIGHT); ball((1.4, .56, .78), .1, TRIM); box(.3, .62, .58, .8, .14, .4, LIGHT, .03)
    wheels(ln, d, (.42, ln - .42)); lamps(ln - .01, .34, d); box(-.03, ln + .04, .14, .2, .02, d - .02, MID)
VEH = [("icecream", v_icecream, 2.2), ("micro", v_micro, 1.55), ("flower", v_flower, 2.1), ("bus", v_bus, 2.6), ("cabrio", v_cabrio, 2.1), ("movers", v_movers, 2.3)]
def cars():
    for i, (n, fn, ln) in enumerate(VEH): sheared(new(fn), -.6 + (i % 3) * 4.7, (3.2, -.6)[i // 3], 1.5)
KIT = {}
def place(name, objs, ox, oz, sc):
    for o in objs: o.matrix_world = Matrix.Translation((ox, 0, oz)) @ Matrix.Scale(sc, 4) @ o.matrix_world
def crate():
    for a, b, z0, z1 in ((0, .55, 0, .42),):
        box(a, b, z0, z1, 0, .4, TRIM)
        for z in (.03, .33): box(a - .015, b + .015, z, z + .06, -.02, .42, MID, .006)
        for x in (.02, .47): box(x, x + .06, 0, .42, -.015, 0, MID, .006)
def scooter():
    for x in (.11, .53): cyl((x, -.03, .1), (x, .03, .1), .1, DARK, 32)
    box(.12, .52, .12, .17, -.06, .06, TRIM); prism([(.3, .16), (.56, .16), (.58, .26), (.32, .26)], -.07, .07, TRIM, .03); box(.34, .58, .27, .31, -.06, .06, DARK)
    cyl((.11, 0, .1), (.17, 0, .42), .025, MID); prism([(.1, .14), (.17, .14), (.2, .36), (.14, .36)], -.06, .06, TRIM, .02); cyl((.17, -.1, .43), (.17, .1, .43), .018, DARK); ball((.12, 0, .38), .035, LIGHT)
def dog():                                                                                       # facing left
    cyl((.17, 0, .24), (.47, 0, .24), .1, TRIM); ball((.17, 0, .24), .105, TRIM); ball((.47, 0, .24), .1, TRIM); ball((.1, 0, .33), .095, TRIM); ball((.03, 0, .3), .05, TRIM, (1.3, 1, .8)); ball((-.02, 0, .31), .018, DARK)
    ball((.13, -.08, .35), .04, MID, (.8, .5, 1.4)); cyl((.55, 0, .28), (.62, 0, .4), .025, TRIM)
    for x, y in ((.16, -.05), (.21, .05), (.44, -.05), (.49, .05)): cyl((x, y, 0), (x, y, .2), .035, TRIM)
    cyl((.08, 0, .25), (.16, 0, .29), .1, MID)
def stall():
    box(0, .75, 0, .34, 0, .4, TRIM)
    for x in (.05, .7): cyl((x, .02, .3), (x, .02, .62), .018, MID)
    prism([(-.06, .56), (.81, .56), (.75, .68), (0, .68)], -.1, .4, LIGHT, .01)
    for i in range(7): ball((.08 + i * .1, .0, .38), .055, MID if i % 2 else TRIM)
def pot():
    cyl((.2, 0, 0), (.2, 0, .18), .1, TRIM, 32, .14); ball((.2, 0, .27), .13, MID); ball((.11, 0, .24), .08, MID); ball((.3, 0, .25), .08, MID)
def vent():
    box(0, .5, 0, .4, 0, .4, TRIM); box(-.02, .52, .39, .45, -.02, .42, MID)
    for i in range(5): box(.06, .44, .07 + i * .06, .1 + i * .06, -.015, 0, DARK, 0)
def awning():
    prism([(0, .95), (1.4, .95), (1.36, .8), (.04, .8)], -.3, .2, LIGHT, .01)
    for x in (.14, 1.26): cyl((x, 0, 0), (x, 0, .82), .025, MID)
    for i in range(7): box(.05 + i * .186, .05 + i * .186 + .18, .72, .81, -.3, -.28, TRIM if i % 2 else MID, .02)
def kit():
    for i, (v, ln) in enumerate(((False, 2.0), (True, 2.2), (False, 1.8))): sheared(new(lambda: car(v, ln)), -.4 + i * 4.5, 3.2, 1.55)
    x = -.5
    for fn, w in ((awning, 1.4), (stall, .75), (crate, .55), (scooter, .64), (dog, .6), (pot, .4), (vent, .5)):
        place(fn.__name__, new(fn), x + .2, -.7, 2.0); x += w * 2 + .48

# ---------------- people stand-ins: wait, reach, cheer, cross ----------------
def person(ox, pose, coat, skin, leg):
    def c(a, b, r, m, r1=None): cyl(a, b, r, m, 24, r1); ball(a, r, m); ball(b, r if r1 is None else r1, m)
    X = lambda x, y, z: (ox + x, y, z)
    for s in (-1, 1): c(X(s * .08, 0, .06), X(s * .08, 0, .4), .065, leg); ball(X(s * .09, -.05, .05), .07, leg, (1, 1.5, .7))
    c(X(0, 0, .42), X(0, 0, .68), .17, coat, .14); ball(X(0, 0, .95), .155, skin); ball(X(0, .03, 1.0), .15, leg, (1, 1, .85)); ball(X(-.03, -.155, .93), .025, skin)
    A = {"wait": ((.2, .42), (.22, .34)), "reach": ((.28, .82), (.34, 1.0)), "cheer": ((.27, .95), (.2, 1.2)), "cross": ((.22, .5), (.3, .36))}[pose]
    for s in (-1, 1):
        e, h = A
        if pose == "cross" and s > 0: e, h = (.28, .72), (.22, .98)
        if pose == "reach" and s > 0: e, h = (.14, .78), (-.02, .98)
        c(X(s * .15, 0, .7), X(s * e[0], -.04, e[1]), .05, coat); c(X(s * e[0], -.04, e[1]), X(s * h[0], -.06, h[1]), .045, coat); ball(X(s * h[0], -.07, h[1]), .06, skin)
def people():
    g = mat(.36); poses = ["wait", "reach", "cross"]
    for i, p in enumerate(poses): person(i * 1.4, p, g, mat(.45), mat(.26))
    P = [((.75, .36, .04), (.78, .45, .28), (.04, .06, .12)), ((.04, .26, .3), (.2, .08, .035), (.05, .05, .06)), ((.6, .06, .04), (.85, .52, .36), (.09, .04, .02)), ((.12, .13, .42), (.1, .035, .015), (.3, .28, .25)), ((.06, .3, .08), (.5, .25, .12), (.12, .1, .09))]
    for i, (a, b, c) in enumerate(P): person((i + 3) * 1.4, "cheer", mat(0, a), mat(0, b), mat(0, c))

{"up": up, "flat": flat, "down": down, "kit": kit, "cars": cars, "people": people}[WHAT]()

# ---------------- camera, light, render ----------------
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 14; cam.location = (6, -40, 2.40625); cam.rotation_euler = (math.pi / 2, 0, 0); cam.data.clip_end = 200
def sun(e, rot, ang):
    l = bpy.data.lights.new("s", "SUN"); l.energy = e; l.angle = ang; o = bpy.data.objects.new("s", l); o.rotation_euler = rot; S.collection.objects.link(o)
sun(2.4, (math.radians(48), math.radians(-22), math.radians(-35)), .25)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.85, .9, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
S.render.engine = "CYCLES"; S.cycles.samples = 64; S.cycles.use_denoising = True
S.render.film_transparent = True; S.view_settings.view_transform = "Standard"
S.render.resolution_x, S.render.resolution_y = 2752, 1536
S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"
if arg("--depth"):                                            # one depth frame of a 16:9 crop: --crop x0,z0,width
    x0, z0, wd = (float(v) for v in arg("--crop").split(",")); ht = wd * 9 / 16
    cam.data.ortho_scale = wd; cam.location = (x0 + wd / 2, -40, z0 + ht / 2)
    m = bpy.data.materials.new("depth"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    c, r, e, o = (nt.nodes.new(x) for x in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    for k, v in (("From Min", 39.6), ("From Max", 40.5), ("To Min", 1.0), ("To Max", .25)): r.inputs[k].default_value = v
    nt.links.new(c.outputs["View Z Depth"], r.inputs["Value"]); nt.links.new(r.outputs["Result"], e.inputs["Color"]); nt.links.new(e.outputs[0], o.inputs["Surface"])
    S.view_layers[0].material_override = m; w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1)
    S.render.film_transparent = False; S.render.resolution_x, S.render.resolution_y = 1024, 576; S.cycles.samples = 4; S.render.image_settings.color_mode = "RGB"
    S.render.filepath = arg("--depth"); bpy.ops.render.render(write_still=True)
else:
    S.render.filepath = os.path.join(OUT, WHAT + ".png"); bpy.ops.render.render(write_still=True)
print("DONE", WHAT)
