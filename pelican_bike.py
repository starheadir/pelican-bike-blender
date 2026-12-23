"""
Pelican riding a bicycle — fully procedural Blender demo.
No generative models: every object is built by this Python script and
rendered with Cycles. Run it with:

    blender -b -P pelican_bike.py

Outputs: out/frame_####.png sequence + out/pelican-bike.blend
Encode afterwards, e.g.:
    ffmpeg -framerate 24 -i out/frame_%04d.png -c:v libx264 -pix_fmt yuv420p pelican-bike.mp4
"""
import bpy
import math
import os
from mathutils import Vector

# ---------------------------------------------------------------- setup
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "out")
os.makedirs(OUT, exist_ok=True)

FPS = 24
FRAMES = 120                     # 5 seconds
TRAVEL = 18.0                    # metres the rig moves over the clip
WHEEL_R = 0.34
WHEEL_REVS = TRAVEL / (2 * math.pi * WHEEL_R)
CRANK_REVS = WHEEL_REVS / 2.2

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- materials
def mat(name, rgb, rough=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    return m

WHITE   = mat("white",  (0.92, 0.93, 0.94))
GREY    = mat("grey",   (0.62, 0.65, 0.68))
ORANGE  = mat("orange", (0.98, 0.45, 0.08))
PALE_OR = mat("pale_orange", (0.99, 0.65, 0.35))
BLACK   = mat("black",  (0.03, 0.03, 0.03), 0.5)
RED     = mat("frame_red", (0.75, 0.10, 0.08), 0.4)
DARK    = mat("dark_metal", (0.08, 0.08, 0.09), 0.45)
GREEN   = mat("grass",  (0.22, 0.48, 0.18))
GREEN2  = mat("tree",   (0.13, 0.38, 0.14))
GREEN3  = mat("tree2",  (0.20, 0.52, 0.20))
BROWN   = mat("trunk",  (0.32, 0.20, 0.10))
ROAD_M  = mat("road",   (0.15, 0.15, 0.16))
CLOUD_M = mat("cloud",  (0.97, 0.98, 1.00), 1.0)

# ---------------------------------------------------------------- helpers
def _finish(obj, material, parent=None):
    if material:
        obj.data.materials.append(material)
    if parent:
        obj.parent = parent
    return obj

def box(name, loc, dims, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.dimensions = dims
    return _finish(o, material, parent)

def sphere(name, loc, radius, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale
    for p in o.data.polygons:
        p.use_smooth = True
    return _finish(o, material, parent)

def cone(name, loc, r1, r2, depth, material, parent=None, quat=None):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc)
    o = bpy.context.object; o.name = name
    if quat:
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = quat
    return _finish(o, material, parent)

def torus(name, loc, major, minor, material, parent=None, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     location=loc, rotation=rot)
    o = bpy.context.object; o.name = name
    return _finish(o, material, parent)

def tube(name, p1, p2, r, material, parent=None):
    """Cylinder stretched between two points (local coords of the parent)."""
    a, b = Vector(p1), Vector(p2)
    mid = (a + b) / 2
    d = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d.length, location=mid)
    o = bpy.context.object; o.name = name
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return _finish(o, material, parent)

def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o

def keyframes(obj, path, values):
    for f, v in values:
        setattr(obj, path, v)
        obj.keyframe_insert(data_path=path, frame=f)

# ---------------------------------------------------------------- world & light
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.52, 0.74, 0.96, 1.0)
bg.inputs[1].default_value = 0.65

bpy.ops.object.light_add(type='SUN', location=(6, -4, 10))
sun = bpy.context.object
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(48), 0, math.radians(-32))

# ---------------------------------------------------------------- rig (bike + bird move together)
rig = empty("Rig", (0, 0, 0))

# ---- wheels
def build_wheel(name, axle):
    w = empty(name, axle, rig)
    torus("tyre", (0, 0, 0), WHEEL_R, 0.022, DARK, w, rot=(math.pi / 2, 0, 0))
    box("spoke_a", (0, 0, 0), (WHEEL_R * 1.9, 0.016, 0.04), GREY, w)
    box("spoke_b", (0, 0, 0), (0.04, 0.016, WHEEL_R * 1.9), GREY, w)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.07, location=(0, 0, 0),
                                        rotation=(math.pi / 2, 0, 0))
    hub = bpy.context.object; hub.name = "hub"; _finish(hub, DARK, w)
    return w

wheel_f = build_wheel("WheelFront", (0.55, 0, WHEEL_R))
wheel_r = build_wheel("WheelRear", (-0.52, 0, WHEEL_R))

# ---- frame
BB = (0.02, 0, 0.30); RA = (-0.52, 0, WHEEL_R); FA = (0.55, 0, WHEEL_R)
ST = (-0.16, 0, 0.88); HT = (0.40, 0, 0.84); HB = (0.47, 0, 0.66)
tube("chainstay", BB, RA, 0.018, RED, rig)
tube("seatstay", ST, RA, 0.016, RED, rig)
tube("seattube", BB, ST, 0.021, RED, rig)
tube("downtube", BB, HB, 0.023, RED, rig)
tube("toptube", ST, HT, 0.021, RED, rig)
tube("headtube", HT, HB, 0.025, RED, rig)
tube("fork", HB, FA, 0.016, RED, rig)
tube("seatpost", ST, (-0.17, 0, 0.95), 0.014, DARK, rig)
box("saddle", (-0.19, 0, 0.97), (0.25, 0.09, 0.05), BLACK, rig)
tube("stem", HT, (0.37, 0, 0.93), 0.014, DARK, rig)
bpy.ops.mesh.primitive_cylinder_add(radius=0.013, depth=0.38, location=(0.37, 0, 0.93),
                                    rotation=(math.pi / 2, 0, 0))
bar = bpy.context.object; bar.name = "handlebar"; _finish(bar, DARK, rig)

# ---- crank + pedals
crank = empty("Crank", BB, rig)
bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.02, location=(0, 0, 0),
                                    rotation=(math.pi / 2, 0, 0))
ring = bpy.context.object; ring.name = "chainring"; _finish(ring, DARK, crank)
box("crankarm", (0, 0, 0), (0.38, 0.028, 0.045), DARK, crank)
box("pedal_a", (0.19, 0, 0), (0.15, 0.10, 0.03), BLACK, crank)
box("pedal_b", (-0.19, 0, 0), (0.15, 0.10, 0.03), BLACK, crank)

# ---------------------------------------------------------------- pelican
bird = empty("Bird", (0, 0, 0), rig)
sphere("body", (-0.05, 0, 1.12), 0.30, (1.35, 0.80, 0.85), WHITE, bird)
tube("neck", (0.20, 0, 1.16), (0.33, 0, 1.38), 0.085, WHITE, bird)
sphere("head", (0.38, 0, 1.43), 0.115, (1, 1, 1), WHITE, bird)
beak_q = Vector((1, 0, -0.18)).to_track_quat('Z', 'Y')
cone("beak", (0.63, 0, 1.385), 0.012, 0.052, 0.52, ORANGE, bird, quat=beak_q)
sphere("pouch", (0.55, 0, 1.30), 0.09, (1.7, 0.55, 0.5), PALE_OR, bird)
sphere("eye_l", (0.45, 0.088, 1.465), 0.016, (1, 1, 1), BLACK, bird)
sphere("eye_r", (0.45, -0.088, 1.465), 0.016, (1, 1, 1), BLACK, bird)
tail_q = Vector((-1, 0, 0.45)).to_track_quat('Z', 'Y')
cone("tail", (-0.44, 0, 1.17), 0.10, 0.01, 0.30, GREY, bird, quat=tail_q)
wing_l = sphere("wing_l", (-0.06, 0.235, 1.17), 0.26, (1.15, 0.20, 0.55), GREY, bird)
wing_r = sphere("wing_r", (-0.06, -0.235, 1.17), 0.26, (1.15, 0.20, 0.55), GREY, bird)

legs = []
for i, side in enumerate((1, -1)):
    hip = empty(f"Hip{i}", (0.02, 0.10 * side, 0.97), bird)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=0.52, location=(0.03, 0, -0.26))
    leg = bpy.context.object; leg.name = f"leg{i}"; _finish(leg, ORANGE, hip)
    box(f"foot{i}", (0.09, 0, -0.52), (0.15, 0.05, 0.03), ORANGE, hip)
    legs.append((hip, i * math.pi))   # legs pedal 180 degrees apart

# ---------------------------------------------------------------- environment
box("ground", (60, 0, -0.05), (400, 90, 0.1), GREEN)
box("road", (60, 0, 0.005), (400, 3.2, 0.03), ROAD_M)
for x in range(-12, 60, 3):
    box("dash", (x, 0, 0.025), (1.3, 0.14, 0.012), WHITE)

import random
random.seed(7)
for i in range(16):
    x = -10 + i * 4.4 + random.uniform(-1.2, 1.2)
    for side in (1, -1):
        y = side * random.uniform(3.8, 6.0)
        tube("trunk", (x, y, 0), (x, y, 0.75), 0.07, BROWN)
        sphere("leaves", (x, y, 1.15), 0.55, (1, 1, 1.1), GREEN2 if i % 2 else GREEN3)
        sphere("leaves2", (x + 0.25, y, 1.5), 0.38, (1, 1, 1), GREEN3 if i % 2 else GREEN2)
for i in range(6):
    cx = -6 + i * 11 + random.uniform(-2, 2)
    cy = random.choice((-1, 1)) * random.uniform(9, 16)
    cz = random.uniform(6.5, 9.5)
    for dx, s in ((0, 1.0), (0.9, 0.7), (-0.9, 0.75)):
        sphere("cloud", (cx + dx, cy, cz), 0.8 * s, (1.3, 1.0, 0.55), CLOUD_M)

# ---------------------------------------------------------------- camera
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
cam.location = (-3.6, -4.8, 1.8)
target = Vector((0.9, 0, 0.72))
cam.rotation_mode = 'QUATERNION'
cam.rotation_quaternion = (target - Vector(cam.location)).to_track_quat('-Z', 'Y')

# ---------------------------------------------------------------- animation (dense keys = no interpolation surprises)
for f in range(1, FRAMES + 1):
    t = (f - 1) / (FRAMES - 1)
    rig_x = TRAVEL * t
    wheel_a = 2 * math.pi * WHEEL_REVS * t
    crank_a = 2 * math.pi * CRANK_REVS * t

    rig.location = (rig_x, 0, 0)
    rig.keyframe_insert(data_path="location", frame=f)

    for w in (wheel_f, wheel_r):
        w.rotation_euler = (0, wheel_a, 0)
        w.keyframe_insert(data_path="rotation_euler", frame=f)

    crank.rotation_euler = (0, crank_a, 0)
    crank.keyframe_insert(data_path="rotation_euler", frame=f)

    bird.location = (0, 0, 0.025 * math.sin(2 * crank_a))
    bird.keyframe_insert(data_path="location", frame=f)
    bird.rotation_euler = (0.02 * math.sin(crank_a), 0, 0)
    bird.keyframe_insert(data_path="rotation_euler", frame=f)

    for hip, phase in legs:
        hip.rotation_euler = (0, 0.50 * math.sin(crank_a + phase), 0)
        hip.keyframe_insert(data_path="rotation_euler", frame=f)

    for wing, ph in ((wing_l, 0.0), (wing_r, 0.6)):
        wing.rotation_euler = (0.06 * math.sin(2 * crank_a + ph), 0, 0)
        wing.keyframe_insert(data_path="rotation_euler", frame=f)

    cam.location = (rig_x - 3.6, -4.8, 1.8)
    cam.keyframe_insert(data_path="location", frame=f)

# ---------------------------------------------------------------- render
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.cycles.device = 'CPU'
scene.render.resolution_x = 854
scene.render.resolution_y = 480
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, FRAMES
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = os.path.join(OUT, "frame_")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "pelican-bike.blend"))
bpy.ops.render.render(animation=True)
print("DONE — frames in", OUT)
