---
name: game-style-voxel
description: Make or render game assets in the Voxel (blocks) style with Blender - what sells the look, how to model for it, the tested render recipe, engine notes and pitfalls. Use when the user asks for voxel, blocky, Minecraft look, cubes, MagicaVoxel, Crossy Road look, block art.
---

# Voxel (blocks)

The model rebuilt from equal cubes on one grid, each block one colour (Minecraft, Crossy Road, Teardown, MagicaVoxel art).

## Render it

```bash
K=<this skill folder>/../game-style-kit/scripts   # the kit is installed next to this skill
blender -b --factory-startup -noaudio --python $K/styles.py -- model.glb out voxel 640
```
Gallery image: `docs/gallery/bear/voxel.png` in the repo.

Uses the shared `game-style-kit` skill (install both). For a comparison sheet add
`STYLES_BG=ffc83d` so only the style changes between images.

## What sells the look

- One block size everywhere, all blocks on one grid.
- Each block one slightly varied colour (no smooth gradients).
- Small features (eyes, nose) are single clean blocks, not fragments.

## Modelling for this style

- Design for the grid: about 30 blocks across the model's height reads well; important features need at least one block.
- In production, author in a voxel editor (MagicaVoxel, Goxel) or voxelize once and clean by hand.

## The recipe (`s_voxel()` in styles.py)

- One shared grid of cells (`height/30`); for each cell centre, parts are tested smallest first (eyes win over the body): inside by ray parity (odd number of surface crossings) for closed parts, or within half a block of the surface for open ones.
- Block colour: the part's colour, or the texture sampled at the nearest surface point (barycentric UV), +-8 % jitter per block.
- Floating islands under 8 blocks are dropped; only faces next to an empty cell are built (one mesh with a corner colour attribute).

## Light and background

Sun (3.0, angle 4) + camera fill; Cycles with flat-shaded blocks.

## In a game engine

- Greedy meshing for real-time chunks; per-vertex colour or a palette texture; ambient occlusion per vertex is the classic voxel look.
- Export the voxel mesh as .glb directly (the colour attribute travels in glTF).

## Pitfalls we hit

- Remesh "Blocks" per part made noisy fragments of the eyes and ribbon. Use one shared grid.
- Face normals cannot decide inside/outside on imported or mirrored meshes (some point inward): we got one giant cube. Use ray parity.
