"""Make a generated texture tile without visible seams (image models rarely match opposite edges).

usage: blender -b --factory-startup -noaudio --python make_seamless.py -- in.jpg out.png [blend=0.35]

Cross-fades the image with a copy rolled by half its size. The rolled copy's borders come from
the middle of the original, so its opposite edges already meet; near the borders the result is
all rolled copy, in the centre all original, with a smooth ramp of width `blend` between.
Works best on even, noisy textures (paper, cardboard, strokes, stone); strong single features
can ghost in the ramp. Check afterwards with tex_seam.py.
"""
import bpy, sys
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
src, out = a[0], a[1]
blend = float(a[2]) if len(a) > 2 else 0.35

im = bpy.data.images.load(src)
w, h = im.size
img = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
rolled = np.roll(np.roll(img, h // 2, axis=0), w // 2, axis=1)

# distance to the nearest border, 0 at the edge .. 0.5 in the centre
yy = np.minimum(np.arange(h), h - 1 - np.arange(h)) / h
xx = np.minimum(np.arange(w), w - 1 - np.arange(w)) / w
d = np.minimum(yy[:, None], xx[None, :])
t = np.clip(d / blend, 0, 1)
t = t * t * (3 - 2 * t)  # smoothstep: no visible ramp edge
res = rolled * (1 - t[..., None]) + img * t[..., None]
res[..., 3] = 1.0

o = bpy.data.images.new("seamless", w, h, alpha=False)
o.pixels = res.ravel()
o.filepath_raw = out
o.file_format = 'PNG' if out.lower().endswith(".png") else 'JPEG'
o.save()
print(f"SEAMLESS {src} -> {out} ({w}x{h}, blend {blend})")
