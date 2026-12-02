"""Episode 'lawn', shot 1: opening wide. Blender -b -P set/scenes/lawn_opening.py -- out.png"""
import bpy, sys, os, math
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, SET)
import importlib, setlib; importlib.reload(setlib)
from setlib import box, mat, coll
out = sys.argv[sys.argv.index("--") + 1]
SUN_AZ = float(os.environ.get("SUN_AZ", "-100"))
setlib.clear_scene(); setlib.render_setup()
# low western sun (from -X, slightly front) -> oak shadow falls east across YOUR lawn
setlib.world_and_light(sun_elev=34, sun_azim=SUN_AZ, strength=4.2, sun_soft=3.0)

Y_FRONT = -1.0          # house front walls
LAWN_Y0 = -10.5         # lawn edge at sidewalk
# ground: street, sidewalk, verge
setlib.street("Street", 120, 7.5, (0, -16.0, 0))
setlib.sidewalk("Sidewalk", 120, 1.5, (0, -11.25, 0))
box("Verge", (120, 1.4, 0.06), (0, -12.7, -0.03), mat("lawn_good", 0.95), coll("Street"), 0)
# lawns (YOU: shaded/patchy, NEIGHBOR: lush)
setlib.lawn("LawnYou", (17, 9.5), (-8.5, (LAWN_Y0 + Y_FRONT) / 2, 0), "lawn_shade")
setlib.lawn("LawnNeighbor", (17, 9.5), (8.5, (LAWN_Y0 + Y_FRONT) / 2, 0), "lawn_good")
setlib.lawn("LawnBack", (400, 300), (0, 149, -0.01), "lawn_good")
box("Horizon", (6000, 6000, 0.1), (0, 0, -0.4), mat("lawn_good", 0.95), coll("Ground"), 0)
setlib.lawn("LawnSides", (120, 9.5), (0, (LAWN_Y0 + Y_FRONT) / 2, -0.012), "lawn_good")
setlib.lawn("LawnAcross", (400, 200), (0, -119.8, 0), "lawn_good")
# houses
you = setlib.ranch_house("HouseYou", -15.5, -1.2, Y_FRONT, garage_side="right", brick="brick_tan", roof="roof_a")
nb = setlib.ranch_house("HouseNeighbor", 1.2, 15.5, Y_FRONT, garage_side="left", brick="brick_red", roof="roof_b")
# driveways from garages to street
for nm, h in (("You", you), ("Nb", nb)):
    gx = h["garage_center"][0]
    setlib.driveway(f"Drive{nm}", (5.4, abs(h["garage_front_y"] - LAWN_Y0) + 3.0), (gx, (h["garage_front_y"] + LAWN_Y0 - 3.0) / 2, 0.0))
# fence on the property line between the driveways
setlib.wood_fence("Fence", (0, LAWN_Y0 + 0.6), (0, Y_FRONT - 0.2))
# live oak in YOUR front yard, left
setlib.live_oak("Oak", (-15.0, -6.5, 0), h=7.5, spread=5.0, seed=4)
# neighbours further along + across the street (sell the suburb)
setlib.ranch_house("HouseL", -33, -18.8, Y_FRONT, garage_side="right", brick="brick_red", roof="roof_b")
setlib.ranch_house("HouseR", 18.8, 33, Y_FRONT, garage_side="left", brick="brick_tan", roof="roof_a")
for i, x in enumerate([-40, -22, -4, 14, 32]):
    setlib.ranch_house(f"BG{i}", x - 7, x + 7, 22, garage_side=["left", "right"][i % 2],
                       brick=["brick_red", "brick_tan"][i % 2], roof=["roof_a", "roof_b"][i % 2])
for i, x in enumerate([-60, -46, 46, 60]):
    setlib.ranch_house(f"BG2_{i}", x - 7, x + 7, 22, garage_side="left", brick="brick_tan", roof="roof_b")
for i, x in enumerate([-50, -30, -12, 8, 26, 44, 62]):
    setlib.tree(f"BGF{i}", (x, 40 + (i % 3) * 4, 0), h=8, r=3.0, seed=40 + i)
# further suburb rows + distant tree line to hide the horizon
for row, yy in enumerate([52, 78, 104]):
    setlib.street(f"BackStreet{row}", 400, 7.0, (0, yy - 8, 0.12))
    for i in range(-5, 6):
        x = i * 15 + (row % 2) * 7
        setlib.ranch_house(f"R{row}_{i}", x - 6.5, x + 6.5, yy, garage_side=["left", "right"][(i + row) % 2],
                           brick=["brick_red", "brick_tan"][(i + row) % 2], roof=["roof_a", "roof_b"][(i * 7 + row) % 2])
        if (i + row) % 2: setlib.tree(f"RT{row}_{i}", (x + 7.5, yy + 13, 0), h=7.5, r=2.8, seed=100 + row * 20 + i)
for i in range(60):
    setlib.tree(f"Line{i}", (-150 + i * 5, 135 + (i % 3) * 4, 0), h=10, r=4.0, seed=300 + i)
for i, x in enumerate([-28, -10, 6, 24, 40]):
    setlib.tree(f"BGT{i}", (x, 15 + (i % 2) * 2, 0), h=7, r=2.6, seed=20 + i)
# far side of the street: sidewalk + mailboxes so the foreground is not empty
setlib.sidewalk("SidewalkAcross", 120, 1.5, (0, -21.0, 0.03))
for i, x in enumerate([-12, 6]):
    box(f"MailPost{i}", (0.12, 0.12, 1.1), (x, -12.3, 0.55), mat("wood_fence", 0.9), coll("Props"), 0.01)
    box(f"MailBox{i}", (0.28, 0.5, 0.3), (x, -12.3, 1.2), mat("asphalt", 0.6), coll("Props"), 0.04)
# camera: elevated, front-left, both houses in frame, HUD over sky
import os as _o
_c = [float(v) for v in _o.environ.get("CAM", "-33,-38,20,-4.5,-2,4.5,28").split(",")]
setlib.camera("Cam", tuple(_c[0:3]), tuple(_c[3:6]), lens=_c[6])
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SET, "lawn_opening.blend"))
