"""Episode 'lawn', opening shot, look v2 (textured, HDRI, AO, DOF, bloom).
CAM="x,y,z,tx,ty,tz,lens,fstop" Blender -b -P set/scenes/lawn_opening_v2.py -- out.png"""
import bpy, sys, os, math
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, SET)
import importlib, setlib; importlib.reload(setlib)
from setlib import box, mat, coll, tex_mat, lawn_mat
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
cam = [float(v) for v in os.environ.get("CAM", "-14,-31,19,-1,-5,1,32,1.4").split(",")]
setlib.clear_scene(); setlib.render_setup()
setlib.look_v2(samples=int(os.environ.get("SAMPLES", "96")), wb_temp=float(os.environ.get("WB", "7000")),
               bloom=0.06, exposure=float(os.environ.get("EXPO", "0.3")))
setlib.hdri_world(os.environ.get("HDRI", "kloofendal_48d_partly_cloudy_puresky"), strength=float(os.environ.get("HSTR", "0.5")),
                  rot_deg=float(os.environ.get("HROT", "0")), bg_strength=1.0)
setlib.sun(elev=float(os.environ.get("SUN_EL", "42")), azim=float(os.environ.get("SUN_AZ", "-20")), energy=float(os.environ.get("SUN_E", "7.5")), soft_deg=3.0, color=(1.0, 0.84, 0.66))

Y_FRONT, LAWN_Y0 = -1.0, -10.5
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
setlib.live_oak("Oak", (float(os.environ.get("OAK_X", "-5.8")), float(os.environ.get("OAK_Y", "-8.6")), 0), h=7.5, spread=float(os.environ.get("OAK_S", "3.8")), seed=4)
# flowerbeds with mulch + shrubs along both facades, walkways to the doors
for nm, x0, x1 in (("You", -9.0, -0.6), ("Nb", 0.6, 9.0)):
    box(f"Bed{nm}", (x1 - x0, 1.3, 0.08), ((x0 + x1) / 2, Y_FRONT - 0.75, 0.02), mat("mulch", 0.95, 0.3, 14), coll("Beds"), 0.02)
    for k in range(4):
        setlib.bush(f"Shrub{nm}{k}", (x0 + 0.9 + k * (x1 - x0 - 1.8) / 3, Y_FRONT - 0.7, 0.05), r=0.6, seed=hash(nm) % 97 + k)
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
import random as _r
for i, (cx, cy, n) in enumerate([(-26, 17, 3), (-9, 20, 4), (8, 18, 3), (24, 21, 4), (-40, 35, 6), (0, 40, 7), (40, 36, 6)]):
    _rc = _r.Random(60 + i) if False else None
    for j in range(n):
        import random as _rr; rr = _rr.Random(60 + i * 10 + j)
        setlib.live_oak(f"BGTC{i}_{j}", (cx + rr.uniform(-7, 7), cy + rr.uniform(-3, 3), 0), h=rr.uniform(4.2, 5.5), spread=rr.uniform(3.8, 5.0), seed=900 + i * 10 + j)
_rn = __import__("random").Random(7)
for i in range(70):  # far tree belt: random scatter, no rows (blurred by DOF)
    p = (_rn.uniform(-90, 90), _rn.uniform(45, 120), 0)
    if i % 3 == 0: setlib.live_oak(f"BGTO{i}", p, h=_rn.uniform(5.5, 8), spread=_rn.uniform(4, 6), seed=700 + i)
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

# ---------- camera ----------
c = setlib.camera("Cam", tuple(cam[0:3]), tuple(cam[3:6]), lens=cam[6])
K = float(os.environ.get("DOFK", "8"))
c.data.sensor_height *= K; c.data.lens *= K
c.data.dof.use_dof = True; c.data.dof.focus_distance = float(os.environ.get("FOCUS", 0)) or (Vector(cam[0:3]) - Vector(cam[3:6])).length
c.data.dof.aperture_fstop = cam[7]
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
if os.environ.get("SAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SET, "lawn_opening_v2.blend"))
