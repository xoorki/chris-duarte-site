"""Model, light and render the exploded-view gaming PC for the home page.

Runs in headless Blender (the `bpy` module, or `blender -b -P build_pc.py`).
Writes one RGBA PNG per frame plus labels.json (where each part's label dot
sits on screen in every frame).

    python build_pc.py --out renders --frames 72 --width 1440 --height 900

The build is a dual-chamber "fishtank" case: glass front and side, a 360 mm
AIO on top, three bottom intake fans, a triple-fan GPU, RGB memory, and the
PSU hidden in the rear chamber behind the motherboard tray. Units are metres.
"""

import argparse
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Quaternion, Vector

# ----------------------------------------------------------------- arguments
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--out", default="renders")
ap.add_argument("--frames", type=int, default=72)
ap.add_argument("--width", type=int, default=1600)
ap.add_argument("--height", type=int, default=900)
ap.add_argument("--samples", type=int, default=48)
ap.add_argument("--only", type=str, default="", help="comma-separated frame numbers to render")
ap.add_argument("--layout", choices=["wide", "tall"], default="wide")
ap.add_argument("--gpu", choices=["OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"], default=None,
                help="render on this GPU backend instead of the CPU")
args = ap.parse_args(argv)
args.out = os.path.abspath(args.out)  # Blender resolves relative render paths against the drive root
os.makedirs(args.out, exist_ok=True)

# --------------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
if args.gpu:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = args.gpu
    prefs.get_devices()
    gpus = [d for d in prefs.devices if d.type == args.gpu]
    for d in prefs.devices:
        d.use = d.type == args.gpu
    if gpus:
        scene.cycles.device = "GPU"
        print("rendering on", ", ".join(d.name for d in gpus))
    else:
        print(f"no {args.gpu} device found, falling back to CPU")
scene.cycles.samples = args.samples
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.max_bounces = 8
scene.cycles.transmission_bounces = 8
scene.cycles.glossy_bounces = 4
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.render.film_transparent = True
scene.cycles.film_transparent_glass = True
scene.render.resolution_x = args.width
scene.render.resolution_y = args.height
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = -0.35

# Soft grey world so metal and glass have something to reflect
world = bpy.data.worlds.new("Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.5, 0.52, 0.56, 1)
bg.inputs["Strength"].default_value = 0.12


# ----------------------------------------------------------------- materials
def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)


def material(name, color, metallic=0.0, rough=0.5, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    if "transmission" in kw:
        p.inputs["Transmission Weight"].default_value = kw["transmission"]
        p.inputs["IOR"].default_value = 1.5
    if "emission" in kw:
        p.inputs["Emission Color"].default_value = (*kw["emission"], 1)
        p.inputs["Emission Strength"].default_value = kw.get("strength", 8)
    if "aniso" in kw:
        p.inputs["Anisotropic"].default_value = kw["aniso"]
    if "coat" in kw:
        p.inputs["Coat Weight"].default_value = kw["coat"]
        p.inputs["Coat Roughness"].default_value = 0.08
    if "bump" in kw:
        # Fine procedural texture: powder coat, brushed grain or fin lines
        kind, scale, strength = kw["bump"]
        tex = nt.nodes.new("ShaderNodeTexWave" if kind == "lines" else "ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        if kind == "lines":
            tex.bands_direction = "X"
            tex.inputs["Distortion"].default_value = 0
        else:
            tex.inputs["Detail"].default_value = 8
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.0004
        nt.links.new(tex.outputs[0 if kind == "lines" else "Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    return m


RGB = srgb("#2b50ff")
M = {
    "case": material("Case", srgb("#e8e9eb"), 0.0, 0.38, coat=0.25, bump=("noise", 900, 0.12)),
    "case_in": material("CaseInner", srgb("#d9dadd"), 0.0, 0.5, bump=("noise", 700, 0.15)),
    "mesh": material("Mesh", srgb("#cfd1d4"), 0.0, 0.55, bump=("noise", 300, 0.8)),
    "black": material("Black", srgb("#141518"), 0.6, 0.4, bump=("noise", 900, 0.12)),
    "glass": material("Glass", (0.9, 0.93, 0.96), 0.0, 0.015, transmission=1.0),
    "pcb": material("PCB", srgb("#16181b"), 0.1, 0.45, coat=0.5, bump=("noise", 1500, 0.05)),
    "gunmetal": material("Gunmetal", srgb("#3a3e44"), 1.0, 0.32, aniso=0.5),
    "alu": material("Aluminium", srgb("#c9ced3"), 1.0, 0.22, aniso=0.7),
    "alu_dark": material("AluminiumDark", srgb("#5c6168"), 1.0, 0.3, aniso=0.6),
    "plastic": material("Plastic", srgb("#ecedef"), 0.0, 0.42),
    "plastic_gloss": material("PlasticGloss", srgb("#f4f5f6"), 0.0, 0.15, coat=1.0),
    "plastic_dark": material("PlasticDark", srgb("#1a1b1e"), 0.0, 0.35, coat=0.6),
    "blade": material("Blade", srgb("#f2f3f5"), 0.0, 0.3, transmission=0.55),
    "slot": material("Slot", srgb("#25272b"), 0.0, 0.5),
    "copper": material("Copper", srgb("#b87341"), 1.0, 0.25),
    "fins": material("Fins", srgb("#b9bec4"), 1.0, 0.35, bump=("lines", 260, 1.0)),
    "rgb": material("RGB", (0, 0, 0), 0.0, 0.3, emission=RGB, strength=14),
    "rgb_soft": material("RGBSoft", (0.9, 0.92, 1.0), 0.0, 0.4, transmission=0.6,
                         emission=RGB, strength=5),
    "lcd": material("LCD", srgb("#05060a"), 0.0, 0.05, emission=srgb("#1b2a80"), strength=2.5),
    "label": material("Label", srgb("#2a2c30"), 0.2, 0.4),
    "gold": material("Gold", srgb("#d8b25a"), 1.0, 0.25),
    "tube": material("Tube", srgb("#eeeff1"), 0.0, 0.5, bump=("lines", 120, 0.3)),
}


# ------------------------------------------------------------------ geometry
def finish(obj, mat, bevel=0.0015, segments=3, smooth=True):
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.harden_normals = True
    if smooth:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        obj.select_set(False)
    return obj


def box(size, loc, mat, bevel=0.0015, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    finish(o, mat, bevel=min(bevel, min(size) * 0.45))
    if parent:
        o.parent = parent
    return o


def cyl(r, depth, loc, mat, rot=(0, 0, 0), verts=48, bevel=0.0008, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    finish(o, mat, bevel=min(bevel, depth * 0.4, r * 0.4))
    if parent:
        o.parent = parent
    return o


def torus(R, r, loc, mat, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=64,
                                     minor_segments=12, location=loc, rotation=rot)
    o = bpy.context.active_object
    finish(o, mat, bevel=0)
    if parent:
        o.parent = parent
    return o


def group(name):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    return e


def frame_mesh(size, depth, r_hole, mat, n=96):
    """Square fan frame with a round throat, built directly: an outer square
    and an inner circle with the same number of points, joined by quads on
    the top and bottom faces, plus the outer and throat walls."""
    import bmesh
    bm = bmesh.new()
    h = size / 2
    rings = {}
    for zi, z in enumerate((depth / 2, -depth / 2)):
        outer, inner = [], []
        for i in range(n):
            a = i / n * math.tau
            c, s_ = math.cos(a), math.sin(a)
            k = h / max(abs(c), abs(s_))  # project the angle onto the square
            outer.append(bm.verts.new((c * k, s_ * k, z)))
            inner.append(bm.verts.new((c * r_hole, s_ * r_hole, z)))
        rings[zi] = (outer, inner)
    (ot, it), (ob, ib) = rings[0], rings[1]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ot[i], ot[j], it[j], it[i]))   # top face
        bm.faces.new((ob[i], ib[i], ib[j], ob[j]))   # bottom face
        bm.faces.new((ot[i], ob[i], ob[j], ot[j]))   # outer wall
        bm.faces.new((it[i], it[j], ib[j], ib[i]))   # throat wall
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("FanFrame")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("FanFrame", me)
    bpy.context.collection.objects.link(o)
    finish(o, mat, bevel=0.0015, segments=2)
    return o


def blades_mesh(r_in, r_out, count, mat, pitch=0.5, thick=0.0012):
    """Fan blades as one mesh: each blade a swept, pitched quad strip from the
    hub out to the frame, with a little thickness. Axis is local Z."""
    import bmesh
    bm = bmesh.new()
    steps = 6
    for i in range(count):
        a0 = i / count * math.tau
        span = math.tau / count * 0.62
        top, bot = [], []
        for k in range(steps + 1):
            f = k / steps
            r = r_in + (r_out - r_in) * f
            sweep = 0.35 * f  # blades sweep back toward the tip
            for side, row in ((0, top), (1, bot)):
                pass
        # leading and trailing edges, pitched in z
        verts = []
        for k in range(steps + 1):
            f = k / steps
            r = r_in + (r_out - r_in) * f
            sweep = 0.35 * f
            lead = a0 + sweep
            trail = a0 + sweep + span
            for ang, z in ((lead, pitch * 0.012), (trail, -pitch * 0.012)):
                for dz in (thick / 2, -thick / 2):
                    verts.append(bm.verts.new((math.cos(ang) * r, math.sin(ang) * r, z + dz)))
        # verts per step: [lead_top, lead_bot, trail_top, trail_bot]
        for k in range(steps):
            q = [verts[k * 4 + j] for j in range(4)]
            n = [verts[(k + 1) * 4 + j] for j in range(4)]
            bm.faces.new((q[0], q[2], n[2], n[0]))  # top
            bm.faces.new((q[1], n[1], n[3], q[3]))  # bottom
            bm.faces.new((q[0], n[0], n[1], q[1]))  # leading edge
            bm.faces.new((q[2], q[3], n[3], n[2]))  # trailing edge
    me = bpy.data.meshes.new("Blades")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Blades", me)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    return o


def fan(size=0.12, depth=0.025, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, rgb=True):
    """A 120/140 mm fan, axis along local Z: frame with a round throat, nine
    translucent blades, hub, and an RGB ring inside the frame."""
    g = group("Fan")
    g.parent = parent
    frame = frame_mesh(size, depth, size * 0.47, M["plastic"])
    frame.parent = g
    if rgb:
        torus(size * 0.465, size * 0.012, (0, 0, depth * 0.22), M["rgb_soft"], parent=g)
        torus(size * 0.465, size * 0.012, (0, 0, -depth * 0.22), M["rgb_soft"], parent=g)
    cyl(size * 0.17, depth * 0.85, (0, 0, 0), M["plastic"], parent=g, bevel=0.002)
    cyl(size * 0.12, 0.001, (0, 0, depth * 0.43), M["plastic_gloss"], parent=g)
    g_blades = blades_mesh(size * 0.18, size * 0.455, 9, M["blade"])
    g_blades.parent = g
    g.location = loc
    g.rotation_euler = rot
    return g


# ---------------------------------------------------------------------- case
# x: depth (front glass at +x), y: width (side glass at -y), z: up.
W, D, H = 0.30, 0.47, 0.47
X0, X1 = -D / 2, D / 2
Y0, Y1 = -W / 2, W / 2
TRAY_Y = 0.062            # motherboard tray; rear chamber is behind it
MAIN_Y = (Y0 + TRAY_Y) / 2  # centre of the main chamber

parts = {}


def part(name, label=None):
    g = group(name)
    parts[name] = {"g": g, "label": label}
    return g


shell = part("shell", "Dual-chamber case")
t = 0.004
box((D, W, t), (0, 0, t / 2), M["case"], parent=shell)                         # floor
box((D, W, 0.006), (0, 0, H - 0.003), M["mesh"], bevel=0.002, parent=shell)  # top mesh
box((D, W, 0.004), (0, 0, H - 0.007), M["case"], parent=shell)                 # top frame
box((t, W, H), (X0 + t / 2, 0, H / 2), M["case"], parent=shell)                # rear
box((D, t, H), (0, Y1 - t / 2, H / 2), M["case"], parent=shell)                # rear side panel
box((D - 0.01, 0.003, H - 0.02), (0, TRAY_Y, H / 2), M["case_in"], parent=shell)  # tray
box((0.012, 0.012, H), (X1 - 0.006, Y0 + 0.006, H / 2), M["case"], parent=shell)   # front pillar
box((D, 0.012, 0.012), (0, Y0 + 0.006, H - 0.006), M["case"], parent=shell)
box((D, 0.012, 0.03), (0, Y0 + 0.006, 0.015), M["case"], parent=shell)
box((0.012, W, 0.03), (X1 - 0.006, 0, 0.015), M["case"], parent=shell)
for i in range(7):  # rear PCIe slot covers
    box((0.002, 0.018, 0.12 * 0 + 0.012), (X0 - 0.001, MAIN_Y + 0.03, 0.07 + i * 0.02), M["case_in"], parent=shell)
for x in (X0 + 0.05, X1 - 0.05):
    for y in (Y0 + 0.04, Y1 - 0.04):
        cyl(0.018, 0.012, (x, y, -0.006), M["plastic"], parent=shell, bevel=0.003)
# Rear exhaust fan sits in the shell
fan(0.12, 0.025, (X0 + 0.017, MAIN_Y, 0.31), (0, math.pi / 2, 0), parent=shell)

glass = part("glass", "Glass panels")
box((D - 0.004, 0.004, H - 0.01), (0, Y0 - 0.002, H / 2), M["glass"], bevel=0.001, parent=glass)
box((0.004, W - 0.004, H - 0.01), (X1 + 0.002, 0, H / 2), M["glass"], bevel=0.001, parent=glass)
box((D - 0.004, 0.0045, 0.012), (0, Y0 - 0.002, H - 0.012), M["plastic_gloss"], bevel=0.0008, parent=glass)
box((0.0045, W - 0.004, 0.012), (X1 + 0.002, 0, H - 0.012), M["plastic_gloss"], bevel=0.0008, parent=glass)

# --------------------------------------------------------------- motherboard
board = part("board", "Motherboard")
BX0, BX1 = X0 + 0.02, X0 + 0.02 + 0.244
BZ0, BZ1 = 0.11, 0.11 + 0.305
BY = TRAY_Y - 0.008
bcx, bcz = (BX0 + BX1) / 2, (BZ0 + BZ1) / 2
box((0.244, 0.0016, 0.305), (bcx, BY, bcz), M["pcb"], bevel=0.0006, parent=board)
SOCK = Vector((BX0 + 0.11, BY, BZ1 - 0.085))
box((0.058, 0.006, 0.058), (SOCK.x, BY - 0.003, SOCK.z), M["slot"], parent=board)
# VRM heatsinks wrapping the socket, rear I/O shroud
box((0.11, 0.024, 0.028), (SOCK.x - 0.01, BY - 0.012, SOCK.z + 0.06), M["gunmetal"], bevel=0.003, parent=board)
box((0.026, 0.024, 0.1), (BX0 + 0.022, BY - 0.012, SOCK.z - 0.005), M["gunmetal"], bevel=0.003, parent=board)
box((0.036, 0.034, 0.16), (BX0 + 0.004, BY - 0.017, BZ1 - 0.09), M["plastic_gloss"], bevel=0.004, parent=board)
box((0.004, 0.035, 0.16), (BX0 + 0.023, BY - 0.0175, BZ1 - 0.09), M["alu"], bevel=0.001, parent=board)
# DIMM slots, 24-pin, PCIe slots, chipset and M.2 heatsinks
for i in range(4):
    box((0.006, 0.008, 0.133), (BX1 - 0.075 + i * 0.0085, BY - 0.004, SOCK.z - 0.004), M["slot"], bevel=0.0008, parent=board)
box((0.012, 0.014, 0.055), (BX1 - 0.01, BY - 0.007, SOCK.z - 0.05), M["slot"], parent=board)
for z in (0.235, 0.155):
    box((0.09, 0.009, 0.009), (BX0 + 0.10, BY - 0.0045, z), M["alu"], bevel=0.001, parent=board)
box((0.11, 0.008, 0.07), (BX0 + 0.12, BY - 0.004, 0.195), M["gunmetal"], bevel=0.002, parent=board)
box((0.075, 0.011, 0.06), (BX1 - 0.055, BY - 0.0055, BZ0 + 0.04), M["gunmetal"], bevel=0.003, parent=board)
box((0.035, 0.0005, 0.02), (BX1 - 0.055, BY - 0.0112, BZ0 + 0.04), M["alu"], bevel=0, parent=board)
for i in range(10):  # capacitors round the VRM
    cyl(0.003, 0.008, (BX0 + 0.045 + i * 0.008, BY - 0.004, SOCK.z + 0.035), M["alu_dark"],
        rot=(math.pi / 2, 0, 0), verts=16, parent=board)

cpu = part("cpu", "Processor")
box((0.04, 0.003, 0.04), (SOCK.x, BY - 0.0075, SOCK.z), M["pcb"], bevel=0.0005, parent=cpu)
box((0.034, 0.004, 0.032), (SOCK.x, BY - 0.0105, SOCK.z), M["alu"], bevel=0.0015, parent=cpu)

ssd = part("ssd", "NVMe SSD")
box((0.08, 0.0012, 0.022), (BX0 + 0.12, BY - 0.0015, 0.282), M["pcb"], bevel=0.0003, parent=ssd)
box((0.07, 0.004, 0.02), (BX0 + 0.12, BY - 0.004, 0.282), M["alu_dark"], bevel=0.001, parent=ssd)
box((0.01, 0.0045, 0.012), (BX0 + 0.083, BY - 0.0025, 0.282), M["gold"], bevel=0.0003, parent=ssd)

ram = part("ram", "Memory")
for i in (1, 3):
    x = BX1 - 0.075 + i * 0.0085
    box((0.0012, 0.03, 0.133), (x, BY - 0.019, SOCK.z - 0.004), M["pcb"], bevel=0.0003, parent=ram)
    box((0.006, 0.034, 0.135), (x, BY - 0.021, SOCK.z - 0.004), M["gunmetal"], bevel=0.0015, parent=ram)
    box((0.0065, 0.008, 0.133), (x, BY - 0.041, SOCK.z - 0.004), M["rgb_soft"], bevel=0.002, parent=ram)

# -------------------------------------------------------------------- cooler
pump = part("pump", "AIO pump")
P = Vector((SOCK.x, BY - 0.014, SOCK.z))
cyl(0.036, 0.034, (P.x, P.y - 0.017, P.z), M["plastic_dark"], rot=(math.pi / 2, 0, 0), bevel=0.004, parent=pump)
cyl(0.03, 0.002, (P.x, P.y - 0.0345, P.z), M["lcd"], rot=(math.pi / 2, 0, 0), bevel=0, parent=pump)
torus(0.033, 0.0015, (P.x, P.y - 0.034, P.z), M["rgb"], rot=(math.pi / 2, 0, 0), parent=pump)
box((0.075, 0.006, 0.075), (P.x, P.y + 0.002, P.z), M["alu_dark"], bevel=0.002, parent=pump)
for dx in (-0.012, 0.012):  # tubes run up toward the radiator
    curve = bpy.data.curves.new("Tube", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.0055
    curve.bevel_resolution = 6
    sp = curve.splines.new("BEZIER")
    sp.bezier_points.add(1)
    a, b2 = sp.bezier_points
    a.co = (P.x + dx, P.y - 0.02, P.z + 0.03)
    a.handle_left = a.co - Vector((0, 0, 0.02))
    a.handle_right = a.co + Vector((0, -0.01, 0.04))
    b2.co = (P.x + dx * 2 + 0.03, MAIN_Y - 0.01, P.z + 0.085)
    b2.handle_left = b2.co - Vector((0.02, 0, 0.03))
    b2.handle_right = b2.co + Vector((0.02, 0, 0.03))
    o = bpy.data.objects.new("Tube", curve)
    bpy.context.collection.objects.link(o)
    o.data.materials.append(M["tube"])
    o.parent = pump

rad = part("rad", "360 mm radiator")
RZ = H - 0.032
box((0.397, 0.12, 0.027), (0.01, MAIN_Y, RZ), M["fins"], bevel=0.001, parent=rad)
for dx in (-0.21, 0.21):
    box((0.02, 0.124, 0.03), (0.01 + dx * 0.97, MAIN_Y, RZ), M["case"], bevel=0.002, parent=rad)
for i in range(3):
    fan(0.12, 0.025, (0.01 - 0.125 + i * 0.125, MAIN_Y, RZ - 0.0265), (math.pi, 0, 0), parent=rad)

# ----------------------------------------------------------------------- GPU
gpu = part("gpu", "Graphics card")
GL, GH, GT = 0.336, 0.14, 0.068          # length, height (out from board), thickness
gx = BX0 + GL / 2 - 0.005
gy = BY - GH / 2 - 0.004
gz = 0.235 - GT / 2 - 0.004
box((GL, GH, GT * 0.55), (gx, gy, gz + GT * 0.2), M["fins"], bevel=0.001, parent=gpu)          # fin stack
box((GL, GH, 0.003), (gx, gy, gz + GT / 2 - 0.0015), M["alu_dark"], bevel=0.0012, parent=gpu)   # backplate
box((GL, GH, 0.016), (gx, gy, gz - GT / 2 + 0.008), M["plastic_gloss"], bevel=0.004, parent=gpu)  # shroud
box((GL - 0.02, 0.004, 0.006), (gx, gy - GH / 2 - 0.001, gz - 0.006), M["rgb"], bevel=0.0015, parent=gpu)  # light bar
box((GL * 0.98, 0.006, GT * 0.8), (gx, gy - GH / 2 + 0.002, gz), M["alu"], bevel=0.0025, parent=gpu)       # side trim
box((0.002, 0.12, GT + 0.01), (BX0 - 0.014, gy + 0.01, gz), M["alu"], bevel=0.0005, parent=gpu)          # bracket
for i in range(3):
    fan(0.092, 0.012, (gx - 0.105 + i * 0.105, gy, gz - GT / 2 - 0.001), (math.pi, 0, 0), parent=gpu, rgb=i == 1)

# ------------------------------------------------------------- bottom fans + PSU
fans = part("fans", "Intake fans")
for i in range(3):
    fan(0.12, 0.025, (0.07 - 0.125 + i * 0.125 + 0.04, MAIN_Y, 0.03), (0, 0, 0), parent=fans)

psu = part("psu", "Power supply")
PS = Vector((X0 + 0.11, (TRAY_Y + Y1) / 2 + 0.002, 0.06))
box((0.16, 0.084, 0.086), PS, M["black"], bevel=0.003, parent=psu)
box((0.12, 0.0006, 0.06), (PS.x, PS.y - 0.0423, PS.z), M["label"], bevel=0, parent=psu)
cyl(0.055, 0.002, (PS.x, PS.y, PS.z - 0.0435), M["mesh"], bevel=0, parent=psu)
for i in range(6):
    box((0.012, 0.03, 0.01), (PS.x + 0.075, PS.y - 0.025 + i * 0.01, PS.z), M["slot"], bevel=0.001, parent=psu)

# ------------------------------------------------------------ floor + lights
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0))
floor = bpy.context.active_object
floor.is_shadow_catcher = True


def area(name, loc, size, power, color=(1, 1, 1), target=(0, 0, 0.23)):
    l = bpy.data.lights.new(name, "AREA")
    l.shape = "RECTANGLE"
    l.size, l.size_y = size
    l.energy = power
    l.color = color
    o = bpy.data.objects.new(name, l)
    bpy.context.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


area("Key", (1.1, -1.7, 1.5), (1.2, 0.9), 380)
area("Fill", (-1.8, -1.2, 0.6), (1.4, 1.0), 90, (0.9, 0.94, 1.0))
area("RimL", (-1.4, 1.2, 1.0), (0.4, 1.6), 520, (0.85, 0.9, 1.0))
area("RimR", (1.6, 1.0, 0.9), (0.4, 1.6), 420)
area("Top", (0, -0.3, 2.0), (1.0, 1.0), 140)
area("Glow", (0.0, -1.0, -0.6), (1.4, 0.4), 60, (0.35, 0.45, 1.0))

# -------------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50
cam_data.sensor_width = 36
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam

# Assembled view and exploded view: azimuth (radians, 0 = looking straight
# at the side glass), elevation, distance, look-at point, horizontal shift.
# The camera swings toward the front so the layers, which leave through the
# side glass, fan out sideways across the frame like a burger's stack.
VIEWS = {
    "wide": {
        "az": (0.55, 1.05), "el": (0.16, 0.2), "dist": (2.0, 2.55),
        "look": (Vector((0.0, 0.0, 0.235)), Vector((0.0, -0.37, 0.23))),
        "shift": (-0.15, -0.125),
    },
    "tall": {
        "az": (0.55, 1.0), "el": (0.16, 0.2), "dist": (2.6, 5.4),
        "look": (Vector((0.0, 0.0, 0.235)), Vector((0.0, -0.36, 0.22))),
        "shift": (0.0, 0.0),
    },
}
V = VIEWS[args.layout]
if args.layout == "tall":
    scene.render.resolution_x, scene.render.resolution_y = args.height, int(args.height * 1.45)


def pose_camera(az, el, dist, look, shift):
    # Camera sits on the -y side (side glass), swung toward +x (front glass)
    pos = look + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    cam.location = pos
    cam.rotation_euler = (look - pos).to_track_quat("-Z", "Y").to_euler()
    cam_data.shift_x = shift
    bpy.context.view_layer.update()


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# One-axis explode: every part leaves through the side glass (-y), stacked
# GAP metres apart by layer, outermost first. dz nudges the radiator up and
# the floor fans down so they clear the layers they share. [a, b] is the
# slice of scroll progress over which the part travels.
GAP = 0.19
LAYERS = {
    "glass": (1.6, 1.1, (0.04, 0.24)),
    "gpu":   (3.9, 0.0, (0.16, 0.36)),
    "rad":   (2.9, 0.13, (0.24, 0.44)),
    "fans":  (2.9, -0.11, (0.26, 0.46)),
    "ram":   (2.9, 0.0, (0.32, 0.52)),
    "pump":  (3.2, 0.0, (0.34, 0.54)),
    "cpu":   (2.1, 0.0, (0.42, 0.62)),
    "ssd":   (2.1, 0.0, (0.44, 0.64)),
    "board": (1.2, 0.0, (0.5, 0.7)),
    "psu":   (0.0, -0.22, (0.56, 0.76)),
    "shell": (0.0, 0.0, (0.0, 0.0)),
}
# The GPU turns as it leaves so its fans face the camera
SPIN = {"gpu": (-math.pi / 2 * 0.85, 0, 0)}


def bbox_world(g):
    pts = []
    for o in g.children_recursive:
        if o.hide_render or o.type not in {"MESH", "CURVE"}:
            continue
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


bpy.context.view_layer.update()
for name, p in parts.items():
    lo, hi = bbox_world(p["g"])
    p["center"] = (lo + hi) / 2
    # Label dot: top of the part, at its centre. The board's dot sits in its
    # lower middle, clear of the parts stacked in front of it.
    p["anchor"] = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z))
    if name == "board":
        p["anchor"] = Vector((p["center"].x + 0.03, lo.y, lo.z + (hi.z - lo.z) * 0.22))

for name, p in parts.items():
    layer, dz, _ = LAYERS[name]
    p["offset"] = Vector((0.0, -layer * GAP, dz))


def apply(progress):
    for name, p in parts.items():
        a, b = LAYERS[name][2]
        t = smooth((progress - a) / (b - a)) if b > a else 0.0
        p["t"] = t
        g = p["g"]
        g.location = p["offset"] * t
        sx, sy, sz = SPIN.get(name, (0, 0, 0))
        # rotate about the part's own centre
        c = p["center"]
        rot = (Matrix.Rotation(sz * t, 4, "Z") @ Matrix.Rotation(sy * t, 4, "Y")
               @ Matrix.Rotation(sx * t, 4, "X"))
        g.matrix_world = Matrix.Translation(c + p["offset"] * t) @ rot @ Matrix.Translation(-c)
    e = smooth((progress - 0.02) / 0.74)
    pose_camera(lerp(V["az"][0], V["az"][1], e), lerp(V["el"][0], V["el"][1], e),
                lerp(V["dist"][0], V["dist"][1], e), V["look"][0].lerp(V["look"][1], e),
                lerp(V["shift"][0], V["shift"][1], smooth((progress - 0.02) / 0.3)))
    # The floor drops away once parts start leaving, so none sink into it
    floor.location.z = -lerp(0.0, 1.2, smooth((progress - 0.15) / 0.3))
    bpy.context.view_layer.update()


labels = {"frames": args.frames, "width": scene.render.resolution_x,
          "height": scene.render.resolution_y, "parts": {}}
only = {int(x) for x in args.only.split(",") if x}
for name, p in parts.items():
    if p["label"]:
        labels["parts"][name] = {"label": p["label"], "track": []}

for i in range(args.frames):
    progress = i / (args.frames - 1)
    apply(progress)
    for name, info in labels["parts"].items():
        p = parts[name]
        g = p["g"]
        anchor = g.matrix_world @ (p["anchor"])  # group matrix maps rest pose to now
        v = world_to_camera_view(scene, cam, anchor)
        info["track"].append([round(v.x, 4), round(1 - v.y, 4), round(p["t"], 3)])
    if only and i not in only:
        continue
    scene.render.filepath = os.path.join(args.out, f"f{i:03d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"rendered frame {i}", flush=True)

with open(os.path.join(args.out, "labels.json"), "w") as fh:
    json.dump(labels, fh)
print("done")
