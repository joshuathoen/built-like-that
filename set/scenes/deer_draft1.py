"""Deer rough cut 1 (29.11.2026): animated version of the v4 test scene, choreography from episodes/deer/plan_draft1.py.
blender -b -P set/scenes/deer_draft1.py -- OUTDIR F0 F1 [STEP]
  env SETV=night|day (which set to build; frames outside that set are skipped), SAMPLES (16), RES (540x960),
      PREVIEW=1 (beauty only, for camera checks)
Per frame: beauty pass (normal look) or, inside an x-ray segment, the passes bg, hull, feat, ctx, focus, focus2
(the contour line is drawn from the hull alpha in tools/deer_comp.py, no Freestyle). Also writes fNNNNN.json with the
screen position (1080x1920 space) of every anchor. Existing files are skipped (resumable).
The buck keeps the Idle pose of frame 1 (inner parts are parented to the root, not to bones); only the tail bone moves."""
import bpy, bmesh, sys, os, math, json, random
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
sys.path.insert(0, os.path.join(ROOT, "episodes", "deer"))
import setlib, plan_draft1 as P
from setlib import mat, coll, srgb
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.object_utils import world_to_camera_view

args = sys.argv[sys.argv.index("--") + 1:]
OUTDIR = args[0]; F0, F1 = int(args[1]), int(args[2]); STEP = int(args[3]) if len(args) > 3 else 1
os.makedirs(OUTDIR, exist_ok=True)
SETV = os.environ.get("SETV", "night"); NIGHT = SETV == "night"
SAMPLES = int(os.environ.get("SAMPLES", "16")); PREVIEW = bool(os.environ.get("PREVIEW"))
RW, RH = (int(v) for v in os.environ.get("RES", "540x960").split("x"))
S = 0.40
rnd = random.Random(7)

setlib.clear_scene(); setlib.render_setup(res=(RW, RH), samples=SAMPLES)
setlib.look_v2(samples=SAMPLES, wb_temp=None, bloom=0.12 if NIGHT else 0.0, exposure=0.0)
sc = bpy.context.scene

def emat(name, hexc, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(hexc); b.inputs["Emission Color"].default_value = srgb(hexc)
    b.inputs["Emission Strength"].default_value = strength; b.inputs["Roughness"].default_value = 0.4; return m
def set_emit(m, v): next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = v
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
def cyl(name, r, h, loc, m, c, rot=(0, 0, 0), v=16, r2=None):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=v, radius1=r, radius2=r if r2 is None else r2, depth=h)
    o = mesh_obj(name, bm, m, c); o.location = loc; o.rotation_euler = rot; return o

# ======================= SET =======================
V = Vector((-0.93, 0.37, 0)).normalized(); Pp = Vector((0.37, 0.93, 0)).normalized()
car_parts, head_lights = [], []
if NIGHT:
    w = sc.world or bpy.data.worlds.new("World"); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); bg.inputs["Color"].default_value = srgb("#16202E"); bg.inputs["Strength"].default_value = 0.6
    setlib.sun(25, 150, energy=0.25, soft_deg=2.0, color=(0.6, 0.7, 1.0))
    fl = bpy.data.lights.new("MoonFill", "AREA"); fl.energy = 260; fl.size = 4.0; fl.color = (0.62, 0.72, 1.0)
    fo = bpy.data.objects.new("MoonFill", fl); sc.collection.objects.link(fo); fo.location = (5.5, 1.5, 3.2)
    fo.rotation_euler = (Vector((0.25, -0.6, 1.1)) - Vector(fo.location)).to_track_quat("-Z", "Y").to_euler()
    gnd = mat("#3A3426", rough=0.95, noise=0.3, noise_scale=0.8, color2="#2C281C")
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -0.01)); bpy.context.object.data.materials.append(gnd)
    road = coll("Road")
    quad_box("Asphalt", (7.0, 140, 0.02), (0, 0, 0.0), mat("asphalt", 0.8, 0.12, 4.0), road)
    for k in range(-30, 30): quad_box(f"Dash{k}", (0.12, 3.0, 0.005), (0, k * 9.0, 0.012), mat("#C9A43A", 0.6), road)
    for x in (-3.3, 3.3): quad_box(f"Edge{x}", (0.12, 140, 0.005), (x, 0, 0.012), mat("#D8D6CF", 0.6), road)
    for i in range(22):
        side = -1 if i % 2 else 1; y = -48 + i * 5.5 + rnd.uniform(-1.5, 1.5)
        setlib.qtree(f"NTree{i}", f"CommonTree_Autumn_{1 + i % 5}", (side * rnd.uniform(6.5, 11), y, 0), rnd.uniform(7, 11))
    bpy.ops.mesh.primitive_cube_add(size=1); hz = bpy.context.object; hz.name = "Haze"; hz.scale = (24, 80, 8); hz.location = (0, -15, 4)
    vm = bpy.data.materials.new("HazeVol"); vm.use_nodes = True; vn = vm.node_tree; vn.nodes.clear()
    pv = vn.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Density"].default_value = 0.036; pv.inputs["Color"].default_value = srgb("#C8D2DC")
    vo = vn.nodes.new("ShaderNodeOutputMaterial"); vn.links.new(pv.outputs[0], vo.inputs["Volume"]); hz.data.materials.append(vm)
    for attr, val in (("volumetric_tile_size", "4"), ("volumetric_samples", 32), ("volumetric_end", 60.0), ("use_volumetric_shadows", True)):
        try: setattr(sc.eevee, attr, val)
        except Exception as e: print("VOL", attr, e)
    car = coll("Car"); body_m = mat("#23282E", rough=0.3); bez_m = mat("#15181B", rough=0.25)
    lens_m = emat("HeadlightLens", "#FFF3DC", 9.0); core_m = emat("HeadlightCore", "#FFFFFF", 40.0)
    CY = -9.6
    car_parts += [quad_box("CarBody", (1.85, 4.5, 0.72), (0, CY, 0.62), body_m, car, bevel=0.12),
                  quad_box("CarCabin", (1.6, 2.2, 0.62), (0, CY - 0.4, 1.28), body_m, car, bevel=0.15),
                  quad_box("Windshield", (1.5, 0.05, 0.5), (0, CY + 0.72, 1.3), mat("#0E1216", 0.1), car, rot=(math.radians(35), 0, 0)),
                  quad_box("Grille", (0.7, 0.04, 0.16), (0, CY + 2.26, 0.62), bez_m, car, bevel=0.02)]
    for sx in (-0.62, 0.62):
        car_parts += [quad_box(f"Bezel{sx}", (0.42, 0.05, 0.2), (sx, CY + 2.255, 0.74), bez_m, car, bevel=0.04),
                      quad_box(f"Lens{sx}", (0.36, 0.04, 0.14), (sx, CY + 2.28, 0.74), lens_m, car, bevel=0.04),
                      cyl(f"Core{sx}", 0.04, 0.02, (sx + 0.08 * (1 if sx > 0 else -1), CY + 2.30, 0.74), core_m, car, rot=(math.radians(90), 0, 0), v=16)]
        ld = bpy.data.lights.new(f"Head{sx}", "SPOT"); ld.energy = 3800; ld.spot_size = math.radians(24); ld.spot_blend = 0.25
        ld.color = (1.0, 0.96, 0.88); ld.shadow_soft_size = 0.05
        lo = bpy.data.objects.new(f"Head{sx}", ld); sc.collection.objects.link(lo); lo.location = (sx, CY + 2.36, 0.74)
        lo.rotation_euler = Vector((-sx * 0.05, 1.0, 0.0)).to_track_quat("-Z", "Y").to_euler()
        car_parts.append(lo); head_lights.append(ld)
    car_rig = bpy.data.objects.new("CarRig", None); sc.collection.objects.link(car_rig)
    for o in car_parts: o.parent = car_rig
else:
    setlib.hdri_world("kloofendal_48d_partly_cloudy_puresky", strength=0.55, rot_deg=200)
    setlib.sun(13, 55, energy=4.2, soft_deg=3.0, color=(1.0, 0.70, 0.45))
    g = mat("#857547", rough=0.95, noise=0.35, noise_scale=0.7, color2="#6A5F38")
    bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, 0)); bpy.context.object.data.materials.append(g)
    leaves = coll("Leaves"); lm = [mat(h, 0.8) for h in ("#B5651D", "#C8782E", "#8E3B1F", "#C99A3E", "#6B4226")]
    bm = bmesh.new()
    for i in range(2600):
        r = 10 * math.sqrt(rnd.random()); a = rnd.uniform(0, 2 * math.pi); s = rnd.uniform(0.035, 0.07)
        cx, cy = r * math.cos(a), r * math.sin(a); rz = rnd.uniform(0, math.pi)
        vs = [bm.verts.new((cx + s * math.cos(rz + k * math.pi / 2) * (1 if k % 2 else 0.55), cy + s * math.sin(rz + k * math.pi / 2) * (1 if k % 2 else 0.55), 0.004 + rnd.uniform(0, 0.01))) for k in range(4)]
        f = bm.faces.new(vs); f.material_index = i % 5
    mesh_obj("LeafLitter", bm, lm, leaves)
    fence_c = V * 7.5
    setlib.wood_fence("Fence", tuple((fence_c - Pp * 11)[:2]), tuple((fence_c + Pp * 11)[:2]), height=1.3)
    for i in range(18):
        p = V * rnd.uniform(9.5, 16) + Pp * rnd.uniform(-9, 9)
        kind = f"CommonTree_Autumn_{1 + i % 5}" if i % 4 else f"BirchTree_{1 + i % 5}"
        setlib.qtree(f"Tree{i}", kind, (p.x, p.y, 0), rnd.uniform(7, 11))
    for i in range(10):   # trees on the other side too: the tail and belly shots look the other way
        p = -V * rnd.uniform(9, 15) + Pp * rnd.uniform(-10, 10)
        setlib.qtree(f"TreeB{i}", f"CommonTree_Autumn_{1 + i % 5}" if i % 3 else f"BirchTree_{1 + i % 5}", (p.x, p.y, 0), rnd.uniform(7, 11))
    fl = bpy.data.lights.new("DayFill", "AREA"); fl.energy = 900; fl.size = 6.0; fl.color = (1.0, 0.95, 0.88)   # camera-side fill
    fo = bpy.data.objects.new("DayFill", fl); sc.collection.objects.link(fo); fo.location = (6.0, -1.0, 4.5)
    fo.rotation_euler = (Vector((0, 0, 1.0)) - Vector(fo.location)).to_track_quat("-Z", "Y").to_euler()
    hp = V * 42 + Pp * 9
    setlib.ranch_house("House", hp.x - 8, hp.x + 8, hp.y - 4, depth=9.0)

# ======================= DEER (as deer_v4) =======================
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets/models/quaternius/animals/Stag.glb"))
for o in list(bpy.data.objects):
    if o.name.startswith(("Icosphere", "Stag_Horns")): bpy.data.objects.remove(o)
root = bpy.data.objects["RootNode"]; arm = bpy.data.objects["AnimalArmature"]; body = bpy.data.objects["Stag"]
act = bpy.data.actions.get("AnimalArmature|Idle") or bpy.data.actions.get("Idle")
arm.animation_data_create(); arm.animation_data.action = act
if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
sc.frame_set(1); bpy.context.view_layer.update()
J = {pb.name: arm.matrix_world @ pb.head for pb in arm.pose.bones}
for m in body.data.materials:
    if m and m.name == "Material.011": m.name = "Eye_Stag"
    elif m and m.name == "Material.001": m.name = "Hooves_Stag"
COAT = {"Material": "#8C5A38", "Material.010": "#5A3B27", "Material.003": "#EDE7DC", "Hooves_Stag": "#2A2622", "Eye_Stag": "#0E0C0A"}
for m in body.data.materials:
    if not m: continue
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Metallic"].default_value = 0.0
    b.inputs["Roughness"].default_value = 0.85
    key = m.name if m.name in COAT else m.name.split(".")[0]
    if key in COAT:
        for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
        b.inputs["Base Color"].default_value = srgb(COAT[key])
X = coll("Inner"); GROUPS = {}; ANCH = {}
def reg(o, grp): GROUPS[o.name] = grp; o.parent = root; return o
def anchor(name, loc):
    e = bpy.data.objects.new(f"A_{name}", None); sc.collection.objects.link(e); e.location = loc; e.parent = root; ANCH[name] = e; return e
bone_m = mat("#DDD5C4", rough=0.6, emission=0.05)
def tube(name, pts, r, m, grp="bone", c=X):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(m); c.objects.link(o); return reg(o, grp)
def blob(name, loc, size, m, rot=(0, 0, 0), sub=2, grp="bone", c=X):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    o = mesh_obj(name, bm, m, c); o.location = loc; o.scale = size; o.rotation_euler = rot; return reg(o, grp)

tail_top = mat("#7A4626", 0.85); tail_white = emat("TailWhite", "#F2EEE6", 0.0); throat_m = mat("#F2EEE6", 0.8)
tb = J["Tail1"]; td = (J.get("Tail2", tb + Vector((0, 0.3, -0.3))) - tb).normalized()
TAILS = []
for nm, mm, dz in (("TailTop", tail_top, 0.05), ("TailUnder", tail_white, -0.04)):
    o = blob(nm, tb + td * 0.22 + Vector((0, 0, dz)), (0.13, 0.26, 0.07), mm, grp="coat", c=coll("Coat"))
    o.rotation_mode = "QUATERNION"; o.rotation_quaternion = td.to_track_quat("Y", "Z"); TAILS.append(o)
th = J["Head"].lerp(J["Neck3"], 0.55) + Vector((0, -0.2, -0.1))
blob("ThroatPatch", th, (0.15, 0.06, 0.1), throat_m, rot=(math.radians(35), 0, 0), grp="coat", c=coll("Coat"))

dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
verts = [body.matrix_world @ v.co for v in me.vertices]
muzzle = max((v for v in verts if (v - J["Head"]).length < 1.6), key=lambda v: (v - J["Head"]).dot(Vector((0, -1, -0.5)).normalized()))
eyes = {}
for poly in me.polygons:
    mn = body.data.materials[poly.material_index].name if poly.material_index < len(body.data.materials) else ""
    if mn.startswith("Eye_Stag"):
        cpos = body.matrix_world @ poly.center; eyes.setdefault("L" if cpos.x > 0 else "R", []).append(cpos)
EARS = {}
for v in me.vertices:
    p_ = body.matrix_world @ v.co
    if p_.z > 3.9 and abs(p_.x) > 0.28 and p_.y > -2.6: EARS.setdefault("L" if p_.x > 0 else "R", []).append(p_)
EARS = {k: sum(v, Vector()) / len(v) for k, v in EARS.items()}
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

# ---- stomach: four chambers ----
bel = J["Torso2"].lerp(J["Torso"], 0.35) + Vector((0.1, 0, -0.55))
ch = [("Rumen", "#C96F7A", (0.32, 0.42, 0.28), Vector((0.02, 0.18, 0.02))), ("Reticulum", "#B3586A", (0.16, 0.16, 0.15), Vector((0.1, -0.3, -0.04))),
      ("Omasum", "#D98C8E", (0.14, 0.14, 0.14), Vector((0.16, -0.12, -0.2))), ("Abomasum", "#A5475A", (0.12, 0.26, 0.1), Vector((0.2, 0.12, -0.25)))]
CHAMB = []
for nm, hx, sz, off in ch: CHAMB.append((blob(nm, bel + off, sz, mat(hx, 0.45, emission=0.35), grp="stomach"), sz))
anchor("rumen", bel + ch[0][3] + Vector((0.3, 0, 0.05)))

# ---- four-step car wash ----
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
    if st == 0:
        for k in range(5):
            cwp(cyl(f"CW_noz{k}", 0.012, 0.04, Vector((base.x - 0.14 + k * 0.07, yc, base.z + 0.33)), blue_m, cw))
            for dd in range(3): cwp(blob(f"CW_drop{k}{dd}", Vector((base.x - 0.14 + k * 0.07, yc + rnd.uniform(-0.02, 0.02), base.z + 0.28 - dd * 0.07)), (0.012, 0.012, 0.02), soap_m, sub=1, grp="carwash", c=cw))
    if st == 1:
        for sx in (-0.13, 0.13):
            for k in range(6): cwp(cyl(f"CW_brush{sx}{k}", 0.055, 0.045, Vector((base.x + sx, yc, base.z + 0.05 + k * 0.05)), blue_m if k % 2 else red_m, cw, v=12))
    if st == 2:
        for k in range(6): cwp(cyl(f"CW_roll{k}", 0.06, 0.05, Vector((base.x - 0.125 + k * 0.05, yc, base.z + 0.25)), red_m if k % 2 else blue_m, cw, rot=(0, math.radians(90), 0), v=12))
    if st == 3:
        cwp(quad_box("CW_dryer", (0.36, 0.12, 0.08), Vector((base.x, yc, base.z + 0.3)), vent_m, cw, bevel=0.01))
        for k in range(4): cwp(quad_box(f"CW_vent{k}", (0.06, 0.1, 0.01), Vector((base.x - 0.12 + k * 0.08, yc, base.z + 0.255)), dark_m, cw))
for k in range(4):
    cwp(blob(f"CW_leafpile{k}", Vector((base.x, base.y + (k + 0.5) * L_ / 4 - 0.04, base.z + 0.06)), (0.09, 0.07, 0.035), leaf_m, sub=1, grp="carwash", c=cw))
anchor("carwash", base + Vector((0.2, L_ * 0.5, 0.36)))

# ---- ears: funnels (organ) turning back, then satellite dishes (object) ----
dish_m = emat("Dish", "#EEF0F2", 0.45); arm_m = mat("#9AA3AC", 0.35, emission=0.1); funnel_m = emat("Funnel", "#E39AA0", 0.5)
FUNNELS = []
def bowl(name, R, depth, m, grp):
    bm = bmesh.new(); rings, segs = 6, 20
    vs = [[bm.verts.new((R * (i / rings) * math.cos(2 * math.pi * j / segs), R * (i / rings) * math.sin(2 * math.pi * j / segs), depth * (i / rings) ** 2)) for j in range(segs)] for i in range(1, rings + 1)]
    cv = bm.verts.new((0, 0, 0))
    for j in range(segs): bm.faces.new((cv, vs[0][j], vs[0][(j + 1) % segs]))
    for i in range(rings - 1):
        for j in range(segs): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][(j + 1) % segs], vs[i][(j + 1) % segs]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.012)
    return reg(mesh_obj(name, bm, m, X), grp)
for s, sgn in (("L", 1), ("R", -1)):
    if s not in EARS: continue
    ctr = EARS[s]; axis = Vector((sgn * 0.6, 0.55, 0.55)).normalized()
    d = bowl(f"Dish.{s}", 0.17, 0.07, dish_m, "dishes"); d.location = ctr; d.rotation_mode = "QUATERNION"; d.rotation_quaternion = axis.to_track_quat("Z", "Y")
    feed = ctr + axis * 0.14
    tube(f"DishArm.{s}", [ctr + axis * 0.02, feed], 0.012, arm_m, grp="dishes")
    o = blob(f"DishLNB.{s}", feed, (0.03, 0.03, 0.045), arm_m, sub=1, grp="dishes"); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = axis.to_track_quat("Z", "Y")
    tube(f"DishMount.{s}", [ctr - axis * 0.02, J["Head"] + Vector((sgn * 0.1, 0.05, 0.1))], 0.02, arm_m, grp="dishes")
    fn = bowl(f"Funnel.{s}", 0.13, 0.16, funnel_m, "funnels"); fn.location = ctr; fn.rotation_mode = "QUATERNION"
    FUNNELS.append((fn, Vector((sgn * 0.6, -0.55, 0.55)).normalized(), axis))
    if s == "L": anchor("dishes", ctr + axis * 0.06); anchor("ear", ctr)

# ---- eye: tapetum (mirror, organ) -> road reflector (object) ----
tap_m = emat("Tapetum", "#8FE3D0", 1.2); refl_m = emat("Reflector", "#F0A030", 2.2); bez2_m = mat("#3A3E44", 0.4)
if "L" in eyes:
    e = eyes["L"]
    tp = blob("Tapetum.L", e + Vector((-0.012, 0.0, 0.0)), (0.012, 0.075, 0.07), tap_m, grp="tapetum")
    ref = cyl("ReflectorBezel.L", 0.115, 0.02, e + Vector((0.01, 0, 0)), bez2_m, X, rot=(0, math.radians(90), 0), v=24); reg(ref, "reflector")
    rf = cyl("ReflectorLens.L", 0.095, 0.024, e + Vector((0.016, 0, 0)), refl_m, X, rot=(0, math.radians(90), 0), v=6); reg(rf, "reflector")   # hexagonal prism lens
    for k in range(6):
        a = k * math.pi / 3
        reg(cyl(f"ReflectorCell{k}.L", 0.026, 0.03, e + Vector((0.02, 0.05 * math.cos(a), 0.05 * math.sin(a))), emat(f"RC{k}", "#FFC66A", 3.0), X, rot=(0, math.radians(90), 0), v=6), "reflector")
    anchor("eye", e); anchor("reflector", e + Vector((0.02, 0, 0)))

# ---- antlers (as v4), on two rigs at the burrs: fall off, grow back ----
def taper(name, pts, r0, r1, m, grp, seed, sides=7, sub=5, bump=0.18):
    rr = random.Random(seed); P_ = []
    for i in range(len(pts) - 1):
        for k in range(sub): P_.append(pts[i].lerp(pts[i + 1], k / sub))
    P_.append(pts[-1]); n = len(P_); bm = bmesh.new(); rings = []
    for i, p in enumerate(P_):
        t = i / (n - 1); d = (P_[min(i + 1, n - 1)] - P_[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized(); b = d.cross(a).normalized()
        r = (r0 + (r1 - r0) * t ** 0.8) * (1 + rr.uniform(-bump, bump) * 0.6)
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * j / sides) + b * math.sin(2 * math.pi * j / sides)) * r * (1 + rr.uniform(-bump, bump))) for j in range(sides)])
    for i in range(n - 1):
        for j in range(sides): bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][(j + 1) % sides], rings[i][(j + 1) % sides]))
    tip = bm.verts.new(P_[-1] + (P_[-1] - P_[-2]).normalized() * r1 * 1.2)
    for j in range(sides): bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], tip))
    bm.faces.new(list(reversed(rings[0])))
    return reg(mesh_obj(name, bm, m, X), grp)
ant_m = mat("#D9CBAA", rough=0.7, noise=0.35, noise_scale=40, color2="#B9A684", emission=0.05)
hd = J["Head"]; ANT = {"L": [], "R": []}; BURR = {}
for s, sgn in (("L", 1), ("R", -1)):
    b0 = hd + Vector((sgn * 0.13, -0.17, 0.27)); BURR[s] = b0
    def Pt(x, y, z, b0=b0, sgn=sgn): return b0 + Vector((sgn * x, y, z))
    beam = [Pt(0, 0, 0), Pt(0.12, 0.10, 0.16), Pt(0.32, 0.14, 0.34), Pt(0.50, 0.02, 0.46), Pt(0.56, -0.22, 0.52), Pt(0.46, -0.48, 0.55), Pt(0.26, -0.66, 0.56)]
    ANT[s].append(taper(f"AntlerBeam.{s}", beam, 0.065, 0.022, ant_m, "antlers", seed=11 + sgn))
    ANT[s].append(taper(f"AntlerBrow.{s}", [Pt(0.05, 0.02, 0.06), Pt(0.07, -0.03, 0.17), Pt(0.07, -0.08, 0.26)], 0.036, 0.012, ant_m, "antlers", seed=21 + sgn))
    for k, (i, Lt) in enumerate(((3, 0.36), (4, 0.42), (5, 0.32))):
        q0 = beam[i]; ANT[s].append(taper(f"AntlerTine{k}.{s}", [q0, q0 + Vector((sgn * 0.03, -0.02, Lt * 0.6)), q0 + Vector((sgn * 0.02, -0.05, Lt))], 0.04, 0.012, ant_m, "antlers", seed=31 + 7 * k + sgn))
    ANT[s].append(blob(f"AntlerBurr.{s}", Pt(0, 0, 0.0), (0.075, 0.075, 0.04), ant_m, sub=1, grp="antlers"))
    if s == "L": anchor("antler_top", beam[4] + Vector((sgn * 0.02, -0.05, 0.42))); anchor("antlers", Pt(0.3, -0.2, 0.3))

# ---- car alarm unit at the tail (grows out of the tail) ----
alarm_red = emat("AlarmRed", "#E0453A", 0.5); alarm_body = mat("#3B4148", 0.45); alarm_white = emat("AlarmWhite", "#F4F1EA", 0.3)
ab = tb + td * 0.3 + Vector((0, 0, 0.12))
ALARMS = [blob("AlarmBox", ab, (0.12, 0.14, 0.07), alarm_body, sub=1, grp="alarm", c=X),
          blob("AlarmDome", ab + Vector((0, 0, 0.08)), (0.07, 0.07, 0.06), alarm_red, sub=2, grp="alarm", c=X),
          cyl("AlarmHorn", 0.05, 0.12, ab + Vector((0, 0.14, 0.0)), alarm_white, X, rot=(math.radians(90), 0, 0), v=14, r2=0.09)]
reg(ALARMS[2], "alarm")
anchor("tail", tb + td * 0.25); anchor("alarm", ab + Vector((0, 0, 0.1)))

# ---- other anchors ----
anchor("skull", sk.location.copy()); anchor("neck", J["Neck2"].copy()); anchor("mouth", muzzle - (muzzle - J["Head"]).normalized() * 0.08)

# ---- glowing eyes (night) ----
shine_m = emat("Eyeshine", "#E4F7C6", 140.0)
if NIGHT:
    for k, p in eyes.items(): blob(f"Eyeshine.{k}", p + Vector((0.025 * (1 if k == "L" else -1), -0.02, 0)), (0.07, 0.07, 0.07), shine_m, sub=2, grp="eyeshine", c=coll("Coat"))

for o in list(X.objects) + list(coll("Coat").objects) + list(coll("CarWash").objects) + list(ANCH.values()):
    o.matrix_parent_inverse = root.matrix_world.inverted()
root.scale = (S, S, S)
if NIGHT: root.location = (0.25, -0.6, 0); root.rotation_euler.z = math.radians(38)
bpy.context.view_layer.update()
H = coll("Hull")
for c in list(body.users_collection): c.objects.unlink(body)
H.objects.link(body)
for m in body.data.materials:
    if m: m.use_backface_culling = True
for o in coll("Coat").objects:
    for c in list(o.users_collection): c.objects.unlink(o)
    H.objects.link(o)

# antler rigs at the burrs (keep world transforms)
ANT_RIG = {}
for s in ("L", "R"):
    rg = bpy.data.objects.new(f"AntRig.{s}", None); sc.collection.objects.link(rg)
    rg.location = root.matrix_world @ BURR[s]; bpy.context.view_layer.update(); ANT_RIG[s] = (rg, rg.location.copy())
    for o in ANT[s]:   # anchors stay on the root: the camera target must not fall with the antlers
        mw = o.matrix_world.copy(); o.parent = rg; o.matrix_world = mw
# tail parts + alarm follow the Tail1 bone
pb_tail = arm.pose.bones["Tail1"]; pb_tail.rotation_mode = "XYZ"
for o in TAILS + ALARMS + [ANCH["tail"], ANCH["alarm"]]:
    mw = o.matrix_world.copy(); o.parent = arm; o.parent_type = "BONE"; o.parent_bone = "Tail1"; bpy.context.view_layer.update(); o.matrix_world = mw
ALARM_SC = {o.name: o.scale.copy() for o in ALARMS}
bpy.context.view_layer.update()
def tail_tip_z(ang):
    pb_tail.rotation_euler = (ang, 0, 0); bpy.context.view_layer.update()
    return (arm.matrix_world @ arm.pose.bones["Tail3"].tail).z
TAIL_SIGN = 1 if tail_tip_z(math.radians(70)) > tail_tip_z(math.radians(-70)) else -1
pb_tail.rotation_euler = (0, 0, 0)
FUN_SC = {}
NIGHT_LOOK = Vector((0.48, -1.23, 1.06))
print("SETUP done", SETV, "tail sign", TAIL_SIGN, flush=True)

# ======================= PASSES =======================
HULL = [body] + list(H.objects)
EXTERNAL = ("antlers", "eyeshine", "alarm")    # outside the body: drawn opaque, also in the x-ray look
SET_ALL = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o not in HULL and o.name not in GROUPS]
INNER = [bpy.data.objects[n] for n, g_ in GROUPS.items() if g_ != "coat"]
orig = {o.name: list(o.data.materials) for o in HULL}
hold = bpy.data.materials.new("Holdout"); hold.use_nodes = True; nt = hold.node_tree; nt.nodes.clear()
nt.links.new(nt.nodes.new("ShaderNodeHoldout").outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
FEAT = ("Eye_", "Hooves")
STATE = {}
def visible_external(o):
    g_ = GROUPS[o.name]
    if g_ == "eyeshine": return STATE.get("eyeshine", 0) > 0.5
    if g_ == "alarm": return STATE.get("alarm", 0) > 0.01
    if g_ == "antlers": return STATE.get("antlers_vis", True)
    return True
def show(set_on, hull_mode, inner, external):
    for o in SET_ALL: o.hide_render = not set_on
    for o in HULL:
        o.hide_render = hull_mode == "off"; o.visible_camera = hull_mode != "shadow"; o.visible_shadow = True
        for i, m in enumerate(orig[o.name]):
            if hull_mode == "feat": o.data.materials[i] = m if (m and m.name.startswith(FEAT)) else hold
            else: o.data.materials[i] = hold if hull_mode == "holdout" else m
    for o in INNER:
        g_ = GROUPS[o.name]
        o.hide_render = not ((g_ in EXTERNAL and external and visible_external(o)) or (g_ in inner))
    sc.render.film_transparent = not set_on

def apply_state(t):
    STATE.clear()
    # camera
    keys = P.cam_keys(t)
    def cam_at(k):
        tg = NIGHT_LOOK if k["tgt"] == "night_look" else ANCH[k["tgt"]].matrix_world.translation.copy()
        d = Vector(k["dir"]).normalized()
        if k["tgt"] != "night_look": d = root.matrix_world.to_3x3().normalized() @ d
        return tg, tg + d * k["dist"], k["lens"]
    pts = [(kt, cam_at(k)) for kt, k in keys]
    tgt = Vector(P.val([(kt, tuple(c[0])) for kt, c in pts], t)); pos = Vector(P.val([(kt, tuple(c[1])) for kt, c in pts], t))
    lens = P.val([(kt, c[2]) for kt, c in pts], t)
    drift = 0.004 * math.sin(t * 0.9) ; pos += Vector((drift, -drift, 0.6 * drift))
    cam.location = pos; cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    if NIGHT:
        car_rig.location.y = P.val(P.CAR_Y, t) - (-9.6)
        hw = P.val(P.HEADW, t)
        for ld in head_lights: ld.energy = hw
        set_emit(lens_m, 9.0 * hw / 3800); set_emit(core_m, 40.0 * hw / 3800)
        es = P.val(P.EYESHINE, t); set_emit(shine_m, max(es, 0.0)); STATE["eyeshine"] = 1.0 if es > 0.5 else 0.0
    else:
        k = P.val(P.FUNNEL_ROT, t)
        for fn, a0, a1 in FUNNELS: fn.rotation_quaternion = a0.lerp(a1, k).normalized().to_track_quat("Z", "Y")
        for (o, sz), tc in zip(CHAMB, P.CHAMBERS):
            kk = max(0.02, P.ramp(t, tc, 0.3)); o.scale = tuple(v * kk for v in sz)
        pb_tail.rotation_euler = (TAIL_SIGN * math.radians(80) * P.val(P.TAIL_UP, t), 0, 0)
        set_emit(tail_white, 6.0 * P.val(P.TAIL_FLASH, t))
        a = P.val(P.ALARM, t); STATE["alarm"] = a
        for o in ALARMS: o.scale = tuple(v * max(a, 0.001) for v in ALARM_SC[o.name])
        set_emit(alarm_red, 0.5 + 14.0 * P.alarm_blink(t)); set_emit(alarm_white, 0.3 + 4.0 * P.alarm_blink(t + 0.125))
        # antlers: fall off (gravity: ease-in drop with a tilt), hidden, then grow back from the burr
        d0, dd = P.ANTLER_DROP; g0, gd = P.ANTLER_GROW
        for s, sgn in (("L", 1), ("R", -1)):
            rg, home = ANT_RIG[s]
            if t < d0: rg.location = home; rg.scale = (1, 1, 1); rg.rotation_euler = (0, 0, 0); vis = True
            elif t < g0:
                u = min(1.0, (t - d0) / dd); fall = u * u
                rg.location = home + Vector((sgn * 0.12 * u, 0.05 * u, -(home.z - 0.12) * fall)); rg.rotation_euler = (0.5 * u, sgn * 1.1 * u, 0)
                rg.scale = (1, 1, 1); vis = t < g0 - 0.35
            else:
                u = P.ease((t - g0) / gd); rg.location = home; rg.rotation_euler = (0, 0, 0); k_ = max(0.02, u); rg.scale = (k_, k_, k_); vis = True
            STATE["antlers_vis"] = vis
    bpy.context.view_layer.update()

def anchors_px():
    out = {}
    for n, e in ANCH.items():
        p = world_to_camera_view(sc, cam, e.matrix_world.translation)
        out[n] = [round(p.x * 1080, 1), round((1 - p.y) * 1920, 1), round(p.z, 3)]
    return out

cam = setlib.camera("Cam", (3, 3, 2), (0, 0, 1), lens=30)
for f in range(F0, F1 + 1, STEP):
    t = f / P.FPS
    if P.segment(t) != SETV: continue
    seg, x, m = P.xray_state(t)
    names = ["beauty"] if (seg is None or PREVIEW) else ["bg", "hull", "feat", "ctx", "focus"] + (["focus2"] if m > 0 else [])
    if all(os.path.exists(f"{OUTDIR}/f{f:05d}_{n}.png") for n in names) and os.path.exists(f"{OUTDIR}/f{f:05d}.json"): continue
    apply_state(t)
    json.dump({"t": t, "anchors": anchors_px(), "passes": names, "alarm": STATE.get("alarm", 0)}, open(f"{OUTDIR}/f{f:05d}.json", "w"))
    for n in names:
        if n == "beauty":   show(True, "shaded", set(), True)
        elif n == "bg":     show(True, "shadow", set(), False)
        elif n == "hull":   show(False, "shaded", set(), False)
        elif n == "feat":   show(False, "feat", set(), True)
        elif n == "ctx":    show(False, "off", {"bone", "ribs"}, False)
        elif n == "focus":  show(False, "off", {seg["focus"]}, False)
        elif n == "focus2": show(False, "off", {seg["focus2"]}, False)
        sc.render.image_settings.color_mode = "RGBA" if n != "beauty" else "RGB"
        sc.render.filepath = f"{OUTDIR}/f{f:05d}_{n}.png"; bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(t, 2), names, flush=True)
print("DONE", SETV, F0, F1)
