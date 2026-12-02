"""X-ray look v3 test with the white-tailed deer (episode "deer", STYLEGUIDE §12). Not an episode build.
Blender -b -P set/scenes/deer_v3.py -- OUTDIR SHOT[,SHOT]
  night  hook still: country road at night, car hood + headlights in the haze, deer with glowing eyes (beauty render)
  head   x-ray passes (bg, hull, line, ctx, focus): ears -> two satellite dishes
  belly  x-ray passes (bg, hull, line, ctx, focus = stomach chambers, focus2 = four-step car wash)
Passes are composited by tools/xray_comp.py (STYLE=v3). Env: SAMPLES (default 64)."""
import bpy, bmesh, sys, os, math, json, random
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
import setlib
from setlib import mat, coll, srgb
from mathutils import Vector, Quaternion

args = sys.argv[sys.argv.index("--") + 1:]
OUTDIR = args[0]; SHOTS = args[1].split(",") if len(args) > 1 else ["night", "head", "belly"]
os.makedirs(OUTDIR, exist_ok=True)
SAMPLES = int(os.environ.get("SAMPLES", "64")); LINE = 9.0; S = 0.40
NIGHT = SHOTS == ["night"]
rnd = random.Random(7)

setlib.clear_scene(); setlib.render_setup(samples=SAMPLES)
setlib.look_v2(samples=SAMPLES, wb_temp=None, bloom=0.12 if NIGHT else 0.0, exposure=0.0)
sc = bpy.context.scene

def emat(name, hexc, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(hexc); b.inputs["Emission Color"].default_value = srgb(hexc)
    b.inputs["Emission Strength"].default_value = strength; b.inputs["Roughness"].default_value = 0.4; return m
def mesh_obj(name, bm, m, c):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
    if isinstance(m, list):
        for mm in m: me.materials.append(mm)
    else: me.materials.append(m)
    c.objects.link(o); return o
def quad_box(name, size, loc, m, c, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    if bevel: bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES")
    o = mesh_obj(name, bm, m, c); o.scale = size; o.location = loc; o.rotation_euler = rot; return o
def cyl(name, r, h, loc, m, c, rot=(0, 0, 0), v=16):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=v, radius1=r, radius2=r, depth=h)
    o = mesh_obj(name, bm, m, c); o.location = loc; o.rotation_euler = rot; return o

# ======================= SET =======================
V = Vector((-0.93, 0.37, 0)).normalized(); P = Vector((V.y * -1, V.x, 0)) * -1   # view dir of the day shots, perpendicular
Pp = Vector((0.37, 0.93, 0)).normalized()
if NIGHT:
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = srgb("#16202E"); bg.inputs["Strength"].default_value = 0.6
    setlib.sun(25, 150, energy=0.25, soft_deg=2.0, color=(0.6, 0.7, 1.0))   # faint moonlight: tree silhouettes, road edges
    gnd = mat("#3A3426", rough=0.95, noise=0.3, noise_scale=0.8, color2="#2C281C")
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -0.01)); bpy.context.object.data.materials.append(gnd)
    road = coll("Road")
    quad_box("Asphalt", (7.0, 140, 0.02), (0, 0, 0.0), mat("asphalt", 0.8, 0.12, 4.0), road)
    for k in range(-30, 30):   # dashed yellow centre line (US two-lane road), white edge lines
        quad_box(f"Dash{k}", (0.12, 3.0, 0.005), (0, k * 9.0, 0.012), mat("#C9A43A", 0.6), road)
    for x in (-3.3, 3.3): quad_box(f"Edge{x}", (0.12, 140, 0.005), (x, 0, 0.012), mat("#D8D6CF", 0.6), road)
    for i in range(16):        # trees along both sides of the road, dark in the night
        side = -1 if i % 2 else 1; y = -20 + i * 5.5 + rnd.uniform(-1.5, 1.5)
        setlib.qtree(f"NTree{i}", f"CommonTree_Autumn_{1 + i % 5}", (side * rnd.uniform(6.5, 11), y, 0), rnd.uniform(7, 11))
    # haze for the headlight beams
    bpy.ops.mesh.primitive_cube_add(size=1); hz = bpy.context.object; hz.name = "Haze"; hz.scale = (24, 40, 8); hz.location = (0, 0, 4)
    vm = bpy.data.materials.new("HazeVol"); vm.use_nodes = True; vn = vm.node_tree; vn.nodes.clear()
    pv = vn.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = float(os.environ.get("HAZE", "0.022")); pv.inputs["Color"].default_value = srgb("#C8D2DC")
    vo = vn.nodes.new("ShaderNodeOutputMaterial"); vn.links.new(pv.outputs[0], vo.inputs["Volume"]); hz.data.materials.append(vm)
    for attr, val in (("volumetric_tile_size", "4"), ("volumetric_samples", 64), ("volumetric_end", 60.0), ("use_volumetric_shadows", True)):
        try: setattr(sc.eevee, attr, val)
        except Exception as e: print("VOL", attr, e)
    # car: dark hood in the foreground, headlights = two spot lights + glowing lenses
    car = coll("Car"); body_m = mat("#2B3138", rough=0.35); lens_m = emat("HeadlightLens", "#FFF6E0", 12.0)
    quad_box("Hood", (1.9, 1.6, 0.25), (0, -8.2, 0.82), body_m, car, rot=(math.radians(-4), 0, 0), bevel=0.06)
    quad_box("Bumper", (1.95, 0.25, 0.4), (0, -7.35, 0.55), body_m, car, bevel=0.05)
    for sx in (-0.62, 0.62):
        cyl(f"Lens{sx}", 0.13, 0.05, (sx, -7.22, 0.78), lens_m, car, rot=(math.radians(90), 0, 0), v=20)
        ld = bpy.data.lights.new(f"Head{sx}", "SPOT"); ld.energy = float(os.environ.get("HEADW", "1400")); ld.spot_size = math.radians(30); ld.spot_blend = 0.35
        ld.color = (1.0, 0.96, 0.88); ld.shadow_soft_size = 0.05
        lo = bpy.data.objects.new(f"Head{sx}", ld); sc.collection.objects.link(lo); lo.location = (sx, -7.15, 0.78)
        lo.rotation_euler = (math.radians(90 - 3), 0, math.radians(180))
        lo.rotation_euler = Vector((-sx * 0.08, 1.0, -0.02)).to_track_quat("-Z", "Y").to_euler()
else:
    setlib.hdri_world("kloofendal_48d_partly_cloudy_puresky", strength=0.55, rot_deg=200)
    setlib.sun(13, float(os.environ.get("SUNAZ", "55")), energy=4.2, soft_deg=3.0, color=(1.0, 0.70, 0.45))
    g = mat("#857547", rough=0.95, noise=0.35, noise_scale=0.7, color2="#6A5F38")
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0)); bpy.context.object.data.materials.append(g)
    leaves = coll("Leaves"); lm = [mat(h, 0.8) for h in ("#B5651D", "#C8782E", "#8E3B1F", "#C99A3E", "#6B4226")]
    bm = bmesh.new()
    for i in range(2200):     # fallen leaves: small tilted quads, deterministic
        r = 9 * math.sqrt(rnd.random()); a = rnd.uniform(0, 2 * math.pi); s = rnd.uniform(0.035, 0.07)
        cx, cy = r * math.cos(a), r * math.sin(a); rz = rnd.uniform(0, math.pi)
        vs = [bm.verts.new((cx + s * math.cos(rz + k * math.pi / 2) * (1 if k % 2 else 0.55), cy + s * math.sin(rz + k * math.pi / 2) * (1 if k % 2 else 0.55), 0.004 + rnd.uniform(0, 0.01))) for k in range(4)]
        f = bm.faces.new(vs); f.material_index = i % 5
    lo_ = mesh_obj("LeafLitter", bm, lm, leaves)
    fence_c = V * 7.5
    setlib.wood_fence("Fence", tuple((fence_c - Pp * 11)[:2]), tuple((fence_c + Pp * 11)[:2]), height=1.3)
    for i in range(18):
        p = V * rnd.uniform(9.5, 16) + Pp * rnd.uniform(-9, 9)
        kind = f"CommonTree_Autumn_{1 + i % 5}" if i % 4 else f"BirchTree_{1 + i % 5}"
        setlib.qtree(f"Tree{i}", kind, (p.x, p.y, 0), rnd.uniform(7, 11))
    hp = V * 42 + Pp * 9
    setlib.ranch_house("House", hp.x - 8, hp.x + 8, hp.y - 4, depth=9.0)

# ======================= DEER =======================
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets/models/quaternius/animals/Deer.glb"))
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
root = bpy.data.objects["RootNode"]; arm = bpy.data.objects["AnimalArmature"]; body = bpy.data.objects["Deer"]
act = bpy.data.actions.get("AnimalArmature|Idle") or bpy.data.actions.get("Idle")
arm.animation_data_create(); arm.animation_data.action = act
if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
sc.frame_set(1); bpy.context.view_layer.update()
J = {pb.name: arm.matrix_world @ pb.head for pb in arm.pose.bones}

# recolour to white-tailed deer: reddish-brown coat, dark accents, white underside/throat (STYLEGUIDE §12.3)
COAT = {"Main": "#8C5A38", "Main_Dark": "#5A3B27", "Main_Light": "#EDE7DC", "Hooves": "#2A2622", "Eye_Lighter": "#E6E0D6"}
for m in body.data.materials:
    if not m: continue
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Metallic"].default_value = 0.0
    b.inputs["Roughness"].default_value = 0.85
    key = m.name.split(".")[0]
    if key in COAT:
        for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
        b.inputs["Base Color"].default_value = srgb(COAT[key])
X = coll("Inner"); GROUPS = {}
def reg(o, grp): GROUPS[o.name] = grp; o.parent = root; return o
bone_m = mat("#DDD5C4", rough=0.6, emission=0.05)
def tube(name, pts, r, m, grp="bone", c=X):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(m); c.objects.link(o); return reg(o, grp)
def blob(name, loc, size, m, rot=(0, 0, 0), sub=2, grp="bone", c=X):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    o = mesh_obj(name, bm, m, c); o.location = loc; o.scale = size; o.rotation_euler = rot; return reg(o, grp)

# tail: brown top, white underside (white-tailed deer), plus a white throat patch
tail_top = mat("#7A4626", 0.85); tail_white = mat("#F2EEE6", 0.8)
tb = J["Tail1"]; td = (J.get("Tail2", tb + Vector((0, 0.3, -0.3))) - tb).normalized()
for nm, mm, dz in (("TailTop", tail_top, 0.05), ("TailUnder", tail_white, -0.04)):
    o = blob(nm, tb + td * 0.22 + Vector((0, 0, dz)), (0.13, 0.26, 0.07), mm, grp="coat", c=coll("Coat"))
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = td.to_track_quat("Y", "Z")
th = J["Head"].lerp(J["Neck3"], 0.55) + Vector((0, -0.2, -0.1))
blob("ThroatPatch", th, (0.15, 0.06, 0.1), tail_white, rot=(math.radians(35), 0, 0), grp="coat", c=coll("Coat"))

# muzzle + skeleton (same construction as xray_v2, horse proportions adapted)
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
verts = [body.matrix_world @ v.co for v in me.vertices]
muzzle = max((v for v in verts if (v - J["Head"]).length < 1.6), key=lambda v: (v - J["Head"]).dot(Vector((0, -1, -0.5)).normalized()))
eyes = {}
for poly in me.polygons:
    mn = body.data.materials[poly.material_index].name if poly.material_index < len(body.data.materials) else ""
    if mn.startswith("Eye_Black"):
        cpos = body.matrix_world @ poly.center; eyes.setdefault("L" if cpos.x > 0 else "R", []).append(cpos)
eyes = {k: sum(v, Vector()) / len(v) for k, v in eyes.items()}
ev.to_mesh_clear()
spine = [J[n] for n in ("Neck3", "Neck2", "Neck1", "Torso3", "Torso2", "Torso") if n in J]
spine = [p + Vector((0, 0, 0.1)) for p in spine]
tube("Spine", spine, 0.05, bone_m)
for i in range(len(spine) - 1):
    for t in (0.25, 0.75): blob(f"Vert{i}_{t}", spine[i].lerp(spine[i + 1], t), (0.08, 0.08, 0.1), bone_m, sub=1)
sk0 = J["Head"]; sk1 = muzzle - (muzzle - J["Head"]).normalized() * 0.1; q = (sk1 - sk0).to_track_quat("Y", "Z")
sk = blob("Skull", sk0.lerp(sk1, 0.45), (0.13, (sk1 - sk0).length * 0.55, 0.13), bone_m, sub=2); sk.rotation_mode = "QUATERNION"; sk.rotation_quaternion = q
tube("NeckTop", [spine[0], sk0], 0.045, bone_m)
ys = [spine[3].y + (spine[-1].y - spine[3].y) * k / 7 for k in range(8)]
for i, y in enumerate(ys):
    sz = spine[3].lerp(spine[-1], i / 7).z; depth = 0.62 - 0.22 * abs(i - 2) / 5; half = 0.4 - 0.1 * abs(i - 2) / 5
    tube(f"Rib{i}", [Vector((math.sin(a) * half, y + 0.05 * (1 - math.cos(a)), sz - 0.05 - depth * (1 - math.cos(a)) / 2)) for a in [math.pi * (k / 14 - 1) for k in range(29)]], 0.026, bone_m, grp="ribs")
for s in ("L", "R"):
    for chain in (("FrontUpperLeg", "FrontLowerLeg", "FF"), ("BackUpperLeg", "BackLowerLeg", "FFB")):
        pts = [J[f"{n}.{s}"] for n in chain if f"{n}.{s}" in J]
        if len(pts) >= 2: tube(f"Leg{chain[0]}.{s}", pts, 0.045, bone_m)

# ---- stomach: four chambers (rumen, reticulum, omasum, abomasum) ----
bel = J["Torso2"].lerp(J["Torso"], 0.35) + Vector((0.1, 0, -0.55))
ch = [("Rumen", "#C96F7A", (0.32, 0.42, 0.28), Vector((0.02, 0.18, 0.02))), ("Reticulum", "#B3586A", (0.16, 0.16, 0.15), Vector((0.1, -0.3, -0.04))),
      ("Omasum", "#D98C8E", (0.14, 0.14, 0.14), Vector((0.16, -0.12, -0.2))), ("Abomasum", "#A5475A", (0.12, 0.26, 0.1), Vector((0.2, 0.12, -0.25)))]
for nm, hx, sz, off in ch: blob(nm, bel + off, sz, mat(hx, 0.45, emission=0.35), grp="stomach")

# ---- four-step car wash (focus2): conveyor + 4 arches: soap spray, side brushes, top roller, dryer ----
cw = coll("CarWash"); frame_m = emat("CW_frame", "#E9ECEF", 0.35); dark_m = mat("#3B4148", 0.5)
blue_m = emat("CW_blue", "#2F7FE0", 0.9); red_m = emat("CW_red", "#E0453A", 0.8); soap_m = emat("CW_soap", "#BFE6FF", 1.6)
leaf_m = emat("CW_leaf", "#5E9A3A", 0.6); vent_m = mat("#7C858F", 0.4)
L_ = 0.95; base = bel + Vector((0.06, -L_ / 2, -0.2))
def cwp(o, grp="carwash"): GROUPS[o.name] = grp; o.parent = root; return o
cwp(quad_box("CW_conveyor", (0.34, L_, 0.03), base + Vector((0, L_ / 2, 0)), dark_m, cw))
for k in range(9): cwp(quad_box(f"CW_slat{k}", (0.35, 0.012, 0.035), base + Vector((0, 0.05 + k * L_ / 9, 0.005)), frame_m, cw))
for st in range(4):
    yc = base.y + (st + 0.5) * L_ / 4
    for sx in (-0.19, 0.19): cwp(quad_box(f"CW_post{st}{sx}", (0.03, 0.03, 0.36), Vector((base.x + sx, yc, base.z + 0.18)), frame_m, cw))
    cwp(quad_box(f"CW_beam{st}", (0.41, 0.035, 0.035), Vector((base.x, yc, base.z + 0.36)), frame_m, cw))
    if st == 0:     # soap arch: nozzles + spray drops
        for k in range(5):
            cwp(cyl(f"CW_noz{k}", 0.012, 0.04, Vector((base.x - 0.14 + k * 0.07, yc, base.z + 0.33)), blue_m, cw))
            for dd in range(3): cwp(blob(f"CW_drop{k}{dd}", Vector((base.x - 0.14 + k * 0.07, yc + rnd.uniform(-0.02, 0.02), base.z + 0.28 - dd * 0.07)), (0.012, 0.012, 0.02), soap_m, sub=1, grp="carwash", c=cw))
    if st == 1:     # two vertical side brushes
        for sx in (-0.13, 0.13):
            for k in range(6): cwp(cyl(f"CW_brush{sx}{k}", 0.055, 0.045, Vector((base.x + sx, yc, base.z + 0.05 + k * 0.05)), blue_m if k % 2 else red_m, cw, v=12))
    if st == 2:     # horizontal top roller
        for k in range(6): cwp(cyl(f"CW_roll{k}", 0.06, 0.05, Vector((base.x - 0.125 + k * 0.05, yc, base.z + 0.25)), red_m if k % 2 else blue_m, cw, rot=(0, math.radians(90), 0), v=12))
    if st == 3:     # dryer hood with vents
        cwp(quad_box("CW_dryer", (0.36, 0.12, 0.08), Vector((base.x, yc, base.z + 0.3)), vent_m, cw, bevel=0.01))
        for k in range(4): cwp(quad_box(f"CW_vent{k}", (0.06, 0.1, 0.01), Vector((base.x - 0.12 + k * 0.08, yc, base.z + 0.255)), dark_m, cw))
for k in range(4):  # the "food": leaves riding through the stations
    cwp(blob(f"CW_leafpile{k}", Vector((base.x, base.y + (k + 0.5) * L_ / 4 - 0.04, base.z + 0.06)), (0.09, 0.07, 0.035), leaf_m, sub=1, grp="carwash", c=cw))

# ---- satellite dishes in the ears (focus for "head") ----
dish_m = emat("Dish", "#EEF0F2", 0.45); arm_m = mat("#9AA3AC", 0.35, emission=0.1)
for s, sgn in (("L", 1), ("R", -1)):
    e2, e4 = J.get(f"Ear2.{s}"), J.get(f"Ear4.{s}")
    if not e2: continue
    ctr = e2.lerp(e4, 0.5); axis = Vector((sgn * 0.55, -0.75, 0.3)).normalized()
    bm = bmesh.new()   # paraboloid bowl
    rings, segs, R, depth = 6, 20, 0.17, 0.07
    vs = [[bm.verts.new((R * (i / rings) * math.cos(2 * math.pi * j / segs), R * (i / rings) * math.sin(2 * math.pi * j / segs), depth * (i / rings) ** 2)) for j in range(segs)] for i in range(1, rings + 1)]
    cv = bm.verts.new((0, 0, 0))
    for j in range(segs): bm.faces.new((cv, vs[0][j], vs[0][(j + 1) % segs]))
    for i in range(rings - 1):
        for j in range(segs): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][(j + 1) % segs], vs[i][(j + 1) % segs]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.012)
    d = mesh_obj(f"Dish.{s}", bm, dish_m, X); d.location = ctr; d.rotation_mode = "QUATERNION"; d.rotation_quaternion = axis.to_track_quat("Z", "Y"); reg(d, "dishes")
    feed = ctr + axis * 0.14
    tube(f"DishArm.{s}", [ctr + axis * 0.02, feed], 0.012, arm_m, grp="dishes")
    o = blob(f"DishLNB.{s}", feed, (0.03, 0.03, 0.045), arm_m, sub=1, grp="dishes"); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = axis.to_track_quat("Z", "Y")
    tube(f"DishMount.{s}", [ctr - axis * 0.02, J["Head"] + Vector((sgn * 0.1, 0.05, 0.1))], 0.02, arm_m, grp="dishes")

# ---- glowing eyes (night) ----
if NIGHT:
    shine = emat("Eyeshine", "#E4F7C6", 90.0)
    for k, p in eyes.items(): blob(f"Eyeshine.{k}", p + Vector((0, -0.03, 0)), (0.05, 0.05, 0.05), shine, sub=2, grp="eyeshine", c=coll("Coat"))

for o in list(X.objects) + list(coll("Coat").objects) + list(coll("CarWash").objects): o.matrix_parent_inverse = root.matrix_world.inverted()
root.scale = (S, S, S)
if NIGHT: root.location = (0.3, -2.4, 0); root.rotation_euler.z = math.radians(-18)
bpy.context.view_layer.update()
H = coll("Hull")
for c in list(body.users_collection): c.objects.unlink(body)
H.objects.link(body)
for m in body.data.materials:
    if m: m.use_backface_culling = True
for o in coll("Coat").objects:
    for c in list(o.users_collection): c.objects.unlink(o)
    H.objects.link(o)      # tail/throat belong to the coat (hull)

def wc(names):
    pts = [bpy.data.objects[n].matrix_world @ Vector(c) for n in names for c in bpy.data.objects[n].bound_box]
    return sum(pts, Vector()) / len(pts)

if NIGHT:
    for n, g_ in GROUPS.items():
        if g_ not in ("coat", "eyeshine"): bpy.data.objects[n].hide_render = True
    tgt = wc(["Skull"]) + Vector((0, 0, -0.35))
    setlib.camera("Cam", (-1.75, -10.9, 1.5), tuple(tgt), lens=float(os.environ.get("LENS", "62")))
    sc.render.filepath = os.path.join(OUTDIR, "night.png"); bpy.ops.render.render(write_still=True); print("PASS night")
    sys.exit(0)

# ======================= X-RAY PASSES (as xray_v2) =======================
HULL = [body] + list(H.objects)
SET_ALL = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o not in HULL and o.name not in GROUPS]
INNER = [bpy.data.objects[n] for n, g_ in GROUPS.items() if g_ != "coat"]
orig = {o.name: list(o.data.materials) for o in HULL}
hold = bpy.data.materials.new("Holdout"); hold.use_nodes = True; nt = hold.node_tree; nt.nodes.clear()
nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
def freestyle(on):
    sc.render.use_freestyle = on
    if not on: return
    sc.render.line_thickness_mode = "ABSOLUTE"; fs = sc.view_layers[0].freestyle_settings
    for ls in list(fs.linesets): fs.linesets.remove(ls)
    ls = fs.linesets.new("Hull"); ls.select_by_collection = True; ls.collection = H; ls.select_by_visibility = True; ls.visibility = "VISIBLE"
    ls.select_by_edge_types = True
    for k in ("select_silhouette", "select_border", "select_external_contour"): setattr(ls, k, True)
    for k in ("select_crease", "select_contour", "select_material_boundary", "select_edge_mark"): setattr(ls, k, False)
    st = ls.linestyle; st.color = (1, 1, 1); st.thickness = LINE; st.thickness_position = "CENTER"; st.caps = "ROUND"; st.chaining = "PLAIN"
FEAT = ("Eye_", "Hooves")     # stay opaque in x-ray (ref 4 keeps the eye solid: anchors the head)
def show(set_on, hull_mode, inner):
    for o in SET_ALL: o.hide_render = not set_on
    for o in HULL:
        o.hide_render = hull_mode == "off"; o.visible_camera = hull_mode != "shadow"; o.visible_shadow = True
        for i, m in enumerate(orig[o.name]):
            if hull_mode == "feat": o.data.materials[i] = m if (m and m.name.startswith(FEAT)) else hold
            else: o.data.materials[i] = hold if hull_mode == "holdout" else m
    for o in INNER: o.hide_render = o.name not in inner
    sc.render.film_transparent = not set_on
SHOT = {"head": dict(focus=["dishes"], focus2=None, tgt=lambda: wc(["Skull"]) + Vector((0, 0.12, -0.02)), dir=(1.0, -0.45, 0.42), dist=1.1),
        "belly": dict(focus=["stomach"], focus2=["carwash"], tgt=lambda: wc(["Rumen", "Reticulum"]) + Vector((0, 0.05, 0.05)), dir=(1.0, -0.35, 0.22), dist=1.75)}
for shot in SHOTS:
    d = SHOT[shot]; tgt = d["tgt"](); dv = Vector(d["dir"]).normalized()
    for o in [o for o in bpy.data.objects if o.type == "CAMERA"]: bpy.data.objects.remove(o)
    setlib.camera("Cam", tuple(tgt + dv * d["dist"]), tuple(tgt), lens=35)
    f1 = {n for n, g_ in GROUPS.items() if g_ in d["focus"]}; f2 = {n for n, g_ in GROUPS.items() if d["focus2"] and g_ in d["focus2"]}
    ctx = {o.name for o in INNER} - f1 - f2
    passes = [("bg", True, "shadow", set(), False), ("hull", False, "shaded", set(), False), ("line", False, "holdout", set(), True),
              ("feat", False, "feat", set(), False), ("ctx", False, "off", ctx, False), ("focus", False, "off", f1, False)] + ([("focus2", False, "off", f2, False)] if f2 else [])
    for pn, so, hm, inn, fsw in passes:
        show(so, hm, inn); freestyle(fsw); sc.render.image_settings.color_mode = "RGBA"
        sc.render.filepath = os.path.join(OUTDIR, f"{shot}_{pn}.png"); bpy.ops.render.render(write_still=True); print("PASS", shot, pn, flush=True)
print("DONE")
