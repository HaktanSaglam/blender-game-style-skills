# Game Style Skills

**Agent skills for game art styles.** Each skill teaches an AI coding agent (Claude Code,
Codex, any agent that reads `SKILL.md`) one look: what sells it, how to model for it, a
tested headless-Blender render recipe, how to rebuild it in a game engine and the pitfalls
we hit. One shared kit renders any `.glb` in all of them.

![The same teddy bear in 15 looks](docs/gallery/bear_styles.png)

*Same model, same colours, same backdrop: only the style changes. Top to bottom, left to
right: as-is, toon, sketch, halftone, 1-bit / clay, plush, knit, papercraft, cardboard /
low poly, voxel, PS1, mono accent, hologram.*

## The styles

| Skill | Look | Reference games |
|---|---|---|
| `game-style-toon` | Hard light bands + ink outline | Wind Waker, cel-shaded games |
| `game-style-halftone` | Comic print: ink + Ben-Day dots in shadows | Spider-Verse, comic covers |
| `game-style-onebit` | Two inks, ordered dither | Return of the Obra Dinn |
| `game-style-sketch` | Loose, overshooting pencil lines over flat colour | storyboards, concept sketches |
| `game-style-mono-accent` | Greys + one hero colour | Lorelei and the Laser Eyes |
| `game-style-clay` | Lumpy plasticine, thumb dents, fingerprints | The Neverhood, Harold Halibut |
| `game-style-plush` | Real fibres, fuzzy silhouette | stuffed-toy mascots |
| `game-style-knit` | V-stitch wool | Kirby's Epic Yarn, Yoshi's Woolly World |
| `game-style-paper` | Folded paper facets, pale creases | Tearaway, Paper Mario |
| `game-style-cardboard` | Kraft card + marker fill + wobbly outline | Lil Gator Game |
| `game-style-lowpoly` | Flat-shaded facets | polygon-art indies |
| `game-style-voxel` | One block grid, one colour per block | Minecraft, Crossy Road |
| `game-style-ps1` | Vertex jitter, nearest texels, low-res dither | Silent Hill, PSX horror |
| `game-style-hologram` | Glowing wireframe, fresnel fill | sci-fi UIs, Tron |

Plus `game-style-kit`: the shared `styles.py` (every recipe), contact sheets, and tools to
make AI-generated textures tile.

## Painted textures survive the styles

![Toy corner in 12 styles](docs/gallery/toy_corner_styles.png)

A small scene textured with images drawn by Google Gemini (painted chest wood, a folk-art
panel, a woven rug, letter blocks; see `examples/toy_corner/`). The styles keep the painted
art: the toon family draws it in bands, voxel samples it per block, PS1 reads it with
nearest-neighbour texels, mono accent turns it grey and keeps the bear pink.

## Install

```bash
git clone https://github.com/HaktanSaglam/game-style-skills
# Claude Code (all projects):
cp -r game-style-skills/skills/* ~/.claude/skills/
# Codex / other agents: copy skills/* into the folder your agent loads skills from
```

Needs [Blender](https://www.blender.org/) 4.2+ (tested on 5.2) on the command line.
Then ask your agent: *"render model.glb in the toon and voxel styles"* or *"make this prop
for a PS1-style game"*.

## Run without an agent

```bash
K=skills/game-style-kit/scripts
blender -b --factory-startup -noaudio --python $K/styles.py -- examples/bear/bear.glb out all 520
STYLES_BG=ffc83d blender -b --factory-startup -noaudio --python $K/styles.py -- examples/bear/bear.glb out toon,clay,voxel 520
```

`STYLES_BG` gives every style the same flat backdrop (best for comparisons). The full option
list is in `skills/game-style-kit/SKILL.md`.

## Examples

- `examples/bear/`: the hero model and `prepare_bear.py`, which turns a downloaded rigged
  Sketchfab model into a clean test model (freeze pose, strip textures, recolour, mirror,
  scale).
- `examples/toy_corner/`: a scene built in code (`build_toy_corner.py`) with Gemini textures:
  metre UVs for tiling wood, whole-face UVs for decals.

## Credits

Teddy bear: "Teddy bears" by [hectopod](https://sketchfab.com/hectopod), CC-BY 4.0, modified.
Details and licences per folder in `CREDITS.md`. Code: MIT.
