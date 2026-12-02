"""Style test: one house, lawn, street. Blender -b -P set/scenes/test_scene.py -- out.png"""
import bpy, sys, os
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, SET)
import importlib, setlib; importlib.reload(setlib)
out = sys.argv[sys.argv.index("--") + 1]
setlib.clear_scene(); setlib.render_setup()
setlib.world_and_light(sun_elev=38, sun_azim=-35, strength=4.0)
# layout: street along X at y=-14, sidewalk y=-10.5, lawn from y=-9.5 to y=6, house front at y=-4
setlib.street("Street", 80, 7.0, (0, -14.5, 0))
setlib.sidewalk("Sidewalk", 80, 1.5, (0, -10.25, 0.0))
setlib.box("Verge", (80, 0.5, 0.06), (0, -11.25, -0.03), setlib.mat("lawn_good", 0.95), setlib.coll("Street"), 0)
setlib.lawn("LawnHome", (30, 16), (0, -1.5, 0.0), "lawn_good")
setlib.lawn("LawnBeyond", (80, 40), (0, 26, -0.01), "lawn_good")
setlib.lawn("LawnOpp", (80, 20), (0, -28, 0.0), "lawn_good")
setlib.house("HouseA", (0, 0, 0), siding="siding_a", roof="roof_a")
setlib.house("HouseB", (24, 2, 0), siding="siding_b", roof="roof_b")
setlib.lawn("LawnB", (18, 16), (24, -1.5, 0.0), "lawn_good")
setlib.driveway("Drive", (3.4, 6.6), (8.5, -7.6, 0))
setlib.tree("TreeA", (-7.5, 3.5, 0), h=7.5, r=2.6, seed=1)
for i, x in enumerate([-30, -14, 2, 18, 34]):
    setlib.house(f"BG{i}", (x, 26, 0), siding=["siding_b", "siding_a"][i % 2], roof=["roof_b", "roof_a"][i % 2])
for i, x in enumerate([-22, -6, 10, 26]):
    setlib.tree(f"BGT{i}", (x, 18 + (i % 2) * 3, 0), h=6.5 + i % 2, r=2.4, seed=10 + i)
setlib.tree("TreeB", (12, 6, 0), h=7, r=2.6, seed=2)
setlib.picket_fence("Fence", 10, (-9.5, -9.2, 0))
setlib.camera("Cam", (14, -40, 9.5), (1.0, -3.0, 3.0), lens=32, dof_dist=38, fstop=16)
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SET, "test_scene.blend"))
