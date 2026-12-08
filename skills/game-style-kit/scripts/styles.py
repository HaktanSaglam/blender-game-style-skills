"""Render one .glb in several visual styles, one PNG per style (auto-framed camera).

usage: blender -b --factory-startup -noaudio --python styles.py -- in.glb out_dir [style,style,...] [size]
styles: lowpoly toon clay clay_lite voxel sketch diorama hologram onebit ps1 mono_accent
        halftone paper felt plush knit cardboard asis   (default: all)

env: STYLES_TEX=<dir>  cardboard.jpg + marker_fill.jpg for cardboard (default: the kit's tex/)
     STYLES_ACCENT=<part name>  the part mono_accent keeps in colour (default: most saturated)
     STYLES_BG=ffc83d  one shared flat backdrop for every style (a comparison sheet reads best
     when only the style changes); STYLES_VIVID=0 goes back to AgX tone mapping, which
     desaturates bright colours toward pastel.

Each style starts from a fresh import, so styles never leak into each other. Every recipe
is a look-development preset, not a game export: clay and voxel rebuild the mesh heavily;
clay_lite is the cheap game route (bevel + detail bump, no remesh).
"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(args[0]), os.path.abspath(args[1])
ALL = ["lowpoly", "toon", "clay", "clay_lite", "voxel", "sketch", "diorama", "hologram",
       "onebit", "ps1", "mono_accent", "halftone", "paper", "felt", "plush", "knit", "cardboard", "asis"]
STYLES = args[2].split(",") if len(args) > 2 and args[2] != "all" else ALL
SIZE = int(args[3]) if len(args) > 3 else 640
_hex = os.environ.get("STYLES_BG", "").lstrip("#")
SHARED_BG = tuple(int(_hex[i:i + 2], 16) / 255 for i in (0, 2, 4)) if len(_hex) == 6 else None
VIVID = os.environ.get("STYLES_VIVID", "1") != "0"
os.makedirs(OUT, exist_ok=True)


def engine_id(want):
    # engine identifiers changed across versions (BLENDER_EEVEE_NEXT in 4.2-4.x). Try each one by
    # assigning it: CYCLES is an add-on engine that is missing from the enum list of an empty
    # factory scene, so the old "is it in the list" check silently fell back to EEVEE.
    r = bpy.context.scene.render
    for cand in want:
        try:
            r.engine = cand
            return cand
        except TypeError:
            pass
    return r.engine


TEX = {}            # style material name -> the image its source part was painted with
PIXEL_TEX = False   # nearest-neighbour texture filtering (PS1)


def fresh():
    global BG, PIXEL_TEX
    BG = None; PIXEL_TEX = False; TEX.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    import bmesh
    for me in {o.data for o in meshes}:
        # glTF splits vertices at every hard edge; Bevel and Smooth ignore such open edges,
        # so weld them first (and drop the imported custom normals that no longer match)
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
        try:
            bpy.context.view_layer.objects.active = next(o for o in meshes if o.data == me)
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except RuntimeError:
            pass
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return meshes, lo, hi


def _image_of(o):
    m = o.active_material
    if m and m.use_nodes:
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b:
            return _upstream_image(b.inputs["Base Color"])
    return None


def base_color(o):
    m = o.active_material
    if m and m.use_nodes:
        b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b:
            inp = b.inputs["Base Color"]
            img = _upstream_image(inp)
            if img is not None:
                # textured parts import with a white factor; flat styles need the texture's
                # own average colour instead, or every textured wall turns white
                return _image_mean(img)
            return tuple(inp.default_value)
    return (0.8, 0.8, 0.8, 1.0)


def _upstream_image(sock, depth=0):
    if not sock.is_linked or depth > 4:
        return None
    n = sock.links[0].from_node
    if n.type == 'TEX_IMAGE' and n.image:
        return n.image
    for s in n.inputs:
        img = _upstream_image(s, depth + 1)
        if img is not None:
            return img
    return None


_MEANS = {}


def _image_mean(img):
    if img.name not in _MEANS:
        import numpy as np
        px = np.empty(len(img.pixels), dtype=np.float32); img.pixels.foreach_get(px)
        px = px.reshape(-1, img.channels)[::7, :3]
        if img.colorspace_settings.name == 'sRGB' and not img.is_float:
            # byte images hand back display (sRGB) values; Base Color wants linear
            px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
        _MEANS[img.name] = (*[float(c) for c in px.mean(axis=0)], 1.0)
    return _MEANS[img.name]


def per_object_material(o, name):
    # glTF instances share mesh data; give each object its own slot so a recolour of one
    # does not repaint the others (the shared-mesh bug from the clay chest)
    col = base_color(o); img = _image_of(o)
    m = bpy.data.materials.new(f"{name}_{o.name}"); m.use_nodes = True
    if img is not None:
        # styles keep the painted texture (Gemini art) instead of flattening it to its mean
        TEX[m.name] = img
    o.data = o.data.copy()
    o.data.materials.clear(); o.data.materials.append(m)
    return m, col


def nodes_of(m):
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return nt, out


def camera(lo, hi, direction=(1.0, -1.3, 0.95), lens=50, margin=0.92, fstop=None, focus=None, fill=0.7):
    c = (lo + hi) / 2; r = (hi - lo).length / 2
    d = Vector(direction).normalized()
    cam = bpy.data.cameras.new("cam"); cam.lens = lens
    o = bpy.data.objects.new("cam", cam); bpy.context.scene.collection.objects.link(o)
    fov = 2 * math.atan(cam.sensor_width / (2 * lens))
    o.location = c + d * (r * margin / math.sin(fov / 2))
    o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    if fill:
        # a big soft light right behind the camera lifts every shadow side a little
        dist = (o.location - c).length
        fl = bpy.data.lights.new("fill", 'AREA'); fl.size = r * 1.5
        fl.energy = fill * math.pi * dist ** 2
        fo = bpy.data.objects.new("fill", fl); bpy.context.scene.collection.objects.link(fo)
        fo.location = o.location + d * r * 0.3; fo.rotation_euler = o.rotation_euler
        fo.visible_camera = False
    if fstop:
        # f-stops were tuned on a ~8 m scene; scale them so a 0.4 m toy is not blurred to mush
        cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop * max(1.0, 8.0 / (hi - lo).length)
        cam.dof.focus_distance = ((focus or c) - o.location).length
    return o


def sun(energy=3.0, rot=(math.radians(50), 0, math.radians(35)), color=(1, 1, 1), angle=8, shadow=True):
    l = bpy.data.lights.new("sun", 'SUN'); l.energy = energy; l.color = color
    l.use_shadow = shadow
    l.angle = math.radians(angle)
    o = bpy.data.objects.new("sun", l); o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)


def world(color, strength=1.0):
    w = bpy.data.worlds.new("w"); w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength
    bpy.context.scene.world = w


def view(look="None", exposure=0.0, transform="AgX"):
    vs = bpy.context.scene.view_settings
    if VIVID and transform == "AgX":
        transform, look, exposure = "Standard", "None", exposure * 0.5
    try:
        vs.view_transform = transform
    except TypeError:
        pass
    try:
        vs.look = look if look == "None" else f"{transform} - {look}"
    except TypeError:
        pass
    vs.exposure = exposure


BG = None  # flat background colour of the current style, set with flat_bg()


def flat_bg(color, fixed=False):
    """fixed: the colour is part of the style itself (hologram night, one-bit paper)."""
    global BG
    BG = tuple(color) if fixed or SHARED_BG is None else SHARED_BG


def render(name, engine=("CYCLES",), samples=64, post=None, div=1, bg=None):
    """post(arr float HxWx4 at SIZE//div) -> arr at SIZE; the label is stamped after post,
    so dithering or pixelating never eats the text.
    bg: one flat display colour behind the model (a plain backdrop reads better than studio
    gradients, which came out dark and uneven). The film renders transparent, a shadow-catcher
    floor keeps the contact shadow, and the colour is laid in behind before post."""
    s = bpy.context.scene
    s.render.engine = engine_id(engine)
    if s.render.engine == "CYCLES":
        s.cycles.samples = samples; s.cycles.use_denoising = True
        try:
            s.cycles.device = 'GPU'
        except TypeError:
            pass
    else:
        try:
            s.eevee.taa_render_samples = samples
        except AttributeError:
            pass
    s.render.resolution_x = s.render.resolution_y = SIZE // div
    bg = BG if bg is None else bg
    s.render.film_transparent = bg is not None
    s.render.image_settings.color_mode = 'RGBA'  # keep the alpha the backdrop composite needs
    for k in ("date", "time", "render_time", "frame", "camera", "lens", "scene", "filename",
              "memory", "marker", "frame_range", "sequencer_strip", "hostname"):
        setattr(s.render, f"use_stamp_{k}", False)
    s.render.use_stamp_note = True; s.render.stamp_note_text = name
    s.render.stamp_font_size = max(16, SIZE // 22)
    s.render.stamp_foreground = (1, 1, 1, 1); s.render.stamp_background = (0, 0, 0, 1)
    path = os.path.join(OUT, f"{name}.png"); s.render.filepath = path
    s.render.use_stamp = post is None and bg is None
    bpy.ops.render.render(write_still=True)
    tris = sum(len(p.vertices) - 2 for o in s.objects if o.type == 'MESH'
               for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    if post is not None or bg is not None:
        arr = read_png(path)
        if bg is not None:
            a = arr[..., 3:4]
            arr[..., :3] = arr[..., :3] * a + np.array(bg, dtype=np.float32) * (1 - a); arr[..., 3] = 1
        if post is not None:
            arr = post(arr)
        write_png(path, arr)
        stamp_label(path)
    print(f"STYLE {name}: {tris} tris -> {path}")


def read_png(path):
    im = bpy.data.images.load(path, check_existing=False)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    bpy.data.images.remove(im); return a


def write_png(path, a):
    h, w = a.shape[:2]; im = bpy.data.images.new("post", w, h, alpha=True)
    im.pixels = np.ascontiguousarray(a, dtype=np.float32).ravel()
    im.filepath_raw = path; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)


def stamp_label(path):
    # render an empty black frame with the stamp on, then copy its label box onto the image
    s = bpy.context.scene
    hidden = [o for o in s.objects if not o.hide_render]
    for o in hidden:
        o.hide_render = True
    s.render.use_freestyle = False; s.world = None
    s.render.engine = engine_id(("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"))
    s.render.resolution_x = s.render.resolution_y = SIZE; s.render.use_stamp = True
    tmp = path[:-4] + "_label.png"; s.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    lab, img = read_png(tmp), read_png(path); os.remove(tmp)
    band = int(s.render.stamp_font_size * 1.9)
    cols = np.where(lab[-band:, :, :3].max(axis=(0, 2)) > 0.2)[0]
    if len(cols):
        x1 = min(img.shape[1], cols.max() + 6)
        img[-band:, :x1] = lab[-band:, :x1]  # pixel rows run bottom-up, so the top band is last
        write_png(path, img)


def bayer(n):
    m = np.array([[0, 2], [3, 1]], dtype=np.float32)
    while m.shape[0] < n:
        m = np.block([[4 * m, 4 * m + 2], [4 * m + 3, 4 * m + 1]])
    return (m + 0.5) / m.size


def upscale(a, k):
    return np.repeat(np.repeat(a, k, axis=0), k, axis=1)


def luminance(a):
    return a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722


def tex_node(nt, m):
    """The part's own painted texture as an Image node on its UVs, or None if it had none."""
    img = TEX.get(m.name)
    if img is None:
        return None
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
    t.interpolation = 'Closest' if PIXEL_TEX else 'Linear'
    return t


def principled(m, col, rough=0.8, metal=0.0, sss=0.0):
    nt, out = nodes_of(m)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = col; b.inputs["Roughness"].default_value = rough
    t = tex_node(nt, m)
    if t is not None:
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = metal
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.4, 0.2, 0.1)
    nt.links.new(b.outputs[0], out.inputs[0])
    return nt, b


def ground_plane(lo, hi, color, z=None):
    r = (hi - lo).length * 40  # big enough that no horizon shows
    bpy.ops.mesh.primitive_plane_add(size=r, location=((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.001 if z is None else z))
    p = bpy.context.object; m = bpy.data.materials.new("floor"); m.use_nodes = True
    principled(m, (*color, 1), rough=0.9); p.data.materials.append(m)
    p.is_shadow_catcher = True
    return p


def freestyle(thickness=1.6, color=(0.05, 0.04, 0.04), sketchy=False):
    s = bpy.context.scene; s.render.use_freestyle = True
    s.render.line_thickness_mode = 'ABSOLUTE'; s.render.line_thickness = 1.0
    fs = bpy.context.view_layer.freestyle_settings
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
    ls.select_by_visibility = True; ls.visibility = 'VISIBLE'
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.select_external_contour = True
    fs.crease_angle = math.radians(140)
    if ls.linestyle is None:  # an empty factory scene has no line style yet
        ls.linestyle = bpy.data.linestyles.new("ink")
    st = ls.linestyle; st.color = color; st.thickness = thickness
    if sketchy:
        # pencil feel: wobble, overshoot past corners, uneven pressure
        st.chaining = 'SKETCHY'; st.rounds = 3
        g = st.geometry_modifiers.new("wobble", 'PERLIN_NOISE_1D'); g.frequency = 8; g.amplitude = 2.5
        st.geometry_modifiers.new("overshoot", 'BACKBONE_STRETCHER').backbone_length = 6
        t = st.thickness_modifiers.new("pressure", 'NOISE'); t.amplitude = 1.2; t.period = 30
        st.alpha = 0.85


# ---------------------------------------------------------------- styles
def s_lowpoly():
    meshes, lo, hi = fresh()
    for o in meshes:
        m, col = per_object_material(o, "lp"); principled(m, col, rough=0.9)
        dec = o.modifiers.new("facets", 'DECIMATE')
        dec.ratio = min(1.0, 700 / max(1, len(o.data.polygons)))
        for p in o.data.polygons:
            p.use_smooth = False
    ground_plane(lo, hi, (0.78, 0.86, 0.95)); flat_bg((0.80, 0.88, 0.96))
    world((0.9, 0.92, 0.95), 0.8); sun(3.5); view("Punchy")
    camera(lo, hi); render("lowpoly", samples=48)


def toon_material(m, col, grey=None):
    """grey=(a, b): a textured part drawn in greys, a + b * luminance (mono / one-bit)."""
    nt, out = nodes_of(m)
    d = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.interpolation = 'CONSTANT'
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.42, 0.42, 0.5, 1)  # cool shadow band
    e[1].position = 0.3; e[1].color = (0.78, 0.78, 0.8, 1)
    hi_el = e.new(0.75); hi_el.color = (1, 1, 1, 1)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 1.0; mix.inputs[6].default_value = col
    t = tex_node(nt, m)
    if t is not None and grey is None:
        nt.links.new(t.outputs[0], mix.inputs[6])
    elif t is not None:
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(t.outputs[0], bw.inputs[0])
        ga = nt.nodes.new("ShaderNodeMath"); ga.operation = 'MULTIPLY_ADD'
        ga.inputs[1].default_value = grey[1]; ga.inputs[2].default_value = grey[0]
        nt.links.new(bw.outputs[0], ga.inputs[0]); nt.links.new(ga.outputs[0], mix.inputs[6])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(d.outputs[0], s2r.inputs[0]); nt.links.new(s2r.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[7]); nt.links.new(mix.outputs[2], em.inputs[0])
    nt.links.new(em.outputs[0], out.inputs[0])


def toon_scene(meshes, lo, hi, recolour=lambda o, c: c, bg=(0.98, 0.93, 0.82), line=2.2, grey=(0.25, 0.75)):
    for o in meshes:
        m, col = per_object_material(o, "toon"); c2 = recolour(o, col)
        # a part the recolour changed is meant to go grey: its texture goes grey too
        toon_material(m, c2, grey=None if tuple(c2) == tuple(col) else grey)
        # smooth normals: flat faces turned the light/shadow band edge into stair steps
        for p in o.data.polygons:
            p.use_smooth = True
    flat_bg(bg); world(BG, 1.0)
    # shadow maps self-shadow the curved forms in jagged steps; toon bands need only N.L
    sun(2.6, rot=(math.radians(50), 0, math.radians(-55)), shadow=False)
    view("None", transform="Standard")  # flat emission colours must stay exactly as painted
    freestyle(line)
    camera(lo, hi, fill=0)  # toon bands are emission: extra light would only shift the bands


EEVEE = ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE")


def s_toon():
    meshes, lo, hi = fresh(); toon_scene(meshes, lo, hi)
    render("toon", engine=EEVEE, samples=32)


def clay_material(m, col, scale):
    # plasticine tells: shallow thumb dents (voronoi cells), fingerprint rings around each dent
    # centre, and a soft waxy highlight (lower roughness than paint)
    nt, b = principled(m, col, rough=0.55, sss=0.12)
    b.inputs["Specular IOR Level"].default_value = 0.6
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale,) * 3
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 2.5
    vor.feature = 'SMOOTH_F1'; vor.inputs["Smoothness"].default_value = 1.0  # soft dents, not pits
    nt.links.new(mp.outputs[0], vor.inputs[0])
    sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = 'SUBTRACT'
    nt.links.new(mp.outputs[0], sub.inputs[0]); nt.links.new(vor.outputs["Position"], sub.inputs[1])
    sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = 'SCALE'; sc.inputs["Scale"].default_value = 5
    nt.links.new(sub.outputs[0], sc.inputs[0])
    wav = nt.nodes.new("ShaderNodeTexWave"); wav.wave_type = 'RINGS'
    wav.inputs["Scale"].default_value = 14; wav.inputs["Distortion"].default_value = 3
    wav.inputs["Detail"].default_value = 2
    nt.links.new(sc.outputs[0], wav.inputs[0])
    # rings only near the middle of a dent, fading out like a real print
    mask = nt.nodes.new("ShaderNodeMapRange"); mask.inputs[1].default_value = 0.35
    mask.inputs[2].default_value = 0.05
    nt.links.new(vor.outputs["Distance"], mask.inputs[0])
    ring = nt.nodes.new("ShaderNodeMath"); ring.operation = 'MULTIPLY'
    nt.links.new(wav.outputs["Fac"], ring.inputs[0]); nt.links.new(mask.outputs[0], ring.inputs[1])
    h = nt.nodes.new("ShaderNodeMath"); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = 0.3
    nt.links.new(ring.outputs[0], h.inputs[0]); nt.links.new(vor.outputs["Distance"], h.inputs[2])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    nt.links.new(h.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])


def studio_backdrop(lo, hi, color):
    p = ground_plane(lo, hi, color)
    world((0.85, 0.84, 0.82), 0.9)
    k = bpy.data.lights.new("key", 'AREA'); k.energy = 700 * ((hi - lo).length / 7) ** 2
    k.size = (hi - lo).length * 0.6
    ko = bpy.data.objects.new("key", k); bpy.context.scene.collection.objects.link(ko)
    c = (lo + hi) / 2; ko.location = c + Vector((-1.2, -1.6, 2.2)) * (hi - lo).length * 0.5
    ko.rotation_euler = (c - ko.location).to_track_quat('-Z', 'Y').to_euler()


def s_clay():
    meshes, lo, hi = fresh(); size = (hi - lo).length
    body = max(meshes, key=lambda o: o.dimensions.x * o.dimensions.y * o.dimensions.z)
    for o in meshes:
        m, col = per_object_material(o, "clay")
        clay_material(m, col, 1.0 / size * 7)
        for p in o.data.polygons:
            p.use_smooth = True
        if (o is not body and len(meshes) > 1) or m.name in TEX:
            # remeshing thin open parts (ribbons, eyes) shreds them or sinks them into the body
            continue
        dims = o.dimensions; thin = min(d for d in dims if d > 1e-4)
        r = o.modifiers.new("remesh", 'REMESH'); r.mode = 'VOXEL'
        r.voxel_size = min(size * 0.0035, max(thin / 4, size * 0.0012))
        sm = o.modifiers.new("smooth", 'SMOOTH'); sm.factor = 0.7; sm.iterations = 4
        t = bpy.data.textures.new(f"lumps_{o.name}", 'CLOUDS'); t.noise_scale = size * 0.06
        dp = o.modifiers.new("lumps", 'DISPLACE'); dp.texture = t; dp.strength = size * 0.008  # big hand-pressed lumps, the clay silhouette
        dp.mid_level = 0.5; dp.texture_coords = 'GLOBAL'
    studio_backdrop(lo, hi, (0.62, 0.56, 0.5)); flat_bg((0.95, 0.80, 0.62)); view("Punchy")
    camera(lo, hi, fstop=2.4); render("clay", samples=96)


def s_clay_lite():
    # the cheap game route from the research: soft low-poly + detail bump, no remesh, no bake
    meshes, lo, hi = fresh(); size = (hi - lo).length
    for o in meshes:
        m, col = per_object_material(o, "cl")
        thin = min(d for d in o.dimensions if d > 1e-4)
        bv = o.modifiers.new("soft", 'BEVEL'); bv.width = min(size * 0.006, thin * 0.3)
        bv.segments = 2; bv.limit_method = 'ANGLE'
        o.modifiers.new("wn", 'WEIGHTED_NORMAL').keep_sharp = False
        clay_material(m, col, 1.0 / size * 7)
        for p in o.data.polygons:
            p.use_smooth = True
    studio_backdrop(lo, hi, (0.62, 0.56, 0.5)); flat_bg((0.93, 0.84, 0.72)); view("Punchy")
    camera(lo, hi, fstop=2.4); render("clay_lite", samples=96)


def _inside(tree, p):
    # ray parity: an odd number of surface crossings means inside. Face normals cannot be
    # trusted for this (imported or mirrored parts often have some pointing inwards).
    d = Vector((1.0, 0.0123, 0.0071)).normalized(); o = p.copy(); hits = 0
    for _ in range(64):
        loc = tree.ray_cast(o, d)[0]
        if loc is None:
            break
        hits += 1; o = loc + d * 1e-5
    return hits % 2 == 1


def _image_array(img):
    """Linear RGBA array of an image (byte sRGB images come back as display values)."""
    a = np.empty(len(img.pixels), dtype=np.float32); img.pixels.foreach_get(a)
    a = a.reshape(img.size[1], img.size[0], img.channels)[..., :3]
    if img.colorspace_settings.name == 'sRGB' and not img.is_float:
        a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return a


def _sample(arr, tri, p):
    from mathutils.geometry import barycentric_transform
    (v0, v1, v2), (t0, t1, t2) = tri
    uv = barycentric_transform(p, v0, v1, v2, t0, t1, t2)
    h, w = arr.shape[:2]
    c = arr[int((uv.y % 1.0) * h) % h, int((uv.x % 1.0) * w) % w]
    return (*[float(x) for x in c], 1.0)


def s_voxel():
    # Remesh "Blocks" per part left the eyes and ribbon as noisy fragments. Here every part is
    # sampled on ONE shared grid; small parts win a cell over the body, so the eyes become clean
    # blocks. Only faces next to an empty cell are built, each block gets a slight colour
    # jitter (the classic voxel read), flat shading.
    from mathutils.bvhtree import BVHTree
    import bmesh, random
    meshes, lo, hi = fresh(); rnd = random.Random(7)
    b = (hi.z - lo.z) / 30
    parts = []
    for o in sorted(meshes, key=lambda o: o.dimensions.x * o.dimensions.y * o.dimensions.z):
        bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
        bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); bm.faces.ensure_lookup_table()
        closed = sum(e.is_manifold for e in bm.edges) > 0.97 * max(1, len(bm.edges))
        img, uvl, tris = _image_of(o), bm.loops.layers.uv.active, None
        if img is not None and uvl is not None:
            tris = [([l.vert.co.copy() for l in f.loops], [Vector((*l[uvl].uv, 0)) for l in f.loops])
                    for f in bm.faces]
            img = _image_array(img)
        parts.append((BVHTree.FromBMesh(bm), base_color(o), closed, img, tris)); bm.free()
    n = [int(math.ceil((hi[i] - lo[i]) / b)) for i in range(3)]
    cells = {}
    for i in range(n[0]):
        for j in range(n[1]):
            for k in range(n[2]):
                p = lo + Vector(((i + 0.5) * b, (j + 0.5) * b, (k + 0.5) * b))
                for tree, col, closed, img, tris in parts:
                    loc, nrm, fi, dist = tree.find_nearest(p)
                    if loc is None:
                        continue
                    if dist < b * 0.55 or (closed and _inside(tree, p)):
                        if tris is not None:
                            col = _sample(img, tris[fi], loc)
                        cells[(i, j, k)] = col; break
    nb6 = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    seen, keep = set(), {}
    for start in cells:
        if start in seen:
            continue
        comp, stack = [], [start]; seen.add(start)
        while stack:
            c = stack.pop(); comp.append(c)
            for a, e, f in nb6:
                nb = (c[0] + a, c[1] + e, c[2] + f)
                if nb in cells and nb not in seen:
                    seen.add(nb); stack.append(nb)
        if len(comp) >= 8:  # floating thread ends and specks go
            keep.update({c: cells[c] for c in comp})
    cells = keep
    quads = {(1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
             (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
             (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
             (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
             (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
             (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}
    vid, verts, faces, cols = {}, [], [], []
    for (i, j, k), col in cells.items():
        jit = 1 + rnd.uniform(-0.08, 0.08); c = [min(1, x * jit) for x in col[:3]] + [1]
        for dvec, corners in quads.items():
            if (i + dvec[0], j + dvec[1], k + dvec[2]) in cells:
                continue
            f = []
            for cx, cy, cz in corners:
                key = (i + cx, j + cy, k + cz)
                if key not in vid:
                    vid[key] = len(verts); verts.append(lo + Vector(key) * b)
                f.append(vid[key])
            faces.append(f); cols.extend([c] * 4)
    for o in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
    me = bpy.data.meshes.new("voxels"); me.from_pydata(verts, [], faces)
    ca = me.color_attributes.new("col", 'FLOAT_COLOR', 'CORNER')
    ca.data.foreach_set("color", np.array(cols, dtype=np.float32).ravel())
    vo = bpy.data.objects.new("voxels", me); bpy.context.scene.collection.objects.link(vo)
    m = bpy.data.materials.new("vx"); m.use_nodes = True
    nt, bs = principled(m, (1, 1, 1, 1), rough=0.8)
    attr = nt.nodes.new("ShaderNodeVertexColor"); attr.layer_name = "col"
    nt.links.new(attr.outputs[0], bs.inputs["Base Color"]); me.materials.append(m)
    ground_plane(lo, hi, (0.55, 0.75, 0.95)); flat_bg((0.62, 0.86, 0.84))
    world((0.95, 0.95, 0.95), 0.9); sun(3.0, angle=4); view("Punchy")
    camera(lo, hi); render("voxel", samples=64)
    print(f"voxel: {len(cells)} blocks of {b * 1000:.1f} mm")


def s_sketch():
    meshes, lo, hi = fresh()
    for o in meshes:
        m, col = per_object_material(o, "sk")
        principled(m, col, rough=1.0)
        for p in o.data.polygons:
            p.use_smooth = False
    world((0.93, 0.89, 0.8), 0.75); flat_bg((0.96, 0.93, 0.86)); sun(1.6); view("None", transform="Standard")
    freestyle(2.0, color=(0.08, 0.06, 0.08), sketchy=True)
    camera(lo, hi); render("sketch", engine=("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"), samples=32)


def s_diorama():
    meshes, lo, hi = fresh()
    for o in meshes:
        m, col = per_object_material(o, "dio")
        sat = tuple(min(1, c * 1.15) for c in col[:3]) + (1,)
        principled(m, sat, rough=0.38)  # painted plastic miniature
        mod = o.modifiers.new("soft", 'BEVEL'); mod.width = 0.015; mod.segments = 2
        mod.limit_method = 'ANGLE'
        for p in o.data.polygons:
            p.use_smooth = True
    size = (hi - lo).length; c = (lo + hi) / 2
    base_r = 0.62 * max(hi.x - lo.x, hi.y - lo.y); base_h = size * 0.06
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=base_r, depth=base_h,
                                        location=(c.x, c.y, lo.z - base_h / 2))
    base = bpy.context.object; bm = bpy.data.materials.new("base"); bm.use_nodes = True
    principled(bm, (0.16, 0.10, 0.07, 1), rough=0.35); base.data.materials.append(bm)
    bv = base.modifiers.new("edge", 'BEVEL'); bv.width = base_h * 0.25; bv.segments = 3
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=base_r * 0.96, depth=base_h * 0.12,
                                        location=(c.x, c.y, lo.z + base_h * 0.01))
    turf = bpy.context.object; tm = bpy.data.materials.new("turf"); tm.use_nodes = True
    nt, tb = principled(tm, (0.32, 0.5, 0.2, 1), rough=1.0)
    noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 600 / size
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
    nt.links.new(noi.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], tb.inputs["Normal"])
    turf.data.materials.append(tm)
    lo = lo - Vector((0, 0, base_h)); lo.x = min(lo.x, c.x - base_r); hi.x = max(hi.x, c.x + base_r)
    lo.y = min(lo.y, c.y - base_r); hi.y = max(hi.y, c.y + base_r)
    ground_plane(lo, hi, (0.2, 0.18, 0.17)); flat_bg((0.97, 0.88, 0.74))
    world((0.95, 0.9, 0.85), 0.8); sun(3.5, color=(1, 0.92, 0.8), angle=3); view("Punchy")
    # high angle + shallow focus = the "tilt-shift" miniature read; the f-stop scales with the
    # object, because the same f-stop that blurs a 6 m house turns a 0.4 m toy to mush
    camera(lo, hi, direction=(0.7, -1.0, 1.25), lens=85, fstop=0.35, focus=c.copy())
    render("diorama", samples=96)


def s_hologram():
    meshes, lo, hi = fresh(); size = (hi - lo).length
    m = bpy.data.materials.new("holo"); m.use_nodes = True; nt, out = nodes_of(m)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (0.15, 0.85, 1.0, 1)
    em.inputs[1].default_value = 6.0; nt.links.new(em.outputs[0], out.inputs[0])
    fill = bpy.data.materials.new("holo_fill"); fill.use_nodes = True; nt2, out2 = nodes_of(fill)
    tr = nt2.nodes.new("ShaderNodeBsdfTransparent"); e2 = nt2.nodes.new("ShaderNodeEmission")
    e2.inputs[0].default_value = (0.05, 0.45, 0.8, 1); e2.inputs[1].default_value = 1.2
    fr = nt2.nodes.new("ShaderNodeLayerWeight"); fr.inputs[0].default_value = 0.35
    mx = nt2.nodes.new("ShaderNodeMixShader")
    nt2.links.new(fr.outputs["Facing"], mx.inputs[0]); nt2.links.new(tr.outputs[0], mx.inputs[1])
    nt2.links.new(e2.outputs[0], mx.inputs[2]); nt2.links.new(mx.outputs[0], out2.inputs[0])
    import bmesh
    for o in meshes:
        o.data = o.data.copy()
        # merge coplanar triangles back into faces, so only real edges glow (no diagonals)
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(2), verts=bm.verts, edges=bm.edges)
        bm.to_mesh(o.data); bm.free()
        o.data.materials.clear(); o.data.materials.append(fill)
        w_obj = o.copy(); w_obj.data = o.data.copy(); bpy.context.scene.collection.objects.link(w_obj)
        w_obj.data.materials.clear(); w_obj.data.materials.append(m)
        w = w_obj.modifiers.new("wire", 'WIREFRAME'); w.thickness = size * 0.0018
        w.use_replace = True; w.use_even_offset = True
    world((0.0, 0.01, 0.03), 1.0); flat_bg((0.0, 0.01, 0.03), fixed=True); view("None")
    camera(lo, hi); render("hologram", samples=48)
    # glare needs the compositor, whose API moved in Blender 5; the wire glow reads without it


def s_onebit():
    # Obra Dinn: grey toon render, then an ordered (Bayer) dither to two inks at half resolution
    meshes, lo, hi = fresh()
    toon_scene(meshes, lo, hi, recolour=lambda o, c: (0.2 + 0.65 * luminance(np.array(c))[()],) * 3 + (1,),
               bg=(1, 1, 1), line=1.6, grey=(0.2, 0.65))
    flat_bg((1, 1, 1), fixed=True)
    ink, paper = np.array([0.13, 0.12, 0.11]), np.array([0.93, 0.9, 0.78])

    def post(a):
        L = luminance(a); h, w = L.shape; t = np.tile(bayer(8), (h // 8 + 1, w // 8 + 1))[:h, :w]
        on = (L > t)[..., None]; out = a.copy(); out[..., :3] = np.where(on, paper, ink)
        return upscale(out, 2)
    render("onebit", engine=EEVEE, samples=16, post=post, div=2)


def s_ps1():
    # PS1: vertices snapped to a coarse grid (the jitter), flat colour, low resolution,
    # 15-bit colour with a 4x4 dither, nearest-neighbour upscale
    global PIXEL_TEX
    meshes, lo, hi = fresh(); grid = (hi - lo).length * 0.006; PIXEL_TEX = True
    for o in meshes:
        m, col = per_object_material(o, "ps1"); principled(m, col, rough=1.0)
        mw = o.matrix_world; inv = mw.inverted()
        for v in o.data.vertices:
            wv = mw @ v.co; v.co = inv @ Vector([round(c / grid) * grid for c in wv])
        for p in o.data.polygons:
            p.use_smooth = False
    ground_plane(lo, hi, (0.25, 0.3, 0.38)); flat_bg((0.20, 0.24, 0.34)); world((0.6, 0.62, 0.7), 0.9); sun(3.5); view("None")
    camera(lo, hi)

    def post(a):
        h, w = a.shape[:2]; t = np.tile(bayer(4), (h // 4 + 1, w // 4 + 1))[:h, :w, None] - 0.5
        out = a.copy(); out[..., :3] = np.floor(np.clip(a[..., :3] + t / 31, 0, 1) * 31 + 0.5) / 31
        return upscale(out, 4)
    render("ps1", samples=24, post=post, div=4)


def s_mono_accent():
    # Lorelei-style palette: everything grey, only the most saturated material keeps its colour
    meshes, lo, hi = fresh()
    # saturation squared x size, or a tiny brass knob wins over the roof
    body = max(meshes, key=lambda o: o.dimensions.x * o.dimensions.y * o.dimensions.z).name
    sat = {o.name: (max(base_color(o)[:3]) - min(base_color(o)[:3])) ** 2 * sum(o.dimensions)
           for o in meshes if o.name != body or len(meshes) == 1}
    # a scene names its hero (STYLES_ACCENT=part name); a lone model takes the most saturated part.
    # Every part painted that same colour keeps it too (all the bear's fur, not one piece of it).
    want = os.environ.get("STYLES_ACCENT")
    win = next((o.name for o in meshes if want and want in o.name), None) or max(sat, key=sat.get)
    wc = np.array(base_color(bpy.data.objects[win])[:3])
    keep = {o.name for o in meshes if np.abs(np.array(base_color(o)[:3]) - wc).max() < 0.05}

    def recolour(o, c):
        if o.name in keep:
            return c
        g = 0.25 + 0.75 * luminance(np.array(c))[()]
        return (g, g, g, 1)
    toon_scene(meshes, lo, hi, recolour=recolour, bg=(0.92, 0.92, 0.9))
    render("mono_accent", engine=EEVEE, samples=32)


def s_halftone():
    # comic print: toon colours, thick ink, Ben-Day dots grow in the shadows
    meshes, lo, hi = fresh()
    toon_scene(meshes, lo, hi, bg=(0.99, 0.95, 0.75), line=3.2)
    cell = max(6, SIZE // 80)

    def post(a):
        h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]
        # 45-degree screen, like print
        u, v = (x + y) / 1.414, (x - y) / 1.414
        du, dv = (u % cell) - cell / 2, (v % cell) - cell / 2
        d = np.sqrt(du * du + dv * dv) / (cell / 2)
        L = luminance(a); r = np.clip((0.62 - L) * 1.5, 0, 0.8)
        dot = (d < r)[..., None]; out = a.copy()
        out[..., :3] = np.where(dot, a[..., :3] * 0.45, a[..., :3]); return out
    render("halftone", engine=EEVEE, samples=32, post=post)


def s_paper():
    # papercraft: matte fibre paper, crisp cut edges, each part slightly off-register, soft box light
    meshes, lo, hi = fresh(); size = (hi - lo).length
    import random; rnd = random.Random(3)
    for o in meshes:
        m, col = per_object_material(o, "paper")
        nt, b = principled(m, col, rough=0.95, sss=0.04)
        noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 900 / size
        noi.inputs["Detail"].default_value = 8
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.3
        nt.links.new(noi.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
        o.rotation_euler.z += math.radians(rnd.uniform(-1.2, 1.2))
        dec = o.modifiers.new("folds", 'DECIMATE')
        dec.ratio = min(1.0, 260 / max(1, len(o.data.polygons)))  # a few hundred folds per part
        for p in o.data.polygons:
            p.use_smooth = False
    studio_backdrop(lo, hi, (0.86, 0.82, 0.74)); flat_bg((0.80, 0.89, 0.95)); view("None", exposure=0.5)
    freestyle(1.3, color=(1.0, 0.93, 0.96))  # pale fold creases, the papercraft tell
    camera(lo, hi, fstop=3.0); render("paper", samples=96)


def s_felt():
    # felt / wool: rounded soft forms, sheen for the fuzzy rim, fine fibre bump, soft light
    meshes, lo, hi = fresh(); size = (hi - lo).length
    for o in meshes:
        m, col = per_object_material(o, "felt")
        nt, b = principled(m, col, rough=1.0)
        b.inputs["Sheen Weight"].default_value = 1.0; b.inputs["Sheen Roughness"].default_value = 0.55
        b.inputs["Sheen Tint"].default_value = (1, 1, 1, 1)
        noi = nt.nodes.new("ShaderNodeTexNoise"); noi.inputs["Scale"].default_value = 2500 / size
        noi.inputs["Detail"].default_value = 15; noi.inputs["Roughness"].default_value = 0.8
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.9
        nt.links.new(noi.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
        thin = min(d for d in o.dimensions if d > 1e-4)
        bv = o.modifiers.new("soft", 'BEVEL'); bv.width = min(size * 0.012, thin * 0.35)
        bv.segments = 4; bv.limit_method = 'ANGLE'
        for p in o.data.polygons:
            p.use_smooth = True
    studio_backdrop(lo, hi, (0.7, 0.62, 0.55)); flat_bg((0.76, 0.84, 0.72)); view("Base Contrast")
    camera(lo, hi, fstop=2.8); render("felt", samples=96)


def s_cardboard():
    # Lil Gator-like: kraft cardboard coloured in with marker + a wobbly marker outline.
    # Needs two tileable textures (made with Antigravity/Gemini) in $STYLES_TEX:
    # cardboard.jpg (plain kraft) and marker_fill.jpg (greyscale marker strokes on white).
    # default: the two Gemini textures that ship with the kit (../tex next to this script)
    tex = os.environ.get("STYLES_TEX") or os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "tex")
    card_p, mark_p = os.path.join(tex, "cardboard.jpg"), os.path.join(tex, "marker_fill.jpg")
    if not (os.path.exists(card_p) and os.path.exists(mark_p)):
        raise FileNotFoundError("set STYLES_TEX to a folder with cardboard.jpg + marker_fill.jpg")
    meshes, lo, hi = fresh(); size = (hi - lo).length
    card, mark = bpy.data.images.load(card_p), bpy.data.images.load(mark_p)
    for o in meshes:
        m, col = per_object_material(o, "card")
        nt, b = principled(m, col, rough=0.9)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0 / (size * 0.09),) * 3
        nt.links.new(tc.outputs["Object"], mp.inputs[0])
        # no UVs needed: box projection paints each face from its own side (glb props have none)
        ims = []
        for img in (card, mark):
            it = nt.nodes.new("ShaderNodeTexImage"); it.image = img
            it.projection = 'BOX'; it.projection_blend = 0.15
            nt.links.new(mp.outputs[0], it.inputs[0]); ims.append(it)
        tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
        tint.inputs[0].default_value = 1.0; tint.inputs[6].default_value = col
        # stretch the marker strokes: Gemini's greys are soft, the streaks must read at game distance
        bw = nt.nodes.new("ShaderNodeRGBToBW"); mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs[1].default_value, mr.inputs[2].default_value = 0.55, 0.95
        mr.inputs[3].default_value, mr.inputs[4].default_value = 0.5, 1.25
        nt.links.new(ims[1].outputs[0], bw.inputs[0]); nt.links.new(bw.outputs[0], mr.inputs[0])
        nt.links.new(mr.outputs[0], tint.inputs[7])
        over = nt.nodes.new("ShaderNodeMix"); over.data_type = 'RGBA'
        over.inputs[0].default_value = 0.85  # a little kraft shows through the marker
        nt.links.new(ims[0].outputs[0], over.inputs[6]); nt.links.new(tint.outputs[2], over.inputs[7])
        nt.links.new(over.outputs[2], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.15
        nt.links.new(ims[0].outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
        for p in o.data.polygons:
            p.use_smooth = False
    ground_plane(lo, hi, (0.93, 0.89, 0.8)); flat_bg((0.94, 0.89, 0.80)); world((0.95, 0.9, 0.82), 0.8)
    sun(3.2, rot=(math.radians(50), 0, math.radians(-55)), color=(1, 0.96, 0.9), angle=12)
    view("Punchy", exposure=0.35); freestyle(2.6, color=(0.07, 0.06, 0.06), sketchy=True)
    camera(lo, hi); render("cardboard", samples=64)


def s_asis():
    # the model with its own materials (textures included), as a reference next to the styles
    meshes, lo, hi = fresh()
    ground_plane(lo, hi, (0.78, 0.74, 0.68)); flat_bg((0.88, 0.86, 0.83)); world((0.85, 0.82, 0.78), 0.8)
    sun(3.0, rot=(math.radians(50), 0, math.radians(-55)), angle=10); view("None")
    camera(lo, hi); render("asis", samples=64)


def _bake_transforms(meshes):
    # glTF nodes can carry parent scales (cm rigs); particle hair lengths are in object
    # space, so put every part into plain world coordinates first
    from mathutils import Matrix
    for o in meshes:
        mw = o.matrix_world.copy(); o.parent = None
        o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix()
        if mw.determinant() < 0:
            o.data.flip_normals()


def _fur_parts(meshes):
    # the "fabric" is the biggest part plus every part painted the same colour as it
    body = max(meshes, key=lambda o: o.dimensions.x * o.dimensions.y * o.dimensions.z)
    bc = np.array(base_color(body)[:3])
    return [o for o in meshes if np.abs(np.array(base_color(o)[:3]) - bc).max() < 0.05]


def s_plush():
    # cotton / plush toy: real hair strands (Cycles curves) on the fabric, soft and slightly
    # messy, so the silhouette itself turns fuzzy; the other parts stay as they are
    meshes, lo, hi = fresh(); size = (hi - lo).length
    _bake_transforms(meshes); fur = _fur_parts(meshes)
    for o in meshes:
        m, col = per_object_material(o, "pl")
        nt, b = principled(m, col, rough=0.9 if o in fur else 0.4)
        if o not in fur:
            continue
        b.inputs["Sheen Weight"].default_value = 0.4; b.inputs["Sheen Tint"].default_value = col
        md = o.modifiers.new("fuzz", 'PARTICLE_SYSTEM'); ps = md.particle_system.settings
        ps.type = 'HAIR'; ps.count = 6000; ps.hair_length = size * 0.016
        # no "advanced hair": there the emit velocity (metres) sets the length, not hair_length
        ps.child_type = 'INTERPOLATED'; ps.rendered_child_count = 30; ps.child_percent = 4
        ps.roughness_1 = 0.004; ps.roughness_1_size = 0.05; ps.roughness_endpoint = 0.003
        ps.clump_factor = 0.15; ps.child_length = 1.0; ps.child_length_threshold = 0.3
        ps.root_radius = 1.0; ps.tip_radius = 0.2; ps.radius_scale = size * 0.0007
        ps.material_slot = m.name; ps.display_step = 3; ps.render_step = 4
    ground_plane(lo, hi, (0.7, 0.62, 0.55)); flat_bg((0.95, 0.80, 0.85))
    world((0.9, 0.9, 0.9), 0.8); sun(3.0, rot=(math.radians(50), 0, math.radians(-55)), angle=15)
    view("Punchy"); camera(lo, hi); render("plush", samples=96)


def _knit_height(px=256, stitches=4):
    # V-stitch height map: each stitch is two tilted oval legs meeting in a V. Tiles both ways.
    y, x = np.mgrid[0:px, 0:px] / (px / stitches)
    u, v = x % 1.0, y % 1.0
    h = np.zeros_like(u)
    for cx, lean in ((0.28, -0.4), (0.72, 0.4)):
        d = np.array([lean, 1.0]) / math.hypot(lean, 1.0); e = np.array([d[1], -d[0]])
        for dv in (-1, 0, 1):
            px_, py_ = u - cx, v + dv - 0.55
            a = (px_ * d[0] + py_ * d[1]) / 0.6; bb = (px_ * e[0] + py_ * e[1]) / 0.2
            h = np.maximum(h, np.sqrt(np.clip(1 - a * a - bb * bb, 0, 1)))
    fibre = 0.88 + 0.12 * np.sin((u * 0.4 + v) * 60)  # spun-yarn twist lines
    h = (h * fibre)[::-1]  # image rows run bottom-up in Blender
    out = np.ones((px, px, 4), dtype=np.float32); out[..., :3] = h[..., None]
    return out


def s_knit():
    # knitted toy: V-stitch relief box-projected on the fabric, dark yarn gaps, soft wool sheen
    meshes, lo, hi = fresh(); size = (hi - lo).length
    path = os.path.join(OUT, "_knit_height.png"); write_png(path, _knit_height())
    img = bpy.data.images.load(path); img.colorspace_settings.name = 'Non-Color'
    _bake_transforms(meshes); fur = _fur_parts(meshes)
    for o in meshes:
        m, col = per_object_material(o, "kn")
        nt, b = principled(m, col, rough=0.95 if o in fur else 0.4)
        if o not in fur:
            continue
        b.inputs["Sheen Weight"].default_value = 0.5; b.inputs["Sheen Tint"].default_value = col
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / (size * 0.05),) * 3  # 4 stitches per tile
        nt.links.new(geo.outputs["Position"], mp.inputs[0])
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
        tex.projection = 'BOX'; tex.projection_blend = 0.35
        nt.links.new(mp.outputs[0], tex.inputs[0])
        shade = nt.nodes.new("ShaderNodeMapRange")
        shade.inputs[3].default_value = 0.3; shade.inputs[4].default_value = 1.0
        nt.links.new(tex.outputs[0], shade.inputs[0])
        mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
        mul.inputs[0].default_value = 1.0; mul.inputs[6].default_value = col
        nt.links.new(shade.outputs[0], mul.inputs[7]); nt.links.new(mul.outputs[2], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 1.0
        bump.inputs["Distance"].default_value = size * 0.004
        nt.links.new(tex.outputs[0], bump.inputs["Height"]); nt.links.new(bump.outputs[0], b.inputs["Normal"])
    ground_plane(lo, hi, (0.7, 0.62, 0.55)); flat_bg((0.85, 0.9, 0.95))
    world((0.9, 0.9, 0.9), 0.8); sun(3.0, rot=(math.radians(50), 0, math.radians(-55)), angle=10)
    view("Punchy"); camera(lo, hi); render("knit", samples=96)


FUNCS = {n: globals()[f"s_{n}"] for n in ALL}
for name in STYLES:
    try:
        FUNCS[name]()
    except Exception as e:  # one broken style must not cost the others
        import traceback; traceback.print_exc(); print(f"STYLE {name}: FAILED {e}")
