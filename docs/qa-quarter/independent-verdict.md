# Independent acceptance: merchant close, 0.26

**Pass for this bounded milestone, not for the entire historic-city commission.** Both fresh ordinary Fabric 26.3 saves recorded below used the same release JAR, seed 12345, city anchor 13784/21784, natural terrain, opposite chunk-ticket order. Release JAR SHA-256: `5285744e5e7bcdd284a2fa12c8f66c591fb6e3e1ae459d1704f2024d05185fed`. No manual repair or structure placement.

| Metric at this city | 0.25 control | 0.26 |
|---|---:|---:|
| Native homes | 90 | 107 |
| Roofed cells / frozen historic land | 3,145/11,777 (26.70%) | 3,464/11,777 (29.41%) |
| Roofed cells / same historic land within 32 of old anchor | 529/2,093 (25.27%) | 686/2,093 (32.78%) |
| Sustained pairs of touching lower-storey walls | 8 | 40 (16 involving new originals) |

The OLD land/roads/water and anchor were **locked to 0.25**. The +319 net is 1,736 newly roofed cells minus 1,417 no longer roofed. Recomputing each city's own ward gives 37.91% for 0.26, but changes the denominator; it is a separate metric. Neither reaches 55–80%.

**Street check:** 18 naturally placed houses are four original plans, not 18 unique models. On both saves every one of their 10,789 authored non-air blocks retained its block ID. No structural overlaps or conflicting contour writes involving those houses. All 18 passed front entrance → actual two-block door → bed. All 43 lateral window/door/gate voxels were clear; none of 28 upper window rays was blocked within two blocks. Both previously exposed 13-block chartmaker sides at 13765/21769 and 13779/21734 now have full end treatments; a third at 13751/21745 has only high windows. Four other long walls remain conservative, not four exposed public façades. At the printer, a nearby road sees the front edge of the closed side; the neighbouring house shields much of that wall.

**Two counterexamples forced changes:**

1. [First frozen candidate](independent-native-frontage-rejected.json) failed despite passing detached model tests: natural generation changed nine new masonry block IDs, including raw granite → copper ore. Fresh save and reverse now both pass [forward](independent-native-frontage.json) / [reverse](independent-native-frontage-reverse.json).
2. The [intermediate cathedral](independent-native-cathedral-before.json) grew a water source in a calcite pier at 13798/85/21722. Water replaced 15 of 225 red carpets on one generation order. The new-generation-only cathedral preserves all 27,551 authored positions; it substitutes 262 spring-eligible calcite blocks with smooth quartz, not the whole facade. The original catalogue file is unmodified. For the new edition, **27,551/27,551 exact block IDs, 225/225 carpets, zero water/lava/waterlogged cells** in the inspected above-floor columns, in [forward](independent-native-cathedral.json) and [reverse](independent-native-cathedral-reverse.json). Static protection models the assembled geometry, not every hypothetical neighbouring mod or terrain situation.

**Limits:** [Extra blocks test](independent-native-interior-extras.json) samples 6,545 cells not authored as solids under the tops of the original houses' floor-mask columns. Both saves contained 7 brown_mushroom. These did not replace an authored block; these interiors are not bit-identical to empty-volume design. A pointwise block-ID audit is not an assertion that every door remained closed, every NPC uses each room, or every seed is artifact-free. Native image views are separate from these geometry tests.
