---
name: game-style-kit
description: Shared toolkit for the game-style-* skills - render any .glb in a game art style with headless Blender (toon, halftone, 1-bit, clay, plush, knit, paper, cardboard, low poly, voxel, PS1, mono accent, hologram, sketch), make comparison sheets, make Gemini/AI textures tile. Use when asked to "render this model in style X", "show it in every style", "make a style sheet", "which style fits my game", or when any game-style-* skill sends you here.
---

# Game style kit

One script renders one model in any of the styles, each from a fresh import so styles never
leak into each other. Every style skill (`game-style-toon`, `game-style-voxel`, ...) says what
makes its look work and how to build assets for it; this kit is the code they share.

Tested with Blender 5.2 (headless, macOS, Apple GPU). Blender 4.2+ should work: engine and
look names are looked up, not hard-coded.

## Run it

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender      # or: blender
K=<this skill folder>/scripts
$B -b --factory-startup -noaudio --python $K/styles.py -- model.glb out_dir toon,voxel 640
$B -b --factory-startup -noaudio --python $K/styles.py -- model.glb out_dir all 520
```

- Args: input `.glb`, output folder, comma list of styles (or `all`), image size in px.
- One PNG per style, labelled in the top-left corner; the log prints
  `STYLE <name>: <tris> tris -> <png>` or `STYLE <name>: FAILED <why>`. One broken style never
  stops the others.
- Sheet: `$B -b --factory-startup -noaudio --python $K/contact_sheet.py -- sheet.png 5 a.png b.png ...`
  (absolute or relative paths, all images the same size).

Environment:

| Variable | Effect |
|---|---|
| `STYLES_BG=ffc83d` | One flat backdrop colour for every style. Use it for comparison sheets: when the backdrop and model colours stay the same, the only thing that changes is the style. Without it each style uses its own colour. |
| `STYLES_VIVID=0` | Back to AgX tone mapping. The default (Standard) keeps saturated colours; AgX pulls them toward pastel. |
| `STYLES_ACCENT=<part>` | The part `mono_accent` keeps in colour (substring of the object name). Default: the most saturated part that is not the biggest one. |
| `STYLES_TEX=<dir>` | `cardboard.jpg` + `marker_fill.jpg` for the cardboard style. Default: this kit's `tex/`. |

## Workflow

1. **Prepare the model.** One `.glb`, metres, standing on z = 0, facing the camera (the camera
   looks from +X/-Y, 3/4 above). Flat material colours or image textures on Base Color; each
   part may be its own object. `examples/bear/prepare_bear.py` shows the full prep for a
   downloaded rigged model: freeze the pose, strip node clutter, recolour, scale, mirror.
2. **Render a test** at 360 px in the styles you are weighing, read the images, compare.
3. **Pick the style** with the user, then follow that style's skill for building new assets.
4. **Final render** at 520-1024 px. `plush` is the slow one (real hair, ~1 min at 520 px).

## What the script does for every style

- Frames the model automatically from its bounds; a soft area fill light sits just behind the
  camera so no style turns dark (toon-family styles skip it: their bands are emission).
- Renders on a transparent film and lays the flat backdrop in afterwards; a Cycles
  shadow-catcher floor keeps the contact shadow.
- Keeps painted textures: textured parts use their image (Gemini art stays visible) in the
  toon family, sketch, paper, low poly, clay, PS1 (nearest-neighbour texels), voxel (per-block
  samples) and mono accent / 1-bit (as greys). Parts without a texture use their flat colour.
- Welds glTF's split vertices and gives every object its own material copy (glTF instances
  share meshes; recolouring one would repaint the others).

## Pitfalls we hit (so you do not)

- **Cycles silently became EEVEE.** In an empty factory scene `CYCLES` is not in the engine
  enum list until assigned, so "is it in the list?" checks fall back to EEVEE. Assign the
  engine and catch `TypeError` instead (`engine_id()`).
- **Pastel instead of vivid.** AgX desaturates bright colours by design. Use Standard for
  stylized looks with saturated palettes.
- **Shadow catcher does nothing.** It is Cycles-only and needs `film_transparent` and an RGBA
  PNG (`image_settings.color_mode = 'RGBA'`).
- **Small objects blurred to mush.** Depth-of-field f-stops tuned on an 8 m scene wreck a
  0.4 m toy; `camera()` scales the f-stop with the model size.
- **Mirrored meshes look inside out.** A negative scale flips the faces; flip the normals back.
- **Remesh throws UVs away.** Never voxel-remesh a textured part (clay skips them).
- Relative output paths can fail inside Blender: pass absolute paths.

## Adding a style

Write `s_<name>()` in `styles.py`: `meshes, lo, hi = fresh()`, build materials with
`per_object_material()` + `principled()` / `toon_material()` (they pick up textures), call
`flat_bg(colour)`, set the light, `camera(lo, hi)`, `render("<name>", ...)`. Add the name to
`ALL`, then write a `game-style-<name>` skill next to the others.

## Textures from an image AI

`make_seamless.py raw.jpg out.jpg` makes an AI texture tile (they never tile on their own),
`tile_preview.py preview.png out.jpg` shows a 2x2 repeat to check by eye,
`height_to_normal.py tex.jpg normal.png 4` derives a normal map. The toy-corner example
(`examples/toy_corner/`) shows a scene textured with Gemini images: metre UVs for tiling
wood, whole-face UVs for decals (panel, rug, letter blocks).
