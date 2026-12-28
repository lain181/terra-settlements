# Street and court / Terra Settlements 0.16

Six original, block-state-authored structures for Minecraft Java 26.3. Each floor plan was drawn for this mod. No author map, mod structure, schematic or coordinates from a third-party building have been included. The old 148-item catalogue and every saved building ID remain intact.

| ID suffix | Lot (width × depth) | What is actually built |
|---|---:|---|
| `weavers_jettied_close` | 7 × 11 | Two ground-floor looms under street windows; staircase to the projecting living floor; rear exit to the dye tub and cloth rack. |
| `bakehouse_yard` | 9 × 11 | Wide street eave and linen awning over the serving hatch, cake on the counter; side fuel door and independently roofed brick oven, sleeping loft, rear yard. |
| `merchants_double_front` | 11 × 11 | Two households on one parcel, **not** two detached lots. Pass through the shared pend to the separate doors, stairs and shops. Their gables, wall line, glazed bay and yards differ. |
| `cross_keys_innyard` | 11 × 13 | Long eave and dormer over a real coach entrance; a slate-roofed taproom returns down the side. A bridge gallery connects four guest beds above the two wings; the court is open to the sky. |
| `roadside_bakecroft` | 9 × 13 | Single habitable storey with low clipped-hip clay roof and covered threshold; bake shed, wood stack, fenced kitchen garden and composter. Hamlet/village/edge only. |
| `quayside_cloth_hall` | 15 × 17 | Stepped brick merchant gable and hoist; a separate colonnaded cloth exchange, a working dye court and rear store under a transverse roof. Two independent stair runs. |

Every public threshold is at `(0,1,0)`, entered from `−Z`; the entries under the inn, exchange and paired houses are open walk-through portals, not missing doors. Their actual occupied rooms have their own doors. All specified beds, chests and POI blocks have an accessible adjacent standing cell with two blocks’ clearance.

## What was measured on author maps

These are design studies of **actual saved world cells**, not ordinary images or claims to have copied the authors. Dimensions are approximate visible roof components and should not be read as precisely separated interiors.

* [Medieval Port City, ForgiaDeiBuilder / Millenniar](https://www.curseforge.com/minecraft/worlds/medieval-port-city/files/6117736): three small waterfront components measured 8×11, 8×11 and 11×8 blocks. A larger neighbour measured 13×14. The repeated little building has a masonry base, small openings and a 5–7-block change through the roof. **Used here:** 7–11-block compact frontage inside street lots; recognizable material families, different volumes, no attempt to transplant the module.
* [King’s Landing 2017, geeberry / WesterosCraft](https://www.curseforge.com/minecraft/worlds/kings-landing-2017-version/files/5482657): local sections show clear carriageway-to-roof-gap reductions **8→4** and **6→3**. Upper floors advance towards the road from a masonry ground storey. **Used here:** inhabitable one-block jetties, paired parcels with room above the pend, restrained roof overhangs. No modded WesterosBlocks asset is needed.
* [Gendry’s Tavern, TryzzMC](https://www.curseforge.com/minecraft/worlds/gendrys-tavern-medieval-village/files/7768650): the irregular complex’s merged 46×52 bounding window has only 29% roof-mask occupancy. Door blocks occurred on levels 104, 107/108, 112 and 114. A smaller 17×13 sample has doors at 92 and 96 and a much lower roof. **Used here:** the inn has several occupied wings and a walled open yard, with a real circulation route between storeys, rather than a scaled-down copy of the much larger authored tavern.
* [Medieval Lords Venture, Silveran666](https://www.curseforge.com/minecraft/worlds/medieval-lords-venture/files/9186040): dense-town estimated roof components had median bounds 15×16.5 in the studied window, vs 14×13.5 in the rural window. **Used here:** a 15×17 trade hall for the important site and a separate low rural plan, not the town merchant repainted as a croft.
* Also compared actual structure NBT from [ChoiceTheorem's Overhauled Village](https://modrinth.com/mod/ct-overhaul-village), [Towns and Towers](https://modrinth.com/mod/towns-and-towers) and [Dungeons and Taverns](https://modrinth.com/datapack/dungeons-and-taverns). Median smaller home samples differed markedly (about 7–9 blocks wide vs about 15 in Dungeons and Taverns). **Used here:** scale is chosen by function. Panels, shutters, counters, corbels and steps are used where they physically do something; there is no decorative-block quota.

## Rebuild or audit

* `python tools/architecture_v16/close.py`: rebuild and append only the six new catalogue entries. Does not alter any existing structure file.
* `python tools/architecture_v16/verify.py [--base path/to/pr7/blueprints]`: assert exact serialized reproducibility; bounded coordinates, foundations, clear aprons, all doors/bed pairs, direction-respecting stair travel to each named room and to every bed, chest and work block; ensure every built voxel is connected to a footing. `--base` also compares the previous 148 resource files byte-for-byte and their index order.
* Compile `tools/CraftAudit.java` and `tools/BlueprintRuntimeAudit.java` against the built mod and its Minecraft 26.3 classpath. Run `java -Dterra.audit.blueprintPrefix=v07_16_ ... dev.terrasettlements.BlueprintRuntimeAudit`. With no prefix the original full-catalogue audit is unchanged. The targeted test checks 48 cases (6 designs × 2 mirrors × 4 orientations) using Minecraft-native states, placement, chunk clipping and support checks. These are placement fixtures, **not** a claim that every one of those lots was selected on a particular naturally generated seed.
* `python tools/architecture_v16/preview.py --client /path/to/26.3-client.jar --out build/architecture16-views --jobs 2` renders front, player-height and rear plates. Requires Python, NumPy, Pillow and DejaVu fonts. Uses the supplied client JAR locally for vanilla block models/textures; no Mojang asset is redistributed. Pictures are software projections, not Minecraft client screenshots. The renderer is adapted from this project's earlier 0.7 visual QA study; lighting/UV locks, entity-only blocks and all live world effects are approximations.

![Software-rendered views of the six original blockstate models](../../docs/architecture-016.jpg)
