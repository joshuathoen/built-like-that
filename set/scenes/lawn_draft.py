"""Episode 'lawn' - rough cut (draft 1). Whole video in one animated set, timed to the ElevenLabs word timestamps.
Blender -b -P set/scenes/lawn_draft.py -- OUT_PREFIX [stills=t1,t2,...]   (frames -> OUT_PREFIX####.png)
Env: SAMPLES (default 6), RES (default 50 = 540x960), FRAMES=a-b (subrange)."""
import bpy, sys, os, math, json, random
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
import importlib, setlib; importlib.reload(setlib)
from setlib import box, mat, coll, tex_mat, lawn_mat
from mathutils import Vector, Euler
args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]; STILLS = [float(v) for v in args[1].split("=")[1].split(",")] if len(args) > 1 else None
WORDS = json.load(open(os.path.join(ROOT, "episodes/lawn/words.json")))
FPS = 30
def W(i): return WORDS[i][1]                      # start time of word i
def F(t): return int(round(t * FPS)) + 1          # frame for time t
END_T = WORDS[-1][2] + 1.6

setlib.clear_scene(); setlib.render_setup()
setlib.look_v2(samples=int(os.environ.get("SAMPLES", "6")), wb_temp=7600, bloom=0.06, exposure=0.45)
sc = bpy.context.scene; sc.eevee.use_raytracing = False
sc.render.resolution_percentage = int(os.environ.get("RES", "50"))
sc.frame_start, sc.frame_end = 1, F(END_T)
setlib.hdri_world("kloofendal_48d_partly_cloudy_puresky", strength=0.5, bg_strength=1.0)
SUN_EL, SUN_AZ = 30.0, -5.0
sun = setlib.sun(elev=SUN_EL, azim=SUN_AZ, energy=7.5, soft_deg=3.0, color=(1.0, 0.84, 0.66))

# ---------------- keyframe helpers ----------------
def key(obj, path, t, value, idx=-1):
    setattr(obj, path, value) if idx < 0 else getattr(obj, path).__setitem__(idx, value)
    obj.keyframe_insert(path, frame=F(t), index=idx)
def keys(obj, path, pts):
    for t, v in pts: key(obj, path, t, v)
def kids(o): return [o] + [c for c in bpy.data.objects if c.parent == o] + [g for c in bpy.data.objects if c.parent == o for g in bpy.data.objects if g.parent == c]
def visible(objs, spans):
    """spans: list of (t_on, t_off). Hidden outside."""
    for o in objs:
        o.hide_render = True; o.keyframe_insert("hide_render", frame=0)
        for a, b in spans:
            o.hide_render = False; o.keyframe_insert("hide_render", frame=F(a))
            o.hide_render = True; o.keyframe_insert("hide_render", frame=F(b))
        o.hide_render = False  # build-time state irrelevant
        o.hide_render = True if spans[0][0] > 0 else False
def fcurves(idb):
    act = idb.animation_data.action
    try: return list(act.fcurves)
    except AttributeError:
        out = []
        for lay in act.layers:
            for st in lay.strips:
                for cb in st.channelbags: out += list(cb.fcurves)
        return out
def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; return e
def parent(objs, p):
    bpy.context.view_layer.update()
    for o in objs: o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted()
def flat(name, hexcol, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = setlib.srgb(hexcol); b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = setlib.srgb(hexcol); b.inputs["Emission Strength"].default_value = emit
    return m
def cyl(name, r, h, loc, m, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o
def sph(name, r, loc, m, seg=12):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object; o.name = name; o.data.materials.append(m); return o
def text(name, body, loc, size, m, rot=(math.radians(90), 0, 0)):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.extrude = 0.02; o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = rot
    cu.materials.append(m); return o
def curve(name, pts, bevel, m, res=2):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = bevel; cu.bevel_resolution = res
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(m); return o

# ---------------- set (v3 look, frontal layout: both houses fully in frame) ----------------
Y_FRONT, LAWN_Y0 = -1.0, -10.5
QREC = {"Green": setlib.foliage_mat("#3E6526", "#5A7A30"), "DarkGreen": setlib.foliage_mat("#2B4A1B", "#3F5F25"),
        "Wood": mat("q_wood", 0.9), "White": mat("q_birch", 0.8), "Black": mat("q_bark_dark", 0.9), "Berry": mat("q_berry", 0.7)}
setlib.street("Street", 160, 7.5, (0, -16.0, 0))
setlib.sidewalk("Sidewalk", 160, 1.5, (0, -11.25, 0))
box("Verge", (160, 1.4, 0.06), (0, -12.7, -0.03), mat("lawn_good"), coll("Street"), 0)
setlib.lawn("LawnYou", (9.1, 9.5), (-4.55, (LAWN_Y0 + Y_FRONT) / 2, 0), "lawn_shade", depth=2.6)
setlib.lawn("LawnNeighbor", (9.1, 9.5), (4.55, (LAWN_Y0 + Y_FRONT) / 2, 0), "lawn_good", depth=2.6)
box("Ground", (2000, 2000, 0.1), (0, 0, -0.4), mat("lawn_good"), coll("Ground"), 0)
setlib.lawn("LawnBack", (160, 60), (0, 29, -0.01), "lawn_good")
setlib.lawn("LawnAcross", (160, 40), (0, -39.8, 0), "lawn_good")
you = setlib.ranch_house("HouseYou", -10.6, -0.4, Y_FRONT, garage_side="left", garage_w=3.6, brick="brick_tan", roof="roof_a")
nb = setlib.ranch_house("HouseNeighbor", 0.4, 10.6, Y_FRONT, garage_side="right", garage_w=3.6, brick="brick_red", roof="roof_b")
for nm, h in (("You", you), ("Nb", nb)):
    gx = h["garage_center"][0]
    setlib.driveway(f"Drive{nm}", (3.0, abs(h["garage_front_y"] - LAWN_Y0) + 3.0), (gx, (h["garage_front_y"] + LAWN_Y0 - 3.0) / 2, 0.012))
# solid board fence (no gaps -> no striped shadow)
fence_m = mat("wood_fence", 0.9, 0.1, 20)
fence = box("Fence_solid", (0.08, 9.2, 1.2), (0, (LAWN_Y0 + 0.6 + Y_FRONT - 0.2) / 2, 0.6), fence_m, coll("Fence"), 0.01)
fence_caps = [box(f"Fence_post{k}", (0.14, 0.14, 1.3), (0, LAWN_Y0 + 0.6 + k * 2.3, 0.65), fence_m, coll("Fence"), 0.01) for k in range(5)]
FENCE_PIV = empty("FencePivot", (0, LAWN_Y0 + 0.6, 0)); parent([fence] + fence_caps, FENCE_PIV)
# beds with Quaternius trees used as round shrubs (crown only, trunk sunk below the mulch)
for nm, x0, x1 in (("You", -8.6, -0.6), ("Nb", 0.6, 8.6)):
    box(f"Bed{nm}", (x1 - x0, 1.3, 0.08), ((x0 + x1) / 2, Y_FRONT - 0.75, 0.02), mat("mulch", 0.95, 0.3, 14), coll("Beds"), 0.02)
    for k in range(4):
        setlib.qtree(f"Shrub{nm}{k}", "CommonTree_4", (x0 + 0.8 + k * (x1 - x0 - 1.6) / 3, Y_FRONT - 0.7, -1.55), 2.9, rot_z=k * 1.7, recolor=QREC)
setlib.ranch_house("HouseL", -28, -14.5, Y_FRONT, garage_side="right", brick="brick_red", roof="roof_b")
setlib.lawn("LawnL", (14, 9.5), (-21, (LAWN_Y0 + Y_FRONT) / 2, -0.005), "lawn_good")
setlib.ranch_house("HouseR", 14.5, 28, Y_FRONT, garage_side="left", brick="brick_tan", roof="roof_a")
setlib.lawn("LawnR", (14, 9.5), (21, (LAWN_Y0 + Y_FRONT) / 2, -0.005), "lawn_good")
for i, (x, side) in enumerate([(-24, "right"), (-6, "left"), (12, "right"), (30, "left")]):
    setlib.ranch_house(f"BG{i}", x - 7, x + 7, 27, garage_side=side, brick=["brick_red", "brick_tan"][i % 2], roof=["roof_a", "roof_b"][(i + 1) % 2])
for i, (x0, x1) in enumerate([(-28, -14.8), (-11.6, -0.15), (0.15, 11.6), (14.8, 28)]):
    setlib.backyard_fence(f"BYF{i}", x0, x1, 9.2, 19.0)
_rn = random.Random(11)
TREES = ["CommonTree_1", "CommonTree_1", "CommonTree_3", "CommonTree_4", "CommonTree_4", "BirchTree_2"]
for i, (cx, cy, n) in enumerate([(-27, 16, 2), (-10, 19, 3), (9, 17, 2), (25, 20, 3), (-42, 34, 4), (-12, 38, 4), (14, 40, 4), (42, 35, 4)]):
    for j in range(n):
        setlib.qtree(f"BGT{i}_{j}", _rn.choice(TREES), (cx + _rn.uniform(-7, 7), cy + _rn.uniform(-3, 3), 0), _rn.uniform(5.5, 8.5), rot_z=_rn.uniform(0, 6.28), recolor=QREC)
for i in range(60):
    setlib.qtree(f"BGF_T{i}", _rn.choice(TREES), (_rn.uniform(-90, 90), _rn.uniform(45, 110), 0), _rn.uniform(5.5, 9), rot_z=_rn.uniform(0, 6.28), recolor=QREC)
for i, x in enumerate([-50, 45]):
    setlib.ranch_house(f"BGF{i}", x - 7, x + 7, 52, garage_side="left", brick="brick_tan", roof="roof_b")

brick_tan = tex_mat("brick_tan", "brick_wall_001", tile=2.2, tint="#CDB497", tint_amt=0.6, tint_mode="MIX", sat=0.7, bright=1.3)
brick_red = tex_mat("brick_red", "brick_wall_001", tile=2.2, tint="#A9705A", tint_amt=0.45, tint_mode="MIX", sat=0.8, bright=1.25)
roof_grey = tex_mat("roof_grey", "grey_roof_01", tile=2.5, tint="#5A6472", tint_amt=0.35, sat=0.6)
roof_brown = tex_mat("roof_brown", "grey_roof_01", tile=2.5, tint="#7A5A42", tint_amt=0.55, sat=0.8)
concrete = tex_mat("concrete", "concrete_pavement", tile=2.0, sat=0.6, bright=1.15)
asphalt = tex_mat("asphalt", "asphalt_02", tile=4.0, sat=0.4, bright=0.9)
lawn_good, lawn_bad = lawn_mat("good"), lawn_mat("bad", stripes=False)
lawn_plain = lawn_mat("good", tile=2.3, stripes=False)
glass = flat("Glass", "#2B3540", 0.06)
mapping = {"_garage_door": mat("garage_door", 0.6), "_gd_line": mat("concrete", 0.7)}
for prefix, brick, roof in (("HouseYou", brick_tan, roof_grey), ("HouseNeighbor", brick_red, roof_brown),
                            ("HouseL", brick_red, roof_brown), ("HouseR", brick_tan, roof_grey)):
    mapping.update({f"{prefix}_garage_roof": roof, f"{prefix}_roof": roof, f"{prefix}_garage": brick, f"{prefix}_body": brick, f"{prefix}_slab": concrete})
for i in range(4):
    p = f"BG{i}"; brick, roof = ((brick_red, roof_grey), (brick_tan, roof_brown))[i % 2]
    mapping.update({f"{p}_garage_roof": roof, f"{p}_roof": roof, f"{p}_garage": brick, f"{p}_body": brick})
mapping.update({"_glass": glass, "Drive": concrete, "Sidewalk_slab": concrete, "Sidewalk_base": concrete, "_porch": concrete, "_step": concrete,
                "Street_asphalt": asphalt, "Street_curb": concrete, "LawnYou_grass": lawn_bad, "LawnNeighbor_grass": lawn_good,
                "_grass": lawn_plain, "Verge": lawn_plain, "Ground": lawn_plain})
setlib.retexture(mapping)

# ---------------- oak: broad spreading crown, front-left of your lawn; low sun puts its shadow on YOUR lawn ----------------
OAK_POS = Vector((-6.4, -9.8, 0))
oak = setlib.qtree("Oak", "CommonTree_1", OAK_POS, 7.6, rot_z=2.4, recolor=QREC, spread=1.9)
OAK_PIV = empty("OakPivot", OAK_POS); parent([oak], OAK_PIV)

# ---------------- characters (Quaternius, CC0) ----------------
FRUST = {"Head": (-22, 0, 0), "UpperArm.L": (15, 0, -70), "LowerArm.L": (0, 0, -125), "UpperArm.R": (-25, 0, 0)}
def char(name, outfit, loc, rot_deg, action="Idle", frame=12, pose=None):
    a = setlib.character(name, outfit, loc, math.radians(rot_deg), action, frame, pose=pose)
    bpy.context.view_layer.update(); return a
def bone_pos(arm, b, tail=True):
    pb = arm.pose.bones[b]; return arm.matrix_world @ (pb.tail if tail else pb.head)
col_props = coll("Props")
# 1) YOU with hose, frustrated (opening + water scene)
you_hose = char("YouHose", "Casual2", (-1.9, -5.6, 0), -35, "Idle_Gun_Pointing", 12, FRUST)
hand = bone_pos(you_hose, "Wrist.R"); fwd = hand - bone_pos(you_hose, "LowerArm.R", False); fwd.z = 0; fwd.normalize()
faucet = Vector(you["faucet_pos"]); mid = (faucet + hand) / 2; mid.z = 0.02
hose = curve("Hose", [faucet, faucet + Vector((-0.3, -0.5, -0.78)), mid + Vector((0.6, 0.6, 0)), hand - fwd * 0.35 + Vector((0, 0, -0.55)), hand], 0.018, mat("hose", 0.5))
water_m = flat("Water", "#A9DCF2", 0.05, 0.3)
drops = []
for k in range(7):  # single animated drops (loop every 14 frames)
    d = sph(f"Drop{k}", 0.028, hand, water_m, 8); drops.append(d)
    f0 = 1 + k * 2
    for fr, p in ((f0, hand + fwd * 0.05), (f0 + 6, hand + fwd * 0.4 + Vector((0, 0, -0.35))), (f0 + 13, Vector((hand.x, hand.y, 0.02)) + fwd * 0.7)):
        d.location = p; d.keyframe_insert("location", frame=fr)
    for fc in fcurves(d): fc.modifiers.new("CYCLES")
wet = sph("WetSpot", 0.3, Vector((hand.x, hand.y, 0.0)) + fwd * 0.7, mat("earth_dark", 0.2)); wet.scale = (1, 0.8, 0.03)
# 2) NEIGHBOR in lounge chair with mug
CX, CY = 3.4, -6.8
cm, cw, cw2 = mat("chair_frame", 0.35), mat("chair_web", 0.8), mat("chair_web2", 0.8)
chair = []
for sx in (-1, 1):
    chair.append(box(f"Chair_rail{sx}", (0.04, 1.0, 0.04), (CX + sx * 0.31, CY - 0.2, 0.38), cm, col_props, 0.01))
    chair.append(box(f"Chair_back{sx}", (0.04, 0.9, 0.04), (CX + sx * 0.31, CY + 0.55, 0.68), cm, col_props, 0.01, rot=(math.radians(-55), 0, 0)))
    for ly in (-0.65, 0.25): chair.append(box(f"Chair_leg{sx}{ly}", (0.04, 0.04, 0.38), (CX + sx * 0.31, CY + ly, 0.19), cm, col_props, 0.01))
for k in range(7): chair.append(box(f"Chair_web{k}", (0.62, 0.1, 0.02), (CX, CY - 0.65 + k * 0.14, 0.40), cw if k % 2 else cw2, col_props, 0.005))
for k in range(6): chair.append(box(f"Chair_bweb{k}", (0.62, 0.1, 0.02), (CX, CY + 0.18 + k * 0.125 * math.cos(math.radians(55)), 0.44 + k * 0.125 * math.sin(math.radians(55))), cw2 if k % 2 else cw, col_props, 0.005, rot=(math.radians(-55), 0, 0)))
SIT = {"Body": (-35, 0, 0, 0, -0.52, 0.05), "Foot.L": (0, 0, 0, 0.05, 0.75, -0.25), "Foot.R": (0, 0, 0, -0.05, 0.8, -0.28), "Head": (25, 0, 0), "LowerArm.R": (70, 0, 0), "UpperArm.L": (0, 0, 20)}
nb_chair = char("NbChair", "Beach", (CX, CY + 0.15, 0), -15, "Idle", 20, SIT)
mug = cyl("Mug", 0.05, 0.11, bone_pos(nb_chair, "Wrist.R", False) + Vector((0, 0, 0.06)), mat("mug", 0.3))
# 3) YOU with chainsaw at the oak
you_saw = char("YouSaw", "Casual2", OAK_POS + Vector((1.3, -0.6, 0)), 60, "Idle_Gun_Pointing", 12, {"UpperArm.R": (-30, 0, 0)})
saw = box("Chainsaw", (0.5, 0.12, 0.18), bone_pos(you_saw, "Wrist.R"), flat("Saw", "#E2702A", 0.5), col_props, 0.02)
saw.rotation_euler.z = math.radians(60)
# 4) YOU walking behind the mower
you_mow = char("YouMow", "Casual2", (-3.0, -6.2, 0), 180 + 10, "Walk", 8)
# 5) phones + lawyer
PHONE = {"UpperArm.L": (15, 0, -70), "LowerArm.L": (0, 0, -125)}
you_ph = char("YouPhone", "Casual2", (-4.6, -5.4, 0), 15, "Idle", 12, PHONE)
nb_ph = char("NbPhone", "Beach", (4.6, -5.4, 0), -15, "Idle", 12, PHONE)
phones = [box(f"Phone{i}", (0.08, 0.02, 0.15), bone_pos(a, "Wrist.L"), flat("PhoneM", "#151515", 0.3), col_props, 0.005) for i, a in enumerate((you_ph, nb_ph))]
lawyer = char("Lawyer", "Suit", (0, -11.2, 0.02), 0, "Idle", 12)
# 6) neighbour, front row, cooler
nb_front = char("NbFront", "Beach", (5.5, -12.1, 0.0), 180, "Idle", 20,
                {"Body": (0, 0, 0, 0, -0.42, 0.0), "Foot.L": (0, 0, 0, 0.1, 0.5, 0.05), "Foot.R": (0, 0, 0, -0.1, 0.5, 0.05), "LowerArm.R": (70, 0, 0)})
cooler = [box("Cooler", (0.55, 0.38, 0.38), (6.25, -11.8, 0.66), flat("CoolerBlue", "#2F6FB5", 0.4), col_props, 0.03),
          box("CoolerLid", (0.58, 0.41, 0.07), (6.25, -11.8, 0.88), flat("CoolerWhite", "#F2F2EE", 0.4), col_props, 0.02)]

# ---------------- props for the escalation ----------------
red, white, dark, chrome = flat("TruckRed", "#B3271E", 0.4), flat("White", "#EEEEEA", 0.5), flat("Tire", "#1C1C1C", 0.8), flat("Chrome", "#C8CBCF", 0.25)
TRUCK = empty("Truck", (60, -16.5, 0))
tparts = [box("Tr_body", (8.0, 2.5, 2.2), (60, -16.5, 1.55), red, col_props, 0.08), box("Tr_cab", (2.2, 2.5, 1.2), (57.0, -16.5, 3.2), red, col_props, 0.08),
          box("Tr_win", (0.05, 2.2, 0.7), (55.88, -16.5, 3.3), glass, col_props, 0.0), box("Tr_stripe", (8.05, 2.55, 0.18), (60, -16.5, 1.2), white, col_props, 0.0),
          box("Tr_ladder", (5.5, 0.6, 0.15), (61.0, -16.5, 2.75), chrome, col_props, 0.02)]
for wx in (56.8, 61.0, 62.8):
    for wy in (-17.75, -15.25): tparts.append(cyl(f"Tr_wheel{wx}{wy}", 0.5, 0.35, (wx, wy, 0.5), dark, rot=(math.radians(90), 0, 0)))
monitor = cyl("Tr_monitor", 0.12, 0.9, (58.6, -16.5, 3.1), chrome, rot=(0, math.radians(-60), 0)); tparts.append(monitor)
parent(tparts, TRUCK)
jet_m = flat("Jet", "#D8F0FA", 0.05, 0.5)
# combine
cg, cy_, = flat("CombineGreen", "#3F7A35", 0.45), flat("HeaderYellow", "#E0B12C", 0.45)
COMB = empty("Combine", (-4.55, -24, 0))
cparts = [box("Cb_body", (3.4, 6.0, 3.2), (-4.55, -24.5, 2.1), cg, col_props, 0.1), box("Cb_cab", (2.2, 2.0, 1.6), (-4.55, -22.6, 4.4), glass, col_props, 0.05),
          box("Cb_cabroof", (2.4, 2.2, 0.15), (-4.55, -22.6, 5.25), cg, col_props, 0.03),
          box("Cb_header", (12.2, 1.6, 0.9), (-4.55, -20.2, 0.6), cy_, col_props, 0.05), cyl("Cb_reel", 0.45, 12.0, (-4.55, -19.8, 1.25), cg, rot=(0, math.radians(90), 0)),
          box("Cb_spout", (0.4, 4.0, 0.4), (-2.7, -25.0, 4.0), cg, col_props, 0.05)]
for wx, wy, r in ((-6.4, -23.0, 0.95), (-2.7, -23.0, 0.95), (-6.2, -26.6, 0.6), (-2.9, -26.6, 0.6)):
    cparts.append(cyl(f"Cb_wheel{wx}{wy}", r, 0.6, (wx, wy, r), dark, rot=(0, math.radians(90), 0)))
parent(cparts, COMB)
dim_m = flat("DimWhite", "#FFFFFF", 0.5, 2.0)
dims = [box("Dim40", (12.2, 0.12, 0.05), (-4.55, -3.9, 1.3), dim_m, col_props, 0), text("Dim40T", "40 ft", (-4.55, -3.1, 1.3), 0.9, dim_m, (0, 0, 0)),
        box("Dim30", (9.1, 0.12, 0.05), (-4.55, -1.9, 0.25), dim_m, col_props, 0), text("Dim30T", "30 ft", (-4.55, -2.6, 0.3), 0.9, dim_m, (0, 0, 0))]
# tall grass (one mesh of blades), mower, smoke
import bmesh
gm = bpy.data.meshes.new("TallGrass"); bm = bmesh.new(); rg = random.Random(5)
for i in range(2600):
    x, y = rg.uniform(-9.0, -0.1), rg.uniform(-10.4, -1.6); h = rg.uniform(0.6, 1.0); a = rg.uniform(0, 6.28); lean = rg.uniform(-0.15, 0.15)
    v1 = bm.verts.new((x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), 0)); v2 = bm.verts.new((x - 0.03 * math.cos(a), y - 0.03 * math.sin(a), 0))
    v3 = bm.verts.new((x + lean, y + lean, h)); bm.faces.new((v1, v2, v3))
bm.to_mesh(gm); bm.free(); tall = bpy.data.objects.new("TallGrass", gm); sc.collection.objects.link(tall)
gm.materials.append(flat("Blade", "#5E8F2E", 0.7))
mower = [box("Mower", (0.55, 0.75, 0.32), (-3.0, -7.3, 0.3), flat("MowerRed", "#C23A22", 0.4), col_props, 0.05),
         box("MowerHandle", (0.5, 0.05, 0.05), (-3.0, -6.55, 0.95), dark, col_props, 0.01)]
smoke = [sph(f"Smoke{k}", 0.25, (-3.0 + 0.2 * k, -7.3, 0.7 + 0.35 * k), flat("SmokeGrey", "#8C8C8C", 0.9)) for k in range(3)]
# cornflake / stubble / frost / field overlays (scale-in from 0)
def overlay(name, x0, x1, hexcol, z=0.012, rough=0.95, origin_left=False):
    o = box(name, (x1 - x0, 9.5, 0.01), ((x0 + x1) / 2, (LAWN_Y0 + Y_FRONT) / 2, z), flat(name + "M", hexcol, rough), col_props, 0)
    if origin_left:
        piv = empty(name + "Piv", (x0, (LAWN_Y0 + Y_FRONT) / 2, z)); parent([o], piv); return o, piv
    return o, o
corn, corn_s = overlay("Cornflake", -9.1, 0, "#C99A45")
corn.data.materials[0] = mat("#B8812F", 0.95, 0.5, 9, "#8A5A22")
stubble, stub_piv = overlay("Stubble", 0, 9.1, "#A7A15A", origin_left=True)
stub_you, _ = overlay("StubbleYou", -9.1, 0, "#A7A15A", z=0.014)
frost, _ = overlay("Frost", -9.1, 9.1, "#DCE6EA", z=0.02, rough=0.5)
field, _ = overlay("Field", -9.1, 9.1, "#3E7F2E", z=0.025)
lines = [box(f"YardLine{k}", (0.12, 9.3, 0.01), (-8.1 + k * 1.8, (LAWN_Y0 + Y_FRONT) / 2, 0.035), white, col_props, 0) for k in range(10)]
gold = flat("GoalYellow", "#E8C32E", 0.4)
goals = []
for sx in (-1, 1):
    gx = sx * 8.9; gy = (LAWN_Y0 + Y_FRONT) / 2
    goals += [cyl(f"GoalPost{sx}", 0.08, 3.0, (gx, gy, 1.5), gold), cyl(f"GoalBar{sx}", 0.07, 3.6, (gx, gy, 3.0), gold, rot=(math.radians(90), 0, 0)),
              cyl(f"GoalU{sx}a", 0.06, 3.5, (gx, gy - 1.8, 4.75), gold), cyl(f"GoalU{sx}b", 0.06, 3.5, (gx, gy + 1.8, 4.75), gold)]
# mulch pieces
mulch_m = mat("mulch", 0.95, 0.3, 14); rm = random.Random(9); mulch = []
for k in range(40):
    p0 = Vector((rm.uniform(-8.4, -0.8), Y_FRONT - 0.75 + rm.uniform(-0.5, 0.5), 0.1))
    m_ = box(f"Mulch{k}", (0.25, 0.25, 0.12), p0, mulch_m, col_props, 0.02); mulch.append(m_)
    keys(m_, "location", [(W(74), p0), (W(76), p0 + Vector((rm.uniform(-2, 2), 6 + rm.uniform(0, 4), 9 + rm.uniform(0, 4)))),
                          (W(82) + 0.4, p0 + Vector((rm.uniform(-15, 15), 70 + rm.uniform(0, 30), 4 + rm.uniform(0, 8))))])
    keys(m_, "rotation_euler", [(W(74), Euler((0, 0, 0))), (W(82), Euler((rm.uniform(5, 15), rm.uniform(5, 15), 0)))])
# heating: pipes drawn on the cut face of your lawn, gas meter, ticket booth
pipe_m = flat("Pipe", "#C8331F", 0.35)
pts = []
for r, z in enumerate((-0.25, -0.55, -0.85, -1.15)):
    xs = (-8.8, -0.3) if r % 2 == 0 else (-0.3, -8.8)
    pts += [Vector((xs[0], LAWN_Y0 - 0.06, z)), Vector((xs[1], LAWN_Y0 - 0.06, z))]
pipes = curve("Pipes", pts, 0.07, pipe_m, 3)
for bp in pipes.data.splines[0].bezier_points: bp.handle_left_type = bp.handle_right_type = "VECTOR"
meter = [box("GasMeter", (0.45, 0.3, 0.6), (-2.4, Y_FRONT - 0.18, 1.05), flat("MeterGrey", "#9AA0A3", 0.4), col_props, 0.03),
         cyl("MeterDial", 0.14, 0.04, (-2.4, Y_FRONT - 0.34, 1.12), white, rot=(math.radians(90), 0, 0))]
needle = box("MeterNeedle", (0.02, 0.02, 0.12), (-2.4, Y_FRONT - 0.37, 1.16), red, col_props, 0)
NEED_PIV = empty("NeedlePiv", (-2.4, Y_FRONT - 0.37, 1.12)); parent([needle], NEED_PIV)
bx = you["garage_center"][0]
booth = [box("Booth", (1.6, 1.4, 2.2), (bx, -7.5, 1.1), white, col_props, 0.04), box("BoothRoof", (1.9, 1.7, 0.15), (bx, -7.5, 2.3), red, col_props, 0.03),
         box("BoothWin", (1.2, 0.05, 0.7), (bx, -8.22, 1.4), glass, col_props, 0), text("BoothSign", "$8", (bx, -8.3, 2.75), 0.7, flat("SignRed", "#B3271E", 0.4, 0.5))]
# night: floodlights, bleachers, crowd, band, scoreboard
bl_m, seat_m = flat("BleacherGrey", "#9EA3A6", 0.4), flat("BleacherSeat", "#C9CDD0", 0.35)
bleach = []
for r in range(4):
    bleach.append(box(f"Bleach{r}", (20, 0.9, 0.45 + r * 0.5), (0, -12.1 - r * 0.9, (0.45 + r * 0.5) / 2), seat_m if r % 2 else bl_m, col_props, 0.02))
for r in range(3):
    bleach.append(box(f"BleachL{r}", (0.9, 9.0, 0.45 + r * 0.5), (-10.4 - r * 0.9, -5.8, (0.45 + r * 0.5) / 2), seat_m if r % 2 else bl_m, col_props, 0.02))
cols = [flat(f"Crowd{i}", c, 0.7) for i, c in enumerate(("#C0392B", "#2C5E9E", "#E8E2CF", "#3A3A3A", "#D4A017", "#5B8C3E"))]
skin = flat("Skin", "#C99A78", 0.6)
crowd = []; rc = random.Random(3)
def person(name, loc, colm):
    b = cyl(name + "b", 0.2, 0.6, loc + Vector((0, 0, 0.3)), colm, verts=8); h = sph(name + "h", 0.13, loc + Vector((0, 0, 0.72)), skin, 8); return [b, h]
n = 0
for r in range(4):
    for k in range(32):
        x = -9.5 + k * 0.6 + rc.uniform(-0.1, 0.1)
        if r == 0 and 4.6 < x < 7.0: continue
        crowd += person(f"P{n}", Vector((x, -12.1 - r * 0.9, 0.45 + r * 0.5)), rc.choice(cols)); n += 1
for r in range(3):
    for k in range(15):
        crowd += person(f"P{n}", Vector((-10.4 - r * 0.9, -9.9 + k * 0.58, 0.45 + r * 0.5)), rc.choice(cols)); n += 1
print("CROWD", n)
BAND = empty("Band", (-9.0, -5.8, 0.03)); band = []
bred, bhat = flat("BandRed", "#9E1B1B", 0.5), flat("BandHat", "#F2F2EE", 0.4)
for i in range(4):
    for j in range(5):
        p = Vector((-9.0 - i * 0.9, -8.6 + j * 1.3, 0.03))
        band += [cyl(f"B{i}{j}b", 0.2, 1.1, p + Vector((0, 0, 0.55)), bred, verts=8), sph(f"B{i}{j}h", 0.14, p + Vector((0, 0, 1.25)), skin, 8),
                 cyl(f"B{i}{j}c", 0.13, 0.28, p + Vector((0, 0, 1.45)), bhat, verts=8)]
parent(band, BAND)
flood = []; flood_lights = []
pole_m, lamp_m = flat("Pole", "#7D8285", 0.4), flat("Lamp", "#FFF6DD", 0.2, 0.0)
for i, (fx, fy) in enumerate([(-12.5, -12.0), (12.5, -12.0), (-12.5, -1.5), (12.5, -1.5)]):
    flood += [cyl(f"FloodPole{i}", 0.18, 14, (fx, fy, 7), pole_m), box(f"FloodHead{i}", (1.6, 0.4, 1.0), (fx, fy, 14.3), lamp_m, col_props, 0.05)]
    ld = bpy.data.lights.new(f"Flood{i}", "SPOT"); ld.energy = 0; ld.spot_size = math.radians(62); ld.color = (1.0, 0.95, 0.85); ld.shadow_soft_size = 0.5
    lo = bpy.data.objects.new(f"Flood{i}", ld); sc.collection.objects.link(lo); lo.location = (fx, fy, 14)
    lo.rotation_euler = (Vector((0, -5.8, 0)) - Vector((fx, fy, 14))).to_track_quat("-Z", "Y").to_euler(); flood_lights.append(lo)
board = [box("Scoreboard", (6, 0.4, 2.6), (0, 6.5, 9.0), dark, col_props, 0.05), cyl("SBPole", 0.2, 8, (0, 6.7, 4), pole_m),
         text("SBText", "HOME 0   GUEST 0", (0, 6.25, 9.1), 0.55, flat("SBGlow", "#FFB347", 0.3, 6.0))]

# ---------------- timeline ----------------
T_CUT1, T_CUT2 = W(138), W(171)          # "Then November", "Friday night"
T_ADM = W(166)
# oak fall (cartoon: pivot slides toward the garage while it tips over)
keys(OAK_PIV, "rotation_euler", [(W(27), Euler((0, 0, 0))), (W(27) + 0.75, Euler((math.radians(-78), math.radians(-6), math.radians(28))))])
keys(OAK_PIV, "location", [(W(27), OAK_POS), (W(27) + 0.75, OAK_POS + Vector((-2.6, 6.6, 1.4)))])
groof = you["garage_roof"] if isinstance(you.get("garage_roof"), bpy.types.Object) else bpy.data.objects["HouseYou_garage_roof"]
keys(groof, "scale", [(W(31), Vector((1, 1, 1))), (W(31) + 0.15, Vector((1, 1, 0.35)))])
keys(groof, "rotation_euler", [(W(31), Euler((0, 0, 0))), (W(31) + 0.15, Euler((0, math.radians(-8), 0)))])
visible(kids(OAK_PIV) + [oak], [(0, T_CUT2)])
# sun: shade on your lawn until the oak falls, Texas sun brighter, November grey, night off
sund = sun.data
for t, c_ in ((T_CUT2 - 0.04, (1.0, 0.84, 0.66)), (T_CUT2, (0.55, 0.65, 1.0))):
    sund.color = c_; sund.keyframe_insert("color", frame=F(t))
keys(sund, "energy", [(0, 7.5), (W(37), 7.5), (W(37) + 0.5, 11.0), (W(48), 11.0), (W(48) + 0.3, 7.5), (T_CUT1 - 0.04, 7.5), (T_CUT1, 3.0), (T_CUT2 - 0.04, 3.0), (T_CUT2, 0.6)])
wnodes = [n_ for n_ in bpy.context.scene.world.node_tree.nodes if n_.type == "BACKGROUND"]
for n_ in wnodes:
    s0 = n_.inputs["Strength"].default_value
    for t, v in ((0, s0), (T_CUT1 - 0.04, s0), (T_CUT1, s0 * 0.55), (T_CUT2 - 0.04, s0 * 0.55), (T_CUT2, s0 * 0.12)):
        n_.inputs["Strength"].default_value = v; n_.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
# November: foliage turns brown/orange
for m_ in (QREC["Green"], QREC["DarkGreen"]):
    ramp = next(n_ for n_ in m_.node_tree.nodes if n_.type == "VALTORGB")
    for e, col in zip(ramp.color_ramp.elements, (setlib.srgb("#8A5A2B"), setlib.srgb("#A8743A"))):
        c0 = tuple(e.color)
        e.color = c0; e.keyframe_insert("color", frame=F(T_CUT1 - 0.04)); e.color = col; e.keyframe_insert("color", frame=F(T_CUT1))
# character / prop visibility
visible(kids(you_hose) + [hose, wet] + drops, [(0, W(21)), (W(48), W(62))])
visible(kids(nb_chair) + chair + [mug], [(0, W(115) + 1.0)])
visible(kids(you_saw) + [saw], [(W(21), W(32))])
visible(kids(you_mow) + mower, [(W(88), W(94))])
visible(smoke, [(W(91), W(94))])
for k, s_ in enumerate(smoke): keys(s_, "scale", [(W(91) + k * 0.15, Vector((0.01, 0.01, 0.01))), (W(91) + k * 0.15 + 0.4, Vector((1, 1, 1)))])
visible(kids(you_ph) + kids(nb_ph) + kids(lawyer) + phones, [(W(127), T_CUT1)])
LX = lawyer.rotation_euler.x
keys(lawyer, "rotation_euler", [(W(127), Euler((LX, 0, 0))), (W(128), Euler((LX, 0, math.radians(144)))), (W(131), Euler((LX, 0, math.radians(144)))),
                                 (W(131) + 0.3, Euler((LX, 0, math.radians(-144)))), (W(134), Euler((LX, 0, math.radians(-144)))), (W(134) + 0.3, Euler((LX, 0, 0)))])
visible(kids(nb_front) + cooler, [(T_CUT2, END_T + 1)])
# cornflake lawn
keys(corn_s, "scale", [(0, Vector((0.001, 0.001, 1))), (W(39), Vector((0.001, 0.001, 1))), (W(47) + 0.3, Vector((1, 1, 1)))])
visible([corn], [(W(39), T_CUT1)])
# fire truck drives in, jet, mulch flies
TB = Vector((60, -16.5, 0))
keys(TRUCK, "location", [(0, TB), (W(62), TB), (W(68) + 0.3, TB + Vector((-63.5, 0, 0)))])
jet_start = Vector((-4.9, -16.5, 3.5))
jet = curve("Jet", [jet_start, jet_start + Vector((0.2, 5.0, 3.8)), Vector((-4.5, -2.0, 0.3))], 0.16, jet_m, 3)
keys(jet.data, "bevel_factor_end", [(W(69), 0.0), (W(69) + 0.5, 1.0)])
visible([jet], [(W(69), W(83))])
visible(tparts, [(W(62), W(83) + 0.5)])
bedyou = bpy.data.objects["BedYou"]; visible([bedyou], [(0, W(74) + 0.05)])
visible(mulch, [(W(74), W(83) + 0.5)])
# grass grows, mower, combine
keys(tall, "scale", [(0, Vector((1, 1, 0.01))), (W(83), Vector((1, 1, 0.01))), (W(86), Vector((1, 1, 0.45))), (W(87), Vector((1, 1, 0.5))), (W(87) + 0.25, Vector((1, 1, 1.0)))])
visible([tall], [(W(83), W(99))])
visible([stub_you], [(W(99), T_CUT1)])
CB = Vector((-4.55, -24, 0))
keys(COMB, "location", [(0, CB), (W(94), CB), (W(98) + 0.6, CB + Vector((0, 15.0, 0))), (W(113), CB + Vector((0, 15.0, 0))),
                        (W(122), CB + Vector((5.0, 15.6, 0))), (W(126) + 0.3, CB + Vector((10.5, 16.4, 0)))])
keys(COMB, "rotation_euler", [(W(113), Euler((0, 0, 0))), (W(122), Euler((0, 0, math.radians(-30))))])
visible(cparts, [(W(94), W(127))])
visible(dims, [(W(99), W(107))])
keys(FENCE_PIV, "rotation_euler", [(W(107), Euler((0, 0, 0))), (W(109) + 0.4, Euler((0, math.radians(88), 0)))])
visible([fence] + fence_caps, [(0, T_CUT2)])
keys(stub_piv, "scale", [(0, Vector((0.001, 1, 1))), (W(122), Vector((0.001, 1, 1))), (W(126) + 0.3, Vector((1, 1, 1)))])
visible([stubble], [(W(122), T_CUT1)])
# November frost
visible([frost], [(W(140), T_CUT2)])
keys(frost, "scale", [(W(140), Vector((0.001, 0.001, 1))), (W(142) + 0.3, Vector((1, 1, 1)))])
# heat the ground: cut-away (hide everything in front of the lawn's cut face)
T_DOWN, T_UP = W(147), W(159) + 0.1
front = [o for o in bpy.data.objects if o.type == "MESH" and (o.name.startswith(("Street", "Sidewalk", "Verge", "Ground", "LawnAcross", "Bleach")) or o.name == "Ground")]
for o in front:
    if o.name.startswith("Bleach"): continue
    o.hide_render = False; o.keyframe_insert("hide_render", frame=0)
    o.hide_render = True; o.keyframe_insert("hide_render", frame=F(T_DOWN))
    o.hide_render = False; o.keyframe_insert("hide_render", frame=F(T_UP))
keys(pipes.data, "bevel_factor_end", [(W(148), 0.0), (W(158), 1.0)])
visible([pipes], [(T_DOWN, T_UP)])
keys(NEED_PIV, "rotation_euler", [(W(160), Euler((0, 0, 0))), (W(166), Euler((0, math.radians(-3600), 0)))])
visible(booth, [(T_ADM, T_CUT2)])
for o in booth: keys(o, "scale", [(T_ADM, Vector((0.01, 0.01, 0.01))), (T_ADM + 0.3, Vector((1, 1, 1)))])
# Friday night
night = bleach + crowd + flood + board + [field] + lines + goals
visible(night, [(T_CUT2, END_T + 1)])
for i, lo in enumerate(flood_lights):
    t_on = W(173) + i * 0.12
    keys(lo.data, "energy", [(0, 0), (t_on, 0), (t_on + 0.06, 250000)])
for o in flood:
    if "Head" in o.name:
        bsdf = o.data.materials[0].node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Emission Color"].default_value = (1, 0.96, 0.85, 1)
        for t, v in ((0, 0), (W(173), 0), (W(173) + 0.1, 25)):
            bsdf.inputs["Emission Strength"].default_value = v; bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=F(t))
visible(band, [(W(177), END_T + 1)])
keys(BAND, "location", [(W(177), Vector((0, 0, 0))), (W(180) + 0.2, Vector((9.5, 0, 0)))])

# ---------------- camera (one continuous move, hard cuts at "Then November" and "Friday night") ----------------
TGT = empty("CamTarget")
cam = setlib.camera("Cam", (0, -30, 9), (0, -4, 1.5), lens=17)
cam.rotation_euler = (0, 0, 0)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
K = 6.0; cam.data.sensor_height *= K; cam.data.dof.use_dof = True; cam.data.dof.focus_object = TGT; cam.data.dof.aperture_fstop = 2.8
OPEN = ((0, -27, 10.5), (0, -5, 0.6), 16)
SHOTS = [  # (t, cam loc, target, lens)  - keys; the camera eases between them
    (0.0, *OPEN), (W(12) - 0.1, (1.0, -26.5, 10.2), (0.7, -5, 0.6), 16),
    (W(12) + 0.9, (-3.8, -21, 4.6), (-4.4, -6, 1.0), 20), (W(21), (-3.6, -20.5, 4.4), (-4.4, -6, 1.0), 20),
    (W(23), (-2.0, -15.2, 1.7), (-5.0, -9.4, 1.6), 22), (W(27), (-2.2, -15.6, 1.8), (-5.0, -9.4, 1.8), 22),
    (W(31), (0.5, -19, 6.5), (-7.5, 0.5, 2.5), 20), (W(32), (0.5, -19.5, 6.6), (-7.5, 0.5, 2.0), 20),
    (W(36), (0, -24, 6.5), (-3.5, -5, 0.6), 18), (W(37), (0, -24, 6.0), (-3.5, -5, 0.6), 18),
    (W(38), (0, -24, 5.5), (-6, 20, 16), 18), (W(39), (0, -24, 5.5), (-6, 20, 16), 18),
    (W(40), (-8.5, -13, 1.6), (-3.5, -3, 0.1), 20), (W(47) + 0.2, (-0.8, -13, 1.6), (-4.5, -3, 0.1), 20),
    (W(49), (-0.5, -11.5, 2.2), (-3.2, -5.8, 0.9), 22), (W(60), (0.6, -11.0, 1.9), (-3.4, -6.4, 0.6), 22),
    (W(61) + 0.3, (1.0, -15.5, 4.2), (-3.2, -6.2, 0.4), 20),
    (W(64), (6, -30, 6.5), (-3, -15, 1.5), 18), (W(68) + 0.4, (5, -29, 6.0), (-3, -14, 2.0), 18),
    (W(70), (2.5, -23.5, 6.0), (-4.5, -7, 0.5), 18), (W(74), (2.5, -23.5, 6.0), (-4.5, -6, 0.5), 18),
    (W(78), (0, -24, 6.0), (-2, 25, 12), 18), (W(82) + 0.3, (0, -24, 6.5), (0, 60, 10), 18),
    (W(84), (-4.5, -13.5, 0.7), (-4.5, -5, 0.6), 20), (W(87), (-4.5, -13.0, 0.45), (-4.5, -5, 0.7), 20),
    (W(89), (-1.0, -10.6, 1.4), (-3.0, -7.0, 0.5), 22), (W(93) + 0.3, (-1.0, -10.6, 1.4), (-3.0, -7.0, 0.5), 22),
    (W(96), (-4.5, -33, 7.5), (-4.5, -12, 2.5), 18), (W(98) + 0.6, (-4.5, -26, 7.0), (-4.5, -7, 1.5), 18),
    (W(99) + 0.3, (-3.5, -4.6, 17), (-3.5, -4.5, 0), 18), (W(106) + 0.2, (-3.5, -4.6, 17), (-3.5, -4.5, 0), 18),
    (W(108), (3.5, -15.5, 1.3), (0, -6.5, 0.8), 20), (W(112) + 0.2, (3.5, -15.5, 1.3), (0, -6.5, 0.6), 20),
    (W(114), (14, -20, 5), (2, -6, 1), 18), (W(126) + 0.4, (16, -17, 5), (7, -6, 1.2), 18),
    (W(128), (-1.5, -22, 3.6), (4.0, -5.5, 1.2), 20), (W(131), (-1.5, -22, 3.6), (4.0, -5.5, 1.2), 20),
    (W(131) + 0.3, (1.5, -22, 3.6), (-4.0, -5.5, 1.2), 20), (W(134), (1.5, -22, 3.6), (-4.0, -5.5, 1.2), 20),
    (W(134) + 0.3, (0, -18.5, 2.2), (0, -11.2, 1.3), 22), (T_CUT1 - 0.04, (0, -18.0, 2.1), (0, -11.2, 1.3), 22),
    (T_CUT1, *OPEN), (W(140), (0.6, -26.5, 10.2), (0.3, -5, 0.6), 16), (W(142) + 0.6, (-2.0, -20, 5), (-2.0, -5, 0.2), 18),
    (T_DOWN - 0.05, (-4.5, -15.5, 0.4), (-4.5, -9, 0.1), 20), (T_DOWN + 0.4, (-4.5, -14.0, -0.55), (-4.5, -9, -0.6), 20),
    (W(158), (-1.5, -14.0, -0.55), (-1.5, -9, -0.6), 20),
    (W(160) + 0.2, (-2.3, -3.4, 1.3), (-2.4, -1.0, 1.1), 26), (W(165) + 0.3, (-2.3, -3.5, 1.3), (-2.4, -1.0, 1.1), 26),
    (T_ADM + 0.4, (-4, -22, 4.5), (-8.0, -7.5, 1.4), 18), (T_CUT2 - 0.04, (-3.5, -23, 4.6), (-7.5, -7.5, 1.4), 18),
    (T_CUT2, (0, -34, 6.0), (0, -5, 1.0), 17), (W(179) + 0.3, (0, -33, 11.0), (0, -5, 0.5), 17),
    (W(181), (5.6, -7.5, 1.4), (5.6, -12.0, 0.9), 22), (W(188) + 0.3, (5.6, -8.2, 1.3), (5.6, -12.0, 0.9), 24),
    (W(189), (0, -24, 4.0), (0, -6, 0.5), 18), (END_T, (0, -40, 26), (0, -4, 0), 17),
]
for t, loc, tgt, lens in SHOTS:
    key(cam, "location", t, Vector(loc)); key(TGT, "location", t, Vector(tgt)); key(cam.data, "lens", t, lens * K)

# ---------------- render ----------------
if STILLS:
    for t in STILLS:
        sc.frame_set(F(t)); sc.render.filepath = f"{OUT}_{t:05.2f}.png"; bpy.ops.render.render(write_still=True)
else:
    fr = os.environ.get("FRAMES")
    if fr: sc.frame_start, sc.frame_end = [int(v) for v in fr.split("-")]
    sc.render.filepath = OUT; sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
