"""Tileable OpenGL normal map (glTF/Blender/Godot/Unity-URP convention: green = up) from a
tileable albedo/height image. Edges wrap, so the normal map tiles exactly like its source.
Usage: blender -b --factory-startup -noaudio --python height_to_normal.py -- in.png out_normal.png [strength]"""
import bpy, numpy as np, sys
args = sys.argv[sys.argv.index("--") + 1:]
src, out = args[0], args[1]; strength = float(args[2]) if len(args) > 2 else 4.0
img = bpy.data.images.load(src); w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)   # row 0 = bottom (Blender)
height = px[..., :3] @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
# Sobel with wrap-around (np.roll) so the left/right and top/bottom edges stay seamless
def sobel(a, axis):
    d = np.roll(a, -1, axis) - np.roll(a, 1, axis)
    other = 1 - axis
    return (np.roll(d, 1, other) + 2 * d + np.roll(d, -1, other)) / 8
dx, dy = sobel(height, 1), sobel(height, 0)
n = np.dstack([-dx * strength * w / 256, -dy * strength * h / 256, np.ones_like(height)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
rgb = n * 0.5 + 0.5
outpx = np.dstack([rgb, np.ones_like(height)]).astype(np.float32)
o = bpy.data.images.new("n", w, h, float_buffer=False); o.colorspace_settings.name = 'Non-Color'
o.pixels = outpx.ravel(); o.filepath_raw = out; o.file_format = 'PNG'; o.save()
print(f"normal map {w}x{h} strength={strength} -> {out}")
