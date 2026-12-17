# Tilesets, environments, and biomes | production runbook

## 1. World planning, not random tiles

Start from a readable blockout: path graph, elevation bands, water edges, traversable vs blocking tiles, environment framing, visibility through tall props and focal narrative object. A biome is a visual *system*, not one PNG. Create biome palette/material families and module inventory.

### Example: original Arhalies dark mystical forest

- Ground: moss, fern-dark soil, broken stone path, damp mud, shallow streams, crystallized soil.
- Transition tiles: dirt↔moss, water↔shore, path↔roots, elevated ledge↔ground.
- Props: twisted trees, petrified stumps, root arch, teal/violet mana crystals, toppled tecnoarcane pillars, mushrooms, reeds.
- Layering: base ground; shadow/midground; walk-behind canopies; roof/foreground; emissive masks; occlusion; wind/fog FX.
- Storytelling: crystal corrosion, ancient glyph-like *original* motifs, abandoned outpost, traces of recent travel; avoid signage/iconography traceable to Eastward.

## 2. Tile families

For 16×16 or 32×32 design: ground core repeats (2–6 variations), border and corner variants, T-junctions and isolated variants, cliffs, detail decals, large props (can exceed tile sizes), animated inserts. A tile is drawn to work adjacent to other tiles, not to win a screenshot alone.

**Seamless repeat**: don't require left/right columns to be identical in all cases. Adjacent boundary contrast must be comparable to interior contrast and visual flow must match; inspect a tiled 3×3 preview including four rotations/variants when intended. A mathematically matching edge may still reveal repetition due to a center rock repeated nine times.

**Autotiling**: four-direction bitmask N/E/S/W yields 16 topology combinations. Eight-way mask with diagonal constraints can yield 47 blob variants, depending on convention. The tile artwork and bit ordering must be documented and validated for the chosen Godot terrain system. Malloy **does not** generate Godot TerrainSets automatically.

**Height, walk-behind and collision**: distinct authoring layers and exported masks/metadata. Organic upper-canopy spans render above character via Y-sorting, trunk collision stays limited to base footprint; do not collide against whole sprite alpha.

## 3. Drawing technique

- Begin with blocked material regions and shared palette ramps; draw edges and context surfaces first, then localized texture clusters and variations.
- Tree crowns: large masses, 2–4 subclusters, selective highlights; avoid indistinguishable noise. Trunks need volume and root attachment. Keep bottom of trunk footpoint consistent for scene sorting.
- Stone: structural crack joins along stress, darker planes below ledges; suppress random dots where silhouette/volume is needed.
- Water: shore separation, readable depth bands and light patterns; animated highlight cels in a separate layer, preserve continuity across frames and tile boundaries.
- Moss/vines: grow along cracks and moisture/shadow logic, not evenly scattered confetti.
- Neon/mana crystals: semantic glow mask, not full-scene cyan wash; color accents reserved to interactables and lore importance.

## 4. Malloy production

`create_tileset_project` builds tilemap structure and starter swatches, not a completed forest. Use `create_tilemap_layer`, `add_tile`, `paint_tile_pixels`, `fill_tile`, `set_tile`, `set_tiles`, `fill_tilemap`, `get_tilemap`; for large standalone props use normal RGBA sprite layers and exports. Use `assess_sprite(check_tiling=True)` on ground tile candidates, and actual 3×3/5×5 scene previews. `get_tilemap` verifies grid and tile indices only, not visual ecology.

## 5. Variation, transition and level review

Create a test atlas with: 3×3 repetition of each core, all border/corner combinations, long diagonal coastline, winding S path, Y-junction, root overhang, character at every corner, dusk/dark light variant. A visual critic should compare intentionality and readability of each test. Export transparent object sprites separately from ground tiles.

## 6. Delivery

Native `.aseprite` sources per family; tilesheet PNG/JSON with exact tile sizes; variation/tile id map; palette spec; collision & occlusion source masks; sample scene preview at 1x; integration checklist for `TileSetAtlasSource`, terrain peering, `TileMapLayer`, collisions, navigation and lighting in Godot (separate from MCP). `DONE` only when seams/variants are tested.
