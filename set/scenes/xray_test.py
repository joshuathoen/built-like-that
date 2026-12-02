"""X-ray test (STYLEGUIDE §12, pillar 2 "animals"): Quaternius horse (CC0) with a see-through hull, white
contour and a simplified skeleton plus heart/lungs inside. One still 1080x1920.
Blender -b -P set/scenes/xray_test.py -- OUT.png
Env: SAMPLES (default 64), ALPHA (hull opacity, default 0.32), RIM (rim glow strength, default 1.4),
LINE (freestyle contour px, default 7), MODE (xray|solid|problem)."""
import bpy, bmesh, sys, os, math
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
import setlib
from setlib import mat, coll, srgb
from mathutils import Vector

OUT = sys.argv[sys.argv.index("--") + 1]
ALPHA = float(os.environ.get("ALPHA", "0.55")); RIM = float(os.environ.get("RIM", "1.4"))
LINE = float(os.environ.get("LINE", "9")); MODE = os.environ.get("MODE", "xray")
S = 0.40   # model units -> metres (horse ~2.3 m to the ear tips)

setlib.clear_scene(); setlib.render_setup(samples=int(os.environ.get("SAMPLES", "64")))
setlib.look_v2(samples=int(os.environ.get("SAMPLES", "64")), wb_temp=6800, bloom=0.05, exposure=0.0)
sc = bpy.context.scene

# ---------- set: pasture with board fence, Quaternius trees, HDRI sky ----------
setlib.hdri_world("kloofendal_48d_partly_cloudy_puresky", strength=1.0, rot_deg=150)
setlib.sun(40, float(os.environ.get("SUNAZ", "55")), energy=3.6, soft_deg=4.0)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); g = bpy.context.object; g.name = "Ground"
GROUND = os.environ.get("GROUND", "good")  # good = green pasture (best contrast, tested vs flat sand and dry grass)
g.data.materials.append(mat("#8F7650", rough=0.9, noise=0.25, noise_scale=0.5, color2="#7A6244") if GROUND == "flat" else setlib.lawn_mat(GROUND, stripes=False))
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
J = {pb.name: arm.matrix_world @ pb.head for pb in arm.pose.bones}   # posed joints, model units, before scaling

# skeleton + organs, built in model units and parented to the root so they scale with the horse
X = coll("Inner")
bone_m = mat("#DDD5C4", rough=0.6, emission=0.05)
heart_m = mat("#D42A3A", rough=0.45, emission=0.5); lung_m = mat("#E2607A", rough=0.55, emission=0.4)

def tube(name, pts, r, m, sides=7):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1
    cu.use_fill_caps = True; sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    o = bpy.data.objects.new(name, cu); o.data.materials.append(m); X.objects.link(o); return o
def blob(name, loc, size, m, rot=(0, 0, 0), sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.scale = size; o.rotation_euler = rot
    me.materials.append(m); X.objects.link(o); return o
def joint(name, p, r): return blob(name, p, (r, r, r), bone_m, sub=1)

# muzzle tip = posed hull vertex furthest from the neck along the head direction
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
hd = (J["Head"] - J["Neck3"]).normalized()
verts = [body.matrix_world @ v.co for v in me.vertices]
muzzle = max((v for v in verts if (v - J["Head"]).length < 2.2), key=lambda v: (v - J["Head"]).dot(Vector((0, -1, -0.6)).normalized()))
top_z = {}
for v in verts:  # back line: highest hull z per y-slice, to keep the spine inside
    k = round(v.y * 4) / 4; top_z[k] = max(top_z.get(k, -9), v.z)
ev.to_mesh_clear()

# spine with vertebrae, skull, tail
spine = [J["Neck3"], J["Neck2"], J["Neck1"], J["Torso3"], J["Torso2"], J["Torso"], J["Back"]]
spine = [Vector((0, p.y, min(p.z + 0.12, top_z.get(round(p.y * 4) / 4, p.z + 1) - 0.25))) for p in spine]
tube("Spine", spine, 0.07, bone_m)
for i in range(len(spine) - 1):
    for t in (0.2, 0.5, 0.8):
        p = spine[i].lerp(spine[i + 1], t); blob(f"Vert{i}_{t}", p, (0.11, 0.11, 0.13), bone_m, sub=1)
print("HEAD", tuple(round(v, 2) for v in J["Head"]), "MUZZLE", tuple(round(v, 2) for v in muzzle), "NECK3", tuple(round(v, 2) for v in J["Neck3"]))
sk0 = J["Head"] + (muzzle - J["Head"]) * 0.05; sk1 = muzzle - (muzzle - J["Head"]).normalized() * 0.12
skull_d = sk1 - sk0; q = skull_d.to_track_quat("Y", "Z")
sk = blob("Skull", sk0.lerp(sk1, 0.5), (0.17, skull_d.length * 0.56, 0.2), bone_m, sub=2); sk.rotation_mode = "QUATERNION"; sk.rotation_quaternion = q
jw = blob("Jaw", sk0.lerp(sk1, 0.6) + Vector((0, 0.08, -0.17)), (0.12, skull_d.length * 0.38, 0.07), bone_m, sub=1); jw.rotation_mode = "QUATERNION"; jw.rotation_quaternion = q
tube("NeckTop", [spine[0], sk0], 0.06, bone_m)
tube("Tail", [J["Back"] + Vector((0, 0.1, 0.05))] + [J[f"Tail{i}"] for i in (1, 2, 3)], 0.045, bone_m)

# ribcage: arcs hanging from the thoracic spine
ys = [spine[3].y + (spine[5].y - spine[3].y) * k / 8 for k in range(9)]
for i, y in enumerate(ys):
    sz = spine[3].lerp(spine[5], i / 8).z
    depth = 0.8 - 0.3 * abs(i - 3) / 5; half = 0.5 - 0.12 * abs(i - 3) / 5
    pts = [Vector((math.sin(a) * half, y + 0.06 * (1 - math.cos(a)), sz - 0.05 - depth * (1 - math.cos(a)) / 2)) for a in [math.pi * (k / 14 - 1) for k in range(29)]]
    tube(f"Rib{i}", pts, 0.035, bone_m)
blob("Pelvis", Vector((0, J["Back"].y - 0.05, J["Back"].z - 0.28)), (0.42, 0.42, 0.2), bone_m, rot=(math.radians(25), 0, 0))

# legs: scapula -> upper -> lower -> hoof, both sides
for s in ("L", "R"):
    sh, up, lo, ft = J[f"FrontShoulder.{s}"], J[f"FrontUpperLeg.{s}"], J[f"FrontLowerLeg.{s}"], J[f"FF.{s}"]
    blob(f"Scapula.{s}", sh.lerp(spine[3], 0.45) + Vector((0.12 * (1 if s == "L" else -1), 0.05, 0)), (0.04, 0.14, 0.3), bone_m, rot=(math.radians(-20), 0, 0))
    tube(f"FrontLeg.{s}", [up, lo, ft + Vector((0, 0, 0.05))], 0.06, bone_m)
    for p in (up, lo): joint(f"FJ{s}{p.z:.2f}", p, 0.1)
    bh, bu, bl, bf = J[f"BackLeg.{s}"], J[f"BackUpperLeg.{s}"], J[f"BackLowerLeg.{s}"], J[f"FFB.{s}"]
    tube(f"BackLeg.{s}", [bh, bu, bl, bf + Vector((0, 0, 0.05))], 0.065, bone_m)
    for p in (bh, bu, bl): joint(f"BJ{s}{p.z:.2f}", p, 0.11)

# organs: heart between the front legs, lungs above it
chest = Vector((0.12, J["FrontUpperLeg.L"].y + 0.3, J["FrontUpperLeg.L"].z - 0.12))
blob("Heart", chest, (0.24, 0.26, 0.31), heart_m, rot=(math.radians(-20), 0, math.radians(10)))
for s, x in (("L", 0.24), ("R", -0.24)):
    blob(f"Lung.{s}", Vector((x, chest.y + 0.6, chest.z + 0.42)), (0.18, 0.5, 0.26), lung_m, rot=(math.radians(-8), 0, 0))

for o in X.objects: o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
root.scale = (S, S, S); root.rotation_euler.z = 0; bpy.context.view_layer.update()

# ---------- hull material: see-through skin, white rim, back faces culled ----------
H = coll("Hull")
for c in list(body.users_collection): c.objects.unlink(body)
H.objects.link(body)
if MODE == "xray" and hasattr(body, "visible_shadow"): body.visible_shadow = False   # hull must not darken the skeleton
for m in body.data.materials:
    if m is None or m.name.startswith("Eye"): continue
    nt = m.node_tree; L = nt.links; out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    m.use_backface_culling = True
    if MODE == "problem":   # ref-4 style problem state: whole animal flat red, opaque
        bsdf.inputs["Base Color"].default_value = srgb("#A8382F"); continue
    if MODE == "solid": continue
    if hasattr(m, "surface_render_method"): m.surface_render_method = os.environ.get("RMETH", "BLENDED")
    else: m.blend_method = "BLEND"
    if hasattr(m, "use_transparency_overlap"): m.use_transparency_overlap = False
    # desaturate the skin a little so the organs carry the colour
    c = bsdf.inputs["Base Color"].default_value
    lum = 0.3 * c[0] + 0.6 * c[1] + 0.1 * c[2]; SATB = float(os.environ.get("SATB", "1.5")); bsdf.inputs["Base Color"].default_value = tuple(max(0.0, min(1.0, 1.6 * (lum + SATB * (c[i] - lum)))) for i in range(3)) + (1,)
    print("HULLMAT", m.name, tuple(round(v, 3) for v in bsdf.inputs["Base Color"].default_value), [l.from_node.type for l in bsdf.inputs["Alpha"].links])
    for l in list(bsdf.inputs["Alpha"].links): L.remove(l)
    # one principled BSDF: alpha = ALPHA, raised towards 1 at grazing angles (rim), white rim emission
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.2
    ramp = nt.nodes.new("ShaderNodeMapRange"); ramp.inputs["From Min"].default_value = 0.5; ramp.inputs["From Max"].default_value = 0.92
    L.new(lw.outputs["Facing"], ramp.inputs["Value"])
    a = nt.nodes.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.inputs[1].default_value = 1 - ALPHA; a.inputs[2].default_value = ALPHA
    L.new(ramp.outputs["Result"], a.inputs[0]); L.new(a.outputs[0], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Color"].default_value = srgb("#F4F2EE")
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = RIM
    L.new(ramp.outputs["Result"], mul.inputs[0]); L.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
    L.new(bsdf.outputs[0], out.inputs["Surface"])
if MODE != "xray":
    for o in X.objects: o.hide_render = True

# ---------- white contour: Freestyle on the hull collection only ----------
if MODE == "xray" and LINE > 0:
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = 1.0
    vl = sc.view_layers[0]; fs = vl.freestyle_settings
    for ls in list(fs.linesets): fs.linesets.remove(ls)
    ls = fs.linesets.new("HullContour"); ls.select_by_collection = True; ls.collection = H
    ls.select_by_visibility = True; ls.visibility = "VISIBLE"
    ls.select_by_edge_types = True
    for k in ("select_silhouette", "select_border", "select_external_contour"): setattr(ls, k, True)
    for k in ("select_crease", "select_contour", "select_material_boundary", "select_edge_mark"): setattr(ls, k, False)
    lsty = ls.linestyle; lsty.color = srgb("#F4F2EE")[:3]; lsty.alpha = 0.85; lsty.thickness = LINE
    lsty.thickness_position = "CENTER"; lsty.caps = "ROUND"; lsty.chaining = "PLAIN"; lsty.use_same_object = True

# ---------- camera: 3/4 side view, horse fills ~75 % of the width ----------
bb = [body.matrix_world @ Vector(v) for v in body.bound_box]
ctr = Vector((sum(v.x for v in bb) / 8, sum(v.y for v in bb) / 8, sum(v.z for v in bb) / 8))
print("HORSE BBOX", [round(min(v[i] for v in bb), 2) for i in range(3)], [round(max(v[i] for v in bb), 2) for i in range(3)])
setlib.camera("Cam", (4.5, -2.6, 3.0), (ctr.x, ctr.y - 0.2, ctr.z - 0.35), lens=float(os.environ.get("LENS", "30")))
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
