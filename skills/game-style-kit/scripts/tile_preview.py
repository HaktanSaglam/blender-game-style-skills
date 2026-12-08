"""Tile each texture 2x2 (at quarter size) side by side, to judge seams by eye.

usage: blender -b --factory-startup -noaudio --python tile_preview.py -- out.png a.jpg [b.jpg ...]
"""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index("--")+1:]; out, ins = a[0], a[1:]
rows = []
for p in ins:
    im = bpy.data.images.load(p); w, h = im.size
    x = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::4, ::4]  # quarter size
    rows.append(np.tile(x, (2, 2, 1)))
r = np.concatenate(rows, axis=1); H, W = r.shape[:2]
o = bpy.data.images.new("t", W, H); o.pixels = r.ravel(); o.filepath_raw = out; o.file_format = 'PNG'; o.save()
