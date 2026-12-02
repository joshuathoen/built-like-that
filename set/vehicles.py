"""Detailed low-poly vehicles built in Blender (no CC0 fire truck / combine found in Quaternius; Kenney not
downloadable automatically). Generic designs, no logos, no brand colour schemes.
Both are built facing -X (front at -X) around a root empty at ground level; parent everything to the root."""
import bpy, bmesh, math
from mathutils import Vector
import setlib

def _m(name, hexcol, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = setlib.srgb(hexcol); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit: b.inputs["Emission Color"].default_value = setlib.srgb(hexcol); b.inputs["Emission Strength"].default_value = emit
    return m

def _box(n, size, loc, m, bev=0.04, rot=(0, 0, 0)):
    return setlib.box(n, size, loc, m, setlib.coll("Vehicles"), bev, rot)

def _cyl(n, r, h, loc, m, rot=(0, 0, 0), v=20):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=v)
    o = bpy.context.active_object; o.name = n; o.data.materials.append(m)
    for c in o.users_collection: c.objects.unlink(o)
    setlib.coll("Vehicles").objects.link(o); bpy.ops.object.shade_flat() if False else None; return o

def _tire_mesh(n, r, w, lugs, lug_h, chevron):
    """tyre around the local Y axis: rounded carcass + tread lugs (straight rows, or angled chevrons for farm tyres)"""
    bm = bmesh.new()
    rc = r - lug_h
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=rc, radius2=rc, depth=w * 0.96)
    for k in range(lugs):
        a = 2 * math.pi * k / lugs
        rows = ((-0.25, 1), (0.25, -1)) if chevron else ((-0.27, 0), (0.0, 0), (0.27, 0))
        for off, tilt in rows:
            if not chevron and (k + int(off * 10)) % 2: continue
            ret = bmesh.ops.create_cube(bm, size=1.0)
            vs = ret["verts"]
            lw, ld = (w * 0.46, 2 * math.pi * rc / lugs * 0.45) if chevron else (w * 0.24, 2 * math.pi * rc / lugs * 0.55)
            bmesh.ops.scale(bm, vec=(ld, lug_h * 2.0, lw), verts=vs)
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(math.radians(28 * tilt), 3, "Y"), verts=vs)
            bmesh.ops.translate(bm, vec=(0, rc, off * w), verts=vs)
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(a, 3, "Z"), verts=vs)
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
    for poly in me.polygons: poly.use_smooth = True
    o = bpy.data.objects.new(n, me); setlib.coll("Vehicles").objects.link(o)
    return o

def _wheel(n, r, w, loc, tire, hub, axis="Y", chevron=False):
    """tyre with tread profile, recessed rim, hub cap and wheel bolts"""
    rot = (math.radians(90), 0, 0) if axis == "Y" else (0, math.radians(90), 0)
    t = _tire_mesh(n + "_tire", r, w, 36 if chevron else 30, max(0.03, r * 0.06), chevron)
    t.location = loc; t.rotation_euler = rot; t.data.materials.append(tire)
    off = Vector((0, w / 2 + 0.005, 0)) if axis == "Y" else Vector((w / 2 + 0.005, 0, 0))
    side = 1 if loc[1] > 0 else -1
    rim = _cyl(n + "_rim", r * 0.62, 0.05, Vector(loc) + off * side, hub, rot, 32)
    cap = _cyl(n + "_cap", r * 0.22, 0.09, Vector(loc) + off * side * 1.06, _m("V_hubcap", "#D9DCDF", 0.2, 0.9), rot, 20)
    P = [t, rim, cap]
    for k in range(8):
        a = 2 * math.pi * k / 8
        d = Vector((math.cos(a), 0, math.sin(a))) * r * 0.36
        P.append(_cyl(f"{n}_bolt{k}", r * 0.035, 0.1, Vector(loc) + off * side * 1.08 + d, _m("V_bolt", "#8E949A", 0.3, 0.9), rot, 6))
    return P

def soften(objs):
    """rounded edges: multi-segment bevel with hardened normals on every box / cylinder, smooth shading"""
    for o in objs:
        if o.type != "MESH" or o.name.endswith("_tire"): continue
        dims = sorted(o.dimensions)
        width = min(0.09, max(0.006, dims[0] * 0.22, dims[1] * 0.06))
        b = o.modifiers.get("bevel") or o.modifiers.new("bevel", "BEVEL")
        b.width = width; b.segments = 3; b.limit_method = "ANGLE"; b.angle_limit = math.radians(40)
        try: b.harden_normals = True
        except Exception: pass
        for poly in o.data.polygons: poly.use_smooth = True

def _headlight(n, loc, r, rot, lens_m, bezel_m):
    return [_cyl(n + "_bezel", r * 1.2, 0.06, loc, bezel_m, rot, 24),
            _cyl(n + "_lens", r, 0.07, loc, lens_m, rot, 24)]

def _mirror(n, base, side, arm_len, m_housing, m_glass, m_arm):
    """west-coast style mirror: two arms + tall housing with a glass face"""
    out = Vector((0, side * arm_len, 0))
    P = [_box(n + "_arm1", (0.04, arm_len, 0.04), base + out * 0.5 + Vector((0, 0, 0.15)), m_arm, 0.01),
         _box(n + "_arm2", (0.04, arm_len, 0.04), base + out * 0.5 + Vector((0, 0, -0.15)), m_arm, 0.01),
         _box(n + "_housing", (0.12, 0.2, 0.55), base + out, m_housing, 0.04),
         _box(n + "_glass", (0.02, 0.16, 0.48), base + out + Vector((0.065, 0, 0)), m_glass, 0.0)]
    return P

def parent_all(objs, root):
    bpy.context.view_layer.update()
    for o in objs: o.parent = root; o.matrix_parent_inverse = root.matrix_world.inverted()

def fire_truck(name="FireTruck"):
    """US-style pumper ~9.6 m: cab with windows, compartments with roll-up doors, white stripe, chrome bumper,
    red/white light bar, ladder on the roof rack, deck gun (water cannon) on top, dual rear wheels."""
    red, white, chrome = _m("FT_red", "#B3221A", 0.35), _m("FT_white", "#F0F0EC", 0.4), _m("FT_chrome", "#C9CDD1", 0.2, 0.8)
    glass, black, tire = _m("FT_glass", "#1F2A33", 0.05), _m("FT_black", "#1A1A1A", 0.6), _m("FT_tire", "#161616", 0.85)
    door, amber = _m("FT_rollup", "#B9BEC3", 0.35, 0.6), _m("FT_amber", "#FFB020", 0.3, 0, 2.0)
    lbar_r, lbar_w = _m("FT_light_red", "#FF2A1A", 0.3, 0, 6.0), _m("FT_light_white", "#FFFFFF", 0.3, 0, 6.0)
    P = []
    # cab (front at -X)
    P += [_box(f"{name}_cab", (2.6, 2.5, 2.0), (-3.5, 0, 1.75), red, 0.12),
          _box(f"{name}_cabroof", (2.4, 2.4, 0.5), (-3.4, 0, 3.0), red, 0.15),
          _box(f"{name}_windshield", (0.06, 2.2, 0.95), (-4.81, 0, 2.55), glass, 0.0),
          _box(f"{name}_grille", (0.06, 1.4, 0.7), (-4.81, 0, 1.4), chrome, 0.01),
          _box(f"{name}_bumper", (0.35, 2.6, 0.3), (-4.95, 0, 0.75), chrome, 0.05)]
    for s in (-1, 1):
        P += [_box(f"{name}_sidewin{s}", (1.0, 0.06, 0.8), (-3.9, s * 1.26, 2.55), glass, 0.0),
              _box(f"{name}_crewwin{s}", (0.8, 0.06, 0.8), (-2.7, s * 1.26, 2.55), glass, 0.0),
              *_mirror(f"{name}_mirror{s}", Vector((-4.55, s * 1.25, 2.55)), s, 0.3, black, _m("FT_mirrorglass", "#AFC4D2", 0.05, 0.9), chrome),
              *_headlight(f"{name}_headA{s}", (-4.86, s * 0.82, 1.42), 0.12, (0, math.radians(90), 0), _m("FT_headl", "#FFF6D8", 0.2, 0, 3.0), chrome),
              *_headlight(f"{name}_headB{s}", (-4.86, s * 1.08, 1.42), 0.09, (0, math.radians(90), 0), _m("FT_headl", "#FFF6D8", 0.2, 0, 3.0), chrome),
              _box(f"{name}_turn{s}", (0.05, 0.18, 0.1), (-4.84, s * 1.0, 1.15), amber, 0.02),
              _box(f"{name}_tail{s}", (0.05, 0.22, 0.3), (4.47, s * 1.05, 1.5), _m("FT_tail", "#C21A12", 0.3, 0, 1.5), 0.02),
              _box(f"{name}_handrail{s}", (0.04, 0.04, 0.9), (-2.25, s * 1.29, 2.2), chrome, 0.01),
              _box(f"{name}_step{s}", (0.55, 0.25, 0.08), (-2.4, s * 1.32, 0.75), chrome, 0.01)]
    # light bar on the cab roof
    P.append(_box(f"{name}_lbar_base", (0.35, 2.0, 0.08), (-4.2, 0, 3.3), black, 0.02))
    for k in range(6):
        P.append(_box(f"{name}_lbar{k}", (0.3, 0.3, 0.16), (-4.2, -0.85 + k * 0.34, 3.42), lbar_r if k % 2 == 0 else lbar_w, 0.03))
    # body with compartments and roll-up doors
    P += [_box(f"{name}_body", (6.6, 2.5, 2.1), (0.95, 0, 1.75), red, 0.08),
          _box(f"{name}_stripe", (9.2, 2.54, 0.16), (-0.35, 0, 1.15), white, 0.0),
          _box(f"{name}_chassis", (9.2, 2.0, 0.35), (-0.35, 0, 0.62), black, 0.02),
          _box(f"{name}_rearbump", (0.3, 2.5, 0.25), (4.3, 0, 0.7), chrome, 0.03)]
    for s in (-1, 1):
        for k, x in enumerate((-1.5, 0.2, 1.9, 3.4)):
            P.append(_box(f"{name}_door{s}{k}", (1.4, 0.05, 1.3), (x, s * 1.26, 2.05), door, 0.01))
            for j in range(5): P.append(_box(f"{name}_dl{s}{k}{j}", (1.38, 0.06, 0.02), (x, s * 1.27, 1.5 + j * 0.25), _m("FT_line", "#8E949A", 0.4, 0.5), 0.0))
        P.append(_box(f"{name}_amber{s}", (0.2, 0.05, 0.12), (4.2, s * 1.27, 1.2), amber, 0.01))
    # roof rack + ladder
    for s in (-1, 1):
        P.append(_box(f"{name}_rail{s}", (6.8, 0.06, 0.06), (0.9, s * 0.42, 3.05), chrome, 0.01))
    for k in range(18):
        P.append(_box(f"{name}_rung{k}", (0.05, 0.84, 0.05), (-2.3 + k * 0.38, 0, 3.05), chrome, 0.0))
    P.append(_box(f"{name}_hosebed", (2.0, 2.2, 0.35), (3.1, 0, 2.95), _m("FT_hose", "#D8C9A0", 0.8), 0.04))
    # deck gun (water cannon): base, elbow, barrel; the nozzle tip is an empty for the jet
    P += [_cyl(f"{name}_gunbase", 0.18, 0.35, (-1.0, 0, 3.0), chrome), _cyl(f"{name}_gunpipe", 0.1, 0.6, (-1.0, 0, 3.4), chrome)]
    barrel = _cyl(f"{name}_gunbarrel", 0.08, 1.1, (-1.35, 0, 3.85), chrome, rot=(0, math.radians(-55), 0)); P.append(barrel)
    P.append(_cyl(f"{name}_gunnozzle", 0.11, 0.18, (-1.8, 0, 4.17), black, rot=(0, math.radians(-55), 0)))
    tip = bpy.data.objects.new(f"{name}_tip", None); setlib.coll("Vehicles").objects.link(tip); tip.location = (-1.9, 0, 4.25)
    # wheels: front single, rear dual (two axles)
    for x in (-3.3,):
        for s in (-1, 1): P += _wheel(f"{name}_wf{s}", 0.55, 0.38, (x, s * 1.1, 0.55), tire, chrome)
    for x in (2.0, 3.2):
        for s in (-1, 1): P += _wheel(f"{name}_wr{x}{s}", 0.55, 0.6, (x, s * 1.0, 0.55), tire, chrome)
    soften(P)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    parent_all(P + [tip], root)
    return root, P + [tip], tip

def combine(name="Combine", header_w=12.19):
    """Combine harvester, front at -X: header (12.2 m = 40 ft) with rotating reel and bats, feeder house,
    body with grain tank, cab with window frame, unloading auger, big front / small rear wheels, ladder,
    beacon, exhaust stack. Neutral green / grey (no brand livery)."""
    body_c, dark_c = _m("CB_yellow", "#9C9400", 0.3), _m("CB_dark", "#3A3A36", 0.5)   # yellow: stands out against the lawn
    grey, steel, glass = _m("CB_grey", "#9AA1A6", 0.4, 0.4), _m("CB_steel", "#C5CACE", 0.25, 0.7), _m("CB_glass", "#6F93A8", 0.04, 0.3)
    tire, amber, black = _m("CB_tire", "#151515", 0.85), _m("CB_amber", "#FFA51F", 0.3, 0, 4.0), _m("CB_black", "#1A1A1A", 0.6)
    P = []
    # body + grain tank
    P += [_box(f"{name}_body", (5.6, 3.0, 2.4), (0.6, 0, 2.2), body_c, 0.12),
          _box(f"{name}_tank", (3.2, 3.2, 1.3), (0.9, 0, 4.0), body_c, 0.1),
          _box(f"{name}_tanklip", (3.3, 3.3, 0.12), (0.9, 0, 4.7), dark_c, 0.03),
          _box(f"{name}_engine", (1.6, 2.6, 1.6), (3.0, 0, 3.4), dark_c, 0.08),
          _box(f"{name}_grill", (0.05, 2.0, 1.0), (3.82, 0, 3.4), grey, 0.0),
          _box(f"{name}_skirt", (5.4, 3.05, 0.3), (0.6, 0, 1.0), dark_c, 0.02)]
    P.append(_cyl(f"{name}_exhaust", 0.09, 1.4, (2.7, 0.9, 4.8), black))
    # cab with frame pillars and glass
    P += [_box(f"{name}_cabglass", (1.9, 1.9, 1.6), (-2.1, 0, 4.0), glass, 0.04),
          _box(f"{name}_cabroof", (2.2, 2.2, 0.18), (-2.1, 0, 4.9), body_c, 0.05),
          _box(f"{name}_cabbase", (2.2, 2.2, 0.35), (-2.1, 0, 3.05), body_c, 0.05)]
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(_box(f"{name}_pillar{sx}{sy}", (0.08, 0.08, 1.6), (-2.1 + sx * 0.95, sy * 0.95, 4.0), dark_c, 0.0))
    frame_m = _m("CB_frame", "#EDE9E3", 0.4)
    P += [_box(f"{name}_winfr_h", (0.06, 1.95, 0.07), (-3.07, 0, 4.0), frame_m, 0.0),
          _box(f"{name}_winfr_v", (0.06, 0.07, 1.6), (-3.07, 0, 4.0), frame_m, 0.0),
          _box(f"{name}_winfr_top", (0.06, 1.95, 0.08), (-3.07, 0, 4.78), frame_m, 0.0),
          _box(f"{name}_winfr_bot", (0.06, 1.95, 0.08), (-3.07, 0, 3.22), frame_m, 0.0)]
    for sy in (-1, 1):
        P += [_box(f"{name}_sidefr{sy}", (1.95, 0.06, 0.07), (-2.1, sy * 0.97, 4.0), frame_m, 0.0),
              _box(f"{name}_wiper{sy}", (0.03, 0.03, 0.7), (-3.1, sy * 0.45, 3.6), black, 0.0, rot=(math.radians(20 * sy), 0, 0))]
    P.append(_box(f"{name}_beaconbase", (0.2, 0.2, 0.08), (-1.6, 0, 5.03), black, 0.01))
    P.append(_cyl(f"{name}_beacon", 0.1, 0.16, (-1.6, 0, 5.15), amber, v=10))
    for s in (-1, 1):
        P += _mirror(f"{name}_mirror{s}", Vector((-2.85, s * 1.1, 4.3)), s, 0.35, black, _m("CB_mirrorglass", "#AFC4D2", 0.05, 0.9), steel)
        for k in range(2):  # work lights on the cab roof front + headlights on the feeder side
            P += _headlight(f"{name}_work{s}{k}", (-3.22, s * (0.35 + k * 0.4), 4.86), 0.09, (0, math.radians(90), 0), _m("CB_light", "#FFF6D8", 0.2, 0, 3.0), black)
        P += _headlight(f"{name}_head{s}", (-2.25, s * 1.42, 2.6), 0.13, (0, math.radians(90), 0), _m("CB_light", "#FFF6D8", 0.2, 0, 3.0), black)
    # ladder to the cab
    for k in range(5): P.append(_box(f"{name}_ladder{k}", (0.5, 0.05, 0.04), (-1.5, -1.55, 1.2 + k * 0.38), steel, 0.0))
    P.append(_box(f"{name}_ladderrail", (0.04, 0.05, 2.0), (-1.75, -1.55, 2.0), steel, 0.0))
    # feeder house + header + reel
    P += [_box(f"{name}_feeder", (2.2, 1.5, 1.0), (-3.3, 0, 1.25), body_c, 0.06, rot=(0, math.radians(18), 0)),
          _box(f"{name}_header", (1.8, header_w, 0.5), (-4.8, 0, 0.55), grey, 0.05),
          _box(f"{name}_headerback", (0.15, header_w, 0.9), (-3.95, 0, 0.95), grey, 0.02),
          _box(f"{name}_cutterbar", (0.12, header_w, 0.08), (-5.72, 0, 0.32), steel, 0.0)]
    for s in (-1, 1):
        P.append(_box(f"{name}_divider{s}", (2.0, 0.08, 0.7), (-4.8, s * header_w / 2, 0.75), body_c, 0.02))
        P.append(_box(f"{name}_reelarm{s}", (2.2, 0.1, 0.12), (-4.6, s * (header_w / 2 - 0.15), 1.6), body_c, 0.02, rot=(0, math.radians(-20), 0)))
    reel = bpy.data.objects.new(f"{name}_reel", None); setlib.coll("Vehicles").objects.link(reel); reel.location = (-5.4, 0, 1.85)
    R = [_cyl(f"{name}_reelshaft", 0.08, header_w - 0.3, (-5.4, 0, 1.85), steel, rot=(math.radians(90), 0, 0), v=10)]
    for k in range(6):
        a = k * math.pi / 3
        R.append(_cyl(f"{name}_bat{k}", 0.075, header_w - 0.4, (-5.4 + 0.65 * math.cos(a), 0, 1.85 + 0.65 * math.sin(a)), _m("CB_bat", "#C23A22", 0.45), rot=(math.radians(90), 0, 0), v=12))
        for yy in (-header_w / 2 + 0.3, -header_w / 4, 0.0, header_w / 4, header_w / 2 - 0.3):  # spokes
            R.append(_box(f"{name}_spoke{k}_{yy:.1f}", (0.05, 0.05, 0.65), (-5.4 + 0.325 * math.cos(a), yy, 1.85 + 0.325 * math.sin(a)), steel, 0.0, rot=(0, -a + math.pi / 2, 0)))
    bpy.context.view_layer.update()
    for o in R: o.parent = reel; o.matrix_parent_inverse = reel.matrix_world.inverted()
    # unloading auger, folded back along the left side
    aug_m = _m("CB_auger", "#4A4A46", 0.45, 0.3)
    d = Vector((0.34, -0.94, 0.12)).normalized(); a0 = Vector((1.2, -1.65, 5.0)); L_ = 5.2; mid = a0 + d * L_ / 2
    au = _cyl(f"{name}_auger", 0.22, L_, mid, aug_m, v=16); au.rotation_mode = "QUATERNION"; au.rotation_quaternion = d.to_track_quat("Z", "Y")
    sp_ = _cyl(f"{name}_spout", 0.25, 0.6, a0 + d * L_ + Vector((0, 0, -0.3)), dark_c, v=16)
    P += [_cyl(f"{name}_augerup", 0.22, 1.6, (1.2, -1.65, 4.2), aug_m, v=16), au, sp_]
    # wheels: big drive wheels front, small steering wheels rear
    for s in (-1, 1):
        P += _wheel(f"{name}_wf{s}", 1.05, 0.75, (-1.6, s * 1.75, 1.05), tire, grey, chevron=True)
        P += _wheel(f"{name}_wr{s}", 0.62, 0.45, (3.0, s * 1.5, 0.62), tire, grey, chevron=True)
    soften(P + R)
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    parent_all(P + [reel], root)
    return root, P + R + [reel], reel
