# A fixed control for the historic quarter

World: Java 26.3, normal overworld, seed 12345, natural `terra_settlements:city` start (13784, 21784). No `/place`, terrain edit, selection seed change, or player world input. Use the same immutable game, Fabric Loader/API and terrain for both releases. The density definition and its implementation are those of 0.25, not a rescaled city block or different denominator.

1. Follow [native QA setup](../../tools/settlement_qa/README.md) to start **each** release from an empty directory with the matching JAR. Add `--mode any --halo 1 --center 13784 21784`. Load the entire bounding extent; do not score ungenerated chunks. The production save **must not** contain the native observer. In this experiment a separate read-only observer sampled the two original noise heightmaps; none of those heights are fetched from the built city. The [small frozen input](seed12345_13784_21784.tsv.gz) has one header and 90,601 independent original terrain columns, not a packed game world or replacement terrain. Radius 150, cross-check: four-column independent resurvey exactly matches all original `x,z,ground,top`; 90,490 of the 90,601 three-deep boreholes contain solid dry material. `openPlain` and `marine` are sampled at ground+1 and are **not full 3D biome data**. The production unique borehole limit and fallback retries still apply.
2. Compile `tools/settlement_qa/WardProjection.java` against each actual release JAR and game classpath; project `seed12345_13784_21784.tsv.gz 13784 21784 12345`. Run existing `tools/settlement_qa/ward_density.py` with that log, frozen terrain and the appropriate actual save. Analyze BOTH orientations; compare the historically established axis 1 on this ordinary site. Repeating on a new save of final 0.25 reproduces [the published measurement](../qa-next/final025/ordinary-ward.json) byte-for-byte, including OLD 3145/11777, R32 529/2093. For the counterfactual, run:

```sh
python3 tools/settlement_qa/quarter_compare.py /tmp/native-old /tmp/native-new \
  --repo . --terrain docs/qa-quarter/seed12345_13784_21784.tsv.gz \
  --old-wards /tmp/old-wards.log --new-wards /tmp/new-wards.log \
  --axis 1 --xz 13784 21784 --out /tmp/quarter-comparison.json
```

This auditor also measures actual saved exterior glazing touching soil, exposed floor-edge stacks, and original vertical cut/fill under each authored floor cell. These are bounded diagnostics: they do not prove every recessed window, layered courtyard or cellar has a clear view. The optional lateral adjacency diagnostic requires equal floor elevations and multiple facing solid wall cells at both y+1 and y+2. An apparent terrace can legitimately fail that strict test.
3. Run `city_saved.py` on both ordinary production saves for road-component, doors, beds, overlaps and headroom. Also run `player_walk.py` using the 26.3 native collision palette for the separate 0.60×1.80 real-block-state traversal. A reached bedside/job interaction is not proof of villager AI scheduling.
4. [Fixed camera specifications](fixed-cameras.json) were frozen **before candidate generation**. First three are the exact prior ordinary street/lane/cathedral camera transforms. Three further player-height gates are in OLD. Two street-axis views were chosen on the baseline only, by a clear 15+ block road and architectural columns flanking it, to avoid a whole set of obstructed market-canopy closeups. Renders use *all* eight positions, not just flattering frames. Supply these to `saved_views.py` at width 640 with the same official 26.3 client JAR on both sides. `fixedEye` prohibits snapping to a nicer location if the candidate built over a camera; the receipt records the new contents of the eye column and nearest connected road. Output is an offline projection of unedited saved blocks with vanilla textures, **not an interactive client screenshot, lightmap, entity/particle simulation or benchmark**.
5. For order verification, use a second empty save, same JAR, same seed/anchor/halo and `--reverse`. Run `order_diff.py` across the original and the reverse save. To verify existing worlds use `--existing-copy /tmp/native-old/smoke-world` in a third, new directory with the new JAR. Compare THAT save to the original with its OLD source JAR; a newly generated city is not a valid compatibility check. This hash excludes entity NBT and lighting.

## Regenerating the original base terrain (optional)

Compile `tools/settlement_qa/NativeHeightTile.java` into a temporary diagnostic jar with a Fabric main entrypoint `dev.terrasettlements.qa.NativeHeightTile`. It reads only the genuine `OCEAN_FLOOR_WG` and `WORLD_SURFACE_WG` queries of the same version/seed. For a table with bore columns, export `SETTLEMENT_QA_BEARING=1` for the process. Use a separate normal `native_run.py --qa-mod /tmp/observer.jar --mode anchor`; the observer writes `base_13784_21784.tsv.gz` in that run's directory and does not place, load or modify blocks. Default anchor/radius is this benchmark. The frozen seven-column compressed fixture SHA-256 is `0c946cc1bf12dcb28f10f2fe147938488ff122486aa04102e2acaa01a417606c`.


`tools/settlement_qa/quarter_house_tour.py` enumerates **every actually generated** new household family and selects the nearest occurrence to the natural city anchor. It emits four deterministic street/side/rear/interior candidate viewpoints per family (or explicitly records that no near standing space was found) for `tools/forts/inside_views.py`. The latter checks real native-sized collision boxes before rendering and logs every final foot position; none of the camera evidence affects the world.

## Final engineering gate for the court and nave

Use the unmodified final JAR on both a completely new world and a second completely new world generated in reverse order. A copy of the old save is only for compatibility testing (it must keep its original cathedral). Typical commands after each fresh run:

```sh
python3 tools/settlement_qa/structure_fluid.py /tmp/native-new --repo . --xz 13784 21784 --out /tmp/primary-fluid.json
python3 tools/settlement_qa/structure_fluid.py /tmp/native-reverse --repo . --xz 13784 21784 --out /tmp/reverse-fluid.json
python3 - <<'PYTHON'
import json
for receipt in ['/tmp/primary-fluid.json', '/tmp/reverse-fluid.json']:
    report = json.load(open(receipt))
    s = report['cathedral_aisle_sentinel']
    assert report['fully_replaced_by_fluid'] == 0, receipt
    assert s['source_xyz'] == [13798, 85, 21722] and s['id'].endswith('_dry'), receipt
    assert s['source_saved'][0] == s['source_specified'] == 'smooth_quartz', receipt
    assert not s['actual_fluids_in_15x20x23_sample'], receipt
    assert s['preserved_main_floor_red_carpet'] == s['specified_main_floor_red_carpet'] == 225, receipt
PYTHON
```

This explicit assertion is **specific to the historical site and seed 12345**. Real saved state and a hash of the actual loaded artifact must be checked before interpreting the result. A dry temple does not make the entire city aesthetically dense or guarantee that another terrain, feature or mod combination behaves identically.
