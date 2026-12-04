"""Street residents: clay people who wait, catch a parcel and cheer, or shake a fist. Same camera as the courier mannequin.

blender -b -P resident.py -- --who baker|granny|teen --what style|preview|depth|clay --out <dir>
Timeline (24 fps): 1-24 wait loop (pose of frame 1 = style frame), 25-40 reach and catch, 41-64 cheer, 65-88 cheer, 89-112 cheer.
'clay' also writes the fist clip as frames 201-224. hands.json holds the middle of the hands per frame (the game draws the
parcel there). Clay frames are the grey, 'not rendered yet' version in the game; LTX paints the same frames.
"""
import bpy, json, math, os, sys
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]
arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
WHO, WHAT = arg("--who", "baker"), arg("--what", "style")
OUT = arg("--out", f"D:/40_AI/LTX/sprite-game/renders/res_{WHO}"); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene

# height of head centre etc. differ per person so every silhouette reads
P = dict(
    baker=dict(hip=.60, chest=1.02, head=1.30, r_body=(.27, .21), shw=.22, leg=.10, hr=.17, yaw=0, belly=.10, skirt=False),
    granny=dict(hip=.52, chest=.88, head=1.14, r_body=(.25, .17), shw=.18, leg=.08, hr=.165, yaw=0, belly=0, skirt=True),
    teen=dict(hip=.66, chest=1.05, head=1.33, r_body=(.17, .155), shw=.18, leg=.085, hr=.16, yaw=0, belly=0, skirt=False),
)[WHO]
H = P

def mat(v):
    m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (v, v, v, 1); b.inputs["Roughness"].default_value = .75; m.diffuse_color = (v, v, v, 1); return m
BODY, SKIN, DARK, LIGHT = mat(.38), mat(.52), mat(.22), mat(.68)

class Cap:
    """Tapered capsule re-posed every frame from point a to point b (length may change a little)."""
    def __init__(self, r0, r1, m, sy=1.0):
        self.objs = []
        for r in (r0, r1):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=r); o = bpy.context.object; o.data.materials.append(m)
            for p in o.data.polygons: p.use_smooth = True
            self.objs.append(o)
        bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=r0, radius2=r1, depth=1.0, end_fill_type="NOTHING"); o = bpy.context.object; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
        o.rotation_mode = "QUATERNION"; self.c = o; self.sy = sy
    def set(self, a, b):
        a, b = Vector(a), Vector(b); d = b - a; L = max(d.length, 1e-4)
        self.objs[0].location, self.objs[1].location = a, b
        self.c.location = (a + b) / 2; self.c.rotation_quaternion = d.to_track_quat("Z", "Y"); self.c.scale = (1, 1, L)
class Ball:
    def __init__(self, r, m, s=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=22, radius=r); self.o = bpy.context.object; self.o.data.materials.append(m); self.o.scale = s
        for p in self.o.data.polygons: p.use_smooth = True
    def set(self, p): self.o.location = p

# person's own axes: x = to their left (screen right), y = away from camera, faces the camera; then turned towards the courier (screen left)
YAW = Matrix.Rotation(math.radians(-32), 4, "Z")
W = lambda p: YAW @ Vector(p)
parts = {}
parts["torso"] = Cap(H["r_body"][0], H["r_body"][1], BODY)
if H["skirt"]: parts["skirt"] = Cap(.30, .22, DARK)
if H["belly"]: parts["belly"] = Ball(.26, LIGHT, (1, .9, 1.05))
parts["head"] = Ball(H["hr"], SKIN, (1, 1, 1.06)); parts["nose"] = Ball(.035, SKIN)
for s in "LR":
    parts["ua" + s] = Cap(.075, .066, BODY); parts["fa" + s] = Cap(.066, .056, BODY); parts["hd" + s] = Ball(.07, SKIN)
    parts["th" + s] = Cap(H["leg"] + .012, H["leg"], DARK); parts["sh" + s] = Cap(H["leg"], H["leg"] - .015, DARK); parts["ft" + s] = Cap(.075, .07, LIGHT)
if WHO == "baker":
    parts["band"] = Cap(.155, .155, LIGHT); parts["hat"] = Ball(.2, LIGHT, (1, 1, .72)); parts["mous1"] = Cap(.028, .012, DARK); parts["mous2"] = Cap(.028, .012, DARK)
if WHO == "granny":
    parts["hair"] = Ball(.18, LIGHT, (1, 1, .98)); parts["bun"] = Ball(.09, LIGHT); parts["shawl"] = Cap(.19, .12, LIGHT)
    parts["gl1"] = Ball(.042, DARK, (1, .4, 1)); parts["gl2"] = Ball(.042, DARK, (1, .4, 1))
if WHO == "teen":
    parts["cap"] = Ball(.172, DARK, (1, 1, .8)); parts["brim"] = Cap(.07, .06, DARK); parts["hoodie"] = Cap(.12, .12, LIGHT)
    parts["ph1"] = Ball(.07, LIGHT, (.6, 1, 1)); parts["ph2"] = Ball(.07, LIGHT, (.6, 1, 1)); parts["pocket"] = Ball(.12, LIGHT, (1, .5, .6))

def ik(a, b, l1, l2, pole):
    a, b, pole = Vector(a), Vector(b), Vector(pole); d = b - a; D = min(max(d.length, 1e-4), (l1 + l2) * .999); u = d.normalized(); b = a + u * D
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(0, l1 * l1 - x * x)); pv = pole - u * pole.dot(u)
    return a + u * x + (pv.normalized() if pv.length > 1e-5 else Vector((0, 0, -1))) * h, b

def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, t): return tuple(p + (q - p) * t for p, q in zip(a, b))
AL = {'baker': .31, 'granny': .27, 'teen': .30}[WHO]
def state(f):
    """hands (L, R), root lift, lean (x, y), squash, head tilt."""
    sx, sz = H["shw"], H["chest"]
    rest = ((sx + .10, -.05, sz - .42), (-sx - .10, -.05, sz - .42))
    if WHO == "baker": rest = ((sx + .10, -.14, sz - .34), (-sx - .10, -.14, sz - .34))          # hands on hips-ish
    if WHO == "granny": rest = ((.05, -.26, sz - .22), (-.05, -.27, sz - .24))                   # hands folded
    if f >= 201:                                                                                  # fist
        t = (f - 201) / 24; k = math.sin(2 * math.pi * 3 * t)
        return dict(hands=((sx + .08, -.10, sz - .36), (-sx - .13, -.22, sz + .30 + .07 * k)), lift=0, lean=(-.03, -.05), sq=.012 * k, tilt=-.02 + .015 * k, rot=-.05)
    t = (f - 1) / 24; br = math.sin(2 * math.pi * t)
    if f <= 24: return dict(hands=tuple((h[0], h[1], h[2] + .008 * br) for h in rest), lift=0, lean=(.012 * math.sin(2 * math.pi * t), 0), sq=.008 * br, tilt=.01 * br, rot=0)
    top = H['head'] - H['chest'] + (.20 if WHO != 'baker' else .22); up = ((.27, -.12, sz + top), (-.27, -.12, sz + top)); reach = ((.06, -.24, sz + .22), (-.22, -.26, sz + .28))
    if f <= 40:
        a = sm((f - 25) / 9); b = sm((f - 34) / 6)
        hands = tuple(lerp(lerp(r, q, a), u, b) for r, q, u in zip(rest, reach, up))
        dip = .05 * math.sin(math.pi * min(1, max(0, (f - 32) / 8)))
        return dict(hands=hands, lift=0, lean=(-.05 * a * (1 - b), -.02 * a), sq=-dip, tilt=.05 * a, rot=-.06 * a * (1 - b))
    c = ((f - 41) % 24) / 24                                                                       # cheer loop: two hops, a side sway
    hop = max(0.0, math.sin(2 * math.pi * 2 * c)); sw = math.sin(2 * math.pi * c)
    hands = tuple((h[0] + .05 * sw, h[1], h[2] - .05 + .05 * math.cos(2 * math.pi * 2 * c - 2.2)) for h in up)
    return dict(hands=hands, lift=.07 * hop, lean=(.03 * sw, 0), sq=-.03 * max(0.0, -math.sin(2 * math.pi * 2 * c)), tilt=.04 * sw, rot=.05 * sw)

def pose(f):
    s = state(f); lx, ly = s["lean"]; z0 = s["lift"]; hip = (lx * .3, 0, H["hip"] + z0 + s["sq"]); ch = (lx, ly, H["chest"] + z0 + s["sq"] * 1.2)
    hd = (lx * 1.4 + s["tilt"], ly * 1.6 - .02, H["head"] + z0 + s["sq"] * 1.2)
    parts["torso"].set(W(lerp(hip, ch, .12)), W(lerp(hip, ch, .86)))
    if "skirt" in parts: parts["skirt"].set(W((lx * .2, 0, .31 + z0 * .8)), W((hip[0], 0, hip[2] + .05)))
    if "belly" in parts: parts["belly"].set(W((lerp(hip, ch, .35)[0], -.10, lerp(hip, ch, .35)[2])))
    parts["head"].set(W(hd)); parts["nose"].set(W((hd[0], hd[1] - H["hr"] - .01, hd[2] - .02)))
    for k, sg in (("L", 1), ("R", -1)):
        sh = (ch[0] + sg * H["shw"], ch[1], ch[2] - .02); h = s["hands"][0 if sg > 0 else 1]; h = (h[0] + lx, h[1] + ly, h[2] + z0 + s["sq"])
        el, h2 = ik(sh, h, AL, AL, (sg * 1.0, .25, -.6)); parts["ua" + k].set(W(sh), W(el)); parts["fa" + k].set(W(el), W(h2)); parts["hd" + k].set(W(h2)); s["h" + k] = h2
        foot = (sg * (.12 if not H["skirt"] else .09), -.01, .10 + z0 * .95); hp = (hip[0] + sg * .09, 0, hip[2] - .02)
        L = (H["hip"] - .10) / 2 + .004; kn, ft = ik(hp, foot, L, L, (sg * .25, -1, 0)); parts["th" + k].set(W(hp), W(kn)); parts["sh" + k].set(W(kn), W(ft))
        parts["ft" + k].set(W((foot[0], .03, foot[2] - .03)), W((foot[0] + sg * .02, -.12, foot[2] - .035)))
    R = lambda dx, dy, dz: W((hd[0] + dx, hd[1] + dy, hd[2] + dz))
    if WHO == "baker":
        parts["band"].set(R(0, 0, .10), R(0, 0, .18)); parts["hat"].set(R(0, .01, .28)); parts["mous1"].set(R(.005, -.175, -.065), R(.10, -.15, -.085)); parts["mous2"].set(R(-.005, -.175, -.065), R(-.10, -.15, -.085))
    if WHO == "granny":
        parts["hair"].set(R(0, .035, .035)); parts["bun"].set(R(0, .03, .21)); parts["shawl"].set(W((ch[0], ch[1], ch[2] - .10)), W((ch[0], ch[1] - .01, ch[2] + .04)))
        parts["gl1"].set(R(.06, -.155, .01)); parts["gl2"].set(R(-.06, -.155, .01))
    if WHO == "teen":
        parts["cap"].set(R(0, .0, .055)); parts["brim"].set(R(0, -.14, .055), R(0, -.23, .045)); parts["hoodie"].set(W((ch[0] - .08, ch[1] + .04, ch[2] + .07)), W((ch[0] + .08, ch[1] + .04, ch[2] + .07)))
        parts["ph1"].set(R(.16, 0, .01)); parts["ph2"].set(R(-.16, 0, .01)); p = lerp(hip, ch, .35); parts["pocket"].set(W((p[0], p[1] - .12, p[2])))
    m = (W(s["hL"]) + W(s["hR"])) / 2; return (m.x, m.z + .05)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 3.5; cam.location = (0, -10, .86); cam.rotation_euler = (math.pi / 2, 0, 0)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
S.render.image_settings.file_format = "PNG"; S.view_settings.view_transform = "Standard"
def depth_setup():
    m = bpy.data.materials.new("depth"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    c, r, e, o = (nt.nodes.new(x) for x in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    for k, v in (("From Min", 9.5), ("From Max", 10.45), ("To Min", 1.0), ("To Max", .25)): r.inputs[k].default_value = v
    nt.links.new(c.outputs["View Z Depth"], r.inputs["Value"]); nt.links.new(r.outputs["Result"], e.inputs["Color"]); nt.links.new(e.outputs[0], o.inputs["Surface"])
    S.view_layers[0].material_override = m; bg.inputs[0].default_value = (0, 0, 0, 1)
    try: S.render.engine = "BLENDER_EEVEE"
    except TypeError: S.render.engine = "BLENDER_EEVEE_NEXT"
def clay_setup(n, film):
    l = bpy.data.lights.new("s", "SUN"); l.energy = 2.4; l.angle = .25; o = bpy.data.objects.new("s", l); o.rotation_euler = (math.radians(48), math.radians(-22), math.radians(-35)); S.collection.objects.link(o)
    bg.inputs[0].default_value = (.85, .9, 1, 1); bg.inputs[1].default_value = .75
    S.render.engine = "CYCLES"; S.cycles.samples = n; S.cycles.use_denoising = True; S.render.film_transparent = film
    S.render.image_settings.color_mode = "RGBA" if film else "RGB"
def render(path, f, wd, ht):
    S.render.resolution_x, S.render.resolution_y = wd, ht; h = pose(f); bpy.context.view_layer.update(); S.render.filepath = path; bpy.ops.render.render(write_still=True); return h
if WHAT == "style":
    clay_setup(32, False); render(os.path.join(OUT, "style_in.png"), 1, 2048, 1152)
elif WHAT == "preview":
    clay_setup(8, False)
    for f in (1, 12, 30, 34, 38, 41, 47, 50, 56, 60, 203, 207): render(os.path.join(OUT, "prev", f"{f:04d}.png"), f, 512, 288)
elif WHAT == "depth":
    depth_setup()
    for f in range(1, 122): render(os.path.join(OUT, "depth", f"{f:04d}.png"), f, 1024, 576)
else:
    clay_setup(20, True); hands = {}
    for f in list(range(1, 25, 4)) + list(range(25, 41, 3)) + list(range(89, 113, 3)) + list(range(201, 225, 3)):
        hands[f] = render(os.path.join(OUT, "clay", f"{f:04d}.png"), f, 1024, 576)
    json.dump(hands, open(os.path.join(OUT, "hands.json"), "w"))
print("DONE", WHO, WHAT)
