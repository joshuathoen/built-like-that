"""X-ray v2 (STYLEGUIDE §12): close shots of the Quaternius horse, rendered as separate passes so the look is
composited deterministically in tools/xray_comp.py:
  bg     scene without the animal (hull casts its shadow only, innards hidden)
  hull   the animal's normal skin alone (transparent film)          -> normal look + silhouette mask
  line   white Freestyle contour of the hull alone (hull = holdout)   -> contour
  ctx    skeleton and organs that are NOT explained in this shot      -> dimmed context
  focus  the explained part only                                      -> drawn in front of the bones
Blender -b -P set/scenes/xray_v2.py -- OUTDIR [shot,shot,...]     shots: head, chest, leg (default all)
Env: SAMPLES (default 64), LINE (contour px, default 9), GROUND (good|flat|asphalt)."""
import bpy, bmesh, sys, os, math, json
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
import setlib
from setlib import mat, coll, srgb
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
OUTDIR = args[0]; SHOTS = args[1].split(",") if len(args) > 1 else ["head", "chest", "leg"]
os.makedirs(OUTDIR, exist_ok=True)
LINE = float(os.environ.get("LINE", "9")); SAMPLES = int(os.environ.get("SAMPLES", "64"))
S = 0.40   # model units -> metres

setlib.clear_scene(); setlib.render_setup(samples=SAMPLES)
setlib.look_v2(samples=SAMPLES, wb_temp=6800, bloom=0.0, exposure=0.0)
sc = bpy.context.scene

# ---------- set ----------
setlib.hdri_world("kloofendal_48d_partly_cloudy_puresky", strength=1.0, rot_deg=150)
setlib.sun(40, float(os.environ.get("SUNAZ", "55")), energy=3.6, soft_deg=4.0)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); g = bpy.context.object; g.name = "Ground"
GROUND = os.environ.get("GROUND", "good")
gm = {"flat": lambda: mat("#B8A27C", rough=0.9, noise=0.12, noise_scale=0.6, color2="#A99269"),
      "asphalt": lambda: mat("asphalt", rough=0.85, noise=0.15, noise_scale=3.0)}.get(GROUND, lambda: setlib.lawn_mat(GROUND, stripes=False))()
g.data.materials.append(gm)
SETOBJ = [g]
setlib.wood_fence("Fence", (-9, 5.5), (9, 5.5), height=1.3)
for i, (x, y, h, k) in enumerate([(-7, 14, 8, "CommonTree_3"), (6, 18, 10, "CommonTree_1"), (12, 11, 7, "CommonTree_4"), (-15, 22, 11, "CommonTree_2")]):
    setlib.qtree(f"Tree{i}", k, (x, y, 0), h)

# ---------- horse ----------
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets/models/quaternius/animals/Horse.glb"))
for o in list(bpy.data.objects):
    if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
root = bpy.data.objects["RootNode"]; arm = bpy.data.objects["AnimalArmature"]; body = bpy.data.objects["Horse"]
act = bpy.data.actions.get("AnimalArmature|Idle") or bpy.data.actions.get("Idle")
arm.animation_data_create(); arm.animation_data.action = act
if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
sc.frame_set(1); bpy.context.view_layer.update()
J = {pb.name: arm.matrix_world @ pb.head for pb in arm.pose.bones}

X = coll("Inner"); GROUPS = {}          # object name -> group (teeth, heart, frontleg_L, tendon, ...)
bone_m = mat("#DDD5C4", rough=0.6, emission=0.05); tooth_m = mat("#F1EEE8", rough=0.35, emission=0.12)
heart_m = mat("#D42A3A", rough=0.45, emission=0.5); lung_m = mat("#E2607A", rough=0.55, emission=0.4)
tendon_m = mat("#9DB8D2", rough=0.35, emission=0.25)

def reg(o, grp): GROUPS[o.name] = grp; return o
def tube(name, pts, r, m, grp="bone"):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 2
    cu.use_fill_caps = True; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(m); X.objects.link(o); return reg(o, grp)
def blob(name, loc, size, m, rot=(0, 0, 0), sub=2, grp="bone"):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.scale = size; o.rotation_euler = rot
    me.materials.append(m); X.objects.link(o); return reg(o, grp)
def cube(name, loc, size, m, quat=None, grp="bone"):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.12, segments=1, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.scale = size
    if quat: o.rotation_mode = "QUATERNION"; o.rotation_quaternion = quat
    me.materials.append(m); X.objects.link(o); return reg(o, grp)

dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
verts = [body.matrix_world @ v.co for v in me.vertices]
muzzle = max((v for v in verts if (v - J["Head"]).length < 2.2), key=lambda v: (v - J["Head"]).dot(Vector((0, -1, -0.6)).normalized()))
top_z = {}
for v in verts:
    k = round(v.y * 4) / 4; top_z[k] = max(top_z.get(k, -9), v.z)
ev.to_mesh_clear()

spine = [J["Neck3"], J["Neck2"], J["Neck1"], J["Torso3"], J["Torso2"], J["Torso"], J["Back"]]
spine = [Vector((0, p.y, min(p.z + 0.12, top_z.get(round(p.y * 4) / 4, p.z + 1) - 0.25))) for p in spine]
tube("Spine", spine, 0.07, bone_m)
for i in range(len(spine) - 1):
    for t in (0.2, 0.5, 0.8):
        blob(f"Vert{i}_{t}", spine[i].lerp(spine[i + 1], t), (0.11, 0.11, 0.13), bone_m, sub=1)

# skull with an open side window for the teeth: upper skull + lower jaw, teeth rows between them
sk0 = J["Head"] + (muzzle - J["Head"]) * 0.05; sk1 = muzzle - (muzzle - J["Head"]).normalized() * 0.12
ax = (sk1 - sk0); L_ = ax.length; axn = ax.normalized(); q = axn.to_track_quat("Y", "Z")
up = (q @ Vector((0, 0, 1))).normalized()
sk = blob("Skull", sk0.lerp(sk1, 0.42) + up * 0.08, (0.16, L_ * 0.52, 0.15), bone_m, sub=2); sk.rotation_mode = "QUATERNION"; sk.rotation_quaternion = q
jw = blob("Jaw", sk0.lerp(sk1, 0.55) - up * 0.24, (0.11, L_ * 0.5, 0.06), bone_m, sub=1); jw.rotation_mode = "QUATERNION"; jw.rotation_quaternion = q
for row, dz in (("U", -0.05), ("L", -0.17)):            # 6 cheek teeth per row (near side) + incisors at the tip
    for k in range(6):
        p = sk0.lerp(sk1, 0.30 + 0.075 * k) + up * dz + Vector((0.09, 0, 0))
        cube(f"Molar{row}{k}", p, (0.055, 0.06, 0.1), tooth_m, q, grp="teeth")
    for k in range(3):
        p = sk0.lerp(sk1, 0.98) + up * (dz + (0.02 if row == "U" else -0.02)) + Vector((-0.06 + 0.06 * k, 0, 0))
        cube(f"Incisor{row}{k}", p, (0.05, 0.045, 0.07), tooth_m, q, grp="teeth")
tube("NeckTop", [spine[0], sk0], 0.06, bone_m)
tube("Tail", [J["Back"] + Vector((0, 0.1, 0.05))] + [J[f"Tail{i}"] for i in (1, 2, 3)], 0.045, bone_m)

ys = [spine[3].y + (spine[5].y - spine[3].y) * k / 8 for k in range(9)]
for i, y in enumerate(ys):
    sz = spine[3].lerp(spine[5], i / 8).z
    depth = 0.8 - 0.3 * abs(i - 3) / 5; half = 0.5 - 0.12 * abs(i - 3) / 5
    pts = [Vector((math.sin(a) * half, y + 0.06 * (1 - math.cos(a)), sz - 0.05 - depth * (1 - math.cos(a)) / 2)) for a in [math.pi * (k / 14 - 1) for k in range(29)]]
    tube(f"Rib{i}", pts, 0.035, bone_m, grp="ribs")
blob("Pelvis", Vector((0, J["Back"].y - 0.05, J["Back"].z - 0.28)), (0.42, 0.42, 0.2), bone_m, rot=(math.radians(25), 0, 0))

for s in ("L", "R"):
    sh, upl, lo, ft = J[f"FrontShoulder.{s}"], J[f"FrontUpperLeg.{s}"], J[f"FrontLowerLeg.{s}"], J[f"FF.{s}"]
    gl = f"frontleg_{s}"
    blob(f"Scapula.{s}", sh.lerp(spine[3], 0.45) + Vector((0.12 * (1 if s == "L" else -1), 0.05, 0)), (0.04, 0.14, 0.3), bone_m, rot=(math.radians(-20), 0, 0), grp="scapula")
    tube(f"FrontLeg.{s}", [upl, lo, ft + Vector((0, 0, 0.05))], 0.06, bone_m, grp=gl)
    for p in (upl, lo): blob(f"FJ{s}{p.z:.2f}", p, (0.1, 0.1, 0.1), bone_m, sub=1, grp=gl)
    blob(f"Hoof.{s}", ft + Vector((0, -0.02, 0.02)), (0.1, 0.12, 0.06), bone_m, sub=1, grp=gl)
    # tendons: two flexor tendons behind the cannon bone, one extensor in front
    sgn = 1 if s == "L" else -1
    for nm, off, r in (("FlexA", 0.10, 0.017), ("FlexB", 0.14, 0.014), ("Ext", -0.085, 0.012)):
        tube(f"Tendon{nm}.{s}", [lo + Vector((0, off, 0.18)), lo.lerp(ft, 0.5) + Vector((0, off * 0.95, 0)), ft + Vector((0, off * 0.7, 0.13)), ft + Vector((0, off * 0.2, 0.04))], r, tendon_m, grp=f"tendon_{s}")
    bh, bu, bl, bf = J[f"BackLeg.{s}"], J[f"BackUpperLeg.{s}"], J[f"BackLowerLeg.{s}"], J[f"FFB.{s}"]
    tube(f"BackLeg.{s}", [bh, bu, bl, bf + Vector((0, 0, 0.05))], 0.065, bone_m)
    for p in (bh, bu, bl): blob(f"BJ{s}{p.z:.2f}", p, (0.11, 0.11, 0.11), bone_m, sub=1)

chest = Vector((0.12, J["FrontUpperLeg.L"].y + 0.3, J["FrontUpperLeg.L"].z - 0.12))
blob("Heart", chest, (0.24, 0.26, 0.31), heart_m, rot=(math.radians(-20), 0, math.radians(10)), grp="heart")
for s, x in (("L", 0.24), ("R", -0.24)):
    blob(f"Lung.{s}", Vector((x, chest.y + 0.6, chest.z + 0.42)), (0.18, 0.5, 0.26), lung_m, rot=(math.radians(-8), 0, 0), grp="lung")

for o in X.objects: o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
root.scale = (S, S, S); bpy.context.view_layer.update()
H = coll("Hull")
for c in list(body.users_collection): c.objects.unlink(body)
H.objects.link(body)
for m in body.data.materials:
    if m: m.use_backface_culling = True

# ---------- passes ----------
def wpos(name): return bpy.data.objects[name].matrix_world.translation.copy()
def wcenter(names):
    pts = [bpy.data.objects[n].matrix_world @ Vector(c) for n in names for c in bpy.data.objects[n].bound_box]
    return sum(pts, Vector()) / len(pts)
SET_ALL = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE") and o != body and o.name not in GROUPS]
INNER = [bpy.data.objects[n] for n in GROUPS]
orig_mats = list(body.data.materials)
hold = bpy.data.materials.new("Holdout"); hold.use_nodes = True; nt = hold.node_tree; nt.nodes.clear()
ho = nt.nodes.new("ShaderNodeHoldout"); mo = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(ho.outputs[0], mo.inputs[0])

def setup_freestyle(on):
    sc.render.use_freestyle = on
    if not on: return
    sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.0
    fs = sc.view_layers[0].freestyle_settings
    for ls in list(fs.linesets): fs.linesets.remove(ls)
    ls = fs.linesets.new("HullContour"); ls.select_by_collection = True; ls.collection = H
    ls.select_by_visibility = True; ls.visibility = "VISIBLE"; ls.select_by_edge_types = True
    for k in ("select_silhouette", "select_border", "select_external_contour"): setattr(ls, k, True)
    for k in ("select_crease", "select_contour", "select_material_boundary", "select_edge_mark"): setattr(ls, k, False)
    st = ls.linestyle; st.color = (1, 1, 1); st.alpha = 1.0; st.thickness = LINE
    st.thickness_position = "CENTER"; st.caps = "ROUND"; st.chaining = "PLAIN"; st.use_same_object = True

def show(set_on, hull_mode, inner_names):
    """hull_mode: 'off' | 'shadow' (shadow caster only) | 'shaded' | 'holdout'"""
    for o in SET_ALL: o.hide_render = not set_on
    body.hide_render = hull_mode == "off"
    body.visible_camera = hull_mode != "shadow"; body.visible_shadow = True
    for i, m in enumerate(orig_mats): body.data.materials[i] = hold if hull_mode == "holdout" else m
    for o in INNER: o.hide_render = o.name not in inner_names
    sc.render.film_transparent = not set_on

SHOT_DEF = {   # focus groups, camera target, view direction (from target to eye), distance (m), lens
    "head":  dict(focus=["teeth"], ctx_skip=[], tgt=lambda: wcenter([n for n, g_ in GROUPS.items() if g_ == "teeth"]) + Vector((0, 0.12, -0.18)),
                  dir=(1.0, -0.5, 0.28), dist=1.45, lens=35),
    "chest": dict(focus=["heart"], ctx_skip=[], tgt=lambda: wpos("Heart") + Vector((0, 0.15, -0.12)),
                  dir=(1.0, -0.38, 0.30), dist=2.45, lens=35),
    "leg":   dict(focus=["frontleg_L", "tendon_L"], ctx_skip=[], tgt=lambda: wcenter(["FrontLeg.L"]) + Vector((0, 0.05, 0.02)),
                  dir=(1.0, -0.42, 0.22), dist=1.65, lens=35),
}
meta = {}
for shot in SHOTS:
    d = SHOT_DEF[shot]; tgt = d["tgt"](); dv = Vector(d["dir"]).normalized()
    for o in [o for o in bpy.data.objects if o.type == "CAMERA"]: bpy.data.objects.remove(o)
    setlib.camera("Cam", tuple(tgt + dv * d["dist"]), tuple(tgt), lens=d["lens"])
    focus = {n for n, g_ in GROUPS.items() if g_ in d["focus"]}; ctx = set(GROUPS) - focus
    passes = [("bg", True, "shadow", set(), False), ("hull", False, "shaded", set(), False), ("line", False, "holdout", set(), True),
              ("ctx", False, "off", ctx, False), ("focus", False, "off", focus, False)]
    only = os.environ.get("PASSES"); tag = os.environ.get("TAG", "")
    for pname, set_on, hm, inner, fsw in passes:
        if only and pname not in only.split(","): continue
        show(set_on, hm, inner); setup_freestyle(fsw)
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.filepath = os.path.join(OUTDIR, f"{shot}_{pname}{tag}.png")
        bpy.ops.render.render(write_still=True); print("PASS", shot, pname, flush=True)
    meta[shot] = dict(focus=sorted(d["focus"]), cam=[round(v, 3) for v in (tgt + dv * d["dist"])], tgt=[round(v, 3) for v in tgt])
json.dump(meta, open(os.path.join(OUTDIR, "meta.json"), "w"), indent=1)
print("DONE", OUTDIR)
