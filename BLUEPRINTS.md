# Terra Settlements 0.8.0 — regional homes

The new generation path selects complete immutable building layouts before sizing and grading a lot. Existing saved 0.4.0 and older structure pieces retain their previous geometry. New blueprint placements use the actual occupied ground mask, original Minecraft block states and a centered doorway; a chosen identity is serialized as `BlueprintId`. Shops without a bed are workplaces rather than fake residential buildings. The settlement's existing road and terrain placement remains in force.

## Regional homes in 0.8

The 16 new assets use the existing regional catalogue contract. The prefix `v07_08_` keeps the 0.7 selector, foundation grading and mirrored floor plans active. The old 79 resources retain their geometry, identifiers and order. The new entries compete with those buildings on site fit and prior use. Existing generated chunks are left alone.

| Setting | Designs |
| --- | --- |
| Alps and forest | Brienz flower gallery, Matten workshop chalet, Lauterbrunnen guesthouse, Emmental orchard house, Black Forest woodshed |
| North Atlantic and coast | Reine net loft, Lofoten cod store, Mousehole sailmaker, Skye croft, Whitby quay house |
| Towns and crafts | Colmar paired shops, Rothenburg oriel, baker with oven wing, open forge, pottery, Goslar herbalist |

Run `python3 tools/architecture_v08/homes.py` to rebuild from source, then `python3 tools/architecture_v08/check_homes.py`. The latter checks source-to-resource parity, lot bounds, paired blocks, support, indoor space and two-block-high routes from the road to 34 doors and 104 destinations, including 22 beds. It approximates collision with a grid and checks property names against similar existing blocks. Use the existing RegionalStateAudit and BlueprintRuntimeAudit under Minecraft 26.3 for native block registry and placement checks.

Visual studies included [Grindelwald](https://www.tour-switzerland.ch/destinations/grindelwald/), [Reine](https://visitlofoten.com/en/accommodation/rorbus-and-seahouses/reine-rorbuer-2/), [alpine eaves](https://www.pinterest.com/pin/alpine-chalet-minecraft-map--1337074885690179/), [harbour buildings](https://www.pinterest.com/pin/i-built-a-small-medieval-port-minecraft--74802043801102906/) and [street gables](https://ph.pinterest.com/pin/37717715625123757/). All new voxel layouts were authored here. No reference images, third-party schematics or textures are bundled.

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
