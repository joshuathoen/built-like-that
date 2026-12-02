"""Quick render check (no project assets): which device renders? Prints a line "GPU: engine=... cycles_device=...".
blender -b -P set/scenes/gpu_check.py                 # Eevee  -> output/test/gpu_check_eevee.png
ENGINE=CYCLES blender -b -P set/scenes/gpu_check.py   # Cycles -> output/test/gpu_check_cycles.png (OptiX on NVIDIA RTX, Metal on the Mac)
The first Cycles run on a new GPU/driver compiles kernels (a few minutes); later runs take seconds."""
import bpy, sys, os
SET = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ROOT = os.path.dirname(SET); sys.path.insert(0, SET)
import setlib
setlib.clear_scene(); setlib.render_setup(res=(540, 960), samples=32)
setlib.world_and_light()
bpy.ops.mesh.primitive_monkey_add(location=(0, 0, 1)); bpy.ops.object.shade_smooth()
bpy.ops.mesh.primitive_plane_add(size=20)
setlib.camera("Cam", (0, -5, 1.6), (0, 0, 1), lens=40)
out = os.path.join(ROOT, "output", "test", f"gpu_check_{'cycles' if bpy.context.scene.render.engine == 'CYCLES' else 'eevee'}.png")
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.context.scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("GPU-CHECK OK", out, flush=True)
