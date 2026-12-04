"""Passers-by: three people walking in place, strict side view facing right, same camera scale as the courier and the residents.

blender -b -P walker.py -- --who lady|gent|kid --what style|preview|depth|clay --out <dir>
Walk period 32 frames. Feet are placed, not swung: each foot slides back 2*A units during its stance (60 % of the cycle), so the
ground speed is exact: stride per cycle = 2*A/0.6 (written to walk.json for the game).
"""
import bpy, json, math, os, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]
arg = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d
WHO, WHAT = arg("--who", "lady"), arg("--what", "style")
OUT = arg("--out", f"D:/40_AI/LTX/sprite-game/renders/walk_{WHO}"); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; PERIOD, DUTY = 32, .6
P = dict(lady=dict(hip=.66, chest=1.05, head=1.33, rb=(.2, .155), leg=.08, hr=.155, A=.22, lean=.03, arm=.27),
         gent=dict(hip=.60, chest=.98, head=1.22, rb=(.21, .18), leg=.09, hr=.16, A=.16, lean=.12, arm=.27),
         kid=dict(hip=.44, chest=.72, head=.97, rb=(.15, .13), leg=.07, hr=.17, A=.16, lean=.04, arm=.19))[WHO]

def mat(v):
    m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (v, v, v, 1); b.inputs["Roughness"].default_value = .75; return m
BODY, SKIN, DARK, LIGHT = mat(.38), mat(.52), mat(.22), mat(.68)
class Cap:
    def __init__(self, r0, r1, m):
        self.o = []
        for r in (r0, r1):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=r); o = bpy.context.object; o.data.materials.append(m)
            for p in o.data.polygons: p.use_smooth = True
            self.o.append(o)
        bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=r0, radius2=r1, depth=1, end_fill_type="NOTHING"); o = bpy.context.object; o.data.materials.append(m)
        for p in o.data.polygons: p.use_smooth = True
        o.rotation_mode = "QUATERNION"; self.c = o
    def set(self, a, b):
        a, b = Vector(a), Vector(b); d = b - a; L = max(d.length, 1e-4); self.o[0].location, self.o[1].location = a, b
        self.c.location = (a + b) / 2; self.c.rotation_quaternion = d.to_track_quat("Z", "Y"); self.c.scale = (1, 1, L)
class Ball:
    def __init__(self, r, m, s=(1, 1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=22, radius=r); self.o = bpy.context.object; self.o.data.materials.append(m); self.o.scale = s
        for p in self.o.data.polygons: p.use_smooth = True
    def set(self, p): self.o.location = p
class Box:
    def __init__(self, s, m):
        bpy.ops.mesh.primitive_cube_add(size=1); self.o = bpy.context.object; self.o.scale = s; self.o.data.materials.append(m); b = self.o.modifiers.new("b", "BEVEL"); b.width = .03; b.segments = 3
    def set(self, p, r=0): self.o.location = p; self.o.rotation_euler = (0, r, 0)
def ik(a, b, l1, l2, pole):
    a, b, pole = Vector(a), Vector(b), Vector(pole); d = b - a; D = min(max(d.length, 1e-4), (l1 + l2) * .999); u = d.normalized(); b = a + u * D
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); h = math.sqrt(max(0, l1 * l1 - x * x)); pv = pole - u * pole.dot(u); return a + u * x + pv.normalized() * h, b

Q = {"torso": Cap(*P["rb"], BODY), "head": Ball(P["hr"], SKIN, (1, 1, 1.05)), "nose": Ball(.035, SKIN)}
for s in "LR":
    Q["ua" + s] = Cap(.068, .06, BODY); Q["fa" + s] = Cap(.06, .05, BODY); Q["hd" + s] = Ball(.062, SKIN)
    Q["th" + s] = Cap(P["leg"] + .012, P["leg"], DARK); Q["sh" + s] = Cap(P["leg"], P["leg"] - .015, DARK); Q["ft" + s] = Cap(.07, .06, LIGHT)
if WHO == "lady":
    Q["coat"] = Cap(.27, .18, BODY); Q["hair"] = Ball(.165, DARK, (1, 1, 1)); Q["bun"] = Ball(.09, DARK); Q["scarf"] = Cap(.13, .13, LIGHT); Q["tail"] = Cap(.06, .05, LIGHT)
    Q["bag"] = Box((.28, .12, .26), LIGHT); Q["st"] = Cap(.012, .012, DARK)
if WHO == "gent":
    Q["coat"] = Cap(.23, .2, BODY); Q["cap"] = Ball(.17, DARK, (1.12, 1.05, .6)); Q["brim"] = Cap(.06, .05, DARK); Q["mous"] = Cap(.035, .02, LIGHT); Q["cane"] = Cap(.018, .018, DARK); Q["knob"] = Ball(.035, LIGHT); Q["paper"] = Cap(.05, .05, LIGHT)
if WHO == "kid":
    Q["hair"] = Ball(.178, DARK, (1, 1, .95)); Q["tail1"] = Cap(.06, .03, DARK); Q["pack"] = Box((.20, .28, .32), LIGHT); Q["cone"] = Cap(.015, .045, LIGHT); Q["ice"] = Ball(.07, SKIN)

def foot(t):
    """foot (x, z) over the cycle, x forward."""
    t %= 1; A = P["A"]
    if t < DUTY: return A - 2 * A * t / DUTY, 0.0
    u = (t - DUTY) / (1 - DUTY); e = u * u * (3 - 2 * u); return -A + 2 * A * e, .13 * math.sin(math.pi * u) * (P["hip"] / .66)
def pose(f):
    ph = (f - 1) / PERIOD; bob = .022 * math.cos(2 * math.pi * 2 * (ph - .3)); hip = Vector((0, 0, P["hip"] + bob)); sw = math.sin(2 * math.pi * ph)
    ch = Vector((P["lean"], 0, P["chest"] + bob)); hd = Vector((P["lean"] * 1.7 + .02, 0, P["head"] + bob + .006 * math.sin(2 * math.pi * 2 * ph)))
    Q["torso"].set(hip + (ch - hip) * .1, hip + (ch - hip) * .88); Q["head"].set(hd); Q["nose"].set(hd + Vector((P["hr"] + .008, 0, -.02)))
    Lg = math.hypot(P["hip"] - .13, P["A"]) / 2 + .004
    for k, y, off in (("L", .09, .5), ("R", -.09, 0.0)):
        fx, fz = foot(ph + off); t = (ph + off) % 1; roll = .05 * max(0, math.sin(math.pi * (t - .42) / .18)) if .42 < t < .6 else 0
        kn, an = ik((0, y, hip.z - .02), (fx, y, .10 + fz + roll), Lg, Lg, (1, 0, .1)); Q["th" + k].set((0, y, hip.z - .02), kn); Q["sh" + k].set(kn, an)
        pitch = -.06 if fz > .02 and t > .85 else (.07 if fz > .02 else 0); Q["ft" + k].set(an + Vector((-.02, 0, -.035 + roll * .3)), an + Vector((.12, 0, -.05 - roll * .6 - pitch * .6)))
        a = -.5 * math.sin(2 * math.pi * (ph + off) + math.pi / 2) * (P["A"] / .3); sh = ch + Vector((0, y * 1.75, -.03)); R = P["arm"] * 1.85
        h = sh + Vector((math.sin(a) * R + .05, math.copysign(.03, y), -math.cos(a) * R))
        if WHO == "gent" and k == "R": h = sh + Vector((.24 + .10 * math.sin(2 * math.pi * ph + .6), -.06, -.36 + .03 * max(0, math.cos(2 * math.pi * ph))))      # cane hand
        if WHO == "gent" and k == "L": h = sh + Vector((.10, .05, -.32))
        if WHO == "kid" and k == "R": h = sh + Vector((.24, -.06, -.02 + .01 * sw))
        if WHO == "lady" and k == "R": h = sh + Vector((.04 + .07 * sw, -.07, -.47))
        el, h = ik(sh, h, P["arm"], P["arm"], (-1, .0, -.3)); Q["ua" + k].set(sh, el); Q["fa" + k].set(el, h); Q["hd" + k].set(h)
        if k == "R":
            if WHO == "lady": Q["st"].set(h + Vector((0, 0, -.02)), h + Vector((.0, 0, -.14))); Q["bag"].set(h + Vector((.02 * sw, -.01, -.25)), .12 * sw)
            if WHO == "gent": Q["knob"].set(h + Vector((0, 0, .03))); fx2 = .34 + .16 * math.sin(2 * math.pi * ph + .6); Q["cane"].set(h, (fx2, h.y, .03 + .05 * max(0, math.cos(2 * math.pi * ph + .2))))
            if WHO == "kid": Q["cone"].set(h + Vector((.0, 0, -.04)), h + Vector((.01, 0, .08))); Q["ice"].set(h + Vector((.015, 0, .16)))
    if WHO == "lady":
        Q["coat"].set((.03 * sw, 0, .44 + bob), (0, 0, hip.z + .08)); Q["hair"].set(hd + Vector((-.035, 0, .035))); Q["bun"].set(hd + Vector((-.16, 0, .08)))
        Q["scarf"].set(ch + Vector((-.02, 0, .09)), ch + Vector((.04, 0, .10))); Q["tail"].set(ch + Vector((-.08, -.06, .08)), ch + Vector((-.36 - .03 * sw, -.06, .02 + .05 * math.sin(2 * math.pi * 2 * ph))))
    if WHO == "gent":
        Q["coat"].set((.0, 0, .46 + bob), (.02, 0, hip.z + .10)); Q["cap"].set(hd + Vector((-.01, 0, .09))); Q["brim"].set(hd + Vector((.13, 0, .065)), hd + Vector((.21, 0, .05))); Q["mous"].set(hd + Vector((.15, 0, -.065)), hd + Vector((.14, -.08, -.10)))
        Q["paper"].set(ch + Vector((-.16, -.17, -.16)), ch + Vector((.20, -.17, -.12)))
    if WHO == "kid":
        Q["hair"].set(hd + Vector((-.03, 0, .04))); Q["tail1"].set(hd + Vector((-.17, 0, .06)), hd + Vector((-.32, 0, -.02 + .06 * math.sin(2 * math.pi * 2 * ph + .8)))); Q["pack"].set(ch + Vector((-.21, 0, -.10 + .008 * math.sin(2 * math.pi * 2 * ph))), .08)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); S.collection.objects.link(cam); S.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 3.5; cam.location = (0, -10, .86); cam.rotation_euler = (math.pi / 2, 0, 0)
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
S.render.image_settings.file_format = "PNG"; S.view_settings.view_transform = "Standard"
def depth_setup():
    m = bpy.data.materials.new("depth"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    c, r, e, o = (nt.nodes.new(x) for x in ("ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    for k, v in (("From Min", 9.55), ("From Max", 10.45), ("To Min", 1.0), ("To Max", .25)): r.inputs[k].default_value = v
    nt.links.new(c.outputs["View Z Depth"], r.inputs["Value"]); nt.links.new(r.outputs["Result"], e.inputs["Color"]); nt.links.new(e.outputs[0], o.inputs["Surface"])
    S.view_layers[0].material_override = m; bg.inputs[0].default_value = (0, 0, 0, 1)
    try: S.render.engine = "BLENDER_EEVEE"
    except TypeError: S.render.engine = "BLENDER_EEVEE_NEXT"
def clay_setup(n, film):
    l = bpy.data.lights.new("s", "SUN"); l.energy = 2.4; l.angle = .25; o = bpy.data.objects.new("s", l); o.rotation_euler = (math.radians(48), math.radians(-22), math.radians(-35)); S.collection.objects.link(o)
    bg.inputs[0].default_value = (.85, .9, 1, 1); bg.inputs[1].default_value = .75; S.render.engine = "CYCLES"; S.cycles.samples = n; S.cycles.use_denoising = True
    S.render.film_transparent = film; S.render.image_settings.color_mode = "RGBA" if film else "RGB"
def render(path, f, wd, ht):
    S.render.resolution_x, S.render.resolution_y = wd, ht; pose(f); bpy.context.view_layer.update(); S.render.filepath = path; bpy.ops.render.render(write_still=True)
if WHAT == "style": clay_setup(32, False); render(os.path.join(OUT, "style_in.png"), 1, 2048, 1152)
elif WHAT == "preview":
    clay_setup(8, False)
    for f in range(1, 33, 4): render(os.path.join(OUT, "prev", f"{f:04d}.png"), f, 512, 288)
elif WHAT == "depth":
    depth_setup()
    for f in range(1, 122): render(os.path.join(OUT, "depth", f"{f:04d}.png"), f, 1024, 576)
else:
    clay_setup(20, True)
    for f in range(65, 97, 4): render(os.path.join(OUT, "clay", f"{f:04d}.png"), f, 1024, 576)
json.dump({"stride": 2 * P["A"] / DUTY}, open(os.path.join(OUT, "walk.json"), "w")); print("DONE", WHO, WHAT)
