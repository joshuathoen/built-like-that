"""Reusable low-poly US-suburb set library (STYLEGUIDE.md §2-5).
Import from any scene script running inside Blender:
    import sys; sys.path.insert(0, SET_DIR); import setlib
All builders are deterministic (no randomness without fixed seed)."""
import bpy, bmesh, math, random, os
from mathutils import Vector

PAL = {
    "sky_top": "#5F95D3", "sky_bottom": "#B9D2EA",
    "lawn_good": "#4F8F34", "lawn_bad": "#9A9A4E",
    "earth_light": "#826242", "earth_dark": "#513C25", "gravel": "#B2BABA",
    "siding_a": "#D0CEC2", "siding_b": "#B9C3C9",
    "roof_a": "#4B586B", "roof_b": "#6D5337",
    "trim": "#EDE9E3", "concrete": "#B2AD9D", "asphalt": "#4A4A48",
    "copper": "#BB6B4D", "pvc": "#EDE9E3", "water": "#4FA3D9",
    "glass": "#2E3B48", "door": "#7A3B2E", "darkest": "#1C1A10",
    "stripe": "#E8E2CF", "trunk": "#6D5337", "foliage": "#4E7F35",
    "brick_tan": "#B89A7A", "brick_red": "#9E6450", "wood_fence": "#8A6A4A",
    "oak_leaf": "#3F6B2E", "oak_bark": "#5A4636", "garage_door": "#E4DFD3",
    "lawn_shade": "#8C8A4A", "mulch": "#5C3A24",
    "q_wood": "#5E4632", "q_birch": "#D9D6CC", "q_bark_dark": "#2A2622", "q_berry": "#8E2A2A",
    "chair_frame": "#C9CCCF", "chair_web": "#2F7F6F", "chair_web2": "#E9E4D6", "mug": "#F1EEE8", "hose": "#2E6B35",
}

def srgb(h):
    h = h.lstrip("#"); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, 1.0)

_mats = {}
def mat(name, rough=0.8, noise=0.0, noise_scale=8.0, color2=None, emission=0.0):
    """Matte principled material; optional noise blend to color2 for subtle variation."""
    key = (name, rough, noise, noise_scale, color2, emission)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(f"M_{name}" + (f"_{color2}" if color2 else ""))
    m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.25
    base = srgb(PAL.get(name, name))
    if noise > 0:
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = noise_scale
        n.inputs["Detail"].default_value = 3.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.5 - noise / 2
        ramp.color_ramp.elements[1].position = 0.5 + noise / 2
        ramp.color_ramp.elements[0].color = base
        ramp.color_ramp.elements[1].color = srgb(PAL.get(color2, color2)) if color2 else tuple(c * 0.8 for c in base[:3]) + (1,)
        nt.links.new(n.outputs["Fac"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = base
    if emission:
        b.inputs["Emission Color"].default_value = base; b.inputs["Emission Strength"].default_value = emission
    _mats[key] = m
    return m

def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    return c

def box(name, size, loc, material, c=None, bevel=0.02, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = 1; mod.limit_method = "ANGLE"
    o.data.materials.append(material)
    _move(o, c); return o

def _move(o, c):
    if c:
        for uc in list(o.users_collection): uc.objects.unlink(o)
        c.objects.link(o)

def prism_roof(name, w, d, h, overhang, loc, material, c=None):
    """Gable roof: ridge along X. w=width(X), d=depth(Y)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    W, D = w / 2 + overhang, d / 2 + overhang
    v = [bm.verts.new(p) for p in [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W, 0, h), (W, 0, h)]]
    for f in [(0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]: bm.faces.new([v[i] for i in f])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.data.materials.append(material)
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.12
    (c or bpy.context.scene.collection).objects.link(o); return o

def gable_walls(name, w, d, h, loc, material, c=None):
    """Triangular gable infill at both X ends (ridge along X)."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    for x in (-w / 2, w / 2):
        a, b_, t = bm.verts.new((x, -d / 2, 0)), bm.verts.new((x, d / 2, 0)), bm.verts.new((x, 0, h))
        bm.faces.new((a, b_, t))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.data.materials.append(material)
    (c or bpy.context.scene.collection).objects.link(o); return o

def house(name, origin=(0, 0, 0), w=11, d=8, floors=2, siding="siding_a", roof="roof_a", facing=-1):
    """Two-storey US colonial-ish house. Front faces -Y when facing=-1."""
    c = coll(name); ox, oy, oz = origin; fh = 2.9; H = floors * fh
    box(f"{name}_found", (w + 0.3, d + 0.3, 0.5), (ox, oy, oz + 0.25), mat("concrete"), c)
    box(f"{name}_body", (w, d, H), (ox, oy, oz + 0.5 + H / 2), mat(siding, 0.85), c)
    prism_roof(f"{name}_roof", w, d, 3.2, 0.45, (ox, oy, oz + 0.5 + H), mat(roof, 0.9), c)
    gable_walls(f"{name}_gable", w, d, 3.2, (ox, oy, oz + 0.5 + H), mat(siding, 0.85), c)
    fy = oy + facing * d / 2
    # windows: 4 per floor, door centered on ground floor
    for fl in range(floors):
        for i, x in enumerate([-4.0, -2.0, 2.0, 4.0]):
            if fl == 0 and abs(x) < 2.5 and False: continue
            z = oz + 0.5 + fl * fh + 1.6
            box(f"{name}_win_{fl}_{i}_frame", (1.15, 0.12, 1.55), (ox + x * w / 11, fy + facing * 0.04, z), mat("trim", 0.7), c, 0.01)
            box(f"{name}_win_{fl}_{i}_glass", (0.95, 0.14, 1.35), (ox + x * w / 11, fy + facing * 0.05, z), mat("glass", 0.15), c, 0)
            for s in (-1, 1):  # shutters
                box(f"{name}_shut_{fl}_{i}_{s}", (0.42, 0.1, 1.55), (ox + x * w / 11 + s * 0.82, fy + facing * 0.04, z), mat(roof, 0.85), c, 0.01)
    box(f"{name}_door", (1.1, 0.14, 2.2), (ox, fy + facing * 0.05, oz + 0.5 + 1.1), mat("door", 0.7), c, 0.01)
    box(f"{name}_doorframe", (1.4, 0.1, 2.45), (ox, fy + facing * 0.02, oz + 0.5 + 1.22), mat("trim", 0.7), c, 0.01)
    # porch slab + steps
    box(f"{name}_porch", (3.2, 1.6, 0.35), (ox, fy + facing * 0.8, oz + 0.33), mat("concrete"), c)
    box(f"{name}_step", (2.2, 0.6, 0.18), (ox, fy + facing * 1.9, oz + 0.09), mat("concrete"), c)
    # porch roof
    box(f"{name}_porchroof", (3.6, 2.0, 0.18), (ox, fy + facing * 1.0, oz + 0.5 + 2.75), mat("trim", 0.8), c)
    for s in (-1, 1):
        box(f"{name}_post{s}", (0.18, 0.18, 2.6), (ox + s * 1.55, fy + facing * 1.75, oz + 0.5 + 1.3 - 0.15), mat("trim", 0.8), c)
    box(f"{name}_chimney", (0.9, 0.9, 3.0), (ox + w * 0.32, oy + 1.4, oz + 0.5 + H + 2.0), mat("copper", 0.9, 0.08, 30), c)
    return c

def lawn(name, size, loc, color="lawn_good", depth=1.2, cut=False):
    """Lawn slab with an earth body below. Top is at loc z. With cut=True the earth
    side faces are shown as a cross-section (grass skin -> topsoil -> earth)."""
    c = coll(name); sx, sy = size; x, y, z = loc
    box(f"{name}_grass", (sx, sy, 0.08), (x, y, z - 0.04), mat(color, 0.95, 0.08, 6.0), c, 0)
    box(f"{name}_topsoil", (sx, sy, 0.3), (x, y, z - 0.23), mat("earth_dark", 0.95, 0.2, 12), c, 0)
    box(f"{name}_earth", (sx, sy, depth), (x, y, z - 0.38 - depth / 2), mat("earth_light", 0.95, 0.3, 18, "earth_dark"), c, 0)
    return c

def street(name, length, width, loc, c=None):
    c = c or coll(name); x, y, z = loc
    box(f"{name}_asphalt", (length, width, 0.1), (x, y, z - 0.15), mat("asphalt", 0.92, 0.06, 30), c, 0)
    for i in range(int(length // 6)):
        box(f"{name}_dash{i}", (2.6, 0.18, 0.02), (x - length / 2 + 3 + i * 6, y, z - 0.095), mat("stripe", 0.85), c, 0)
    for s in (-1, 1):
        box(f"{name}_curb{s}", (length, 0.3, 0.22), (x, y + s * (width / 2 + 0.15), z - 0.11), mat("concrete"), c, 0.02)
    return c

def sidewalk(name, length, width, loc, c=None):
    c = c or coll(name); x, y, z = loc
    box(f"{name}_base", (length, width + 0.02, 0.1), (x, y, z - 0.09), mat("concrete", 0.9), c, 0)
    for i in range(int(length // 1.6)):
        box(f"{name}_slab{i}", (1.585, width, 0.12), (x - length / 2 + 0.8 + i * 1.6, y, z - 0.06), mat("concrete", 0.85, 0.05, 20), c, 0.008)
    return c

def driveway(name, size, loc, c=None):
    c = c or coll(name)
    return box(f"{name}_drive", (size[0], size[1], 0.1), (loc[0], loc[1], loc[2] - 0.04), mat("concrete", 0.85), c, 0.01)

def tree(name, loc, h=6.0, r=2.2, seed=0, c=None):
    c = c or coll("Trees"); x, y, z = loc
    bpy.ops.mesh.primitive_cylinder_add(vertices=7, radius=0.22, depth=h * 0.5, location=(x, y, z + h * 0.25))
    t = bpy.context.active_object; t.name = f"{name}_trunk"; t.data.materials.append(mat("trunk", 0.9)); _move(t, c)
    rnd = random.Random(seed)
    for i in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r * (1 - i * 0.2),
            location=(x + rnd.uniform(-0.4, 0.4), y + rnd.uniform(-0.4, 0.4), z + h * 0.55 + i * r * 0.55))
        f = bpy.context.active_object; f.name = f"{name}_leaf{i}"; f.data.materials.append(mat("foliage", 0.9, 0.15, 4))
        bpy.ops.object.shade_flat(); _move(f, c)

def picket_fence(name, length, loc, axis="X", c=None):
    c = c or coll(name); x, y, z = loc; n = int(length / 0.35)
    for i in range(n):
        p = (x - length / 2 + i * 0.35, y, z + 0.5) if axis == "X" else (x, y - length / 2 + i * 0.35, z + 0.5)
        box(f"{name}_p{i}", (0.1, 0.06, 1.0) if axis == "X" else (0.06, 0.1, 1.0), p, mat("trim", 0.8), c, 0.01)
    for hgt in (0.3, 0.75):
        box(f"{name}_rail{hgt}", (length, 0.05, 0.08) if axis == "X" else (0.05, length, 0.08), (x, y, z + hgt), mat("trim", 0.8), c, 0)

def world_and_light(sun_elev=45, sun_azim=135, sun_soft=4.0, strength=3.2):
    sc = bpy.context.scene; w = sc.world or bpy.data.worlds.new("World"); sc.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB"); bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = srgb(PAL["sky_bottom"])
    ramp.color_ramp.elements[1].position = 0.22; ramp.color_ramp.elements[1].color = srgb(PAL["sky_top"])
    bg.inputs["Strength"].default_value = 1.0
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs[0])
    sd = bpy.data.lights.new("Sun", "SUN"); sd.energy = strength; sd.angle = math.radians(sun_soft)
    sd.color = (1.0, 0.94, 0.86)
    so = bpy.data.objects.new("Sun", sd); sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(90 - sun_elev), 0, math.radians(sun_azim))

def render_setup(res=(1080, 1920), fps=30, samples=64):
    sc = bpy.context.scene; r = sc.render
    r.engine = "BLENDER_EEVEE" if "BLENDER_EEVEE" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE_NEXT"
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100; r.fps = fps
    ee = sc.eevee
    for attr, val in [("taa_render_samples", samples), ("use_gtao", True), ("gtao_distance", 1.0),
                      ("use_shadows", True), ("shadow_ray_count", 2), ("shadow_step_count", 8),
                      ("use_raytracing", False), ("fast_gi_distance", 1.0)]:
        if hasattr(ee, attr): setattr(ee, attr, val)
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError as e:
        print("LOOK-FALLBACK", e)
    sc.view_settings.exposure = 0.15
    r.image_settings.file_format = "PNG"
    if os.environ.get("ENGINE", "").upper() == "CYCLES":   # opt-in; the look is tuned for Eevee
        r.engine = "CYCLES"; sc.cycles.samples = samples
    gpu_setup()

def gpu_setup():
    """Pick the render device. Eevee always renders on the GPU Blender runs on (Metal on the Mac, OpenGL/Vulkan
    on the NVIDIA card under Windows). For Cycles the compute device is chosen here: OPTIX (NVIDIA RTX) > CUDA >
    HIP > ONEAPI > METAL (Mac) > CPU. Override with env CYCLES_DEVICE=OPTIX|CUDA|METAL|CPU|..."""
    sc = bpy.context.scene
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        print("GPU: cycles add-on not available"); return None
    want = os.environ.get("CYCLES_DEVICE", "").upper()
    order = [want] if want else ["OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"]
    chosen = None
    for kind in order:
        if kind == "CPU": continue
        try:
            prefs.compute_device_type = kind
            prefs.refresh_devices()
        except (TypeError, AttributeError):   # enum is dynamic: types this build/OS does not offer raise TypeError
            continue
        devs = [d for d in prefs.devices if d.type == kind]
        if devs:
            for d in prefs.devices: d.use = d.type == kind
            chosen = kind; break
    if hasattr(sc, "cycles"):
        sc.cycles.device = "GPU" if chosen else "CPU"
    if not chosen: prefs.compute_device_type = "NONE"
    print(f"GPU: engine={sc.render.engine} cycles_device={chosen or 'CPU'}"
          f" devices={[d.name for d in prefs.devices if d.use] if chosen else []}", flush=True)
    return chosen

def camera(name, loc, target, lens=32, dof_dist=None, fstop=4.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
    o = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if dof_dist:
        cd.dof.use_dof = True; cd.dof.focus_distance = dof_dist; cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o; return o

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()


# ---------- Texas suburb builders ----------
def hip_roof(name, w, d, h, overhang, loc, material, c=None):
    """Hip roof: rectangle base, ridge along the longer axis."""
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    W, D = w / 2 + overhang, d / 2 + overhang
    r = max(0.0, (W - D)) if W >= D else 0.0
    base = [bm.verts.new(p) for p in [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0)]]
    a, b = bm.verts.new((-r, 0, h)), bm.verts.new((r, 0, h))
    bm.faces.new((base[0], base[1], b, a)); bm.faces.new((base[2], base[3], a, b))
    bm.faces.new((base[3], base[0], a)); bm.faces.new((base[1], base[2], b))
    bm.faces.new(list(reversed(base)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.data.materials.append(material)
    sol = o.modifiers.new("thick", "SOLIDIFY"); sol.thickness = 0.12
    (c or bpy.context.scene.collection).objects.link(o); return o

def ranch_house(name, x0, x1, y_front, depth=10.0, garage_side="right", garage_w=6.4,
                brick="brick_tan", roof="roof_a", trim_col="trim"):
    """Single-storey Texas brick ranch with attached two-car garage (front-facing).
    Spans x0..x1, front wall at y_front, extends to +Y. Returns dict of key objects."""
    c = coll(name); H = 3.0; out = {}
    if garage_side == "right": gx0, gx1, bx0, bx1 = x1 - garage_w, x1, x0, x1 - garage_w
    else: gx0, gx1, bx0, bx1 = x0, x0 + garage_w, x0 + garage_w, x1
    bw, cx = bx1 - bx0, (bx0 + bx1) / 2; yc = y_front + depth / 2
    box(f"{name}_slab", (x1 - x0 + 0.3, depth + 0.3, 0.3), ((x0 + x1) / 2, yc, 0.15), mat("concrete"), c)
    out["body"] = box(f"{name}_body", (bw, depth, H), (cx, yc, 0.3 + H / 2), mat(brick, 0.9, 0.05, 60), c)
    hip_roof(f"{name}_roof", bw, depth, 2.4, 0.6, (cx, yc, 0.3 + H), mat(roof, 0.9), c)
    for sx, sy, lx, ly in ((0, -1, bw + 1.2, 0.06), (0, 1, bw + 1.2, 0.06), (-1, 0, 0.06, depth + 1.2), (1, 0, 0.06, depth + 1.2)):
        box(f"{name}_fascia{sx}{sy}", (lx, ly, 0.22), (cx + sx * (bw / 2 + 0.6), yc + sy * (depth / 2 + 0.6), 0.3 + H - 0.02), mat(trim_col, 0.7), c, 0)
    gcx = (gx0 + gx1) / 2; gd = depth - 1.0; gyc = y_front + 0.5 + gd / 2 - 0.5
    out["garage"] = box(f"{name}_garage", (garage_w, gd, H - 0.3), (gcx, gyc, 0.3 + (H - 0.3) / 2), mat(brick, 0.9, 0.05, 60), c)
    out["garage_roof"] = hip_roof(f"{name}_garage_roof", garage_w + 0.6, gd, 1.8, 0.5, (gcx + (0.3 if garage_side == "right" else -0.3), gyc, 0.3 + H - 0.3), mat(roof, 0.9), c)
    gy = gyc - gd / 2
    out["garage_door"] = box(f"{name}_garage_door", (garage_w - 1.2, 0.12, 2.2), (gcx, gy - 0.04, 0.3 + 1.1), mat("garage_door", 0.7), c, 0.01)
    for k in range(1, 4):
        box(f"{name}_gd_line{k}", (garage_w - 1.25, 0.14, 0.03), (gcx, gy - 0.05, 0.3 + k * 0.55), mat("concrete", 0.8), c, 0)
    yf = y_front
    # front door (centred-ish toward garage) + windows
    dx = cx + (bw * 0.22 if garage_side == "right" else -bw * 0.22)
    box(f"{name}_door", (1.0, 0.14, 2.2), (dx, yf - 0.05, 0.3 + 1.1), mat("door", 0.7), c, 0.01)
    box(f"{name}_doorframe", (1.3, 0.1, 2.4), (dx, yf - 0.02, 0.3 + 1.2), mat(trim_col, 0.7), c, 0.01)
    wx = [bx0 + bw * f for f in (0.18, 0.42)] if garage_side == "right" else [bx1 - bw * f for f in (0.18, 0.42)]
    for i, x in enumerate(wx):
        box(f"{name}_win{i}_frame", (1.7, 0.12, 1.4), (x, yf - 0.04, 0.3 + 1.65), mat(trim_col, 0.7), c, 0.01)
        box(f"{name}_win{i}_glass", (1.5, 0.14, 1.2), (x, yf - 0.05, 0.3 + 1.65), mat("glass", 0.15), c, 0)
        box(f"{name}_win{i}_sill", (1.9, 0.25, 0.1), (x, yf - 0.1, 0.3 + 1.0), mat("concrete"), c, 0.01)
        box(f"{name}_win{i}_munv", (0.06, 0.16, 1.2), (x, yf - 0.07, 0.3 + 1.65), mat(trim_col, 0.7), c, 0)
        box(f"{name}_win{i}_munh", (1.5, 0.16, 0.06), (x, yf - 0.07, 0.3 + 1.65), mat(trim_col, 0.7), c, 0)
    out["faucet_pos"] = (bx0 + 0.6 if garage_side == "right" else bx1 - 0.6, yf - 0.1, 0.8)
    out["garage_center"] = (gcx, gyc, 0.3 + H); out["garage_front_y"] = gy
    return out

def live_oak(name, loc, h=7.5, spread=6.0, seed=3, c=None):
    """Texas live oak: short thick trunk, low wide flattened canopy. Parent empty at the trunk
    base (rotate it to fell the tree)."""
    c = c or coll(name); x, y, z = loc; rnd = random.Random(seed)
    root = bpy.data.objects.new(f"{name}_pivot", None); root.location = loc; c.objects.link(root)
    def add(o):
        _move(o, c); o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.55, radius2=0.3, depth=h * 0.72, location=(x, y, z + h * 0.36))
    t = bpy.context.active_object; t.name = f"{name}_trunk"; t.data.materials.append(mat("oak_bark", 0.95, 0.15, 10)); add(t)
    for ang, ln in ():  # limbs hidden inside canopy: disabled
        bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.22, depth=ln,
            location=(x + math.cos(ang) * ln * 0.35, y + math.sin(ang) * ln * 0.35, z + h * 0.62),
            rotation=(math.radians(55) * math.sin(ang), -math.radians(55) * math.cos(ang), 0))
        b = bpy.context.active_object; b.name = f"{name}_limb"; b.data.materials.append(mat("oak_bark", 0.95)); add(b)
    for i in range(22):
        a = i / 22 * math.tau + rnd.uniform(-0.3, 0.3); r = spread * rnd.uniform(0.3, 0.85)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=spread * rnd.uniform(0.22, 0.32),
            location=(x + math.cos(a) * r, y + math.sin(a) * r, z + h * rnd.uniform(0.74, 0.88)))
        f = bpy.context.active_object; f.name = f"{name}_leaf{i}"; f.scale = (1, 1, 0.55)
        f.data.materials.append(mat("oak_leaf", 0.9, 0.12, 3)); bpy.ops.object.shade_flat(); add(f)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=spread * 0.55, location=(x, y, z + h * 0.95))
    f = bpy.context.active_object; f.name = f"{name}_crown"; f.scale = (1, 1, 0.5)
    f.data.materials.append(mat("oak_leaf", 0.9, 0.12, 3)); bpy.ops.object.shade_flat(); add(f)
    return root

def wood_fence(name, p0, p1, height=1.2, c=None):
    """Board fence between two ground points (x,y)."""
    c = c or coll(name); a, b = Vector((*p0, 0)), Vector((*p1, 0)); d = b - a; L = d.length
    ang = math.atan2(d.y, d.x); n = int(L / 0.16)
    for i in range(n):
        p = a + d * ((i + 0.5) / n)
        box(f"{name}_b{i}", (0.15, 0.03, height), (p.x, p.y, height / 2), mat("wood_fence", 0.9, 0.1, 20), c, 0.005, rot=(0, 0, ang))
    for k in range(int(L / 2.4) + 1):
        p = a + d * min(1, k * 2.4 / L)
        box(f"{name}_post{k}", (0.12, 0.12, height + 0.1), (p.x, p.y, (height + 0.1) / 2), mat("wood_fence", 0.9), c, 0.01, rot=(0, 0, ang))
    return c


# =====================================================================
# Look v2 (STYLEGUIDE §3/§4): textured low-poly, HDRI sky, AO, DOF, bloom
# Textures: Poly Haven CC0, see assets/LICENSES.md
# =====================================================================
import os as _os
ASSETS = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "assets")

def _img(path, noncolor=False):
    im = bpy.data.images.load(path, check_existing=True)
    if noncolor: im.colorspace_settings.name = "Non-Color"
    return im

def _boxtex(nt, tex_id, tile, which="diff", noncolor=False):
    """World-space box-projected image texture (no UVs needed). tile = metres per repeat."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tile,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    t = nt.nodes.new("ShaderNodeTexImage"); t.projection = "BOX"; t.projection_blend = 0.25
    fn = [f for f in _os.listdir(f"{ASSETS}/textures/{tex_id}") if f.startswith(which)][0]
    t.image = _img(f"{ASSETS}/textures/{tex_id}/{fn}", noncolor)
    nt.links.new(mp.outputs["Vector"], t.inputs["Vector"]); return t

def tex_mat(name, tex_id, tile=2.0, tint=None, tint_amt=0.0, sat=1.0, bright=1.0, rough=None, bump=0.25, tint_mode="COLOR"):
    """Matte textured material. tint: palette key/hex blended over the texture (tint_amt 0..1);
    sat/bright adjust the texture before tinting."""
    key = ("tex", name, tex_id, tile, tint, tint_amt, sat, bright, rough, bump, tint_mode)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(f"T_{name}"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.2
    d = _boxtex(nt, tex_id, tile)
    hsv = nt.nodes.new("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = sat; hsv.inputs["Value"].default_value = bright
    nt.links.new(d.outputs["Color"], hsv.inputs["Color"]); col = hsv.outputs["Color"]
    if tint:
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = tint_mode
        mix.inputs["Factor"].default_value = abs(tint_amt); mix.inputs["B"].default_value = srgb(PAL.get(tint, tint))
        nt.links.new(col, mix.inputs["A"]); col = mix.outputs["Result"]
    nt.links.new(col, b.inputs["Base Color"])
    if rough is None and any(f.startswith("rough") for f in _os.listdir(f"{ASSETS}/textures/{tex_id}")):
        r = _boxtex(nt, tex_id, tile, "rough", True); nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = rough if rough is not None else 0.85
    if bump:
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(d.outputs["Color"], bw.inputs["Color"])
        bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = bump; bn.inputs["Distance"].default_value = 0.02
        nt.links.new(bw.outputs["Val"], bn.inputs["Height"]); nt.links.new(bn.outputs["Normal"], b.inputs["Normal"])
    _mats[key] = m; return m

def lawn_mat(kind="good", tile=1.6, stripes=True):
    """kind good: lush green with fine blade texture + mowing stripes.
    kind bad: patchy mix of straw-dry and tired green."""
    key = ("lawn", kind, tile, stripes)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(f"Lawn_{kind}"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.92
    if "Specular IOR Level" in b.inputs: b.inputs["Specular IOR Level"].default_value = 0.15
    blades = _boxtex(nt, "leafy_grass", tile); bw = nt.nodes.new("ShaderNodeRGBToBW"); L.new(blades.outputs["Color"], bw.inputs["Color"])
    detail = nt.nodes.new("ShaderNodeMapRange"); detail.inputs["From Min"].default_value = 0.05; detail.inputs["From Max"].default_value = 0.45
    detail.inputs["To Min"].default_value = 0.55; detail.inputs["To Max"].default_value = 1.35; L.new(bw.outputs["Val"], detail.inputs["Value"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 0.35; noise.inputs["Detail"].default_value = 4
    L.new(geo.outputs["Position"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); L.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    els = ramp.color_ramp.elements
    if kind == "good":
        els[0].position, els[0].color = 0.35, srgb("#4E7F30"); els[1].position, els[1].color = 0.7, srgb("#6A8F3C")
    else:
        els[0].position, els[0].color = 0.42, srgb("#B39A5C"); els[1].position, els[1].color = 0.6, srgb("#7E8A44")
        e = els.new(0.5); e.color = srgb("#9C8F52")
    col = ramp.outputs["Color"]
    if kind == "bad":  # dry straw texture shows through in patches
        dry = _boxtex(nt, "withered_grass", tile * 1.5)
        mk = nt.nodes.new("ShaderNodeTexNoise"); mk.inputs["Scale"].default_value = 0.9; mk.inputs["Detail"].default_value = 6
        L.new(geo.outputs["Position"], mk.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.45; mr.inputs["From Max"].default_value = 0.6
        L.new(mk.outputs["Fac"], mr.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; L.new(mr.outputs["Result"], mix.inputs["Factor"])
        L.new(col, mix.inputs["A"]); L.new(dry.outputs["Color"], mix.inputs["B"]); col = mix.outputs["Result"]
    big = _boxtex(nt, "leafy_grass", tile * 3.7); bbw = nt.nodes.new("ShaderNodeRGBToBW"); L.new(big.outputs["Color"], bbw.inputs["Color"])
    bmr = nt.nodes.new("ShaderNodeMapRange"); bmr.inputs["To Min"].default_value = 0.8; bmr.inputs["To Max"].default_value = 1.15
    L.new(bbw.outputs["Val"], bmr.inputs["Value"])
    dm = nt.nodes.new("ShaderNodeMath"); dm.operation = "MULTIPLY"; L.new(detail.outputs["Result"], dm.inputs[0]); L.new(bmr.outputs["Result"], dm.inputs[1])
    detail = dm
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    L.new(col, mul.inputs["A"]); cv = nt.nodes.new("ShaderNodeCombineColor")
    for s in ("Red", "Green", "Blue"): L.new(detail.outputs[0], cv.inputs[s])
    L.new(cv.outputs["Color"], mul.inputs["B"]); col = mul.outputs["Result"]
    if stripes and kind == "good":  # mowing stripes, 1.2 m bands along X
        sep = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sep.inputs["Vector"])
        mth = nt.nodes.new("ShaderNodeMath"); mth.operation = "PINGPONG"; mth.inputs[1].default_value = 0.9
        L.new(sep.outputs["X"], mth.inputs[0])
        rnd = nt.nodes.new("ShaderNodeMath"); rnd.operation = "ROUND"; L.new(mth.outputs[0], rnd.inputs[0])
        st = nt.nodes.new("ShaderNodeMapRange"); st.inputs["To Min"].default_value = 0.94; st.inputs["To Max"].default_value = 1.05
        L.new(rnd.outputs[0], st.inputs["Value"])
        m2 = nt.nodes.new("ShaderNodeVectorMath"); m2.operation = "SCALE"; L.new(col, m2.inputs[0]); L.new(st.outputs["Result"], m2.inputs["Scale"])
        col = m2.outputs["Vector"]
    L.new(col, b.inputs["Base Color"])
    bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = 0.35; bn.inputs["Distance"].default_value = 0.03
    L.new(bw.outputs["Val"], bn.inputs["Height"]); L.new(bn.outputs["Normal"], b.inputs["Normal"])
    _mats[key] = m; return m

def foliage_mat(base="#4E7F35", var="#6B8F3A"):
    key = ("fol", base, var)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new("Foliage"); m.use_nodes = True; nt = m.node_tree; L = nt.links
    b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.8
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 6.0; L.new(geo.outputs["Position"], vor.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; L.new(geo.outputs["Position"], nz.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); L.new(nz.outputs["Fac"], ramp.inputs["Fac"])
    ramp.color_ramp.elements[0].color = srgb(base); ramp.color_ramp.elements[1].color = srgb(var)
    ramp.color_ramp.elements[0].position = 0.35; ramp.color_ramp.elements[1].position = 0.65
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.75; mr.inputs["To Max"].default_value = 1.1
    L.new(vor.outputs["Distance"], mr.inputs["Value"])
    sc_ = nt.nodes.new("ShaderNodeVectorMath"); sc_.operation = "SCALE"; L.new(ramp.outputs["Color"], sc_.inputs[0]); L.new(mr.outputs["Result"], sc_.inputs["Scale"])
    L.new(sc_.outputs["Vector"], b.inputs["Base Color"])
    bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = 0.6; L.new(vor.outputs["Distance"], bn.inputs["Height"])
    L.new(bn.outputs["Normal"], b.inputs["Normal"])
    if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = 0.0
    _mats[key] = m; return m

def retexture(prefix_map):
    """Swap flat materials for textured ones on objects whose names contain a key.
    prefix_map: {name_substring: material}"""
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        for sub, m in prefix_map.items():
            if sub in o.name:
                o.data.materials.clear(); o.data.materials.append(m); break

def hdri_world(hdri_id, strength=1.0, rot_deg=0.0, bg_strength=None):
    sc = bpy.context.scene; w = sc.world or bpy.data.worlds.new("World"); sc.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); L = nt.links
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot_deg))
    env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = _img(f"{ASSETS}/hdri/{hdri_id}.exr")
    L.new(tc.outputs["Generated"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], env.inputs["Vector"])
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputWorld"); L.new(env.outputs["Color"], bg.inputs["Color"])
    if bg_strength is not None:  # separate camera-visible strength
        bg2 = nt.nodes.new("ShaderNodeBackground"); bg2.inputs["Strength"].default_value = bg_strength
        L.new(env.outputs["Color"], bg2.inputs["Color"])
        lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader")
        L.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); L.new(bg.outputs[0], mx.inputs[1]); L.new(bg2.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs[0])
    else:
        L.new(bg.outputs[0], out.inputs[0])

def sun(elev, azim, energy=4.0, soft_deg=2.5, color=(1.0, 0.88, 0.74)):
    sd = bpy.data.lights.new("Sun", "SUN"); sd.energy = energy; sd.angle = math.radians(soft_deg); sd.color = color
    so = bpy.data.objects.new("Sun", sd); bpy.context.scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim)); return so

def look_v2(samples=96, wb_temp=None, bloom=0.08, exposure=0.0):
    sc = bpy.context.scene; ee = sc.eevee
    for attr, val in [("taa_render_samples", samples), ("use_raytracing", True), ("use_fast_gi", True),
                      ("fast_gi_distance", 2.0), ("fast_gi_quality", 0.5), ("shadow_ray_count", 3), ("shadow_step_count", 12),
                      ("use_shadows", True), ("shadow_resolution_scale", 1.0)]:
        if hasattr(ee, attr):
            try: setattr(ee, attr, val)
            except Exception as e: print("EEVEE-SKIP", attr, e)
    vs = sc.view_settings
    try:
        vs.view_transform = "AgX"; vs.look = _os.environ.get("LOOK", "AgX - Medium High Contrast")
    except TypeError as e: print("LOOK-FALLBACK", e)
    vs.exposure = exposure
    if wb_temp:
        vs.use_white_balance = True; vs.white_balance_temperature = wb_temp
    if bloom:
        ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers"); gl = ng.nodes.new("CompositorNodeGlare"); go = ng.nodes.new("NodeGroupOutput")
        try:
            gl.inputs["Type"].default_value = "Bloom"
        except Exception as e: print("GLARE-TYPE", e)
        for k, v in (("Threshold", 0.85), ("Strength", bloom), ("Size", 0.6), ("Quality", "High")):
            try: gl.inputs[k].default_value = v
            except Exception as e: print("GLARE", k, e)
        hs = ng.nodes.new("CompositorNodeHueSat")
        try: hs.inputs["Saturation"].default_value = float(_os.environ.get("SATC", "0.85"))
        except Exception as e: print("HUESAT", e, [i.name for i in hs.inputs])
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"]); ng.links.new(gl.outputs["Image"], hs.inputs["Image"])
        ng.links.new(hs.outputs["Image"], go.inputs[0])
        sc.compositing_node_group = ng
        sc.render.use_compositing = True

def bush(name, loc, r=0.7, seed=0, c=None):
    c = c or coll("Shrubs"); rnd = random.Random(seed)
    for i in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=r * rnd.uniform(0.7, 1.0),
            location=(loc[0] + rnd.uniform(-r, r) * 0.6, loc[1] + rnd.uniform(-r, r) * 0.3, loc[2] + r * 0.55))
        o = bpy.context.active_object; o.name = f"{name}_{i}"; o.scale = (1, 1, 0.75)
        o.data.materials.append(foliage_mat("#3E6A2B", "#5C7F33")); bpy.ops.object.shade_flat(); _move(o, c)


def backyard_fence(name, x0, x1, y0, y1, height=1.9):
    """Texas-style 6 ft privacy fence around a backyard (three sides, open to the house)."""
    c = coll(name); m = tex_mat("planks_bg", "weathered_planks", tile=1.6, sat=0.9, bright=1.35)
    for (a, b) in (((x0, y0), (x0, y1)), ((x0, y1), (x1, y1)), ((x1, y1), (x1, y0))):
        A, B = Vector((*a, 0)), Vector((*b, 0)); d = B - A
        box(f"{name}_{a}_{b}", (d.length, 0.08, height), ((A + B) / 2 + Vector((0, 0, height / 2))), m, c, 0,
            rot=(0, 0, math.atan2(d.y, d.x)))

def tree_cluster(name, center, n=5, spread=6.0, seed=0, hmin=7, hmax=11):
    rnd = random.Random(seed)
    for i in range(n):
        tree(f"{name}_{i}", (center[0] + rnd.uniform(-spread, spread), center[1] + rnd.uniform(-spread / 2, spread / 2), 0),
             h=rnd.uniform(hmin, hmax), r=rnd.uniform(2.4, 3.6), seed=seed * 31 + i)


# ---------- Quaternius CC0 assets (trees, characters) ----------
QDIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "models", "quaternius")

def qtree(name, kind, loc, height, rot_z=0.0, c=None, recolor=None, spread=1.0):
    """Append a Quaternius nature mesh (e.g. 'CommonTree_3'), scale to `height` m, place base at loc."""
    path = os.path.join(QDIR, "nature", kind + ".blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    col = c or coll("QTrees"); out = None
    for o in dst.objects:
        if o is None or o.type != "MESH": continue
        col.objects.link(o); o.name = name
        bpy.context.view_layer.update()
        bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
        zmin = min(v.z for v in bb); zmax = max(v.z for v in bb)
        s = height / (zmax - zmin); o.scale = [v * s for v in o.scale]
        if spread != 1.0: bpy.context.view_layer.update(); o.scale = [v * spread for v in o.scale]; bpy.context.view_layer.update(); f = height / (max((o.matrix_world @ Vector(v)).z for v in o.bound_box) - min((o.matrix_world @ Vector(v)).z for v in o.bound_box)); o.scale = [v * f for v in o.scale]; o.scale = [v for v in o.scale]
        o.rotation_euler.z += rot_z; bpy.context.view_layer.update()
        bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
        cx = sum(v.x for v in bb) / 8; cy = sum(v.y for v in bb) / 8; zmin = min(v.z for v in bb)
        o.location += Vector((loc[0] - cx, loc[1] - cy, loc[2] - zmin))
        if recolor:
            for i, m in enumerate(o.data.materials):
                if m and m.name.split(".")[0] in recolor: o.data.materials[i] = recolor[m.name.split(".")[0]]
        out = o
    return out

def character(name, outfit, loc, rot_z=0.0, action="Idle", frame=1, pose=None, c=None, recolor=None):
    """Append one Quaternius 'Ultimate Modular Men' outfit with its own armature.
    pose: {bone: (rx, ry, rz) degrees} applied on top of the action pose (XYZ euler, bone-local)."""
    path = os.path.join(QDIR, "Humans_Master.blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == "CharacterArmature" or n.split("_")[0] == outfit]
        dst.actions = [a for a in src.actions if a == action]
    col = c or coll("Characters")
    arm = next(o for o in dst.objects if o and o.type == "ARMATURE")
    for o in dst.objects:
        if o: col.objects.link(o)
    arm.name = name
    for o in dst.objects:
        if o and o.type == "MESH":
            o.name = f"{name}_{o.name.split('_', 1)[1]}"
            if o.parent is None: o.parent = arm
            for md in o.modifiers:
                if md.type == "ARMATURE": md.object = arm
            if recolor:
                for i, m in enumerate(o.data.materials):
                    if m and m.name.split(".")[0] in recolor: o.data.materials[i] = recolor[m.name.split(".")[0]]
    arm.location = loc; arm.rotation_euler = (arm.rotation_euler.x, 0, rot_z)
    act = dst.actions[0] if dst.actions and dst.actions[0] else None
    ad = arm.animation_data_create()
    if act:
        ad.action = act
        try:
            if act.slots and not ad.action_slot: ad.action_slot = act.slots[0]
        except Exception: pass
    bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
    if pose:
        snap = {pb.name: (pb.location.copy(), pb.rotation_quaternion.copy(), pb.rotation_euler.copy(), pb.rotation_mode) for pb in arm.pose.bones}
        ad.action = None
        for pb in arm.pose.bones:
            l, q, e, mode = snap[pb.name]; pb.location = l; pb.rotation_quaternion = q; pb.rotation_euler = e
        from mathutils import Euler
        for b, rot in pose.items():
            pb = arm.pose.bones[b]
            if len(rot) == 6:  # (rx,ry,rz, dx,dy,dz): also move the bone (legs: move Foot.L/R IK targets + Body)
                pb.location += Vector(rot[3:]); rot = rot[:3]
            qd = Euler([math.radians(v) for v in rot], "XYZ").to_quaternion()
            if pb.rotation_mode == "QUATERNION": pb.rotation_quaternion = pb.rotation_quaternion @ qd
            else: pb.rotation_euler = (pb.rotation_euler.to_quaternion() @ qd).to_euler(pb.rotation_mode)
    return arm
