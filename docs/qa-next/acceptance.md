# Independent acceptance, not a feature count

A complete city earns a verdict only on the exact built JAR and an unedited saved world. A successful compiler, clean plan geometry, size, number of block types, front elevation or attractive overview is **not** an artistic sign-off. An artist's preview and a benchmark/harness world remain separately labelled. A rejected view is retained as evidence, not silently replaced by the only attractive corner. No scores for uninspected items, no grades inferred from automation. The person who created an asset is not its final art reviewer.

## Sample identity and anti-cherry-picking

Record commit, JAR SHA256, Java/Minecraft/Fabric/API, dependencies, level type, seed, `/tp` and `/locate`, original asset identifiers + hashes, independently sampled site order and rejection counts. For city comparisons repeat same terrain, start and camera point/heading; state any displacement. Sample uncluttered front and the *worst* accessible side, shared wall, rear service lane and an actual occupied interior. Atlas/script shots are allowed only as labelled previews. Preserve source rights/credits separately; publicly visible is not redistribution permission.

## Fifteen artistic criteria, each individually 0–10 or NOT OBSERVED

| # | Inspect | What actually makes a difference at walking speed |
|---|---|---|
|1|Composition|Main volume, secondary/service wing and court hierarchy; not a rectangle dressed with attached props.|
|2|Silhouette|Outline at the end of two streets and from the valley/river; a row's shadow must not form a repeated stamp.|
|3|Proportions|Record bays in blocks, floor heights, eave/ridge versus frontage; compare intentional narrow Netherlands frontage vs broad Alpine gable, not an all-purpose ratio.|
|4|Facade|Door lands at pavement, visible trade or living frontage, structural window rhythm changes between shop and dwelling.|
|5|Roof|Actual rake, eaves, hip/gable, flashing/chimney and handling of party walls; inspect from side/rear and above.|
|6|Depth|At least one spatially meaningful recess, overhang, stair, loading bay or sheltered working area that reads from 4–12 blocks. Do not count random trapdoors.|
|7|Materials|Base/body/weathering/roof read separately, with believable local materials in daylight and without shaders.|
|8|Sides/rear|Service face has a reason: yard, loading entrance, stair, shutter or fire wall. Blank fabric/ornate front on a box is a veto when exposed.|
|9|Interior|Show inhabited rooms, furniture, working elevations + connecting stairs, usable headroom. No sealed decorative top storeys unless documented as e.g. roof voids.|
|10|Function|Read the occupation without the asset label. Reach entrance and key work/bed/store/assembly points from public circulation.|
|11|Region|Recognizable construction, not palette swap; name a specific professional precedent and an observable adaptation.|
|12|Terrain|Front AND rear at real base, dry/retained/bridged where justified. Check foundation from the exposed downslope side.|
|13|Individuality|Trim and colour variants of a shared shell count as siblings. Compare repeated lots in the same street; silhouette, use and massing matter.|
|14|Player-eye quality|From an independently chosen street tile, arrival, threshold, tight lane and interior; useful sightlines plus readable near details, no aesthetic rescue by drone.|
|15|Reference fidelity|Name a reference source, reference dimensions/palette/circulation where available, and 2–3 specific borrowed principles; distinguish measured/estimated.|

Verdicts `PASS`, `REWORK` or `NOT VERIFIED`. Thresholds requested: residential ≥8.5; occupational/public ≥9; monumental ≥9.5; whole city ≥9. Explain scores; a severe defect vetoes the mean. Every structure must be viewed front, both sides, back, high-oblique, at ground level, next to neighbors as an actual street and inside. A city also needs aerial and distant hillside, approach, gate, square, main st., alley, courtyard, outskirts, waterfront (or explicitly geographically inapplicable), dwelling/public interiors, nighttime and bad weather. Lightless reconstructions cannot verify nighttime. A concrete defect gets a location + seed/build/view + expected correction + independent retest.

## Technical gates

1. Native clean ordinary and Terra Alpina test separately, plus nonqualifying negative control. A superflat natural structure start verifies persistence and building placement on superflat only. Never substitute for ordinary broad plains or a mountainside.
2. Save, flush, stop, reopen; read every chunk in the declared piece envelope, all FULL. Test border models/roads/joins and read exact serialized states rather than a palette label or a bounding box. Repeat two fresh saves with different ticket order; compare structure-owned geometry and relevant terrain separately from ticking crops/entities/snow. Test old saves on copies only.
3. Detect roof and body overlap in 3D, explicit permitted party walls; collision with roads or trees. Compare above/below natural grade on occupied footprint + across exposed perimeter + in front of windows/door. Test water crossing from one bank to the other, river flow/corridor and wrapped shoreline; do not assume bridge by ID.
4. Test accessible mainland roads/gates/square → doors → bedrooms/work and public hall → upper floor; distinguish full-block approximations, native collision shapes, AI and real gameplay. A reachable *door block* without a reachable interior, or side/back door behind a locked courtyard, does not count.
5. Report control and changes in generated region size, forced-load and startup time, bounded scan attempts, process peak, active entity/block entity counts and hardware/memory. Headless VM timing is not FPS on the owner's RTX 3070.
