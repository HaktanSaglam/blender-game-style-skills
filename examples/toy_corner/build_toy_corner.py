"""Toy corner: the pink bear sitting on a hand-painted toy chest, on a rug, with letter blocks.
Built to show Gemini textures (painted wood, folk-art panel, woven rug, letter faces) next to
the style sheet. Missing textures fall back to flat colours, so the geometry can be built first.

usage: blender -b --factory-startup -noaudio --python build_toy_corner.py -- bear.glb out.glb
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
BEAR, DST = os.path.abspath(args[0]), os.path.abspath(args[1])
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
UP = Vector((0, 0, 1))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, colour, image=None, rough=0.75, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    path = next((os.path.join(TEX, f"{image}.{ext}") for ext in ("png", "jpg")
                 if image and os.path.exists(os.path.join(TEX, f"{image}.{ext}"))), None)
    if path:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(path)
        m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    elif image:
        print(f"texture {image} missing: flat colour")
    return m


def box(name, size, loc, mat, bevel=0.0, rot=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler.z = math.radians(rot)
    me.materials.append(mat)
    if bevel:
        bv = o.modifiers.new("bevel", 'BEVEL'); bv.width = bevel; bv.segments = 2
        bv.limit_method = 'ANGLE'
    return o


def face_frame(n):
    # screen "up" and "right" of a face as a viewer outside it sees them, so letters stay upright
    up = UP if abs(n.z) < 0.7 else Vector((0, 1, 0))
    return up.cross(n).normalized(), up


def uv_metres(o, tile):
    """Painted planks: UVs in metres, u along the face's horizontal, so grain runs level and
    the pattern keeps one scale on every face (no stretching)."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        right, up = face_frame(p.normal)
        for li in p.loop_indices:
            v = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (v.dot(right) / tile, v.dot(up) / tile)


def uv_whole_face(o):
    """Decals (letters, panel, rug): every face shows the whole image once, upright."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        right, up = face_frame(p.normal)
        pts = [me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices]
        us = [q.dot(right) for q in pts]; vs = [q.dot(up) for q in pts]
        for li, u, v in zip(p.loop_indices, us, vs):
            uv.data[li].uv = ((u - min(us)) / (max(us) - min(us) or 1), (v - min(vs)) / (max(vs) - min(vs) or 1))


# ---------------------------------------------------------------- materials
wood = material("chest_wood", (0.05, 0.12, 0.55), "chest_wood", rough=0.7)
panel = material("chest_panel", (0.05, 0.12, 0.55), "chest_panel", rough=0.65)
trim = material("trim_gold", (0.95, 0.55, 0.05), rough=0.5)
iron = material("iron", (0.03, 0.03, 0.035), rough=0.45, metal=0.8)
rug_m = material("rug", (0.7, 0.15, 0.08), "rug", rough=0.95)
blocks = [material(f"block_{c}", col, f"block_{c}", rough=0.6)
          for c, col in (("a", (0.9, 0.7, 0.4)), ("b", (0.9, 0.7, 0.4)), ("c", (0.9, 0.7, 0.4)))]

# ---------------------------------------------------------------- rug
RUG_T = 0.008
rug = box("rug", (1.12, 0.78, RUG_T), (0.06, -0.04, RUG_T / 2), rug_m)
uv_whole_face(rug)
z0 = RUG_T

# ---------------------------------------------------------------- chest (0.72 x 0.42, 0.5 tall)
W, D = 0.72, 0.42
FEET, PLINTH, BODY, LID = 0.035, 0.05, 0.34, 0.055
cx, cy = -0.05, 0.12
for sx in (-1, 1):
    for sy in (-1, 1):
        box("foot", (0.07, 0.07, FEET), (cx + sx * (W / 2 - 0.04), cy + sy * (D / 2 - 0.04), z0 + FEET / 2), iron, 0.008)
zp = z0 + FEET
plinth = box("plinth", (W + 0.03, D + 0.03, PLINTH), (cx, cy, zp + PLINTH / 2), wood, 0.008)
zb = zp + PLINTH
body = box("body", (W, D, BODY), (cx, cy, zb + BODY / 2), wood, 0.004)
zl = zb + BODY + 0.004
lid = box("lid", (W + 0.04, D + 0.04, LID), (cx, cy, zl + LID / 2), wood, 0.012)
for o in (plinth, body, lid):
    uv_metres(o, 0.32)
# painted corner posts and lid rim
for sx in (-1, 1):
    for sy in (-1, 1):
        box("post", (0.035, 0.035, BODY), (cx + sx * (W / 2 - 0.012), cy + sy * (D / 2 - 0.012), zb + BODY / 2), trim, 0.005)
box("rim", (W + 0.046, D + 0.046, 0.012), (cx, cy, zl + 0.006), trim, 0.003)
# the folk-art panel on the front, and a lock plate under the lid
pw, ph = 0.6, 0.26
front = box("panel", (pw, 0.006, ph), (cx, cy - D / 2 - 0.002, zb + BODY / 2 - 0.01), panel)
uv_whole_face(front)
box("lock", (0.07, 0.012, 0.085), (cx, cy - D / 2 - 0.006, zb + BODY - 0.03), trim, 0.006)
# iron side handles
for sx in (-1, 1):
    box("handle", (0.012, 0.14, 0.022), (cx + sx * (W / 2 + 0.022), cy, zb + BODY * 0.68), iron, 0.005)
    for sy in (-1, 1):
        box("handle_post", (0.03, 0.014, 0.022), (cx + sx * (W / 2 + 0.01), cy + sy * 0.065, zb + BODY * 0.68), iron, 0.004)
top = zl + LID

# ---------------------------------------------------------------- letter blocks on the rug
S = 0.1
for (x, y, z, r), m in zip(((0.36, -0.24, z0 + S / 2, 18), (0.49, -0.1, z0 + S / 2, -14),
                            (0.37, -0.23, z0 + S * 1.5 + 0.001, 41)), blocks):
    uv_whole_face(box("block", (S, S, S), (x, y, z), m, 0.007, rot=r))

# ---------------------------------------------------------------- the bear on the lid
before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=BEAR)
for o in set(bpy.data.objects) - before:
    if o.parent is None:
        o.location += Vector((cx + 0.04, cy - 0.03, top))

tris = sum(len(p.vertices) - 2 for o in scene.objects if o.type == 'MESH' for p in o.data.polygons)
print(f"toy corner: {len(scene.objects)} objects, ~{tris} tris (before bevels)")
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_apply=True)
print("wrote", DST)
