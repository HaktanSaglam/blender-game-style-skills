"""Turn hectopod's "Teddy bears" (CC-BY 4.0, see source/CREDITS.md) into our hero test object.

Keeps the sitting white bear with the ribbon, freezes its rig pose into plain meshes, drops the
knit texture (the style renders should show the style, not the source texture), recolours it pink, scales it to ~0.4 m tall
standing on z=0 and facing -Y (the default style camera looks from +X/-Y).

  blender -b --factory-startup -noaudio --python prepare_bear.py -- source/teddy_bears.glb out/bear.glb
"""
import bpy, math, sys
from mathutils import Vector, Matrix

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)

KEEP_RIG = "Object_23"          # the white bear's armature
RIBBON = "bow_bear__FRONT_427414_0"


def under(o, name):
    while o:
        if o.name == name:
            return True
        o = o.parent
    return False


keep = [o for o in bpy.data.objects if o.type == 'MESH' and (under(o, KEEP_RIG) or o.name == RIBBON)]

# freeze the posed (skinned) shape into plain meshes in world space
dg = bpy.context.evaluated_depsgraph_get()
frozen = []
for o in keep:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(o.matrix_world)
    n = bpy.data.objects.new(o.name, me); bpy.context.scene.collection.objects.link(n)
    frozen.append(n)
for o in list(bpy.data.objects):
    if o not in frozen:
        bpy.data.objects.remove(o, do_unlink=True)

# flat materials: saturated hot-pink fur, turquoise ribbon (vivid, no pastels),
# dark nose / mouth, glossy eyes. Linear values; little sheen, it greys the colour out.
COLOURS = {
    "fabric_white": ("fur", (0.88, 0.05, 0.27), 0.85, 0.15),
    "FRONT_427414": ("ribbon", (0.0, 0.52, 0.46), 0.5, 0.1),
    "Nose.002": ("nose", (0.20, 0.09, 0.10), 0.45, 0.0),
    "Material.012": ("thread", (0.20, 0.09, 0.10), 0.8, 0.0),
    "eyes": ("eye", (0.02, 0.02, 0.025), 0.15, 0.0),
}
for o in frozen:
    for i, m in enumerate(o.data.materials):
        name, col, rough, sheen = COLOURS.get(m.name, (m.name, (0.8, 0.8, 0.8), 0.8, 0.0))
        nm = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        nm.use_nodes = True
        nt = nm.node_tree
        for n in [n for n in nt.nodes if n.type not in ('BSDF_PRINCIPLED', 'OUTPUT_MATERIAL')]:
            nt.nodes.remove(n)      # knit colour + knit normal map go away
        b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Sheen Weight"].default_value = sheen
        if name == "eye":
            b.inputs["Coat Weight"].default_value = 1.0
        o.data.materials[i] = nm
    for p in o.data.polygons:
        p.use_smooth = True

# scale to 0.4 m, stand on the ground, centre on the origin
pts = [o.matrix_world @ Vector(v.co) for o in frozen for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
s = 0.4 / (hi.z - lo.z)
M = Matrix.Scale(s, 4) @ Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))
ROT = float(sys.argv[sys.argv.index("--") + 3]) if len(sys.argv) > sys.argv.index("--") + 3 else 0.0
# mirrored on X so the bear sits facing the other way; a mirror turns the
# faces inside out, so the normals are flipped back afterwards
M = Matrix.Rotation(math.radians(ROT), 4, 'Z') @ Matrix.Scale(-1, 4, (1, 0, 0)) @ M
for o in frozen:
    o.data.transform(M); o.data.flip_normals()
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in frozen)
print(f"bear: {[o.name for o in frozen]} {tris} tris, size {tuple(round(v * s, 3) for v in (hi - lo))}")
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB')
print("wrote", dst)
