"""Episode 'lawn' - version 2: extended script (December, kids, school team, frozen field, lines, goalposts welded
from the fence, bleachers from the garage, $5 admission) on top of version 1 (full quality). Draft 4 plus: shutter 0.1 (0.35 only while water/mulch/dust fly),
slower whip pans, frosted grass + fog + cold light in November, blue-hour finale with lit floodlights, light cones and
glow, Quaternius crowd, yellow combine. Draft 4 notes: darker/saturated day look, motion blur, particle mulch + soft dust,
translucent water, rounded vehicles, field shot fixed. Whole video in one animated set, timed to the ElevenLabs word timestamps.
Blender -b -P set/scenes/lawn_draft.py -- OUT_PREFIX [stills=t1,t2,...]   (frames -> OUT_PREFIX####.png)
Env: SAMPLES (default 6), RES (default 50 = 540x960), FRAMES=a-b (subrange)."""
import bpy, bmesh, sys, os, math, json, random
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
import importlib, setlib, vehicles; importlib.reload(setlib); importlib.reload(vehicles)
from setlib import box, mat, coll, tex_mat, lawn_mat
from mathutils import Vector, Euler
args = sys.argv[sys.argv.index("--") + 1:]
OUT = args[0]; STILLS = [float(v) for v in args[1].split("=")[1].split(",")] if len(args) > 1 else None
WORDS = json.load(open(os.environ.get("WORDS", os.path.join(ROOT, "episodes/lawn/words.json"))))
FPS = 30
def WN(i): return WORDS[i][1]                     # start time of word i (v2 script, 275 words)
def W(i):                                          # v1 word index -> v2 time: v2 inserts 76 words before v1 #166
    return WORDS[i if i < 166 else (i + 76 if i < 171 else i + 78)][1]   # ("So you start charging admission.") and 2 ("Five bucks.") before "Friday"
assert len(WORDS) == 275 and WORDS[249][0] == "Friday" and WORDS[242][0] == "So"
def F(t): return int(round(t * FPS)) + 1          # frame for time t
END_T = WORDS[-1][2] + 1.6

setlib.clear_scene(); setlib.render_setup()
DAY_EXPO, NIGHT_EXPO = float(os.environ.get("EXPO", "-0.05")), float(os.environ.get("NEXPO", "0.65"))      # draft 3: 0.45 everywhere -> day about -0.4 EV
NLIFT = float(os.environ.get("NLIFT", "0.988"))   # night lift < 1: deeper shadows, more contrast
DAY_SAT, NIGHT_SAT = float(os.environ.get("SATC", "0.95")), float(os.environ.get("NSAT", "0.75"))
os.environ["SATC"] = str(DAY_SAT)
setlib.look_v2(samples=int(os.environ.get("SAMPLES", "6")), wb_temp=7600, bloom=0.06, exposure=DAY_EXPO)
sc = bpy.context.scene; sc.eevee.use_raytracing = False
# warmer shadows: lift pushed to orange in the compositor (after bloom + saturation)
CG = sc.compositing_node_group; HS = next(n_ for n_ in CG.nodes if n_.bl_idname == "CompositorNodeHueSat")
GO = next(n_ for n_ in CG.nodes if n_.bl_idname == "NodeGroupOutput")
CB_ = CG.nodes.new("CompositorNodeColorBalance")
LIFT = tuple(float(v) for v in os.environ.get("LIFT", "1.015,1.0,0.985").split(","))
def _cb_sock(name):
    return next((i for i in CB_.inputs if i.name == name and i.type == "RGBA"), None)
def _cb_set(name, val):
    if _cb_sock(name) is not None: _cb_sock(name).default_value = (*val, 1.0); return
    try: setattr(CB_, name.lower(), val)
    except Exception as e_: print("CB-SKIP", name, e_, [i.name for i in CB_.inputs])
try: CB_.correction_method = "LIFT_GAMMA_GAIN"
except Exception:
    try: CB_.inputs["Type"].default_value = "Lift/Gamma/Gain"
    except Exception as e_: print("CB-TYPE", e_, [i.name for i in CB_.inputs])
_cb_set("Lift", LIFT)
CG.links.new(HS.outputs["Image"], CB_.inputs["Image"]); CG.links.new(CB_.outputs["Image"], GO.inputs[0])
# motion blur (mulch, water, fast camera moves)
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = float(os.environ.get("SHUTTER", "0.1"))
try: sc.eevee.motion_blur_steps = int(os.environ.get("MB_STEPS", "1"))
except Exception as e_: print("MB-STEPS", e_)
sc.render.resolution_percentage = int(os.environ.get("RES", "50"))
sc.frame_start, sc.frame_end = 1, F(END_T)
setlib.hdri_world("kloofendal_48d_partly_cloudy_puresky", strength=0.5, bg_strength=float(os.environ.get("SKY", "0.7")))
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
def soft_puff_mat(name, hexcol, alpha):
    """smoke / dust puff: alpha falls off towards the silhouette (layer weight facing) and is broken up by noise,
    so a sphere reads as a soft cloud instead of a faceted ball"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; L = nt.links; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = setlib.srgb(hexcol); b.inputs["Roughness"].default_value = 1.0
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(lw.outputs["Facing"], inv.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2; L.new(inv.outputs[0], pw.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 4.0
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.7
    L.new(nz.outputs["Fac"], mr.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; L.new(pw.outputs[0], mul.inputs[0]); L.new(mr.outputs[0], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = alpha; L.new(mul.outputs[0], mul2.inputs[0])
    L.new(mul2.outputs[0], b.inputs["Alpha"])
    try: m.surface_render_method = "BLENDED"
    except Exception: m.blend_method = "BLEND"
    try: m.use_transparency_overlap = True
    except Exception: pass
    return m
def translucent(m, alpha):
    m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha
    try: m.surface_render_method = "BLENDED"
    except Exception: m.blend_method = "BLEND"
    return m
def smooth_sph(name, r, loc, m, seg=24):
    o = sph(name, r, loc, m, seg)
    for poly in o.data.polygons: poly.use_smooth = True
    return o
def chip_meshes(n, seed):
    """irregular bark-mulch chips: flattened, jittered icospheres"""
    import bmesh as _bm
    out = []; r_ = random.Random(seed)
    for i in range(n):
        bm = _bm.new(); _bm.ops.create_icosphere(bm, subdivisions=1, radius=0.5)
        for v in bm.verts: v.co = Vector((v.co.x * r_.uniform(0.7, 1.4), v.co.y * r_.uniform(0.5, 0.9), v.co.z * r_.uniform(0.15, 0.3)))
        me = bpy.data.meshes.new(f"Chip{i}"); bm.to_mesh(me); bm.free(); out.append(me)
    return out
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
FENCE_Y0, FENCE_Y1 = LAWN_Y0 + 0.6, Y_FRONT - 0.2
fence_boards = []
nb_ = 12; seg = (FENCE_Y1 - FENCE_Y0) / nb_
for k in range(nb_):  # solid fence made of panels (no gaps -> no striped shadow), panels can fly apart
    fence_boards.append(box(f"Fence_panel{k}", (0.08, seg + 0.01, 1.2), (0, FENCE_Y0 + (k + 0.5) * seg, 0.6), fence_m, coll("Fence"), 0.005))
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
col_props = coll("Props")

# ---------------- characters (Quaternius, CC0) + motion helpers ----------------
FRUST = {"Head": (-22, 0, 0), "UpperArm.L": (15, 0, -70), "LowerArm.L": (0, 0, -125), "UpperArm.R": (-25, 0, 0)}
def char(name, outfit, loc, rot_deg, action="Idle", frame=12, pose=None, recolor=None):
    a = setlib.character(name, outfit, loc, math.radians(rot_deg), action, frame, pose=pose, recolor=recolor)
    if not pose and a.animation_data and a.animation_data.action:  # loop the clip for the whole video
        for fc in fcurves(a): fc.modifiers.new("CYCLES")
    bpy.context.view_layer.update(); return a
def bone_pos(arm, b, tail=True):
    pb = arm.pose.bones[b]; return arm.matrix_world @ (pb.tail if tail else pb.head)
def bone_child(o, arm, b):
    """parent o to a bone, keeping its world transform"""
    bpy.context.view_layer.update(); mw = o.matrix_world.copy()
    o.parent = arm; o.parent_type = "BONE"; o.parent_bone = b; bpy.context.view_layer.update()
    o.matrix_world = mw
def wiggle(arm, bone, amp, period, t0, t1, phase=0.0):
    """keyframed oscillation on top of a static pose (amp = (rx, ry, rz) degrees)"""
    pb = arm.pose.bones[bone]; q0 = pb.rotation_quaternion.copy(); step = period / 4
    t = t0; k = 0
    while t <= t1 + step:
        s_ = math.sin(2 * math.pi * (t - t0) / period + phase)
        pb.rotation_quaternion = q0 @ Euler([math.radians(a * s_) for a in amp]).to_quaternion()
        pb.keyframe_insert("rotation_quaternion", frame=F(t)); t += step; k += 1
    pb.rotation_quaternion = q0
def face(d): return math.atan2(d[0], -d[1])  # rot_z that makes a character (default facing -Y) look along d
def walk_path(arm, pts):
    """pts: [(t, (x,y)), ...]; moves the armature and turns it along the path"""
    for i, (t, p) in enumerate(pts):
        arm.location = (p[0], p[1], arm.location.z); arm.keyframe_insert("location", frame=F(t))
        if i + 1 < len(pts):
            q = pts[i + 1][1]; d = (q[0] - p[0], q[1] - p[1])
            if abs(d[0]) + abs(d[1]) > 0.01:
                arm.rotation_euler.z = face(d); arm.keyframe_insert("rotation_euler", index=2, frame=F(t))
                arm.keyframe_insert("rotation_euler", index=2, frame=F(pts[i + 1][0]) - 2)

# 1) YOU with hose, frustrated (opening + water scene): head shakes, hand rubs the forehead
you_hose = char("YouHose", "Casual2", (-1.9, -5.6, 0), -35, "Idle_Gun_Pointing", 12, FRUST)
wiggle(you_hose, "Head", (6, 0, 14), 1.3, 0, 17)
wiggle(you_hose, "LowerArm.L", (0, 0, 8), 0.9, 0, 17)
wiggle(you_hose, "Chest", (5, 0, 0), 2.2, 0, 17)
hand = bone_pos(you_hose, "Wrist.R"); fwd = hand - bone_pos(you_hose, "LowerArm.R", False); fwd.z = 0; fwd.normalize()
faucet = Vector(you["faucet_pos"]); mid = (faucet + hand) / 2; mid.z = 0.02
hose = curve("Hose", [faucet, faucet + Vector((-0.3, -0.5, -0.78)), mid + Vector((0.6, 0.6, 0)), hand - fwd * 0.35 + Vector((0, 0, -0.55)), hand], 0.018, mat("hose", 0.5))
water_m = translucent(flat("Water", "#A9DCF2", 0.05, 0.3), 0.6)
drops = []
for k in range(7):
    d = smooth_sph(f"Drop{k}", 0.028, hand, water_m, 12); drops.append(d)
    f0 = 1 + k * 2
    for fr, p in ((f0, hand + fwd * 0.05), (f0 + 6, hand + fwd * 0.4 + Vector((0, 0, -0.35))), (f0 + 13, Vector((hand.x, hand.y, 0.02)) + fwd * 0.7)):
        d.location = p; d.keyframe_insert("location", frame=fr)
    for fc in fcurves(d): fc.modifiers.new("CYCLES")
wet = sph("WetSpot", 0.3, Vector((hand.x, hand.y, 0.0)) + fwd * 0.7, mat("earth_dark", 0.2)); wet.scale = (1, 0.8, 0.03)
# 2) NEIGHBOR in lounge chair, sipping coffee
CX, CY = 3.4, -6.8
cm, cw, cw2 = mat("chair_frame", 0.35), mat("chair_web", 0.8), mat("chair_web2", 0.8)
chair = []
for sx in (-1, 1):
    chair.append(box(f"Chair_rail{sx}", (0.04, 1.0, 0.04), (CX + sx * 0.31, CY - 0.2, 0.38), cm, col_props, 0.01))
    chair.append(box(f"Chair_back{sx}", (0.04, 0.9, 0.04), (CX + sx * 0.31, CY + 0.55, 0.68), cm, col_props, 0.01, rot=(math.radians(-55), 0, 0)))
    for ly in (-0.65, 0.25): chair.append(box(f"Chair_leg{sx}{ly}", (0.04, 0.04, 0.38), (CX + sx * 0.31, CY + ly, 0.19), cm, col_props, 0.01))
for k in range(7): chair.append(box(f"Chair_web{k}", (0.62, 0.1, 0.02), (CX, CY - 0.65 + k * 0.14, 0.40), cw if k % 2 else cw2, col_props, 0.005))
for k in range(6): chair.append(box(f"Chair_bweb{k}", (0.62, 0.1, 0.02), (CX, CY + 0.18 + k * 0.125 * math.cos(math.radians(55)), 0.44 + k * 0.125 * math.sin(math.radians(55))), cw2 if k % 2 else cw, col_props, 0.005, rot=(math.radians(-55), 0, 0)))
CHAIR_PIV = empty("ChairPiv", (CX, CY, 0)); parent(chair, CHAIR_PIV)
SIT = {"Body": (-35, 0, 0, 0, -0.52, 0.05), "Foot.L": (0, 0, 0, 0.05, 0.75, -0.25), "Foot.R": (0, 0, 0, -0.05, 0.8, -0.28), "Head": (25, 0, 0), "LowerArm.R": (70, 0, 0), "UpperArm.L": (0, 0, 20)}
nb_chair = char("NbChair", "Beach", (CX, CY + 0.15, 0), -15, "Idle", 20, SIT)
mug = cyl("Mug", 0.05, 0.11, bone_pos(nb_chair, "Wrist.R", False) + Vector((0, 0, 0.06)), mat("mug", 0.3)); bone_child(mug, nb_chair, "Wrist.R")
wiggle(nb_chair, "LowerArm.R", (28, 0, 0), 2.6, 0, 33)
wiggle(nb_chair, "Head", (8, 0, 10), 3.1, 0, 33, 1.0)
# neighbour flees from the combine (run)
nb_run = char("NbRun", "Beach", (CX, CY, 0), 0, "Run", 1)
# 3) YOU with chainsaw at the oak (saw vibrates)
you_saw = char("YouSaw", "Casual2", OAK_POS + Vector((1.05, -0.48, 0)), 240, "Idle_Gun_Pointing", 12, {"UpperArm.R": (-30, 0, 0)})
# chainsaw: engine housing at the hands, bar + chain into the trunk, rear handle; sawdust spray at the cut
bpy.context.view_layer.update()
HAND = bone_pos(you_saw, "Wrist.R"); CUT = Vector((OAK_POS.x, OAK_POS.y, HAND.z)); dsaw = (CUT - HAND); dsaw.z = 0; dsaw.normalize()
SAW = empty("SawRoot", HAND); SAW.rotation_euler.z = math.atan2(dsaw.y, dsaw.x)
saw_or, saw_gr, saw_bk = flat("Saw", "#E2702A", 0.45), flat("SawBar", "#B8BDC2", 0.3), flat("SawBlack", "#1E1E1E", 0.6)
def mbox(name, size, loc, m, rot_z=0.0):
    """box built directly as mesh data (no bpy.ops, no modifiers)"""
    bm2 = bmesh.new(); bmesh.ops.create_cube(bm2, size=1.0)
    for v in bm2.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    me2 = bpy.data.meshes.new(name); bm2.to_mesh(me2); bm2.free(); me2.materials.append(m)
    o2 = bpy.data.objects.new(name, me2); sc.collection.objects.link(o2); o2.location = loc; o2.rotation_euler.z = rot_z; return o2
RZ = math.atan2(dsaw.y, dsaw.x)
saw_parts = [mbox("SawBody", (0.46, 0.26, 0.3), HAND + dsaw * 0.05, saw_or, RZ),
             mbox("SawBar", (0.85, 0.04, 0.13), HAND + dsaw * 0.68 + Vector((0, 0, -0.04)), saw_gr, RZ),
             mbox("SawChain", (0.87, 0.05, 0.025), HAND + dsaw * 0.68 + Vector((0, 0, -0.11)), saw_bk, RZ),
             mbox("SawHandle", (0.06, 0.2, 0.16), HAND - dsaw * 0.16 + Vector((0, 0, 0.12)), saw_bk, RZ)]
saw = saw_parts[0]
for o in saw_parts:
    base_ = o.location.copy()
    for k in range(int((W(32) - W(21)) / 0.05)):   # engine vibration
        o.location = base_ + Vector(((k % 2) * 0.006, ((k // 2) % 2) * 0.006, (k % 3) * 0.004)); o.keyframe_insert("location", frame=F(W(21) + k * 0.05))
    o.location = base_
dust_saw_m = flat("Sawdust", "#D9BE8C", 0.9); rsd = random.Random(23); sawdust = []
for k in range(60):
    d_ = smooth_sph(f"Sawdust{k}", rsd.uniform(0.012, 0.025), CUT - dsaw * 0.3, dust_saw_m, 8); sawdust.append(d_)
    f0 = 1 + rsd.randrange(0, 12); p0 = CUT - dsaw * 0.3 + Vector((0, 0, -0.05))
    side = Vector((-dsaw.y, dsaw.x, 0)) * rsd.uniform(-0.6, 0.6)
    for fr, p_ in ((f0, p0), (f0 + 6, p0 - dsaw * 0.35 + side + Vector((0, 0, 0.15))), (f0 + 12, p0 - dsaw * 0.6 + side * 1.6 + Vector((0, 0, -0.8)))):
        d_.location = p_; d_.keyframe_insert("location", frame=fr)
    for fc in fcurves(d_): fc.modifiers.new("CYCLES")
wiggle(you_saw, "UpperArm.R", (4, 0, 3), 0.12, W(21), W(32))
wiggle(you_saw, "Head", (0, 0, 10), 0.8, W(21), W(32))
# 4) YOU walking behind the mower (mower moves with him, then dies)
you_mow = char("YouMow", "Casual2", (-3.0, -6.2, 0), 180, "Walk", 1)
MOWER = empty("MowerRoot", (-3.0, -7.0, 0))
mower = [box("Mower", (0.55, 0.75, 0.32), (-3.0, -7.0, 0.3), flat("MowerRed", "#C23A22", 0.4), col_props, 0.05),
         box("MowerHandle", (0.5, 0.05, 0.05), (-3.0, -6.3, 0.95), flat("Tire", "#1C1C1C", 0.8), col_props, 0.01)]
parent(mower, MOWER)
walk_path(you_mow, [(W(88) - 0.3, (-3.0, -4.6)), (W(91), (-3.0, -6.0)), (W(91) + 0.2, (-3.0, -6.05))])
keys(MOWER, "location", [(W(88) - 0.3, Vector((-3.0, -5.4, 0))), (W(91), Vector((-3.0, -6.8, 0))), (W(91) + 0.2, Vector((-3.0, -6.85, 0)))])
you_mow_stop = char("YouMowStop", "Casual2", (-3.0, -6.05, 0), 180, "Idle_Gun_Pointing", 12, FRUST)
wiggle(you_mow_stop, "Head", (6, 0, 14), 1.0, W(91), W(94))
# 5) phones + lawyer who walks from the neighbour to you
PHONE = {"UpperArm.L": (15, 0, -70), "LowerArm.L": (0, 0, -125)}
you_ph = char("YouPhone", "Casual2", (-4.6, -5.4, 0), 15, "Idle", 12, PHONE)
nb_ph = char("NbPhone", "Beach", (4.6, -5.4, 0), -15, "Idle", 12, PHONE)
for a_, ph_ in ((you_ph, 0.0), (nb_ph, 1.3)):
    wiggle(a_, "Head", (6, 0, 12), 1.4, W(127), W(138), ph_); wiggle(a_, "Chest", (4, 0, 6), 1.9, W(127), W(138), ph_)
phones = []
for i, a_ in enumerate((you_ph, nb_ph)):
    bpy.context.view_layer.update(); wb_ = max(("Wrist.L", "Wrist.R"), key=lambda b_: bone_pos(a_, b_).z)   # the hand at the ear
    ph = mbox(f"Phone{i}", (0.09, 0.025, 0.16), bone_pos(a_, wb_) + Vector((0, 0, 0.04)), flat("PhoneM", "#151515", 0.3)); bone_child(ph, a_, wb_); phones.append(ph)
TWO_PHONES = {"UpperArm.L": (15, 0, -70), "LowerArm.L": (0, 0, -125), "UpperArm.R": (-15, 0, 70), "LowerArm.R": (0, 0, 125)}
lawyer = char("Lawyer", "Suit", (0, -8.6, 0.0), 0, "Idle", 12, TWO_PHONES)
for b_ in ("Wrist.L", "Wrist.R"):
    ph = mbox(f"LawyerPhone{b_}", (0.09, 0.025, 0.16), bone_pos(lawyer, b_) + Vector((0, 0, 0.04)), flat("PhoneM2", "#151515", 0.3)); bone_child(ph, lawyer, b_)
wiggle(lawyer, "Head", (4, 0, 22), 1.0, W(127), W(138))   # looks left, right: talking to both
wiggle(lawyer, "Chest", (3, 0, 8), 1.0, W(127), W(138))
# 6) YOU waves from the ticket booth
bx = you["garage_center"][0]
you_wave = char("YouWave", "Casual2", (bx + 1.3, -8.6, 0), -10, "Wave", 1)
# 7) neighbour, front row, cooler (toasts with a can)
nb_front = char("NbFront", "Beach", (5.5, -12.1, 0.0), 180, "Idle", 20,
                {"Body": (0, 0, 0, 0, -0.42, 0.0), "Foot.L": (0, 0, 0, 0.1, 0.5, 0.05), "Foot.R": (0, 0, 0, -0.1, 0.5, 0.05), "LowerArm.R": (70, 0, 0)})
can = cyl("Can", 0.035, 0.12, bone_pos(nb_front, "Wrist.R", False) + Vector((0, 0, 0.06)), flat("CanRed", "#C0392B", 0.3)); bone_child(can, nb_front, "Wrist.R")
cooler = [box("Cooler", (0.55, 0.38, 0.38), (6.25, -11.8, 0.66), flat("CoolerBlue", "#2F6FB5", 0.4), col_props, 0.03),
          box("CoolerLid", (0.58, 0.41, 0.07), (6.25, -11.8, 0.88), flat("CoolerWhite", "#F2F2EE", 0.4), col_props, 0.02)]
wiggle(nb_front, "LowerArm.R", (35, 0, 0), 1.6, W(171), END_T + 1)
wiggle(nb_front, "Head", (6, 0, 12), 2.0, W(171), END_T + 1)

# ---------------- props ----------------
glass2 = flat("Glass2", "#2B3540", 0.06)
TRUCK, tparts, tip = vehicles.fire_truck("FireTruck")
TB = Vector((60, -16.5, 0)); TRUCK.location = TB
jet_m = translucent(flat("Jet", "#B4DDF2", 0.05, 0.15), 0.5)
COMB, cparts, reel = vehicles.combine("Combine")
COMB.rotation_euler.z = math.radians(-90)
keys(reel, "rotation_euler", [(0, Euler((0, 0, 0))), (END_T, Euler((0, math.radians(-360 * 40), 0)))])
dim_m = flat("DimWhite", "#FFFFFF", 0.5, 2.0)
dims = [box("Dim40", (12.2, 0.14, 0.05), (-4.55, -11.95, 0.95), dim_m, col_props, 0),
        text("Dim40T", "40 ft", (-4.55, -9.0, 0.3), 1.0, dim_m, (0, 0, 0)),
        box("Dim30", (9.1, 0.14, 0.05), (-4.55, -3.0, 0.3), dim_m, col_props, 0),
        text("Dim30T", "30 ft", (-4.55, -4.1, 0.3), 1.0, dim_m, (0, 0, 0))]
for sx in (-1, 1):  # end ticks
    dims += [box(f"Dim40e{sx}", (0.14, 0.7, 0.05), (-4.55 + sx * 6.1, -11.95, 0.95), dim_m, col_props, 0),
             box(f"Dim30e{sx}", (0.14, 0.7, 0.05), (-4.55 + sx * 4.55, -3.0, 0.3), dim_m, col_props, 0)]
import bmesh
gm = bpy.data.meshes.new("TallGrass"); bm = bmesh.new(); rg = random.Random(5)
for i in range(2600):
    x, y = rg.uniform(-9.0, -0.1), rg.uniform(-10.4, -1.6); h = rg.uniform(0.6, 1.0); a = rg.uniform(0, 6.28); lean = rg.uniform(-0.15, 0.15)
    v1 = bm.verts.new((x + 0.03 * math.cos(a), y + 0.03 * math.sin(a), 0)); v2 = bm.verts.new((x - 0.03 * math.cos(a), y - 0.03 * math.sin(a), 0))
    v3 = bm.verts.new((x + lean, y + lean, h)); bm.faces.new((v1, v2, v3))
bm.to_mesh(gm); bm.free(); tall = bpy.data.objects.new("TallGrass", gm); sc.collection.objects.link(tall)
gm.materials.append(flat("Blade", "#5E8F2E", 0.7))
smoke_m = soft_puff_mat("SmokeSoft", "#8C8C8C", 0.8)
smoke = [smooth_sph(f"Smoke{k}", 0.3, (-3.0 + 0.2 * k, -7.0, 0.7 + 0.35 * k), smoke_m) for k in range(5)]
# cornflake lawn: dry, curled chips with dark cracks between them
soil = box("CrackSoil", (9.1, 9.5, 0.01), (-4.55, (LAWN_Y0 + Y_FRONT) / 2, 0.006), flat("CrackDark", "#3B2716", 0.95), col_props, 0)
cm_ = bpy.data.meshes.new("Chips"); bm = bmesh.new(); rc_ = random.Random(21); cell = 0.42
nx, ny = int(9.1 / cell), int(9.5 / cell)
for i in range(nx):
    for j in range(ny):
        cx_, cy_ = -9.1 + (i + 0.5) * cell + rc_.uniform(-0.06, 0.06), LAWN_Y0 + (j + 0.5) * cell + rc_.uniform(-0.06, 0.06)
        r_ = cell * rc_.uniform(0.40, 0.47); n_ = rc_.choice((5, 6, 7)); rot_ = rc_.uniform(0, 6.28)
        vs = []
        for k in range(n_):
            a = rot_ + k * 2 * math.pi / n_ + rc_.uniform(-0.25, 0.25); rr = r_ * rc_.uniform(0.75, 1.1)
            vs.append(bm.verts.new((cx_ + rr * math.cos(a), cy_ + rr * math.sin(a), 0.012 + rc_.uniform(0.02, 0.07))))  # curled edges
        c_ = bm.verts.new((cx_, cy_, 0.012))
        for k in range(n_):
            f_ = bm.faces.new((c_, vs[k], vs[(k + 1) % n_])); f_.material_index = (i * 7 + j * 3) % 2
bm.to_mesh(cm_); bm.free(); chips = bpy.data.objects.new("Chips", cm_); sc.collection.objects.link(chips)
cm_.materials.append(mat("#C8923A", 0.9, 0.4, 14, "#A86F2A")); cm_.materials.append(mat("#B07A30", 0.9, 0.4, 14, "#8B5A22"))
CHIP_PIV = empty("ChipPiv", (-4.55, (LAWN_Y0 + Y_FRONT) / 2, 0)); parent([chips, soil], CHIP_PIV)
# overlays
def overlay(name, x0, x1, hexcol, z=0.012, rough=0.95, origin_left=False):
    o = box(name, (x1 - x0, 9.5, 0.01), ((x0 + x1) / 2, (LAWN_Y0 + Y_FRONT) / 2, z), flat(name + "M", hexcol, rough), col_props, 0)
    if origin_left:
        piv = empty(name + "Piv", (x0, (LAWN_Y0 + Y_FRONT) / 2, z)); parent([o], piv); return o, piv
    return o, o
stubble, stub_piv = overlay("Stubble", 0, 9.1, "#B9AE5E", z=0.03, origin_left=True)
stub_you, _ = overlay("StubbleYou", -9.1, 0, "#B9AE5E", z=0.03)
frost, _ = overlay("Frost", -9.1, 9.1, "#DCE6EA", z=0.04, rough=0.5)
field, _ = overlay("Field", -9.1, 9.1, "#3E9A34", z=0.05)
white = flat("White", "#EEEEEA", 0.5)
lines = [box(f"YardLine{k}", (0.12, 9.3, 0.01), (-8.1 + k * 1.8, (LAWN_Y0 + Y_FRONT) / 2, 0.06), white, col_props, 0) for k in range(10)]
# goalposts welded together from the old fence: plank uprights + crossbar, steel patch plates at every joint
steel_m = flat("WeldPlate", "#8E949A", 0.35); steel_m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8
goals = {-1: [], 1: []}
for sx in (-1, 1):
    gx = sx * 8.9; gy = (LAWN_Y0 + Y_FRONT) / 2
    g_ = [box(f"GoalPost{sx}", (0.16, 0.16, 3.0), (gx, gy, 1.5), fence_m, col_props, 0.01),
          box(f"GoalBar{sx}", (0.14, 3.7, 0.16), (gx, gy, 3.0), fence_m, col_props, 0.01)]
    for sy in (-1, 1):
        g_ += [box(f"GoalU{sx}{sy}", (0.13, 0.13, 3.5), (gx, gy + sy * 1.8, 4.75), fence_m, col_props, 0.01),
               box(f"GoalPlate{sx}{sy}", (0.22, 0.3, 0.3), (gx, gy + sy * 1.8, 3.0), steel_m, col_props, 0.005),
               box(f"GoalPlateU{sx}{sy}", (0.18, 0.18, 0.25), (gx, gy + sy * 1.8, 4.6), steel_m, col_props, 0.005)]
    g_ += [box(f"GoalPlateM{sx}", (0.22, 0.3, 0.3), (gx, gy, 3.0), steel_m, col_props, 0.005),
           box(f"GoalPlateB{sx}", (0.24, 0.24, 0.2), (gx, gy, 1.2), steel_m, col_props, 0.005)]
    for o in g_: o.location = o.location   # (boxes placed by location after creation, see mbox note)
    goals[sx] = g_
# dust at the garage
dust_m = soft_puff_mat("DustSoft", "#C9BBA2", 0.55)
dust = [smooth_sph(f"Dust{k}", 0.35, (-8.8 + random.Random(k).uniform(-2.0, 2.0), 2.5 + random.Random(k + 9).uniform(-2.5, 2.5), 3.6 + random.Random(k + 5).uniform(0, 1.0)), dust_m) for k in range(22)]
# mulch: irregular bark chips (3 shades) + fine bits, launched by the jet, arc over the houses; soft brown dust
mulch_ms = [mat("mulch", 0.95, 0.3, 14), flat("MulchDark", "#4A2E1A", 0.9), flat("MulchLight", "#8A5A36", 0.9)]
CHIPS = chip_meshes(12, 41); rm = random.Random(9); mulch = []
for k in range(900):
    fine = k >= 520
    p0 = Vector((rm.uniform(-8.4, -0.8), Y_FRONT - 0.75 + rm.uniform(-0.55, 0.55), 0.08))
    sz = rm.uniform(0.025, 0.05) if fine else rm.uniform(0.07, 0.17)
    me = CHIPS[k % len(CHIPS)].copy(); me.materials.append(mulch_ms[k % 3])
    m_ = bpy.data.objects.new(f"Mulch{k}", me); col_props.objects.link(m_); m_.location = p0; m_.scale = (sz, sz, sz); mulch.append(m_)
    t0 = W(74) + rm.uniform(0, 0.45); spd = rm.uniform(0.8, 1.25) * (1.15 if fine else 1.0)
    keys(m_, "location", [(t0, p0), (t0 + 0.4, p0 + Vector((rm.uniform(-2, 2), (3 + rm.uniform(0, 3)) * spd, (6 + rm.uniform(0, 4)) * spd))),
                          (t0 + 1.1, p0 + Vector((rm.uniform(-6, 6), (18 + rm.uniform(0, 8)) * spd, (14 + rm.uniform(0, 6)) * spd))),
                          (W(82) + 0.6, p0 + Vector((rm.uniform(-22, 22), (80 + rm.uniform(0, 40)) * spd, 10 + rm.uniform(0, 10))))])
    keys(m_, "rotation_euler", [(t0, Euler((rm.uniform(0, 3), rm.uniform(0, 3), rm.uniform(0, 3)))), (W(82), Euler((rm.uniform(10, 30), rm.uniform(10, 30), rm.uniform(0, 10))))])
    for fc in fcurves(m_):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR" if fc.data_path == "rotation_euler" else "BEZIER"
mulch_dust_m = soft_puff_mat("MulchDustSoft", "#6E4A2E", 0.55)
mulch_dust = []
for k in range(60):  # soft brown dust that billows up with the chips and drifts over the houses
    p0 = Vector((rm.uniform(-8.0, -1.0), Y_FRONT - 0.8 + rm.uniform(-0.4, 0.4), 0.4)); d = smooth_sph(f"MulchDust{k}", 1.0, p0, mulch_dust_m); mulch_dust.append(d)
    t0 = W(74) + rm.uniform(0, 0.5); low = k < 20   # first third stays low over the bed and settles
    if low:
        keys(d, "scale", [(t0, Vector((0.1, 0.1, 0.1))), (t0 + 0.5, Vector((1.2, 1.2, 0.8))), (W(82) + 0.6, Vector((2.6, 2.6, 1.4)))])
        keys(d, "location", [(t0, p0), (W(82) + 0.6, p0 + Vector((rm.uniform(-2, 2), rm.uniform(1, 4), rm.uniform(0.5, 1.5))))])
    else:
        keys(d, "scale", [(t0, Vector((0.1, 0.1, 0.1))), (t0 + 0.6, Vector((1.1, 1.1, 0.9))), (W(82) + 0.6, Vector((3.4, 3.4, 2.4)))])
        keys(d, "location", [(t0, p0), (t0 + 0.8, p0 + Vector((rm.uniform(-3, 3), 6 + rm.uniform(0, 4), 8 + rm.uniform(0, 4)))),
                             (W(82) + 0.6, p0 + Vector((rm.uniform(-12, 12), 45 + rm.uniform(0, 20), 14 + rm.uniform(0, 6))))])
# heating: pipes on the cut face, gas meter, ticket booth
pipe_m = flat("Pipe", "#C8331F", 0.35)
pts = []
for r, z in enumerate((-0.25, -0.55, -0.85, -1.15)):
    xs = (-8.8, -0.3) if r % 2 == 0 else (-0.3, -8.8)
    pts += [Vector((xs[0], LAWN_Y0 - 0.06, z)), Vector((xs[1], LAWN_Y0 - 0.06, z))]
pipes = curve("Pipes", pts, 0.07, pipe_m, 3)
for bp in pipes.data.splines[0].bezier_points: bp.handle_left_type = bp.handle_right_type = "VECTOR"
red = flat("Red", "#B3271E", 0.4)
meter = [box("GasMeter", (0.45, 0.3, 0.6), (-2.4, Y_FRONT - 0.18, 1.05), flat("MeterGrey", "#9AA0A3", 0.4), col_props, 0.03),
         cyl("MeterDial", 0.14, 0.04, (-2.4, Y_FRONT - 0.34, 1.12), white, rot=(math.radians(90), 0, 0))]
needle = box("MeterNeedle", (0.02, 0.02, 0.12), (-2.4, Y_FRONT - 0.37, 1.16), red, col_props, 0)
NEED_PIV = empty("NeedlePiv", (-2.4, Y_FRONT - 0.37, 1.12)); parent([needle], NEED_PIV)
booth = [box("Booth", (1.6, 1.4, 2.2), (bx, -7.5, 1.1), white, col_props, 0.04), box("BoothRoof", (1.9, 1.7, 0.15), (bx, -7.5, 2.3), red, col_props, 0.03),
         box("BoothWin", (1.2, 0.05, 0.7), (bx, -8.22, 1.4), glass2, col_props, 0), text("BoothSign", "$5", (bx, -8.3, 2.75), 0.7, flat("SignRed", "#B3271E", 0.4, 0.5))]
# night: floodlights, bleachers, crowd (cheering), marching band (real characters), scoreboard
bl_m, seat_m = flat("BleacherGrey", "#AEB3B6", 0.4), flat("BleacherSeat", "#D5D9DC", 0.35)
door_m, log_m = mat("garage_door", 0.6), flat("OakLog", "#6B4A2E", 0.85)
bleach_rows = []   # per row: list of objects (riser of roof shingles, seat plank from the garage door, oak-log supports)
for r in range(4):
    h = 0.45 + r * 0.5; y = -12.1 - r * 0.9; row = [mbox(f"Bleach{r}", (20, 0.9, h), Vector((0, y, h / 2)), roof_grey),
                                                     mbox(f"BleachSeat{r}", (20.2, 0.95, 0.07), Vector((0, y, h + 0.035)), door_m)]
    for k in range(6): row.append(cyl(f"BleachLog{r}_{k}", 0.17, 0.95, (-9.5 + k * 3.8, y, h / 2), log_m, rot=(math.radians(90), 0, 0), verts=12))
    bleach_rows.append(row)
for r in range(3):
    h = 0.45 + r * 0.5; x = -10.4 - r * 0.9; row = [mbox(f"BleachL{r}", (0.9, 9.0, h), Vector((x, -5.8, h / 2)), roof_grey),
                                                     mbox(f"BleachLSeat{r}", (0.95, 9.2, 0.07), Vector((x, -5.8, h + 0.035)), door_m)]
    for k in range(3): row.append(cyl(f"BleachLLog{r}_{k}", 0.17, 0.95, (x, -9.6 + k * 3.8, h / 2), log_m, rot=(0, math.radians(90), 0), verts=12))
    bleach_rows.append(row)
bleach = [o for row in bleach_rows for o in row]
# crowd: seated Quaternius characters (6 outfits x 2 arm poses), baked to static meshes and instanced
FAN_OUTFITS = ["Casual", "Worker", "Farmer", "Punk", "Adventurer", "Casual2"]
SEAT = {"Body": (0, 0, 0, 0, -0.42, 0.0), "Foot.L": (0, 0, 0, 0.1, 0.5, 0.05), "Foot.R": (0, 0, 0, -0.1, 0.5, 0.05)}
ARMS_UP = {"UpperArm.L": (0, 0, 55), "UpperArm.R": (0, 0, -55), "LowerArm.L": (0, 0, 40), "LowerArm.R": (0, 0, -40)}
def bake_variant(tag, outfit, pose):
    a_ = setlib.character(f"Bake{tag}", outfit, (0, 0, 0), 0.0, "Idle", 20, pose=pose)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); parts = []
    for o in [c for c in bpy.data.objects if c.parent == a_ and c.type == "MESH"]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); parts.append((me, a_.matrix_world.inverted() @ o.matrix_world))
    for o in [c for c in bpy.data.objects if c.parent == a_] + [a_]: bpy.data.objects.remove(o, do_unlink=True)
    return parts
VARIANTS = [bake_variant(f"{i}{j}", o_, dict(SEAT, **(ARMS_UP if j else {}))) for i, o_ in enumerate(FAN_OUTFITS) for j in (0, 1)]
crowd = []; crowd_rows = []; rc = random.Random(3); n = 0
def seated(name, loc, rot_deg, row):
    v = VARIANTS[rc.randrange(len(VARIANTS))]
    M = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    for k_, (me, ml) in enumerate(v):
        o = bpy.data.objects.new(f"{name}_{k_}", me); col_props.objects.link(o); o.matrix_world = M @ ml; row.append(o)
from mathutils import Matrix
for r in range(4):
    row = []
    for k in range(32):
        x = -9.5 + k * 0.6 + rc.uniform(-0.05, 0.05)
        if r <= 2 and 2.9 < x < 8.9: continue
        seated(f"P{n}", Vector((x, -12.1 - r * 0.9, r * 0.5)), 180 + rc.uniform(-10, 10), row); n += 1
    crowd_rows.append(row); crowd += row
for r in range(3):
    row = []
    for k in range(15):
        seated(f"P{n}", Vector((-10.4 - r * 0.9, -9.9 + k * 0.58, r * 0.5)), 90 + rc.uniform(-10, 10), row); n += 1
    crowd_rows.append(row); crowd += row
for ri, row in enumerate(crowd_rows):  # rows bob up and down (cheering), out of phase
    rp = empty(f"Row{ri}"); parent(row, rp)
    t = W(171); k = 0
    while t < END_T + 0.5:
        rp.location.z = 0.12 if k % 2 else 0.0; rp.keyframe_insert("location", index=2, frame=F(t)); t += 0.35 + 0.04 * ri; k += 1
fans = []; rf_ = random.Random(31)
fan_spots = [(0, x) for x in (3.2, 3.9, 7.5, 8.3)] + [(1, 3.2 + 0.72 * k) for k in range(8)] + [(2, 3.5 + 0.72 * k) for k in range(7)]
for fi, (r, x) in enumerate(fan_spots):
    a_ = char(f"Fan{fi}", FAN_OUTFITS[fi % len(FAN_OUTFITS)], (x, -12.1 - r * 0.9, r * 0.5), 180 + rf_.uniform(-12, 12), "Idle", 20, SEAT)
    wiggle(a_, "UpperArm.L", (0, 0, 35), 0.7 + 0.1 * (fi % 4), W(171), END_T + 1, fi * 0.7)
    wiggle(a_, "UpperArm.R", (0, 0, -35), 0.8 + 0.1 * (fi % 3), W(171), END_T + 1, fi * 0.4)
    wiggle(a_, "Head", (6, 0, 10), 1.3, W(171), END_T + 1, fi)
    fans.append(a_)
band_red = flat("BandRed", "#A51C1C", 0.5); band_white = flat("BandWhite", "#F2F2EE", 0.4)
BAND = empty("Band", (0, 0, 0.05)); band_arms = []
for i in range(3):
    for j in range(4):
        a_ = char(f"Band{i}{j}", "Suit", (-9.0 - i * 1.0, -8.4 + j * 1.5, 0.05), 90, "Walk", 1)
        for o in kids(a_):
            if o.type == "MESH":
                for si, m_ in enumerate(o.data.materials):
                    nmn = m_.name.lower() if m_ else ""
                    if not any(k_ in nmn for k_ in ("skin", "eye", "hair", "brow")):
                        o.data.materials[si] = band_white if "Legs" in o.name or "Feet" in o.name else band_red
        hat = cyl(f"BandHat{i}{j}", 0.13, 0.3, bone_pos(a_, "Head") + Vector((0, 0, 0.12)), band_white, verts=10); bone_child(hat, a_, "Head")
        band_arms.append(a_)
parent(band_arms, BAND)
flood = []; flood_lights = []
pole_m, lamp_m = flat("Pole", "#7D8285", 0.4), flat("Lamp", "#FFF6DD", 0.2, 0.0)
for i, (fx, fy) in enumerate([(-12.5, -12.0), (12.5, -12.0), (-12.5, -1.5), (12.5, -1.5)]):
    flood += [cyl(f"FloodPole{i}", 0.18, 14, (fx, fy, 7), pole_m), box(f"FloodHead{i}", (1.6, 0.4, 1.0), (fx, fy, 14.3), lamp_m, col_props, 0.05)]
    ld = bpy.data.lights.new(f"Flood{i}", "SPOT"); ld.energy = 0; ld.spot_size = math.radians(70); ld.color = (1.0, 0.96, 0.88); ld.shadow_soft_size = 1.5
    lo = bpy.data.objects.new(f"Flood{i}", ld); sc.collection.objects.link(lo); lo.location = (fx, fy, 14)
    lo.rotation_euler = (Vector((0, -7.5, 0)) - Vector((fx, fy, 14))).to_track_quat("-Z", "Y").to_euler(); flood_lights.append(lo)
# soft key light from the field onto the bleachers / the neighbour (front light)
kd = bpy.data.lights.new("FrontKey", "AREA"); kd.energy = 0; kd.size = 6.0; kd.color = (1.0, 0.95, 0.88)
key_l = bpy.data.objects.new("FrontKey", kd); sc.collection.objects.link(key_l); key_l.location = (4.0, -5.0, 4.5)
key_l.rotation_euler = (Vector((5.5, -12.3, 0.8)) - key_l.location).to_track_quat("-Z", "Y").to_euler()
board = [box("Scoreboard", (6, 0.4, 2.6), (0, 6.5, 9.0), flat("SBDark", "#1C1C1C", 0.8), col_props, 0.05), cyl("SBPole", 0.2, 8, (0, 6.7, 4), pole_m),
         text("SBText", "HOME 0   GUEST 0", (0, 6.25, 9.1), 0.55, flat("SBGlow", "#FFB347", 0.3, 6.0))]

# ---------------- timeline ----------------
T_CUT1, T_CUT2 = W(138), W(171)          # "Then November", "Friday night"
T_ADM = W(166)
T_LAND = W(27) + 0.75
keys(OAK_PIV, "rotation_euler", [(W(27), Euler((0, 0, 0))), (T_LAND, Euler((math.radians(-76), math.radians(-4), math.radians(12))))])
keys(OAK_PIV, "location", [(W(27), OAK_POS), (T_LAND, OAK_POS + Vector((-1.6, 6.6, 1.4)))])
# roof caves in visibly at impact, oak settles into it
groof = you["garage_roof"]
keys(groof, "scale", [(T_LAND - 0.05, Vector((1, 1, 1))), (T_LAND + 0.12, Vector((1.04, 1.0, 0.25))), (T_LAND + 0.3, Vector((1.02, 1.0, 0.3)))])
keys(groof, "rotation_euler", [(T_LAND - 0.05, Euler((0, 0, 0))), (T_LAND + 0.12, Euler((math.radians(6), math.radians(-10), 0)))])
keys(OAK_PIV, "location", [(T_LAND + 0.15, OAK_POS + Vector((-1.6, 6.6, 0.7)))])
for k, d_ in enumerate(dust):
    t0 = T_LAND + 0.02 * k
    keys(d_, "scale", [(t0, Vector((0.05, 0.05, 0.05))), (t0 + 0.5, Vector((1.4, 1.4, 1.0))), (t0 + 1.0, Vector((1.9, 1.9, 1.3)))])
    keys(d_, "location", [(t0, d_.location.copy()), (t0 + 1.0, d_.location + Vector((0, 0, 1.2)))])
visible(dust, [(T_LAND, T_LAND + 1.1)])
visible(kids(OAK_PIV) + [oak], [(0, WN(225))])   # the oak trunk becomes a bleacher support
sund = sun.data
for t, c_ in ((T_CUT2 - 0.04, (1.0, 0.84, 0.66)), (T_CUT2, (0.55, 0.68, 1.0))):
    sund.color = c_; sund.keyframe_insert("color", frame=F(t))
keys(sund, "energy", [(0, 7.5), (W(37), 7.5), (W(37) + 0.5, 11.0), (W(48), 11.0), (W(48) + 0.3, 7.5), (T_CUT1 - 0.04, 7.5), (T_CUT1, 3.0), (T_CUT2 - 0.04, 3.0), (T_CUT2, 1.6)])
wnodes = [n_ for n_ in bpy.context.scene.world.node_tree.nodes if n_.type == "BACKGROUND"]
for n_ in wnodes:  # blue hour: sky stays readable
    s0 = n_.inputs["Strength"].default_value
    for t, v in ((0, s0), (T_CUT1 - 0.04, s0), (T_CUT1, s0 * 0.55), (T_CUT2 - 0.04, s0 * 0.55), (T_CUT2, s0 * 0.4)):
        n_.inputs["Strength"].default_value = v; n_.inputs["Strength"].keyframe_insert("default_value", frame=F(t))
for t, v in ((0, DAY_EXPO), (T_CUT2 - 0.04, DAY_EXPO), (T_CUT2, NIGHT_EXPO)):
    sc.view_settings.exposure = v; sc.view_settings.keyframe_insert("exposure", frame=F(t))
for t, v in ((0, DAY_SAT), (T_CUT2 - 0.04, DAY_SAT), (T_CUT2, NIGHT_SAT)):
    HS.inputs["Saturation"].default_value = v; HS.inputs["Saturation"].keyframe_insert("default_value", frame=F(t))
for t, v in ((0, LIFT), (T_CUT2 - 0.04, LIFT), (T_CUT2, (1.0, 1.0, 1.0))):
    try: _cb_sock("Lift").default_value = (*v, 1.0); _cb_sock("Lift").keyframe_insert("default_value", frame=F(t))
    except Exception as e_: print("CB-KEY-SKIP", e_)
wb_view = sc.view_settings
for t, v in ((T_CUT2 - 0.04, 7600), (T_CUT2, 9500)):  # cooler white balance -> blue-hour sky, warm floodlights
    try: wb_view.white_balance_temperature = v; sc.keyframe_insert("view_settings.white_balance_temperature", frame=F(t))
    except Exception as e_: print("WB-KEY-SKIP", e_)
for m_ in (QREC["Green"], QREC["DarkGreen"]):
    ramp = next(n_ for n_ in m_.node_tree.nodes if n_.type == "VALTORGB")
    for e, col in zip(ramp.color_ramp.elements, (setlib.srgb("#8A5A2B"), setlib.srgb("#A8743A"))):
        c0 = tuple(e.color)
        e.color = c0; e.keyframe_insert("color", frame=F(T_CUT1 - 0.04)); e.color = col; e.keyframe_insert("color", frame=F(T_CUT1))
# characters / props visibility
visible(kids(you_hose) + [hose, wet] + drops, [(0, W(21)), (W(48), W(62))])
T_FLEE = W(120)
visible(kids(nb_chair) + [mug], [(0, T_FLEE)])
visible(chair, [(0, W(124))])
keys(CHAIR_PIV, "location", [(W(122) + 0.4, Vector((CX, CY, 0))), (W(124), Vector((CX + 4, CY + 3, 2.5)))])
keys(CHAIR_PIV, "rotation_euler", [(W(122) + 0.4, Euler((0, 0, 0))), (W(124), Euler((2.5, 1.0, 3.0)))])
walk_path(nb_run, [(T_FLEE, (CX, CY)), (T_FLEE + 1.6, (CX + 3.5, CY + 4.6))])
visible(kids(nb_run), [(T_FLEE, T_FLEE + 1.8)])
visible(kids(you_saw), [(W(21), W(32))])
visible(saw_parts, [(W(21), W(32))]); visible(sawdust, [(W(23), W(27) + 0.2)])
visible(kids(you_mow) + mower, [(W(88) - 0.3, W(91) + 0.2)])
visible(kids(you_mow_stop), [(W(91) + 0.2, W(94))])
visible(mower[:0], [(0, 1)]) if False else None
visible(smoke, [(W(91), W(94))])
for k, s_ in enumerate(smoke): keys(s_, "scale", [(W(91) + k * 0.15, Vector((0.01, 0.01, 0.01))), (W(91) + k * 0.15 + 0.4, Vector((1, 1, 1)))])
visible(kids(you_ph) + kids(nb_ph) + phones, [(W(127), T_CUT1)])
visible(kids(lawyer), [(W(127), T_CUT1)])
visible(kids(you_wave), [(T_ADM, T_CUT2)])
visible(kids(nb_front) + cooler, [(T_CUT2, END_T + 1)])
# cornflake: the lawn dries and cracks into curled chips
keys(CHIP_PIV, "scale", [(0, Vector((0.001, 0.001, 1))), (W(39), Vector((0.001, 0.001, 1))), (W(47) - 0.1, Vector((1, 1, 1)))])
visible([chips, soil], [(W(39), T_CUT1)])
# fire truck drives in, deck gun fires, mulch cloud
keys(TRUCK, "location", [(0, TB), (W(62), TB), (W(68) + 0.3, TB + Vector((-62.0, 0, 0)))])
bpy.context.view_layer.update()
TIP = Vector((-1.9, 0, 4.25)) + TB + Vector((-62.0, 0, 0))
P0, P1, P2 = TIP, TIP + Vector((-0.6, 5.0, 3.5)), Vector((-4.5, -2.0, 0.3))
core_m = flat("JetCore", "#9CCFEA", 0.05, 0.12); core_m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.22
try: core_m.surface_render_method = "BLENDED"
except Exception: core_m.blend_method = "BLEND"
jet = curve("Jet", [P0, P1, P2], 0.045, core_m, 3)
keys(jet.data, "bevel_factor_end", [(W(69), 0.0), (W(69) + 0.5, 1.0)])
def bez(t_): return (1 - t_) ** 2 * P0 + 2 * t_ * (1 - t_) * P1 + t_ ** 2 * P2
rj = random.Random(17); jet_drops = []
for k in range(170):
    r_ = rj.uniform(0.03, 0.11); d = smooth_sph(f"JetDrop{k}", r_, P0, jet_m, 12); jet_drops.append(d)
    f0 = 1 + rj.randrange(0, 18); side = Vector((rj.uniform(-1, 1), rj.uniform(-1, 1), rj.uniform(-0.6, 0.6)))
    for j in range(6):
        tt = j / 5; d.location = bez(tt) + side * (0.08 + 0.55 * tt * tt) + Vector((0, 0, rj.uniform(-0.1, 0.1)))
        d.keyframe_insert("location", frame=f0 + j * 3)
    for fc in fcurves(d): fc.modifiers.new("CYCLES")
visible([jet] + jet_drops, [(W(69), W(81))])
visible(tparts, [(W(62), W(81))])  # gone while the camera looks at the sky, so the move down to the grass never passes through it
bedyou = bpy.data.objects["BedYou"]; visible([bedyou], [(0, W(74) + 0.05)])
visible(mulch + mulch_dust, [(W(74), W(83) + 0.5)])
keys(tall, "scale", [(0, Vector((1, 1, 0.01))), (W(83), Vector((1, 1, 0.01))), (W(86), Vector((1, 1, 0.45))), (W(87), Vector((1, 1, 0.5))), (W(87) + 0.25, Vector((1, 1, 1.0)))])
visible([tall], [(W(83), W(99))])
visible([stub_you], [(W(99), T_CUT1)])
# combine: street -> front of your lawn (top view) -> through the fence -> turns onto his lawn and mows a swath
CB = lambda x, y: Vector((x, y, 0))
keys(COMB, "location", [(0, CB(-4.55, -26)), (W(94), CB(-4.55, -26)), (W(98) + 0.5, CB(-4.55, -15.6)), (W(107), CB(-4.55, -15.6)),
                        (W(112) + 0.3, CB(-4.55, -11.0)), (W(115), CB(-3.6, -8.0)), (W(121), CB(-1.5, -6.2)), (W(126) + 0.3, CB(4.2, -6.0))])
keys(COMB, "rotation_euler", [(W(112) + 0.3, Euler((0, 0, math.radians(-90)))), (W(121), Euler((0, 0, math.radians(-180))))])
visible(cparts, [(W(94), W(127))])
visible(dims, [(W(99) + 0.2, W(107))])
T_HIT = W(109) + 0.15   # header reaches the fence ("fence has to go")
rf = random.Random(4)
for k, b_ in enumerate(fence_boards):
    p0 = b_.location.copy(); dt = 0.03 * k
    keys(b_, "location", [(T_HIT + dt, p0), (T_HIT + dt + 0.35, p0 + Vector((rf.uniform(-1.5, 2.5), rf.uniform(1, 3), rf.uniform(1.5, 3)))),
                          (T_HIT + dt + 0.8, p0 + Vector((rf.uniform(-2, 4), rf.uniform(2, 5), -0.55)))])
    keys(b_, "rotation_euler", [(T_HIT + dt, Euler((0, 0, 0))), (T_HIT + dt + 0.8, Euler((rf.uniform(-1.6, 1.6), math.radians(90), rf.uniform(0, 3))))])
visible(fence_boards, [(0, T_CUT2)])
keys(stub_piv, "scale", [(0, Vector((0.001, 1, 1))), (W(121) - 0.4, Vector((0.001, 1, 1))), (W(126) + 0.3, Vector((1, 1, 1)))])
visible([stubble], [(W(121) - 0.4, T_CUT1)])
visible([frost], [(END_T + 5, END_T + 6)])   # flat frost slab retired (frosted lawn shader + blades instead)
T_DOWN, T_UP = W(147), W(159) + 0.1
front = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(("Street", "Sidewalk", "Verge", "Ground", "LawnAcross"))]
for o in front:
    o.hide_render = False; o.keyframe_insert("hide_render", frame=0)
    o.hide_render = True; o.keyframe_insert("hide_render", frame=F(T_DOWN))
    o.hide_render = False; o.keyframe_insert("hide_render", frame=F(T_UP))
keys(pipes.data, "bevel_factor_end", [(W(148), 0.0), (W(158), 1.0)])
visible([pipes], [(T_DOWN, T_UP)])
keys(NEED_PIV, "rotation_euler", [(WN(160), Euler((0, 0, 0))), (WN(165) + 0.5, Euler((0, math.radians(-3600), 0))),
                                   (WN(235), Euler((0, math.radians(-3600), 0))), (WN(241) + 0.4, Euler((0, math.radians(-7200), 0)))])
visible(booth, [(T_ADM, T_CUT2)])
for o in booth: keys(o, "scale", [(T_ADM, Vector((0.01, 0.01, 0.01))), (T_ADM + 0.3, Vector((1, 1, 1)))])
night = crowd + flood + board + [can]
visible(night, [(T_CUT2, END_T + 1)])
T_DEC = WN(166)                       # "Now you have the only green grass in the county."
visible([field], [(T_DEC - 0.3, END_T + 1)])
T_PAINT0, T_PAINT1 = WN(199), WN(202)  # "paint" ... "Every ten yards."
T_WELD = WN(210)
for k, ln in enumerate(lines):         # first line painted along its length with the cart, the other nine pop in one after another
    ln.data.vertices.foreach_set("co", [c for v in ln.data.vertices for c in (v.co.x, v.co.y, v.co.z)])
    if k == 0:
        piv = empty("LinePiv0", (ln.location.x, LAWN_Y0 + 0.6, 0.06)); parent([ln], piv)
        keys(piv, "scale", [(T_PAINT0, Vector((1, 0.001, 1))), (T_PAINT1 - 0.1, Vector((1, 1, 1)))])
        visible([ln], [(T_PAINT0, END_T + 1)])
    else:
        t_k = T_PAINT1 + (k - 1) * 0.13; visible([ln], [(t_k, END_T + 1)])
        keys(ln, "scale", [(t_k, Vector((1, 0.05, 1))), (t_k + 0.12, Vector((1, 1, 1)))])
visible(goals[1], [(T_WELD - 0.2, END_T + 1)]); visible(goals[-1], [(WN(214), END_T + 1)])
T_BUILD = WN(225)                      # "So you build bleachers ..."
for r, row in enumerate(bleach_rows):
    t_r = T_BUILD + r * 0.22; visible(row, [(t_r, END_T + 1)])
    for o in row: keys(o, "scale", [(t_r, Vector((1, 1, 0.02))), (t_r + 0.18, Vector((1, 1, 1)))])
for i, lo in enumerate(flood_lights):
    t_on = W(173) + i * 0.12
    keys(lo.data, "energy", [(0, 0), (T_CUT2 - 0.04, 0), (T_CUT2, 300000)])   # visibly on in every night shot
keys(kd, "energy", [(0, 0), (T_CUT2 - 0.04, 0), (T_CUT2, 2500)])
bsdf = lamp_m.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Emission Color"].default_value = (1, 0.96, 0.85, 1)
for t, v in ((0, 0.0), (T_CUT2 - 0.04, 0.0), (T_CUT2, 30)):
    bsdf.inputs["Emission Strength"].default_value = v; bsdf.inputs["Emission Strength"].keyframe_insert("default_value", frame=F(t))
visible([o for a_ in band_arms for o in kids(a_)], [(W(177) - 0.3, END_T + 1)])
visible([o for a_ in fans for o in kids(a_)], [(T_CUT2, END_T + 1)])
keys(BAND, "location", [(W(177) - 0.3, Vector((0, 0, 0.05))), (END_T, Vector((13.0, 0, 0.05)))])

# ---------------- November: frosted grass, fog, cold light ----------------
T_FR0, T_FR1 = W(140), W(142) + 0.3
frost.hide_render = True; frost.keyframe_insert("hide_render", frame=0)   # old flat frost slab retired
def frost_key(sock, v0, v1):
    for t, v in ((0, v0), (T_FR0, v0), (T_FR1, v1)):   # winter lasts to the end
        sock.default_value = v; sock.keyframe_insert("default_value", frame=F(t))
def frostify(m):
    """lawn texture stays visible; turns brown-grey and gets white-blue rime in noisy patches as frost (0..1) rises"""
    nt = m.node_tree; L_ = nt.links; b = nt.nodes["Principled BSDF"]; lk = b.inputs["Base Color"].links
    if not lk: return
    src = lk[0].from_socket
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.35; hs.inputs["Value"].default_value = 0.85
    hs.inputs["Hue"].default_value = 0.47; L_.new(src, hs.inputs["Color"])
    tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs["Factor"].default_value = 0.6
    L_.new(hs.outputs["Color"], tint.inputs["A"]); tint.inputs["B"].default_value = (*setlib.srgb("#9A8A70")[:3], 1)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 2
    geo_ = nt.nodes.new("ShaderNodeNewGeometry"); L_.new(geo_.outputs["Position"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.7
    mr.inputs["To Min"].default_value = 0.30; mr.inputs["To Max"].default_value = 0.38; L_.new(nz.outputs["Fac"], mr.inputs["Value"])   # even veil
    rime = nt.nodes.new("ShaderNodeMix"); rime.data_type = "RGBA"; rime.blend_type = "SCREEN"; L_.new(mr.outputs["Result"], rime.inputs["Factor"])  # lighten only: blade texture stays
    L_.new(tint.outputs["Result"], rime.inputs["A"]); rime.inputs["B"].default_value = (*setlib.srgb("#C8D8EA")[:3], 1)
    fin = nt.nodes.new("ShaderNodeMix"); fin.data_type = "RGBA"; L_.new(src, fin.inputs["A"]); L_.new(rime.outputs["Result"], fin.inputs["B"])
    L_.new(fin.outputs["Result"], b.inputs["Base Color"]); frost_key(fin.inputs["Factor"], 0.0, 1.0)
    frost_key(b.inputs["Roughness"], b.inputs["Roughness"].default_value, 0.6)
for m_ in {lawn_good, lawn_bad, lawn_plain, roof_grey, roof_brown}: frostify(m_)   # roofs rimed too: grey-white winter
# short frosted blades over both front lawns (read as grass in the low November shots)
fm = bpy.data.meshes.new("FrostBlades"); bm = bmesh.new(); rgf = random.Random(77)
for i in range(26000):
    x, y = rgf.uniform(-9.05, 9.05), rgf.uniform(-10.45, -1.1); h = rgf.uniform(0.05, 0.13); a = rgf.uniform(0, 6.28); lean = rgf.uniform(-0.04, 0.04)
    v1 = bm.verts.new((x + 0.012 * math.cos(a), y + 0.012 * math.sin(a), 0.0)); v2 = bm.verts.new((x - 0.012 * math.cos(a), y - 0.012 * math.sin(a), 0.0))
    v3 = bm.verts.new((x + lean, y + lean, h)); bm.faces.new((v1, v2, v3))
bm.to_mesh(fm); bm.free(); fblades = bpy.data.objects.new("FrostBlades", fm); sc.collection.objects.link(fblades)
bm_ = bpy.data.materials.new("FrostBlade"); bm_.use_nodes = True; nt_ = bm_.node_tree; bb_ = nt_.nodes["Principled BSDF"]
g_ = nt_.nodes.new("ShaderNodeNewGeometry"); sz_ = nt_.nodes.new("ShaderNodeSeparateXYZ"); nt_.links.new(g_.outputs["Position"], sz_.inputs[0])
mr_ = nt_.nodes.new("ShaderNodeMapRange"); mr_.inputs["From Min"].default_value = 0.02; mr_.inputs["From Max"].default_value = 0.11; nt_.links.new(sz_.outputs["Z"], mr_.inputs["Value"])
rp_ = nt_.nodes.new("ShaderNodeValToRGB"); nt_.links.new(mr_.outputs["Result"], rp_.inputs["Fac"])
rp_.color_ramp.elements[0].color = setlib.srgb("#6E6450"); rp_.color_ramp.elements[1].color = setlib.srgb("#A39A80"); rp_.color_ramp.elements[1].position = 0.55
fz_ = nt_.nodes.new("ShaderNodeMix"); fz_.data_type = "RGBA"; nt_.links.new(rp_.outputs["Color"], fz_.inputs["A"]); fz_.inputs["B"].default_value = (*setlib.srgb("#E4EEF6")[:3], 1)
tipm = nt_.nodes.new("ShaderNodeMath"); tipm.operation = "MULTIPLY"; nt_.links.new(mr_.outputs["Result"], tipm.inputs[0])
nt_.links.new(tipm.outputs[0], fz_.inputs["Factor"]); nt_.links.new(fz_.outputs["Result"], bb_.inputs["Base Color"]); bb_.inputs["Roughness"].default_value = 0.55
frost_key(tipm.inputs[1], 0.0, 1.1)   # rime creeps up the blades
fm.materials.append(bm_)
visible([fblades], [(T_CUT1, T_DEC - 0.3)])
# fog / haze volume (November: light grey-blue fog; night: thin haze so the floodlight cones show)
fog = box("FogVolume", (260, 260, 30), (0, 20, 14.9), bpy.data.materials.new("Fog"), col_props, 0)
fmat = fog.data.materials[0]; fmat.use_nodes = True; fnt = fmat.node_tree; fnt.nodes.remove(fnt.nodes["Principled BSDF"])
pv = fnt.nodes.new("ShaderNodeVolumePrincipled"); pv.inputs["Color"].default_value = (*setlib.srgb("#C9D3DC")[:3], 1)
fnt.links.new(pv.outputs[0], fnt.nodes["Material Output"].inputs["Volume"])
for t, v in ((0, 0.0), (T_CUT1 - 0.04, 0.0), (T_CUT1, 0.010), (T_DEC - 0.04, 0.010), (T_DEC, 0.0035), (T_CUT2 - 0.04, 0.0035), (T_CUT2, 0.0)):
    pv.inputs["Density"].default_value = v; pv.inputs["Density"].keyframe_insert("default_value", frame=F(t))
visible([fog], [(T_CUT1, T_CUT2)])
# night haze only as light cones under the floodlights
cone_m = bpy.data.materials.new("FloodCone"); cone_m.use_nodes = True; cnt = cone_m.node_tree; cnt.nodes.remove(cnt.nodes["Principled BSDF"])
cv = cnt.nodes.new("ShaderNodeVolumePrincipled"); cv.inputs["Density"].default_value = float(os.environ.get("CONE_DEN", "0.004")); cv.inputs["Color"].default_value = (1, 0.97, 0.9, 1)
cv.inputs["Anisotropy"].default_value = float(os.environ.get("CONE_ANISO", "0.7"))
cnt.links.new(cv.outputs[0], cnt.nodes["Material Output"].inputs["Volume"])
cones = []
for i, lo in enumerate(flood_lights):
    apex = lo.location.copy(); tgt_ = Vector((0, -7.5, 0)); d_ = (tgt_ - apex); L_c = d_.length
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=L_c * math.tan(math.radians(float(os.environ.get("CONE_ANG", "11")))), radius2=0.3, depth=L_c)
    c_ = bpy.context.active_object; c_.name = f"FloodCone{i}"; c_.data.materials.append(cone_m)
    c_.location = apex + d_ * 0.5; c_.rotation_mode = "QUATERNION"; c_.rotation_quaternion = (-d_).to_track_quat("Z", "Y"); cones.append(c_)
visible(cones, [(T_CUT2, END_T + 1)])
try: sc.eevee.volumetric_end = 160.0; sc.eevee.volumetric_tile_size = os.environ.get("VOL_TILE", "2"); sc.eevee.use_volumetric_shadows = True
except Exception as e_: print("VOL-SET", e_)
# cold light: blue-white sun, cooler white balance, lift slightly cool
for t, c_ in ((T_CUT1 - 0.04, (1.0, 0.84, 0.66)), (T_CUT1, (0.80, 0.88, 1.0))):
    sund.color = c_; sund.keyframe_insert("color", frame=F(t))
for t, v in ((T_CUT1 - 0.04, 7600), (T_CUT1, 8800)):
    try: sc.view_settings.white_balance_temperature = v; sc.keyframe_insert("view_settings.white_balance_temperature", frame=F(t))
    except Exception as e_: print("WB-KEY-SKIP", e_)
for t, v in ((T_CUT1 - 0.04, LIFT), (T_CUT1, (0.99, 1.0, 1.015)), (T_CUT2 - 0.04, (0.99, 1.0, 1.015)), (T_CUT2, (NLIFT,) * 3)):
    try: _cb_sock("Lift").default_value = (*v, 1.0); _cb_sock("Lift").keyframe_insert("default_value", frame=F(t))
    except Exception as e_: print("CB-KEY-SKIP", e_)
# ---------------- blue hour finale: dark blue -> violet sky, glow ----------------
wnt = sc.world.node_tree; env_ = next(n_ for n_ in wnt.nodes if n_.type == "TEX_ENVIRONMENT")
tcw = next(n_ for n_ in wnt.nodes if n_.type == "TEX_COORD")
sep = wnt.nodes.new("ShaderNodeSeparateXYZ"); wnt.links.new(tcw.outputs["Generated"], sep.inputs[0])
grad = wnt.nodes.new("ShaderNodeMapRange"); grad.inputs["From Min"].default_value = 0.0; grad.inputs["From Max"].default_value = 0.6
wnt.links.new(sep.outputs["Z"], grad.inputs["Value"])
skyr = wnt.nodes.new("ShaderNodeValToRGB"); wnt.links.new(grad.outputs["Result"], skyr.inputs["Fac"])
skyr.color_ramp.elements[0].color = (0.55, 0.36, 0.95, 1); skyr.color_ramp.elements[1].color = (0.12, 0.18, 0.75, 1)   # horizon violet -> zenith deep blue
mul = wnt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
wnt.links.new(env_.outputs["Color"], mul.inputs["A"]); wnt.links.new(skyr.outputs["Color"], mul.inputs["B"])
for l_ in [l_ for l_ in wnt.links if l_.from_node == env_ and l_.to_node.type == "BACKGROUND"]:
    to = l_.to_socket; wnt.links.remove(l_); wnt.links.new(mul.outputs["Result"], to)
for t, v in ((0, 0.0), (T_CUT2 - 0.04, 0.0), (T_CUT2, 1.0)):
    mul.inputs["Factor"].default_value = v; mul.inputs["Factor"].keyframe_insert("default_value", frame=F(t))
GL = next(n_ for n_ in CG.nodes if n_.bl_idname == "CompositorNodeGlare")
for nm_, vd, vn in (("Strength", 0.06, 0.16), ("Threshold", 0.85, 0.8)):
    try:
        for t, v in ((0, vd), (T_CUT2 - 0.04, vd), (T_CUT2, vn)):
            GL.inputs[nm_].default_value = v; GL.inputs[nm_].keyframe_insert("default_value", frame=F(t))
    except Exception as e_: print("GLARE-KEY", nm_, e_)
for lo in flood_lights: lo.data.spot_blend = 0.35


# ================= v2: December build-up (new script words 166-248) =================
def recolor_char(a_, top, bottom):
    for o in kids(a_):
        if o.type == "MESH":
            for si, m_ in enumerate(o.data.materials):
                nmn = m_.name.lower() if m_ else ""
                if not any(k_ in nmn for k_ in ("skin", "eye", "hair", "brow")):
                    o.data.materials[si] = bottom if ("Legs" in o.name or "Feet" in o.name) else top
def scale_char(a_, f): a_.scale = (f, f, f)
# garage pieces disappear when the bleachers are built from them
gar = [o for o in bpy.data.objects if o.name.startswith(("HouseYou_garage", "HouseYou_gd"))]
for o in gar:
    o.hide_render = False; o.keyframe_insert("hide_render", frame=0); o.hide_render = True; o.keyframe_insert("hide_render", frame=F(WN(225)))
# --- kids playing football on the green field
KID_OUT = ["Casual", "Punk", "Adventurer", "Casual2", "Worker"]
kid_a = char("KidA", KID_OUT[0], (-5.0, -6.2, 0), face((1, 0.3)) * 180 / math.pi, "Idle", 12); scale_char(kid_a, 0.62)
kid_b = char("KidB", KID_OUT[1], (2.0, -4.2, 0), face((-1, -0.3)) * 180 / math.pi, "Idle", 12); scale_char(kid_b, 0.62)
runners = []
for k in range(3):
    r_ = char(f"KidR{k}", KID_OUT[2 + k], (-2 + k * 1.5, -8 + k, 0), 0, "Run", 1); scale_char(r_, 0.62); runners.append(r_)
    c0 = Vector((-1.5 + k * 1.2, -6.0 + 0.6 * k)); rad = 1.6 + 0.4 * k; pts = []
    t = WN(178) - 0.1; a0 = k * 2.1
    while t < WN(197):
        pts.append((t, (c0.x + rad * math.cos(a0), c0.y + rad * math.sin(a0)))); t += 0.25; a0 += 0.55
    walk_path(r_, pts)
ball = smooth_sph("Football", 0.11, (-5, -6.2, 0.75), flat("Leather", "#7A3E1C", 0.6), 16); ball.scale = (1.0, 0.62, 0.62)
A_, B_ = Vector((-4.8, -6.1, 0.72)), Vector((1.8, -4.3, 0.72)); t = WN(178)
while t < WN(197):
    for k in range(9):
        u = k / 8; p_ = A_.lerp(B_, u) + Vector((0, 0, 3.2 * 4 * u * (1 - u)))
        ball.location = p_; ball.keyframe_insert("location", frame=F(t + u * 1.0))
    A_, B_ = B_, A_; t += 1.15
for k in range(int((WN(197) - WN(178)) / 0.1)):
    ball.rotation_euler = (0, k * 0.9, 0); ball.keyframe_insert("rotation_euler", frame=F(WN(178) + k * 0.1))
kids_all = kids(kid_a) + kids(kid_b) + [o for r_ in runners for o in kids(r_)] + [ball]
visible(kids_all, [(WN(178) - 0.1, WN(197))])
# --- yellow school bus pulls up, the team gets out
bus_y, bus_bk, bus_gl = flat("BusYellow", "#F2B705", 0.35), flat("BusBlack", "#1C1C1C", 0.5), flat("BusGlass", "#2B3540", 0.06)
BP = [mbox("BusBody", (11.0, 2.5, 2.3), Vector((0.4, 0, 1.75)), bus_y), mbox("BusHood", (1.6, 2.3, 1.2), Vector((-5.9, 0, 1.2)), bus_y),
      mbox("BusRoof", (10.8, 2.3, 0.18), Vector((0.4, 0, 2.98)), bus_y), mbox("BusBumperF", (0.25, 2.5, 0.3), Vector((-6.8, 0, 0.7)), bus_bk),
      mbox("BusBumperR", (0.25, 2.5, 0.3), Vector((6.0, 0, 0.7)), bus_bk), mbox("BusWind", (0.06, 2.2, 1.0), Vector((-5.07, 0, 2.3)), bus_gl)]
for sy in (-1, 1):
    BP += [mbox(f"BusStripe{sy}a", (11.0, 0.03, 0.08), Vector((0.4, sy * 1.26, 1.35)), bus_bk), mbox(f"BusStripe{sy}b", (11.0, 0.03, 0.08), Vector((0.4, sy * 1.26, 1.05)), bus_bk)]
    for k in range(8): BP.append(mbox(f"BusWin{sy}{k}", (0.95, 0.04, 0.75), Vector((-3.6 + k * 1.2, sy * 1.26, 2.25)), bus_gl))
BP.append(mbox("BusDoor", (0.9, 0.05, 1.9), Vector((-4.6, 1.27, 1.45)), bus_gl))
BP.append(cyl("BusStop", 0.22, 0.03, (-4.0, -1.42, 1.9), flat("StopRed", "#C0261C", 0.4), rot=(math.radians(90), 0, 0), verts=8))
for x_ in (-4.4, 3.6):
    for sy in (-1, 1): BP += vehicles._wheel(f"BusW{x_}{sy}", 0.55, 0.35, (x_, sy * 1.1, 0.55), flat("BusTire", "#151515", 0.85), flat("BusHub", "#B8BDC2", 0.3))
BUS = empty("Bus", (0, 0, 0)); vehicles.parent_all(BP, BUS)
keys(BUS, "location", [(0, Vector((60, -14.6, 0))), (WN(186) - 0.4, Vector((22, -14.6, 0))), (WN(190) + 0.4, Vector((3.0, -14.6, 0)))])
for fc in fcurves(BUS):
    for kp in fc.keyframe_points: kp.interpolation = "SINE"; kp.easing = "EASE_OUT"
visible(BP, [(WN(186) - 0.4, WN(197))])
jersey, jersey_w = flat("JerseyRed", "#B3271E", 0.6), flat("JerseyWhite", "#EEEEEA", 0.6)
team = []
for k in range(4):
    pl = char(f"Player{k}", ["Worker", "Casual", "Farmer", "Casual2"][k], (-1.6, -13.4, 0), 0, "Walk", 1); recolor_char(pl, jersey, jersey_w)
    t0 = WN(191) + 0.15 + k * 0.28
    walk_path(pl, [(t0, (-1.6, -13.4)), (t0 + 1.4, (-3.5 + k * 1.6, -9.8 + 0.3 * k))])
    visible(kids(pl), [(t0, WN(197))]); team.append(pl)
# --- their field is frozen (hard cut away and back): icy school field far from the set
ice = flat("Ice", "#CFE3EE", 0.06); ice.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.15
FZ = [mbox("IceField", (40, 24, 0.06), Vector((300, 2, 0.02)), ice)]
for k in range(7): FZ.append(mbox(f"IceLine{k}", (0.12, 22, 0.01), Vector((288 + k * 4, 2, 0.06)), flat("IceLineM", "#F4F7F8", 0.4)))
FZ += [cyl("IceGoalPost", 0.08, 3.0, (312, 2, 1.5), flat("IceGoal", "#E8C32E", 0.4)), cyl("IceGoalBar", 0.07, 3.6, (312, 2, 3.0), flat("IceGoal", "#E8C32E", 0.4), rot=(math.radians(90), 0, 0))]
for k in range(10): FZ.append(smooth_sph(f"SnowBank{k}", 1.2, Vector((282 + k * 4, -11, -0.6)), flat("Snow", "#EEF3F6", 0.7)))
for k in range(12): FZ.append(cyl(f"IceFence{k}", 0.04, 1.8, (282 + k * 3.3, 14, 0.9), flat("FencePole", "#9AA0A3", 0.4)))
slider = char("Slider", "Worker", (296, 0, 0), 90, "Run", 6, {"UpperArm.L": (0, 0, 60), "UpperArm.R": (0, 0, -60)}); recolor_char(slider, flat("JerseyBlue", "#2C5E9E", 0.6), jersey_w)
keys(slider, "location", [(WN(193), Vector((297.0, 0.4, 0.0))), (WN(197), Vector((302.5, -0.5, 0.0)))])
keys(slider, "rotation_euler", [(WN(193), Euler((0, 0, math.radians(80)))), (WN(197), Euler((math.radians(12), math.radians(-15), math.radians(290))))])
visible(FZ + kids(slider), [(WN(193) - 0.04, WN(197))])
# --- you paint the lines with a line-marker cart
you_paint = char("YouPaint", "Casual2", (-8.1, -11.3, 0), 0, "Walk", 1)
cart = [mbox("CartBox", (0.45, 0.7, 0.4), Vector((-8.1, -10.5, 0.42)), white), mbox("CartStripe", (0.46, 0.71, 0.08), Vector((-8.1, -10.5, 0.5)), red),
        cyl("CartWheel", 0.18, 0.08, (-8.1, -10.2, 0.18), flat("Tire", "#1C1C1C", 0.8), rot=(0, math.radians(90), 0)),
        mbox("CartHandle", (0.05, 0.05, 0.9), Vector((-8.1, -10.9, 0.85)), flat("Tire", "#1C1C1C", 0.8))]
CART = empty("Cart", (0, 0, 0)); vehicles.parent_all(cart, CART)
walk_path(you_paint, [(T_PAINT0 - 0.1, (-8.1, -11.6)), (T_PAINT1 - 0.1, (-8.1, -2.8))])
keys(CART, "location", [(T_PAINT0 - 0.1, Vector((0, -0.3, 0))), (T_PAINT1 - 0.1, Vector((0, 8.5, 0)))])
visible(kids(you_paint) + cart, [(T_PAINT0 - 0.15, WN(204) + 0.4)])
# --- the coach points at the end of the field, clipboard in hand
coach = char("Coach", "Farmer", (3.4, -9.6, 0), 90, "Idle_Gun_Pointing", 12)
bpy.context.view_layer.update()
clip_ = mbox("Clipboard", (0.24, 0.03, 0.32), bone_pos(coach, "Wrist.L") + Vector((0, 0, 0.05)), flat("ClipBrown", "#8A6A3E", 0.6)); bone_child(clip_, coach, "Wrist.L")
wiggle(coach, "Head", (0, 0, 8), 1.2, WN(205), WN(209) + 0.3)
visible(kids(coach) + [clip_], [(WN(205) - 0.1, WN(209) + 0.3)])
# --- you weld the goalposts: sparks + flickering arc light
you_weld = char("YouWeld", "Casual2", (8.25, -6.45, 0), face((0.6, 0.65)) * 180 / math.pi, "Idle_Gun_Pointing", 12, {"Head": (25, 0, 0)})
bpy.context.view_layer.update(); WH = bone_pos(you_weld, "Wrist.R")
torch = mbox("Torch", (0.06, 0.06, 0.3), WH, flat("TorchM", "#2A2A2A", 0.4)); bone_child(torch, you_weld, "Wrist.R")
WP = Vector((8.8, -5.85, WH.z)); spark_m = flat("Spark", "#FFC060", 0.2, 25.0); rs = random.Random(51); sparks = []
for k in range(70):
    d_ = smooth_sph(f"Spark{k}", rs.uniform(0.008, 0.016), WP, spark_m, 6); sparks.append(d_); f0 = 1 + rs.randrange(0, 10)
    v_ = Vector((rs.uniform(-1, 1), rs.uniform(-1, 1), rs.uniform(0.2, 1.2))).normalized() * rs.uniform(0.5, 1.1)
    for j in range(4):
        u = j / 3; d_.location = WP + v_ * u + Vector((0, 0, -1.2 * u * u)); d_.keyframe_insert("location", frame=f0 + j * 3)
    for fc in fcurves(d_): fc.modifiers.new("CYCLES")
ad_ = bpy.data.lights.new("ArcLight", "POINT"); ad_.color = (0.75, 0.85, 1.0); ad_.shadow_soft_size = 0.05
arc = bpy.data.objects.new("ArcLight", ad_); sc.collection.objects.link(arc); arc.location = WP + Vector((-0.1, -0.1, 0.05))
for k in range(int((WN(216) + 0.3 - T_WELD) * FPS)):
    ad_.energy = 0 if (k % 3 == 2) else (150 if k % 2 else 60); ad_.keyframe_insert("energy", frame=F(T_WELD) + k)
ad_.energy = 0; ad_.keyframe_insert("energy", frame=F(T_WELD) - 1); ad_.keyframe_insert("energy", frame=F(WN(216) + 0.3) + 1)
visible(kids(you_weld) + [torch] + sparks, [(T_WELD - 0.1, WN(216) + 0.3)])
# --- 200 people want to sit (standing at the edge), later queueing at the $5 booth
ST_VARIANTS = [bake_variant(f"St{i}", o_, None) for i, o_ in enumerate(FAN_OUTFITS)]
rq = random.Random(8)
def standing(name, loc, rot_deg, lst):
    v = ST_VARIANTS[rq.randrange(len(ST_VARIANTS))]; M = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(rot_deg), 4, "Z")
    for k_, (me, ml) in enumerate(v):
        o = bpy.data.objects.new(f"{name}_{k_}", me); col_props.objects.link(o); o.matrix_world = M @ ml; lst.append(o)
wait_crowd = []
for r in range(2):
    for k in range(34):
        standing(f"W{r}_{k}", Vector((-9.6 + k * 0.58 + rq.uniform(-0.1, 0.1), -11.9 - r * 0.7 + rq.uniform(-0.1, 0.1), 0.06)), 180 + rq.uniform(-25, 25), wait_crowd)
visible(wait_crowd, [(WN(217) - 0.1, T_BUILD - 0.05)])
queue = []
for k in range(8): standing(f"Q{k}", Vector((bx + 0.25, -8.7 - k * 0.62, 0.02)), 180 + rq.uniform(-10, 10), queue)
visible(queue, [(T_ADM, T_CUT2)])
for o in queue:   # "Five bucks.": the line shuffles one place forward
    p0 = o.location.copy(); keys(o, "location", [(WN(247), p0), (WN(247) + 0.45, p0 + Vector((0, 0.62, 0)))])

# ---------------- camera: continuous move, alternating wide / medium / close; hard cuts at "Then November" and "Friday night" ----------------
BAND_T0, BAND_X0 = W(177) - 0.3, -10.0   # band block centre x (columns at -9, -10, -11), moves +13 m until END_T
def bx_(t): return BAND_X0 + 13.0 * min(1, max(0, (t - BAND_T0) / (END_T - BAND_T0)))
TGT = empty("CamTarget")
cam = setlib.camera("Cam", (0, -30, 9), (0, -4, 1.5), lens=17)
tc = cam.constraints.new("TRACK_TO"); tc.target = TGT; tc.track_axis = "TRACK_NEGATIVE_Z"; tc.up_axis = "UP_Y"
K = 6.0; cam.data.sensor_height *= K; cam.data.dof.use_dof = True; cam.data.dof.focus_object = TGT; cam.data.dof.aperture_fstop = 2.8
OPEN = ((0, -27, 10.5), (0, -5, 0.6), 16)
SHOTS = [
    (0.0, *OPEN), (W(7) - 0.1, (0.3, -26.5, 10.2), (0.2, -5, 0.6), 16),                                     # wide
    (W(9), (5.5, -14.5, 3.0), (3.4, -6.6, 0.8), 22), (W(12) - 0.1, (5.0, -14.0, 2.9), (3.4, -6.6, 0.8), 22),   # medium: neighbour
    (W(13) + 0.3, (0.2, -11.0, 1.9), (-1.9, -5.6, 1.1), 26), (W(20), (0.0, -10.6, 1.8), (-1.9, -5.6, 1.1), 26),  # close: you
    (W(23) + 0.1, (-6.5, -12.9, 1.45), (-5.9, -10.0, 1.2), 26), (W(26), (-6.7, -13.0, 1.5), (-5.9, -10.0, 1.25), 26),   # side view: saw + sawdust readable  # close: chainsaw (slower pan in)
    (W(27) + 0.4, (-17.0, -7.5, 4.0), (-8.8, 1.8, 2.8), 19), (T_LAND, (-16.8, -7.2, 4.1), (-8.8, 2.4, 2.8), 19), (W(32) - 0.1, (-16.5, -6.9, 4.2), (-8.8, 2.6, 2.7), 20),  # close: roof + dust
    (W(36), (0, -21, 6.5), (-3.5, -5, 0.6), 18), (W(36) + 0.25, (0, -21, 6.2), (-3.5, -5, 0.6), 18),        # medium
    (W(38), (0, -21, 5.5), (-6, 20, 16), 18), (W(38) + 0.25, (0, -21, 5.5), (-6, 20, 16), 18),                 # sky (slower tilt up and down)
    (W(41) + 0.25, (-6.5, -12.4, 1.3), (-4.5, -7.5, 0.0), 24), (W(47) + 0.3, (-3.0, -11.6, 0.75), (-3.6, -8.4, 0.0), 26),  # close: cornflake chips
    (W(49) + 0.2, (0.6, -11.5, 2.4), (-1.9, -5.6, 1.0), 22), (W(53), (0.4, -9.2, 1.6), (-2.2, -6.2, 0.7), 26),     # medium -> close hose
    (W(60), (0.3, -8.8, 1.5), (-2.2, -6.4, 0.6), 26), (W(61) + 0.3, (1.0, -15.5, 4.2), (-2.2, -6.0, 0.4), 20),
    (W(64), (8, -30, 6.5), (-3, -15, 1.5), 18), (W(68) + 0.4, (5, -29, 6.0), (-3, -14, 2.0), 18),            # wide street
    (W(70), (-1.0, -21.5, 5.6), (-5.0, -10, 2.5), 22), (W(74), (-1.2, -21.0, 5.6), (-4.5, -4, 1.0), 22),     # close behind the cannon
    (W(77), (0, -22, 5.0), (-3, 4, 4), 18), (W(82) + 0.3, (0, -23, 6.0), (-1, 45, 14), 18),                  # follow the mulch cloud
    (W(84), (-4.5, -13.5, 0.7), (-4.5, -5, 0.6), 22), (W(87), (-4.5, -13.0, 0.45), (-4.5, -5, 0.7), 22),     # close: grass
    (W(89), (-0.8, -9.4, 1.5), (-3.0, -6.4, 0.6), 24), (W(93) + 0.3, (-0.9, -9.6, 1.5), (-3.0, -6.6, 0.6), 24),  # close: mower
    (W(96), (-3.2, -3.0, 6.2), (-4.5, -18, 2.4), 18), (W(98) + 0.5, (-3.4, -3.4, 5.8), (-4.5, -15.6, 2.4), 18),  # wide: combine from the front (reel, cab, auger)
    (W(99) + 0.3, (-3.2, -8.6, 21), (-3.2, -8.5, 0), 18), (W(106) + 0.2, (-3.2, -8.6, 21), (-3.2, -8.5, 0), 18),  # top view
    (W(108), (5.0, -14.0, 1.6), (0, -8.5, 1.2), 20), (W(112) + 0.2, (5.0, -13.5, 1.6), (0, -7.5, 1.2), 20),  # close: fence breaks
    (W(114), (-3.0, -25.5, 4.8), (-1.5, -6.5, 1.0), 18), (W(126) + 0.4, (6.5, -25.0, 4.8), (5.5, -6.0, 1.0), 18),  # side tracking along the swath
    (W(127) + 0.2, (5.9, -8.6, 1.75), (4.6, -5.4, 1.45), 28), (W(131) - 0.05, (5.7, -8.5, 1.72), (4.6, -5.4, 1.45), 28),      # close: neighbour calls
    (W(131) + 0.25, (-5.9, -8.6, 1.75), (-4.6, -5.4, 1.45), 28), (W(134) - 0.05, (-5.7, -8.5, 1.72), (-4.6, -5.4, 1.45), 28),  # close: you call
    (W(134) + 0.25, (0.0, -11.5, 1.7), (0.0, -8.6, 1.5), 28), (W(136) - 0.05, (0.0, -11.3, 1.68), (0.0, -8.6, 1.5), 28),      # close: same guy, two phones
    (T_CUT1 - 0.04, (0.0, -17.5, 2.8), (0.0, -6.5, 1.2), 20),                                                                   # pull back: small town
    (T_CUT1, *OPEN), (W(140), (0.6, -26.5, 10.2), (0.3, -5, 0.6), 16), (W(142) + 0.6, (-2.0, -18, 4.5), (-2.0, -5, 0.2), 20),
    (T_DOWN - 0.05, (-4.5, -15.5, 0.4), (-4.5, -9, 0.1), 20), (T_DOWN + 0.4, (-4.5, -14.0, -0.55), (-4.5, -9, -0.6), 20),
    (W(158), (-1.5, -14.0, -0.55), (-1.5, -9, -0.6), 20),
    (W(160) + 0.2, (-2.3, -3.4, 1.3), (-2.4, -1.0, 1.1), 26), (W(165) + 0.3, (-2.3, -3.5, 1.3), (-2.4, -1.0, 1.1), 26),
    (T_DEC + 0.1, (-2.0, -12.0, 4.5), (-1.5, -5.0, 0.5), 20), (WN(176), (0, -34, 40), (0, -4, 0), 17), (WN(177) + 0.5, (0, -37, 47), (0, -4, 0), 17),   # crane: only green rectangle
    (WN(178) + 1.0, (1.5, -11.2, 1.7), (-1.6, -5.4, 0.7), 22),   # crane comes down to the kids (1.6 s) (WN(185) + 0.2, (1.2, -11.5, 1.8), (-1.6, -5.4, 0.8), 22),       # kids play football
    (WN(186) + 0.1, (6.5, -9.0, 2.2), (6.0, -15.0, 1.4), 18), (WN(190) + 0.3, (6.0, -9.2, 2.0), (1.0, -14.2, 1.3), 18), (WN(193) - 0.04, (4.5, -8.6, 1.9), (-1.5, -12.0, 1.0), 20),   # curb side: team steps out    # bus pulls up, team gets out
    (WN(193), (299.5, -5.2, 1.2), (299.4, 0.0, 0.6), 18), (WN(197) - 0.04, (300.0, -5.1, 1.2), (300.2, 0.0, 0.6), 18),   # slider crosses the frame          # hard cut: frozen school field
    (WN(197), (-1.0, -16.0, 7.0), (-6.0, -6.0, 0.0), 18), (WN(204) + 0.3, (0.0, -17.0, 9.0), (-1.0, -5.5, 0.0), 17),           # hard cut back: painting the lines
    (WN(205) + 0.15, (1.4, -13.2, 1.7), (4.6, -8.6, 1.3), 26), (WN(208) + 0.3, (1.6, -13.0, 1.7), (4.6, -8.6, 1.3), 26),        # coach points
    (WN(209) + 0.15, (7.0, -7.7, 1.3), (8.8, -5.8, 1.3), 28), (WN(212), (7.1, -7.8, 1.35), (8.8, -5.8, 1.35), 28),              # close: welding sparks
    (WN(214), (4.2, -11.0, 2.4), (8.9, -5.75, 2.6), 20), (WN(216) + 0.3, (4.0, -11.4, 2.5), (8.9, -5.75, 2.7), 20),             # patched goalposts
    (WN(218) + 0.4, (0.0, -26.0, 4.5), (0.0, -10.5, 1.2), 17), (WN(221) + 0.1, (0.0, -25.5, 4.6), (0.0, -10.5, 1.2), 17),      # people want to sit
    (WN(225) + 0.2, (4.5, -8.0, 2.3), (-1.5, -13.3, 1.0), 18), (WN(233), (3.0, -8.3, 2.5), (-3.5, -13.3, 1.1), 18),   # close on the garage-part bleachers      # bleachers from the garage
    (WN(235) + 0.25, (-2.3, -3.4, 1.3), (-2.4, -1.0, 1.1), 26), (WN(241) + 0.3, (-2.3, -3.5, 1.3), (-2.4, -1.0, 1.1), 26),      # gas meter keeps spinning
    (T_ADM + 0.4, (-5.0, -17.0, 3.2), (-8.4, -7.8, 1.4), 20), (T_CUT2 - 0.04, (-4.6, -17.5, 3.3), (-8.2, -7.8, 1.4), 20),
    (T_CUT2, (0, -34, 6.0), (0, -5, 1.0), 17), (WN(251) - 0.04, (0, -33.5, 6.4), (0, -5, 1.0), 17),                       # Friday night: wide
    (WN(251), (9.2, -15.8, 1.7), (12.5, -12.0, 13.5), 24), (WN(252) - 0.04, (9.0, -15.6, 1.9), (12.5, -12.0, 13.8), 24),     # cut: Floodlights (pole head blazing)
    (WN(252), (3.0, -8.8, 2.3), (-3.0, -13.6, 1.3), 20), (WN(255) - 0.04, (0.5, -8.8, 2.5), (-5.5, -13.6, 1.3), 20),         # cut: Two hundred people on the garage bleachers
    (WN(255), (0, -33, 8.0), (0, -5, 0.7), 17), (W(179) + 0.3, (0, -31, 9.5), (0, -5, 0.5), 17),                            # cut: wide, the band marches in
    (W(181), (5.6, -20.0, 6.5), (5.6, -5.0, 1.0), 20), (W(182) + 0.25, (8.6, -11.0, 3.6), (6.5, -3.0, 0.5), 20), (W(183) + 0.1, (8.8, -8.6, 2.0), (5.9, -12.2, 0.9), 22),   # over the bleachers to the front row
    (W(185), (6.2, -9.3, 1.5), (5.9, -12.0, 0.85), 26), (W(188) + 0.1, (6.1, -9.5, 1.45), (5.9, -12.0, 0.85), 26),  # close: neighbour + cooler
    (W(189) + 0.55, (bx_(W(189) + 0.55) + 0.4, -11.6, 1.9), (bx_(W(189) + 0.55) + 0.15, -5.5, 0.75), 11.5),
    (W(190) + 0.25, (bx_(W(190) + 0.25) + 0.6, -11.6, 1.9), (bx_(W(190) + 0.25) + 0.35, -5.5, 0.75), 11.5),   # field level: whole band incl. hats, scoreboard above frame
    (W(190) + 0.6, (bx_(W(190) + 0.6) + 0.6, -10.8, 6.5), (bx_(W(190) + 0.6) + 0.3, -4.5, 0.6), 15),   # rise straight up first (no crowd cut at the bottom)
    (W(190) + 1.2, (-1.0, -19, 12.0), (-1.0, -4.5, 0.6), 17), (END_T, (0, -30, 36), (0, -3.5, 0.5), 17),               # crane up into the floodlit aerial
]
for t, v in ((0, 0.1), (T_LAND - 0.05, 0.1), (T_LAND, 0.35), (T_LAND + 1.1, 0.35), (T_LAND + 1.15, 0.1),
             (W(49) + 0.3, 0.1), (W(49) + 0.35, 0.35), (W(60) - 0.05, 0.35), (W(60), 0.1),
             (W(69) - 0.05, 0.1), (W(69), 0.35), (W(83) + 0.5, 0.35), (W(83) + 0.55, 0.1)):
    sc.render.motion_blur_shutter = v; sc.keyframe_insert("render.motion_blur_shutter", frame=F(t))
try:
    for fc in fcurves(sc):
        if fc.data_path == "render.motion_blur_shutter":
            for kp in fc.keyframe_points: kp.interpolation = "CONSTANT"
except Exception as e_: print("SHUTTER-INTERP", e_)
for t, loc, tgt, lens in SHOTS:
    key(cam, "location", t, Vector(loc)); key(TGT, "location", t, Vector(tgt)); key(cam.data, "lens", t, lens * K)

if os.environ.get("DEBUG_COVER"):
    import re as _re
    ST = json.load(open(os.path.join(ROOT, "output/voice/lawn/v2/sentence_times.json")))
    def camstate(fr):
        sc.frame_set(fr); bpy.context.view_layer.update(); return cam.matrix_world.translation.copy(), TGT.matrix_world.translation.copy()
    def vis(fr):
        sc.frame_set(fr); return {o.name for o in sc.objects if o.type in ("MESH", "CURVE", "FONT") and not o.hide_render}
    def grp(n): return _re.sub(r"[\d_.]+$", "", _re.sub(r"(\d+|_[A-Za-z0-9]+)$", "", n))
    rows = []
    for i, st_ in enumerate(ST):
        t0 = st_["start"]; t1 = ST[i + 1]["start"] if i + 1 < len(ST) else END_T
        f0, f1 = F(t0), max(F(t0) + 1, F(t1) - 1)
        c0, g0 = camstate(f0); c1, g1 = camstate(f1)
        jump = 0.0; prev = c0
        for fr in range(f0 + 1, f1 + 1):
            c, _ = camstate(fr); jump = max(jump, (c - prev).length); prev = c
        v0, v1 = vis(max(1, f0 - 2)), vis(f1)
        new = sorted({grp(n) for n in v1 - v0})[:6]
        rows.append({"i": i, "text": st_["text"], "start": round(t0, 2), "dur": round(t1 - t0, 2), "cam_move": round((c1 - c0).length + (g1 - g0).length, 2),
                     "cut": jump > 3.0, "new": new})
    json.dump(rows, open(os.path.join(ROOT, "output/voice/lawn/v2/coverage.json"), "w"), indent=1)
    sys.exit(0)
if os.environ.get("DEBUG_SLIDER"):
    sc.frame_set(F(58.4)); bpy.context.view_layer.update()
    from bpy_extras.object_utils import world_to_camera_view
    print("DBGS slider", tuple(round(v, 2) for v in slider.matrix_world.translation), slider.hide_render, [ (o.name, o.hide_render) for o in kids(slider)[:4]], "scale", tuple(slider.scale))
    print("DBGS cam", tuple(round(v, 2) for v in cam.matrix_world.translation), "proj", tuple(round(v, 2) for v in world_to_camera_view(sc, cam, slider.matrix_world.translation)))
    sys.exit(0)
if os.environ.get("DEBUG_SAW"):
    sc.frame_set(F(6.9)); bpy.context.view_layer.update()
    print("DBG HAND", HAND, "CUT", CUT, "dsaw", dsaw)
    for o in saw_parts + [SAW]: print("DBG", o.name, tuple(round(v, 2) for v in o.matrix_world.translation), o.hide_render, o.parent.name if o.parent else None)
    from bpy_extras.object_utils import world_to_camera_view
    for o in saw_parts: print("DBGV", o.name, tuple(round(v,3) for v in world_to_camera_view(sc, sc.camera, o.matrix_world.translation)), tuple(round(v,2) for v in o.dimensions), [m.name for m in o.data.materials], o.visible_get(), [c.name for c in o.users_collection])
    print("DBG wristR", bone_pos(you_saw, "Wrist.R"), "wristL", bone_pos(you_saw, "Wrist.L"), "arm", you_saw.location)
    sys.exit(0)
# thumbnail camera (THUMB="cx,cy,cz;tx,ty,tz;lens"): fixed camera, only for stills
if os.environ.get("THUMB"):
    c_, t_, l_ = os.environ["THUMB"].split(";")
    for o in (cam, TGT, cam.data): o.animation_data_clear()
    cam.location = Vector([float(v) for v in c_.split(",")]); TGT.location = Vector([float(v) for v in t_.split(",")]); cam.data.lens = float(l_) * K
# ---------------- render ----------------
if STILLS:
    for t in STILLS:
        sc.frame_set(F(t)); sc.render.filepath = f"{OUT}_{t:05.2f}.png"; bpy.ops.render.render(write_still=True)
else:
    fr = os.environ.get("FRAMES")
    if fr: sc.frame_start, sc.frame_end = [int(v) for v in fr.split("-")]
    sc.render.filepath = OUT; sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
