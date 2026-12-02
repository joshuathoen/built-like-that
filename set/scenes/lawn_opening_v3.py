"""Episode 'lawn', opening shot v3: Quaternius CC0 trees + characters, low sun, sky band.
CAM="x,y,z,tx,ty,tz,lens,fstop" Blender -b -P set/scenes/lawn_opening_v3.py -- out.png"""
import bpy, sys, os, math
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, SET)
import importlib, setlib; importlib.reload(setlib)
from setlib import box, mat, coll, tex_mat, lawn_mat
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
cam = [float(v) for v in os.environ.get("CAM", "-14,-31,19,-1,-5,1,32,1.4").split(",")]
setlib.clear_scene(); setlib.render_setup()
setlib.look_v2(samples=int(os.environ.get("SAMPLES", "96")), wb_temp=float(os.environ.get("WB", "7600")),
               bloom=0.06, exposure=float(os.environ.get("EXPO", "0.45")))
setlib.hdri_world(os.environ.get("HDRI", "kloofendal_48d_partly_cloudy_puresky"), strength=float(os.environ.get("HSTR", "0.5")),
                  rot_deg=float(os.environ.get("HROT", "0")), bg_strength=1.0)
setlib.sun(elev=float(os.environ.get("SUN_EL", "27")), azim=float(os.environ.get("SUN_AZ", "66")), energy=float(os.environ.get("SUN_E", "7.5")), soft_deg=3.0, color=(1.0, 0.84, 0.66))

Y_FRONT, LAWN_Y0 = -1.0, -10.5
QREC = {"Green": setlib.foliage_mat("#3E6526", "#5A7A30"), "DarkGreen": setlib.foliage_mat("#2B4A1B", "#3F5F25"),
        "Wood": mat("q_wood", 0.9), "White": mat("q_birch", 0.8), "Black": mat("q_bark_dark", 0.9), "Berry": mat("q_berry", 0.7)}
# ---------- geometry (same layout as v1 so later shots stay consistent) ----------
setlib.street("Street", 160, 7.5, (0, -16.0, 0))
setlib.sidewalk("Sidewalk", 160, 1.5, (0, -11.25, 0))
box("Verge", (160, 1.4, 0.06), (0, -12.7, -0.03), mat("lawn_good"), coll("Street"), 0)
setlib.lawn("LawnYou", (9.1, 9.5), (-4.55, (LAWN_Y0 + Y_FRONT) / 2, 0), "lawn_shade")
setlib.lawn("LawnNeighbor", (9.1, 9.5), (4.55, (LAWN_Y0 + Y_FRONT) / 2, 0), "lawn_good")
setlib.lawn("LawnYouSide", (6.4, 1.0), (-12.3, LAWN_Y0 + 0.5, -0.004), "lawn_shade")
box("Ground", (2000, 2000, 0.1), (0, 0, -0.4), mat("lawn_good"), coll("Ground"), 0)
setlib.lawn("LawnBack", (160, 60), (0, 29, -0.01), "lawn_good")
setlib.lawn("LawnAcross", (160, 40), (0, -39.8, 0), "lawn_good")
# garages on the OUTER sides -> the two lawns meet at the fence; each lawn 9.1 m (30 ft) wide
you = setlib.ranch_house("HouseYou", -15.5, -0.3, Y_FRONT, garage_side="left", brick="brick_tan", roof="roof_a")
nb = setlib.ranch_house("HouseNeighbor", 0.3, 15.5, Y_FRONT, garage_side="right", brick="brick_red", roof="roof_b")
for nm, h in (("You", you), ("Nb", nb)):
    gx = h["garage_center"][0]
    setlib.driveway(f"Drive{nm}", (5.4, abs(h["garage_front_y"] - LAWN_Y0) + 3.0), (gx, (h["garage_front_y"] + LAWN_Y0 - 3.0) / 2, 0.0))
setlib.wood_fence("Fence", (0, LAWN_Y0 + 0.6), (0, Y_FRONT - 0.2))
# flowerbeds with mulch + shrubs along both facades, walkways to the doors
for nm, x0, x1 in (("You", -9.0, -0.6), ("Nb", 0.6, 9.0)):
    box(f"Bed{nm}", (x1 - x0, 1.3, 0.08), ((x0 + x1) / 2, Y_FRONT - 0.75, 0.02), mat("mulch", 0.95, 0.3, 14), coll("Beds"), 0.02)
    for k in range(4):
        setlib.qtree(f"Shrub{nm}{k}", f"Bush_{1 + k % 2}", (x0 + 0.9 + k * (x1 - x0 - 1.8) / 3, Y_FRONT - 0.7, 0.05), 0.9 + 0.15 * (k % 2), rot_z=k * 1.3, recolor=QREC)
# side neighbours (partly in frame) + a few blurred houses behind, varied trees (no rows)
setlib.ranch_house("HouseL", -33, -18.8, Y_FRONT, garage_side="right", brick="brick_red", roof="roof_b")
setlib.lawn("LawnL", (17, 9.5), (-25.9, (LAWN_Y0 + Y_FRONT) / 2, -0.005), "lawn_good")
setlib.ranch_house("HouseR", 18.8, 33, Y_FRONT, garage_side="left", brick="brick_tan", roof="roof_a")
setlib.lawn("LawnR", (17, 9.5), (25.9, (LAWN_Y0 + Y_FRONT) / 2, -0.005), "lawn_good")
for i, (x, side) in enumerate([(-24, "right"), (-6, "left"), (12, "right"), (30, "left")]):
    setlib.ranch_house(f"BG{i}", x - 7, x + 7, 27, garage_side=side, brick=["brick_red", "brick_tan"][i % 2], roof=["roof_a", "roof_b"][(i + 1) % 2])
# backyards: privacy fences + irregular tree clusters (fill the mid-ground, no rows)
for i, (x0, x1) in enumerate([(-33, -15.8), (-15.5, -0.15), (0.15, 15.5), (15.8, 33)]):
    setlib.backyard_fence(f"BYF{i}", x0, x1, 9.2, 19.0)
_rn = __import__("random").Random(11)
TREES = ["CommonTree_1", "CommonTree_1", "CommonTree_3", "CommonTree_4", "CommonTree_4", "BirchTree_2"]
for i, (cx, cy, n) in enumerate([(-27, 16, 2), (-10, 19, 3), (9, 17, 2), (25, 20, 3), (-42, 34, 4), (-12, 38, 4), (14, 40, 4), (42, 35, 4)]):
    for j in range(n):  # irregular clusters, varied species and heights (no rows)
        setlib.qtree(f"BGT{i}_{j}", _rn.choice(TREES), (cx + _rn.uniform(-7, 7), cy + _rn.uniform(-3, 3), 0), _rn.uniform(5.5, 8.5), rot_z=_rn.uniform(0, 6.28), recolor=QREC)
for i in range(70):  # far belt, blurred by DOF, forms the skyline
    setlib.qtree(f"BGF_T{i}", _rn.choice(TREES), (_rn.uniform(-90, 90), _rn.uniform(45, 110), 0), _rn.uniform(5.5, 9), rot_z=_rn.uniform(0, 6.28), recolor=QREC)
for i, x in enumerate([-50, 45]):
    setlib.ranch_house(f"BGF{i}", x - 7, x + 7, 52, garage_side="left", brick="brick_tan", roof="roof_b")

# ---------- look v2 materials ----------
brick_tan = tex_mat("brick_tan", "brick_wall_001", tile=2.2, tint="#CDB497", tint_amt=0.6, tint_mode="MIX", sat=0.7, bright=1.3)
brick_red = tex_mat("brick_red", "brick_wall_001", tile=2.2, tint="#A9705A", tint_amt=0.45, tint_mode="MIX", sat=0.8, bright=1.25)
roof_grey = tex_mat("roof_grey", "grey_roof_01", tile=2.5, tint="#5A6472", tint_amt=0.35, sat=0.6)
roof_brown = tex_mat("roof_brown", "grey_roof_01", tile=2.5, tint="#7A5A42", tint_amt=0.55, sat=0.8)
concrete = tex_mat("concrete", "concrete_pavement", tile=2.0, sat=0.6, bright=1.15)
asphalt = tex_mat("asphalt", "asphalt_02", tile=4.0, sat=0.4, bright=0.9)
planks = tex_mat("planks", "weathered_planks", tile=1.6, sat=0.9, bright=1.45)
bark = tex_mat("bark", "bark_brown_02", tile=1.2)
lawn_good, lawn_bad = lawn_mat("good"), lawn_mat("bad", stripes=False)
lawn_plain = lawn_mat("good", tile=2.3, stripes=False)
foliage = setlib.foliage_mat("#355C26", "#5B7C31")
glass = bpy.data.materials.new("Glass"); glass.use_nodes = True
gb = glass.node_tree.nodes["Principled BSDF"]; gb.inputs["Base Color"].default_value = setlib.srgb("#2B3540"); gb.inputs["Roughness"].default_value = 0.06
door_white = mat("garage_door", 0.6); gd_line = mat("concrete", 0.7)
mapping = {"_garage_door": door_white, "_gd_line": gd_line}
for prefix, brick, roof in (("HouseYou", brick_tan, roof_grey), ("HouseNeighbor", brick_red, roof_brown),
                            ("HouseL", brick_red, roof_brown), ("HouseR", brick_tan, roof_grey)):
    mapping.update({f"{prefix}_garage_roof": roof,
                    f"{prefix}_roof": roof, f"{prefix}_garage": brick, f"{prefix}_body": brick, f"{prefix}_slab": concrete})
for i in range(4):
    p = f"BG{i}"; brick, roof = ((brick_red, roof_grey), (brick_tan, roof_brown))[i % 2]
    mapping.update({f"{p}_garage_roof": roof, f"{p}_roof": roof,
                    f"{p}_garage": brick, f"{p}_body": brick})
mapping.update({"_glass": glass, "Drive": concrete, "Sidewalk_slab": concrete, "Sidewalk_base": concrete, "_porch": concrete, "_step": concrete,
                "Street_asphalt": asphalt, "Street_curb": concrete, "Fence_": planks, "Oak_trunk": bark, "Oak_leaf": foliage,
                "Oak_crown": foliage, "BGT": None, "LawnYou_grass": lawn_bad, "LawnYouSide_grass": lawn_bad, "LawnNeighbor_grass": lawn_good,
                "_grass": lawn_plain, "Verge": lawn_plain, "Ground": lawn_plain})
setlib.retexture({k: v for k, v in mapping.items() if v is not None} | {"BGT": foliage} if False else {k: v for k, v in mapping.items() if v is not None})
fol_b = setlib.foliage_mat("#4A7432", "#7A9446")
for o in bpy.data.objects:  # background tree foliage, two tones so clusters read as different trees
    if o.name.startswith("BGT") and ("leaf" in o.name or "crown" in o.name):
        o.data.materials.clear(); o.data.materials.append(foliage if hash(o.name.split("_")[0]) % 2 else fol_b)
    if o.name.startswith("BGT") and "trunk" in o.name: o.data.materials.clear(); o.data.materials.append(bark)

# ---------- oak (Quaternius), shade caster, characters, props ----------
from mathutils import Euler
OAK = (float(os.environ.get("OAK_X", "-2.6")), float(os.environ.get("OAK_Y", "-8.4")), 0)
oak = setlib.qtree("Oak", os.environ.get("OAK_KIND", "CommonTree_1"), OAK, float(os.environ.get("OAK_H", "7.0")), rot_z=float(os.environ.get("OAK_ROT", "0.6")), recolor=QREC, spread=float(os.environ.get("OAK_S", "1.5")))
# invisible shade caster (parented to the oak, so felling the oak removes the shade): its shadow covers YOUR lawn only
sun_dir = Vector((-math.sin(math.radians(float(os.environ.get("SUN_AZ", "66")))) * math.cos(math.radians(float(os.environ.get("SUN_EL", "27")))),
                  math.cos(math.radians(float(os.environ.get("SUN_AZ", "66")))) * math.cos(math.radians(float(os.environ.get("SUN_EL", "27")))),
                  -math.sin(math.radians(float(os.environ.get("SUN_EL", "27"))))))
CH = 6.0
for k, (tx, ty, r) in enumerate([(-3.4, -6.0, 2.8), (-6.4, -4.8, 2.6), (-1.9, -7.9, 1.5), (-5.6, -8.0, 1.6), (-2.0, -3.2, 1.8)]):
    t = (CH) / -sun_dir.z; p = Vector((tx, ty, 0)) - sun_dir * t
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=p, segments=16, ring_count=8)
    cst = bpy.context.active_object; cst.name = f"OakShadeCaster{k}"; cst.scale = (1.0, 1.0, 0.25)
    cst.visible_camera = False; cst.visible_diffuse = False; cst.visible_glossy = False; cst.visible_transmission = False
    cst.visible_volume_scatter = False; cst.visible_shadow = True; cst.parent = oak; cst.matrix_parent_inverse = oak.matrix_world.inverted()

# NEIGHBOR: relaxed in a lounge chair on his green lawn, coffee mug in hand
CX, CY = float(os.environ.get("NB_X", "3.4")), float(os.environ.get("NB_Y", "-6.2"))
cm = mat("chair_frame", 0.35); cw = mat("chair_web", 0.8); cw2 = mat("chair_web2", 0.8); cc = coll("Props")
L, W = 1.0, 0.62
for sx in (-1, 1):  # side rails: seat rail + leg rest + backrest rail
    box(f"Chair_rail{sx}", (0.04, L, 0.04), (CX + sx * W / 2, CY - 0.2, 0.38), cm, cc, 0.01)
    box(f"Chair_back{sx}", (0.04, 0.9, 0.04), (CX + sx * W / 2, CY + 0.55, 0.68), cm, cc, 0.01, rot=(math.radians(-55), 0, 0))
    for ly in (-0.65, 0.25): box(f"Chair_leg{sx}{ly}", (0.04, 0.04, 0.38), (CX + sx * W / 2, CY + ly, 0.19), cm, cc, 0.01)
for k in range(7):  # webbing straps, alternating colours
    box(f"Chair_web{k}", (W, 0.1, 0.02), (CX, CY - 0.65 + k * 0.14, 0.40), cw if k % 2 else cw2, cc, 0.005)
for k in range(6):
    a = math.radians(-55); yy = CY + 0.2 + k * 0.13 * math.cos(-a) * -1 * -1
    box(f"Chair_bweb{k}", (W, 0.1, 0.02), (CX, CY + 0.18 + k * 0.125 * math.cos(math.radians(55)), 0.44 + k * 0.125 * math.sin(math.radians(55))), cw2 if k % 2 else cw, cc, 0.005, rot=(math.radians(-55), 0, 0))
nb_arm = setlib.character("Neighbor", os.environ.get("NB_OUTFIT", "Beach"), (CX, CY + 0.15, 0.0), math.radians(float(os.environ.get("NB_ROT", "-15"))), "Idle", 20,
    pose={"Body": (-35, 0, 0, 0, -0.52, 0.05), "Foot.L": (0, 0, 0, 0.05, 0.75, -0.25), "Foot.R": (0, 0, 0, -0.05, 0.8, -0.28),
          "Head": (25, 0, 0), "LowerArm.R": (70, 0, 0), "UpperArm.L": (0, 0, 20)})
bpy.context.view_layer.update()
wr = nb_arm.pose.bones["Wrist.R"]; hand = nb_arm.matrix_world @ wr.head
bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.11, location=hand + Vector((0, 0, 0.06)), vertices=16)
mug = bpy.context.active_object; mug.name = "Mug"; mug.data.materials.append(mat("mug", 0.3))

# YOU: frustrated with a garden hose on your yellow lawn (Idle_Gun_Pointing = arm forward, nozzle in hand)
YX, YY = float(os.environ.get("YOU_X", "-4.6")), float(os.environ.get("YOU_Y", "-6.0"))
you_arm = setlib.character("You", os.environ.get("YOU_OUTFIT", "Casual2"), (YX, YY, 0), math.radians(float(os.environ.get("YOU_ROT", "-35"))), "Idle_Gun_Pointing", 12,
    pose={"Head": (-18, 0, 0), "UpperArm.R": (-25, 0, 0)})
bpy.context.view_layer.update()
hand = you_arm.matrix_world @ you_arm.pose.bones["Wrist.R"].tail
fwd = hand - you_arm.matrix_world @ you_arm.pose.bones["LowerArm.R"].head; fwd.z = 0; fwd.normalize()
faucet = Vector(you["faucet_pos"])
cu = bpy.data.curves.new("Hose", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.018; cu.bevel_resolution = 2
spl = cu.splines.new("BEZIER"); mid = (faucet + hand) / 2; mid.z = 0.02
pts = [faucet, faucet + Vector((-0.3, -0.5, -0.78)), mid + Vector((0.6, 0.6, 0)), hand - fwd * 0.35 + Vector((0, 0, -0.55)), hand]
spl.bezier_points.add(len(pts) - 1)
for bp, p in zip(spl.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
ho = bpy.data.objects.new("Hose", cu); cc.objects.link(ho); cu.materials.append(mat("hose", 0.5))
# thin, sad water stream: short arc from nozzle into the dry grass
wcu = bpy.data.curves.new("Water", "CURVE"); wcu.dimensions = "3D"; wcu.bevel_depth = 0.006; wcu.bevel_resolution = 2
ws = wcu.splines.new("BEZIER"); end = hand + fwd * 0.85; end.z = 0.02
wp = [hand + fwd * 0.05, hand + fwd * 0.45 + Vector((0, 0, -0.12)), end]
ws.bezier_points.add(len(wp) - 1)
for bp, p in zip(ws.bezier_points, wp): bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
wo = bpy.data.objects.new("WaterStream", wcu); cc.objects.link(wo)
wm = bpy.data.materials.new("Water"); wm.use_nodes = True; wb = wm.node_tree.nodes["Principled BSDF"]
wb.inputs["Base Color"].default_value = setlib.srgb("#9FD3EE"); wb.inputs["Roughness"].default_value = 0.05; wb.inputs["Alpha"].default_value = 0.4
wb.inputs["Emission Color"].default_value = setlib.srgb("#BFE3F5"); wb.inputs["Emission Strength"].default_value = 0.1
wcu.materials.append(wm)
bpy.ops.mesh.primitive_circle_add(vertices=24, radius=0.35, fill_type="NGON", location=(end.x, end.y, 0.012))
wet = bpy.context.active_object; wet.name = "WetSpot"; wet.scale = (0.6, 0.45, 1); wet.data.materials.append(mat("earth_dark", 0.2))

# ---------- camera ----------
c = setlib.camera("Cam", tuple(cam[0:3]), tuple(cam[3:6]), lens=cam[6])
K = float(os.environ.get("DOFK", "8"))
c.data.sensor_height *= K; c.data.lens *= K
c.data.dof.use_dof = True; c.data.dof.focus_distance = float(os.environ.get("FOCUS", 0)) or (Vector(cam[0:3]) - Vector(cam[3:6])).length
c.data.dof.aperture_fstop = cam[7]
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
if os.environ.get("SAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SET, "lawn_opening_v2.blend"))
