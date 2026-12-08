"""Tile same-sized PNGs into one contact sheet, left to right, top to bottom.

usage: blender -b --factory-startup -noaudio --python contact_sheet.py -- out.png COLS a.png b.png ...
"""
import bpy, os, sys
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:]
out, cols, files = os.path.abspath(a[0]), int(a[1]), [os.path.abspath(f) for f in a[2:]]
ims = []
for f in files:
    im = bpy.data.images.load(f); w, h = im.size
    px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); ims.append(px.reshape(h, w, 4))
h, w = ims[0].shape[:2]
if any(i.shape[:2] != (h, w) for i in ims):
    sys.exit("contact_sheet: every image must have the same size")
rows = (len(ims) + cols - 1) // cols
g = np.ones((rows * h, cols * w, 4), np.float32)
for i, im in enumerate(ims):
    r, c = divmod(i, cols)
    g[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = im  # Blender rows run bottom-up
o = bpy.data.images.new("sheet", cols * w, rows * h); o.pixels.foreach_set(g.ravel())
o.filepath_raw = out; o.file_format = 'PNG'; o.save()
print("wrote", out)
