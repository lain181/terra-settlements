# Source-map Alpine placement (0.19)

The runtime selector introduces no new biome or block-generation logic outside
settlements. It is intentionally limited to the approved Trek map extracts
with IDs prefixed `v19_trek_` (the ID prefix is not a version promise). The
integrated catalogue independently
requires a signed approval ledger and inhibits generic/fallback selection.

The centre of a settlement must be dry, genuinely elevated and on a buildable
bench measured from real generator heights. Mountain relief is measured at
18, 50 and 90 blocks away; a high flat field, shore, escarpment, unfamiliar
biome, volcanic upland, Scottish heath or city is not a Trek district. Missing
or unsuitable assets simply leave the established 0.17 catalogue in place.
Fixed author snow is confined to snowy mountain biomes (grove, snowy slopes,
snowy taiga); a large green farm cannot appear in the snowy profile. No
random per-building cross-family dice, snow replacement or template scaling.

The two compact actual residences are preferred when their true lots fit.
A cold site can use both; a warm site receives spruce and retains its previous
compatible locals for variation. This is not a promise of two complete new
residential styles in each climate. A named chapel can be commissioned once
on an available village/town frontage. Buildings retain their own roles and
actual bed counts. Cottage repeats are capped per settlement (2 hamlet,
3 village, 5 town), at least 25 blocks apart in rural settlements or 22 in
towns; the reservation adds explicitly open space around the full author
footprint. No giant landmark in a hamlet, normal compact plot or catalogue
fallback. Deterministic settlement-wide rarity (1/8 village, 1/4 town before
context/terrain checks) attempts at most one large expedition depot/farm/manor
on an outer frontage after ordinary occupancy and density requirements. A
non-fit landmark is skipped, never cut down or squeezed into a smaller lot.

Every source column and neighbouring support/grade cell is checked again for
actual water, burial and fill. Source columns cannot be cut more than one
block above the reference floor; supporting large parcels have no more than
three blocks of fill. The exact normal road approach, collision and terrain
checks still apply. The author's original approach, doorway, states and
complete footprint must pass native block-placement review separately.

`tools/AlpineSitingAudit.java` is a pure classifier unit test. The game-facing
planner regression runs `tools/PlannerAudit.java` on both original and new
jars. `tools/AlpinaAlpha16Scout.java` optionally reads *the actual installed
Alpha16* terrain/biome source using its 26.3 preset coordinates and the original
random spread algorithm. It performs no world/chunk writes. Its output is a
**candidate anchor**, not proof of generated or visible buildings: check with
native starts, full chunk saving and rendered evidence.
