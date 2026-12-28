# LostInMC map buildings | rural houses 0.17

These are two block-for-block adaptations of structures selected from eight inspected candidates in LostInMC's original Java 1.19.3 **Medieval Castle and Village** world. They are not images, generated approximations or schematic silhouettes. The author's specific grant and attribution are packaged in the mod (see `META-INF/licenses/LostInMC-Medieval-Castle-and-Village.txt`). The source world and the official game textures are not redistributed. The source save includes more terrain and buildings than either blueprint.

| Piece | Original door floor X,Y,Z | Architectural use | Gameplay adaptation |
|---|---|---|---|
| Hearth croft | 545,64,-312 | Two-bed worker home. Twin structural supports, porch and sheltered front door, side shutters, original lilac boxes, narrow kitchen with smoker and furnace. | Removed two doorway trip hazards, preserved both beds, added a restrained stove flue and terrain-independent apron. |
| Village forge | 575,62,-280 | Asymmetric, T-shaped shop with intact back yard, masonry chimney, separate fuel bin, masonry/timber workshop, two beds and balcony upstairs. | Finished ground supports, added a ladder to the loft, replaced one existing furnace with the working blast furnace. |

Both doors face the incoming street after a single quarter turn. Only changed block IDs/properties needed by data migration, access and foundations are applied. `source-cuts.json` records the exact source SHA-256, entrances, rotation, unchanged counts, and resulting counts. Model-to-source matches count a source state after honest rotation, reduced old IDs and occupied-bed normalization. All containers are empty; no entities, map NBT or game textures are imported. These are inexpensive homes for hamlet/village and town edges: neither should become an entire row of repeated houses.

## Reproduce

1. Download the original archive via [LostInMC's author post](https://www.patreon.com/posts/medieval-castle-128063245) (digest documented in `source-cuts.json`).
2. `python3 tools/map_rural17/extract.py /path/to/original.zip` at repo root rewrites the two source blueprint JSONs and provenance. The integration catalog owns its active index.
3. `MC_CLIENT_JAR=/path/to/26.3-client.jar OPENBLAS_NUM_THREADS=1 python3 tools/map_rural17/render.py` reproduces the views without shipping the texture pack. The five views are street eye height, front 3/4, lateral elevation, rear and interior; the flat ground and street are presentation context only. Rendered with vanilla block models/textures; **not game-client screenshots**.
4. With the provided Fabric 26.3 dependency classpath and JDK 25 run `bash tools/build.sh`, compile `tools/{CraftAudit,BlueprintRuntimeAudit}.java` and `tools/map_rural17/RuralAccessAudit.java`. Register the two assets in the active index, execute `dev.terrasettlements.BlueprintRuntimeAudit` with `-Dterra.audit.blueprintPrefix=v17_rural_`, and `dev.terrasettlements.RuralAccessAudit`. The latter walks native block collision boxes to the doors, resident spawn, both beds in each house, and the actual job blocks, in all four rotations.

## Additional crew residence (second independently credited source)

The *workmen's gallery* is a full five-bed dwelling with two connected wings, shared cooking and crafting space, a sheltered working side, and a distinct lighter roof. It is not a second Weaver shop. Its original floor is partly below the entrance; the native foundation adaptation brings the previously sunken stone up by one block. The third-party mod's two custom upright slabs become vanilla upright oak trapdoors; the original two downstairs beds and three upstairs beds, gables, timber frames and long roof are intact. An unobtrusive supported ladder makes the loft accessible independent of adjacent lots.

Run `python3 tools/map_rural17/crew_house.py /path/to/Abandoned-Village-LostInMC.litematic` to reproduce. `crew-house-cut.json` records this separate source digest and local Litematica region coordinates. Source and required creator-channel credit are bundled in `META-INF/licenses/LostInMC-Workmens-Gallery.txt`. The output JPEGs are optional review material only, separate from the JAR.

Independent review required a second pass for this piece: removed non-structural iron ridge finials and their posts, replaced the bulky timber hood with a compact stone flue, and turned two shutter pieces into a real loft casement looking into the sleeping area (not a decorative blind window). Those changes are explicit and repeatable in the importer. The final model passed native block survival and collision-walk checks in four rotations, including all five real beds and the three crafting surfaces.
