---
name: game-style-ps1
description: Make or render game assets in the PS1 (PSX retro 3D) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for ps1, psx, playstation 1, retro 3D, low res 3D, vertex jitter, PSX horror look.
---

# PS1 (PSX retro 3D)

Fifth-generation console 3D: low resolution, wobbly snapped vertices, nearest-neighbour textures and a coarse colour dither (Silent Hill, Crash Bandicoot, PSX-horror indies).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out ps1 640
```
Gallery image: `docs/gallery/bear/ps1.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- Chunky low-resolution pixels, upscaled without smoothing.
- Vertices snapped to a coarse grid (the jitter).
- Texels sharp and square (no filtering); a 15-bit colour dither.

## Modelling for this style

- Low poly (hundreds of triangles per prop), low-res textures (64-256 px) with baked lighting painted in.
- Avoid thin parts: vertex snapping collapses them.

## The recipe (`s_ps1()` in styles.py)

- Every vertex snapped to a grid of `size * 0.006` in world space; flat shading; Principled roughness 1.
- Textures sampled with Closest (nearest-neighbour) interpolation.
- Render at a quarter of the size, 15-bit colour with a 4x4 Bayer dither, nearest-neighbour upscale x4.

## Light and background

Sun (3.5) + camera fill; dark or shared backdrop.

## In a game engine

- Vertex snapping in the vertex shader (round clip-space xy to a low virtual resolution); affine texture mapping (no perspective correction) for the warping textures; point filtering; render to a low-res target and upscale.

## Pitfalls we hit

- Snap grid too fine = no visible jitter; too coarse = parts collapse. `size*0.006` held up on a toy and a room-size scene.
- Dither before the upscale, never after.
