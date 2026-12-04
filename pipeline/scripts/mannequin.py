"""Gray courier mannequin for sprite cycles: run in place, side view, orthographic camera.

blender -b -P mannequin.py -- --anim run --out <dir> [--mode preview|full]
Writes <out>/gray/####.png (studio clay, 2048x1152 for frame 1, 1024x576 for the rest) and <out>/depth/####.png.
Facing +X. Joint rotations about Y: for limbs hanging down, negative = forward; for the spine, positive = lean forward.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
arg = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
CYCLE = arg("--anim", "run")
OUT = arg("--out", r"D:\40_AI\LTX\sprite-game\renders\run_v1")
MODE = arg("--mode", "full")
FRAMES = int(arg("--frames", "121"))
PERIOD = int(arg("--period", "20"))     # video frames per full cycle (two steps)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, FRAMES

# ---------------- materials ----------------
def mat(name, rgb):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    return m
CLAY, DARK, LIGHT = mat("clay", (0.62, 0.62, 0.62)), mat("dark", (0.32, 0.32, 0.33)), mat("light", (0.85, 0.85, 0.85))

# ---------------- geometry ----------------
def capsule(name, a, b, r0, r1=None, m=CLAY, parent=None, sy=1.0):
    """Tapered capsule from a to b (in parent's local space)."""
    r1 = r0 if r1 is None else r1
    a, b = Vector(a), Vector(b)
    L = max((b - a).length, 1e-4)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=r0, radius2=r1, depth=L,
                          matrix=__import__("mathutils").Matrix.Translation((0, 0, L / 2)))
    for r, z in ((r0, 0.0), (r1, L)):
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=r,
                                  matrix=__import__("mathutils").Matrix.Translation((0, 0, z)))
    for v in bm.verts:
        v.co.y *= sy
    # place: z axis along a->b
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    q = (b - a).to_track_quat("Z", "Y")
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    ob.location = a
    if parent:
        ob.parent = parent
    return ob

def box(name, c, s, m=LIGHT, parent=None, bevel=0.03):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.location = c
    if parent:
        ob.parent = parent
    if bevel:
        bv = ob.modifiers.new("bv", "BEVEL"); bv.width = bevel; bv.segments = 3
    return ob

def joint(name, loc, parent=None):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.location = loc
    if parent:
        e.parent = parent
    e.rotation_mode = "XYZ"
    return e

# ---------------- chunky courier proportions (height ~1.42) ----------------
root = joint("root", (0, 0, 0))
pelvis = joint("pelvis", (0, 0, 0.60), root)
spine = joint("spine", (0, 0, 0.08), pelvis)
chest = joint("chest", (0, 0, 0.20), spine)
neck = joint("neck", (0, 0, 0.18), chest)
# raincoat body: flared toward the hem
capsule("coat_low", (0, 0, -0.16), (0, 0, 0.10), 0.21, 0.17, CLAY, spine, sy=0.85)
capsule("coat_up", (0, 0, -0.04), (0, 0, 0.16), 0.175, 0.16, CLAY, chest, sy=0.85)
# head with a pointed hood (hood tip trails back-up)
head = joint("head", (0, 0, 0.04), neck)
capsule("head", (0.0, 0, 0.15), (0.0, 0, 0.17), 0.19, 0.19, LIGHT, head)
capsule("hood", (-0.04, 0, 0.18), (-0.30, 0, 0.17), 0.15, 0.035, CLAY, head)
capsule("hood_back", (-0.02, 0, 0.10), (-0.05, 0, 0.22), 0.20, 0.19, CLAY, head)
# parcel box on the back
pack = box("parcel", (-0.30, 0, -0.10), (0.40, 0.36, 0.46), LIGHT, chest)
box("strap", (-0.02, 0, 0.0), (0.06, 0.36, 0.04), DARK, chest, bevel=0.01)

limbs = {}
for s, y in (("L", 0.11), ("R", -0.11)):
    sh = joint(f"shoulder.{s}", (0.0, y * 1.45, 0.11), chest)
    capsule(f"uarm.{s}", (0, 0, 0), (0, 0, -0.19), 0.08, 0.072, CLAY, sh)
    el = joint(f"elbow.{s}", (0, 0, -0.19), sh)
    capsule(f"farm.{s}", (0, 0, 0), (0, 0, -0.15), 0.07, 0.064, CLAY, el)
    capsule(f"hand.{s}", (0, 0, -0.17), (0, 0, -0.20), 0.068, 0.062, LIGHT, el)
    hp = joint(f"hip.{s}", (0, y, -0.04), pelvis)
    capsule(f"thigh.{s}", (0, 0, 0), (0, 0, -0.27), 0.098, 0.086, DARK, hp)
    kn = joint(f"knee.{s}", (0, 0, -0.27), hp)
    capsule(f"shin.{s}", (0, 0, 0), (0, 0, -0.24), 0.084, 0.078, DARK, kn)
    an = joint(f"ankle.{s}", (0, 0, -0.24), kn)
    capsule(f"boot.{s}", (-0.03, 0, -0.04), (0.13, 0, -0.05), 0.09, 0.08, CLAY, an, sy=1.0)
    limbs[s] = (sh, el, hp, kn, an)

# ---------------- run cycle ----------------
def periodic(keys, t):
    """Catmull-Rom over a closed list of (phase, value) keys, phase in [0,1)."""
    t %= 1.0
    n = len(keys)
    for i in range(n):
        p0, v0 = keys[i]
        p1, v1 = keys[(i + 1) % n]
        if p1 <= p0:
            p1 += 1.0
        tt = t if t >= p0 else t + 1.0
        if p0 <= tt < p1:
            u = (tt - p0) / (p1 - p0)
            vm = keys[(i - 1) % n][1]
            vp = keys[(i + 2) % n][1]
            return 0.5 * ((2 * v0) + (-vm + v1) * u + (2 * vm - 5 * v0 + 4 * v1 - vp) * u * u + (-vm + 3 * v0 - 3 * v1 + vp) * u ** 3)
    return keys[0][1]

D = math.radians
# phase 0 = this leg's heel strike, foot ahead
THIGH = [(0.0, 32), (0.10, 12), (0.25, -22), (0.36, -32), (0.50, -12), (0.65, 38), (0.80, 58), (0.90, 46)]
KNEE = [(0.0, 14), (0.10, 42), (0.25, 22), (0.36, 48), (0.50, 108), (0.65, 98), (0.80, 52), (0.90, 20)]
ANKLE = [(0.0, -8), (0.10, 8), (0.25, 22), (0.36, 38), (0.50, 20), (0.65, -5), (0.80, -15), (0.90, -12)]

def run_pose(ph):
    out = {}
    for s, off in (("L", 0.0), ("R", 0.5)):
        t = ph + off
        sh, el, hp, kn, an = limbs[s]
        thigh = periodic(THIGH, t)
        out[hp] = -D(thigh)                       # forward = negative
        out[kn] = D(periodic(KNEE, t))            # knee bends the shin backward
        out[an] = -D(periodic(ANKLE, t)) * 0.6
        arm = -0.75 * (thigh - 12)                # opposite to same-side leg
        out[sh] = -D(arm)
        out[el] = -D(78 + 14 * math.sin(2 * math.pi * (t + 0.1)))
    # torso lean, counter-rotation shows as small pitch bob, head stays level-ish
    step = 2 * math.pi * 2 * ph
    out[pelvis] = D(12 + 2.0 * math.cos(step))
    out[chest] = D(3 - 1.5 * math.cos(step))
    out[head] = D(-9 + 1.5 * math.cos(step + 0.6))
    # vertical: lowest mid-stance (0.10 / 0.60), highest in flight (~0.36 / 0.86)
    z = 0.035 * math.cos(2 * math.pi * 2 * (ph - 0.36))
    return out, z

# ---------------- other cycles ----------------
# Every non-run clip starts on the exact run pose of frame 1 (so the approved run style frame is its first frame),
# blends into the cycle over BLEND frames, then repeats the cycle with period PERIOD from frame BLEND+1.
# Keys in degrees: thigh/arm positive = forward, knee/elbow positive = bend, spine positive = lean forward.
BLEND = 16
RUN_PERIOD = int(arg("--runp", "30"))
def K(ph, vals): return list(zip(ph, vals))
JP = [0, .12, .22, .32, .45, .58, .70, .80, .90]
HP = [0, .08, .18, .30, .45, .60, .75, .88]
IP = [0, .25, .5, .75]
CYCLES = {
    "jump": dict(
        thL=K(JP, [25, 35, 75, 100, 105, 85, 35, 45, 30]), knL=K(JP, [20, 70, 100, 125, 130, 110, 30, 85, 40]),
        thR=K(JP, [-15, 15, -30, 75, 95, 75, 15, 35, -10]), knR=K(JP, [40, 75, 15, 125, 130, 110, 35, 75, 60]),
        anL=K(JP, [0, 15, 0, -10, -10, -5, -15, 15, 0]), anR=K(JP, [10, 20, 35, 0, -10, -5, -10, 15, 10]),
        arL=K(JP, [-10, -40, 60, 85, 95, 70, 30, 30, 0]), arR=K(JP, [15, -45, 50, 80, 90, 60, 20, 20, 10]),
        elL=K(JP, [70, 50, 40, 60, 70, 60, 50, 60, 75]), elR=K(JP, [70, 50, 40, 60, 70, 60, 50, 60, 75]),
        pelvis=K(JP, [14, 22, 18, 4, 0, 2, 10, 22, 16]), chest=K(JP, [2, 8, -4, -8, -8, -4, 2, 8, 2]),
        head=K(JP, [-8, -12, 0, 5, 4, 0, -4, -12, -8]), pack=K(JP, [-14, -8, -20, -10, -4, -6, -14, -24, -14]),
        contact=K(JP, [1, 1, 1, 0, 0, 0, 0, 1, 1]), rootx=K(JP, [0] * 9)),
    "hit": dict(
        thL=K(HP, [30, 35, 40, 15, -5, 30, 20, 30]), knL=K(HP, [15, 10, 20, 60, 30, 20, 30, 15]),
        thR=K(HP, [-12, -20, -5, -25, 35, 0, -15, -12]), knR=K(HP, [100, 50, 30, 40, 70, 90, 100, 100]),
        anL=K(HP, [0] * 8), anR=K(HP, [10, 0, 0, 5, 0, 10, 10, 10]),
        arL=K(HP, [-15, 70, 110, 60, 20, -20, -15, -15]), arR=K(HP, [18, 80, 120, 50, -10, 20, 18, 18]),
        elL=K(HP, [80, 30, 25, 50, 80, 85, 80, 80]), elR=K(HP, [70, 30, 25, 50, 80, 85, 75, 70]),
        pelvis=K(HP, [14, -8, -18, -10, 10, 22, 16, 14]), chest=K(HP, [2, -12, -14, -6, 6, 6, 2, 2]),
        head=K(HP, [-8, 18, 22, 10, -6, -10, -8, -8]), pack=K(HP, [-14, 8, 14, -2, -24, -18, -14, -14]),
        contact=K(HP, [1] * 8), rootx=K(HP, [0, -0.10, -0.22, -0.26, -0.18, -0.08, -0.02, 0])),
    "idle": dict(
        thL=K(IP, [4, 7, 4, 3]), knL=K(IP, [6, 12, 6, 4]), thR=K(IP, [-4, -1, -4, -5]), knR=K(IP, [8, 13, 8, 5]),
        anL=K(IP, [0] * 4), anR=K(IP, [0] * 4),
        arL=K(IP, [4, 9, 4, 0]), arR=K(IP, [-2, 3, -2, -6]), elL=K(IP, [18, 26, 18, 12]), elR=K(IP, [16, 24, 16, 10]),
        pelvis=K(IP, [4, 7, 4, 2]), chest=K(IP, [-2, 2, -2, -4]), head=K(IP, [-4, 2, -4, -7]),
        pack=K(IP, [-12, -8, -12, -14]), contact=K(IP, [1] * 4), rootx=K(IP, [0] * 4)),
}

def cycle_pose(name, ph):
    c = CYCLES[name]; v = {k: periodic(keys, ph) for k, keys in c.items()}
    out = {}
    for s in ("L", "R"):
        sh, el, hp, kn, an = limbs[s]
        out[hp] = -D(v["th" + s]); out[kn] = D(v["kn" + s]); out[an] = -D(v["an" + s]) * 0.6
        out[sh] = -D(v["ar" + s]); out[el] = -D(v["el" + s])
    out[pelvis] = D(v["pelvis"]); out[chest] = D(v["chest"]); out[head] = D(v["head"])
    out[pack] = D(v["pack"])
    return out, v["contact"], v["rootx"]

def run_full(ph):
    pose, z = run_pose(ph)
    pose[pack] = D(-14 - 3 * math.sin(2 * math.pi * 2 * ph - 1.2))
    return pose, z

# run-based clips: 'throw' = run legs + an overhand lob of the near arm every THROW_P frames, so throws start on different
# run phases; 'up' / 'down' = run on the game's stairs (rise 1.4 over 2.2), feet on the slope through the body's x.
THROW_P = int(arg("--throwp", "24"))
SLOPE = {"up": 1.4 / 2.2, "down": -1.4 / 2.2}.get(CYCLE, 0.0)
TP = [0, .15, .30, .42, .55, .70, .85]
T_ARM, T_EL = K(TP, [0, 150, 215, 130, 60, 25, 5]), K(TP, [78, 60, 40, 8, 8, 45, 75])
T_CH, T_HD = K(TP, [3, -8, -12, 8, 16, 8, 3]), K(TP, [-9, 4, 6, -8, -12, -10, -9])
def run_variant(f):
    pose, z = run_full((f - 1) / RUN_PERIOD)
    if CYCLE == "throw":
        tt = (max(0, f - 1 - BLEND) % THROW_P) / THROW_P
        e = min(1, tt / .12) if tt < .6 else max(0, 1 - (tt - .6) / .2)
        e = e * e * (3 - 2 * e) * (1 if f - 1 > BLEND else 0)
        sh, el = limbs["R"][0], limbs["R"][1]
        for ob, val in ((sh, -D(periodic(T_ARM, tt))), (el, -D(periodic(T_EL, tt))), (chest, D(periodic(T_CH, tt))), (head, D(periodic(T_HD, tt)))):
            pose[ob] = (1 - e) * pose[ob] + e * val
        return pose, z
    ph = (f - 1) / RUN_PERIOD; up = CYCLE == "up"
    for s, off in (("L", 0.0), ("R", 0.5)):
        sh, el, hp, kn, an = limbs[s]; lift = max(0.0, math.sin(2 * math.pi * (ph + off - 0.45)))     # swing half of the cycle
        pose[hp] -= D((10 + 22 * lift) if up else -6); pose[kn] += D((14 + 12 * lift) if up else 10)
    pose[pelvis] += D(8 if up else -12); pose[head] -= D(6 if up else -4)
    return pose, z

RUN_ANKLE_Z = 0.0413     # lowest ankle height of the run (measured), so every cycle stands on the same ground
ankles = [limbs[s][4] for s in ("L", "R")]
if SLOPE:      # one steady body height per phase: the raw foot-on-slope correction jumps when the feet pass behind the body
    raw = []
    for i in range(RUN_PERIOD):
        for ob, a in run_variant(i + 1)[0].items(): ob.rotation_euler = (0, a, 0)
        root.location = (0, 0, 0); bpy.context.view_layer.update()
        raw.append(RUN_ANKLE_Z - min(a.matrix_world.translation.z - SLOPE * a.matrix_world.translation.x for a in ankles))
    mean = sum(raw) / len(raw); ZS = [mean + 0.22 * (v - mean) for v in raw]
    ZS = [sum(ZS[(i + k) % RUN_PERIOD] for k in range(-3, 4)) / 7 for i in range(RUN_PERIOD)]
for f in range(1, FRAMES + 1):
    if CYCLE == "run":
        pose, z = run_full((f - 1) / PERIOD); x = 0.0
    elif CYCLE in ("throw", "up", "down"):
        pose, z = run_variant(f); x = 0.0
        if SLOPE:
            rp, rz = run_full((f - 1) / RUN_PERIOD); u = min(1.0, (f - 1) / BLEND); w = u * u * (3 - 2 * u)
            pose = {ob: (1 - w) * rp[ob] + w * pose[ob] for ob in rp}
            z = (1 - w) * rz + w * ZS[(f - 1) % RUN_PERIOD]
    else:
        rp, rz = run_full((f - 1) / RUN_PERIOD)
        cph = max(0, f - 1 - BLEND) / PERIOD
        cp, contact, x = cycle_pose(CYCLE, cph)
        u = min(1.0, (f - 1) / BLEND); w = u * u * (3 - 2 * u)
        pose = {ob: (1 - w) * rp[ob] + w * cp[ob] for ob in rp}
        x *= w
        # stand on the ground: evaluate the blended pose, lift/lower root so the lower ankle sits at run level
        for ob, a in pose.items():
            ob.rotation_euler = (0, a, 0)
        root.location = (x, 0, 0)
        bpy.context.view_layer.update()
        corr = RUN_ANKLE_Z - min(a.matrix_world.translation.z for a in ankles)
        z = (1 - w) * rz + w * (contact * corr)
    for ob, a in pose.items():
        ob.rotation_euler = (0, a, 0)
        ob.keyframe_insert("rotation_euler", frame=f)
    root.location = (x, 0, z)
    root.keyframe_insert("location", frame=f)

# ---------------- camera, light ----------------
cam_d = bpy.data.cameras.new("cam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = 3.5
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
cam.location = (0.0, -10.0, 0.76)
cam.rotation_euler = (math.pi / 2, 0, 0)
scene.camera = cam

world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]

depth_mat = bpy.data.materials.new("depth")
depth_mat.use_nodes = True
nt = depth_mat.node_tree
nt.nodes.clear()
camd = nt.nodes.new("ShaderNodeCameraData")
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = 9.55
mr.inputs["From Max"].default_value = 10.45
mr.inputs["To Min"].default_value = 1.0
mr.inputs["To Max"].default_value = 0.25
em = nt.nodes.new("ShaderNodeEmission")
outn = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(camd.outputs["View Z Depth"], mr.inputs["Value"])
nt.links.new(mr.outputs["Result"], em.inputs["Color"])
nt.links.new(em.outputs[0], outn.inputs["Surface"])

scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "Standard"

def render(kind, frames, w, h):
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    vl = scene.view_layers[0]
    d = os.path.join(OUT, kind)
    os.makedirs(d, exist_ok=True)
    if kind == "depth":
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        vl.material_override = depth_mat
        bg.inputs["Color"].default_value = (0, 0, 0, 1)
    else:
        scene.render.engine = "BLENDER_WORKBENCH"
        sh = scene.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_shadows = False
        sh.show_cavity = True
        sh.background_type = "VIEWPORT"
        sh.background_color = (0.80, 0.80, 0.80)
        vl.material_override = None
    for f in frames:
        scene.frame_set(f)
        scene.render.filepath = os.path.join(d, f"{f:04d}.png")
        bpy.ops.render.render(write_still=True)

if MODE == "depth":
    render("depth", range(1, FRAMES + 1), 1024, 576)
elif MODE == "preview":
    render("gray", range(1, FRAMES + 1, 4), 512, 288)
else:
    render("gray", [1], 2048, 1152)
    os.rename(os.path.join(OUT, "gray", "0001.png"), os.path.join(OUT, "styleframe_src_2048.png"))
    render("gray", range(1, FRAMES + 1), 1024, 576)
    render("depth", range(1, FRAMES + 1), 1024, 576)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{CYCLE}.blend"))
print("DONE", OUT)
