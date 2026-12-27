# Terra Settlements 0.7.0 — vernacular architecture

The new generation path selects complete immutable building layouts before sizing and grading a lot. Existing saved 0.4.0 and older structure pieces retain their previous geometry. New blueprint placements use the actual occupied ground mask, original Minecraft block states and a centered doorway; a chosen identity is serialized as `BlueprintId`. Shops without a bed are workplaces rather than fake residential buildings. The settlement's existing road and terrain placement remains in force.

## Original designs

Original full voxel archetypes are independently authored for Terra Settlements, including an asymmetric alpine chalet, fishing house with a working wing, an irregular medieval merchant house, a three-wing inn, the stone chapel with offset bell tower, a bakery with real ovens, a guildhall with council chamber, and a paired-gable courtyard townhouse. Full reflected floor plans add actual layout variation. They are original layouts, not reconstructed unlicensed buildings.

## MIT-licensed selected architectural references

Some intentionally selected templates are adapted from **Chek's Mint Structures (Villages), © 2026 Chekmate90**, MIT license. Original download and license: https://www.curseforge.com/minecraft/data-packs/cheks-mint-structures/files/9036494 and https://www.curseforge.com/minecraft/data-packs/cheks-mint-structures/license. Modrinth release: https://modrinth.com/datapack/cheks-mint-structures/version/26.3. We retain the full MIT notice in `assets/terra_settlements/blueprints/LICENSE-Chekmate90-MIT.txt` and per-blueprint source metadata. Adjustments: normalized entrance/rotation, removal of structure marker/entity NBT and unsuitable landscape cells, full floor-mask conversion, two raised desert arch centers, regional timber substitutions where needed, integration with our original roads/grade/loot. No unlicensed reference build is incorporated.

These are a curated subset, not the entire source pack. Roles that have not yet got a suitable authored or licensed blueprint fall back to the existing regional construction recipe. There are no extra external resource-pack dependencies.


## Organic settlement generation in 0.6

Settlement plans now begin with a small irregular central green or market and terrain-following, seed-asymmetric approaches. Villages use a small fork/town green and rural houses with agricultural yards; market towns add active trading streets; cities grow additional lanes and connected neighborhoods around the civic core. Productive new branches are accepted atomically only if they accommodate at least two viable occupied lots. The plot density declines toward the outskirts, measured from actual footprint cells and sampled usable dry land. Streets and field corridors remain traversably connected, and unused remote spur tips are removed where safe.

Eight additional original voxel plans distinguish low crofts, farmhouse/orchard courts, barn-loading yards and compact hamlet cottages from narrow jettied urban rowhouses, masonry stepped-gable townhouses, arcaded trading houses and stone forges. Context-tagged assets are selected for the appropriate settlement kind; all previous blueprint IDs are preserved unchanged for existing starts.

Minecraft 26.3 / Fabric Loader 0.20.1+ / Java25 / Fabric API 0.166.2+26.3. Only newly generated settlement starts use the new planner. Existing terrain or already generated structures are not rewritten.


## Original regional architecture in 0.7

Twenty-seven new original full-voxel plans, designed by architecture from
region and role rather than using a texture overlay on a common house shell.

- Alpine/forest: gallery chalet, broad farmhouse, mountain inn, small
  shepherd's house, stilted granary, sawyard, winter homestead, woodland
  cottage. Broad timber galleries and supported eaves; stone bases.
- Highland/Atlantic/coastal: Hebridean long croft, shieling, harled Orkney
  crofthouse, two Icelandic turf layouts, timber boathouse, fishing/net
  cottage, elevated loading warehouse, red rorbu. Region-specific shape,
  roof and building-material families.
- Urban: Alsatian jettied house, merchant hall, narrow Flemish stepped
  brick house, market/guildhall with lower arcade, apothecary courtyard,
  bread shop and oven wing, weaver workshop, worker home, compact shop
  with dormer, paired connected street houses. Room hierarchy and
  function-specific windows, interior stairs and workable service courts.

Reference principles came from publicly documented historic vernacular
architecture and building tutorials, including WesterosCraft building
fundamentals, Orkney housing guidance, Highland housing design guidance,
Hitra municipality's maritime building guidance, historic Swiss timber
building surveys and Historic England merchant house documentation.
All geometry is freshly authored, not copied from unlicensed builds; no
proprietary schematics or textures are packaged. Previous MIT notice
continues to cover its unchanged old catalogue subset.

Runtime selection prefers local region/settlement context and penalizes
reusing the same underlying archetype, including its reflection. Complete
architectures are placed on a verified ground footprint with a narrow
graded setback. New models are only eligible in their explicit region
families. The old selection/organic road plan is a last-resort fallback
when a feasible previous site cannot accommodate new plans, without
weakening road, grade, support, capacity or density checks. Previously
serialized blueprint IDs remain present and unchanged.

Reproduction: authored Python scripts and their helper modules are stored
under `tools/architecture_v07/{alpine,coastal,urban}/`. Run each local
`design_*_v07.py` and copy its generated v07 JSONs into the resources
folder; the exact published asset hashes and role metadata are recorded
in `tools/architecture_v07/MANIFEST.json`. Build with official supported
Minecraft 26.3/Fabric inputs via `tools/build.sh`, setting `TERRA_DEPS`.
