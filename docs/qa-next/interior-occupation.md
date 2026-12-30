# Independent occupation audit / 26.3 overworld

This pass distinguishes a workshop's architecture, the job block Minecraft actually registered, the profession of a resident who claimed it, the physical path to it, and the stock inside a pre-existing cupboard. These are five different questions.

## City: actual saved UUID → brain → POI → block

Seed **12345**, city **13784, 21784**. In [the native receipt](evidence/occupied-trades-13784.json), 125 planned source spawn addresses reproduce 125 specific saved villager UUIDs using the piece seed and original local and world spawn coordinates. The same 125 identifiers occur in the no-stock control (9596040e), the first stock implementation (919b1259), and the combined candidate (6ee9181e). The test checks only these mod-created villager identities, no player information.

In the latter snapshot, **124 of 125** had saved home memory; all 124 point to distinct native home POIs and actual bed heads. **112 of 125** had saved job memory; all 112 point to distinct matching POIs and the correct vanilla block for the resident's saved profession. Not everyone had claimed a home/job yet, 15 of those jobs were outside the resident's original building, and there were **37 vanilla fishermen** (41 in the no-stock control). Barrels double as fisherman workstations; these numbers are **not** a simulated city economy or evidence of daily movement. Exact counts vary with tick time. No NPC was added or moved for this evidence.

All 120 deferred table IDs, saved seeds, and container addresses agree between the two independent stock-enabled worlds. Source verification checks the packaged tables: only already enumerated vanilla materials, no recursive rolls or item components. The 13 families have at most 1–3 rolls and upper bounds of 6–21 item units per selected cupboard, not 6–21 valuable objects guaranteed. We did not open a single cupboard or copy inventories from a reference map.

[Matched close views](evidence/occupied-trade-interiors.jpg) / [camera poses](evidence/occupied-trade-interiors.json). Three occupied addresses were selected by smallest distance to the geometric center for each source occupation, **not** best appearance. The smith has an anvil/forge and a real floor; the baker's smoker was claimed by a vanilla butcher (Minecraft has no baker profession). The nearest weaver and baker both reuse the same 5×8 plank-floor/bench-under-window arrangement. The new stock is real, but it does not make these two rooms artistically distinct. **Rework their typology; no ≥9 art score.** These are illustrations reconstructed from saved blocks with bundled vanilla client models/textures, not client captures; they do not represent actual lighting, AI or motion.

## Native licensed dyer's lodging: camera-grid false negative and a separate real stock bug

Seed **12345**, market town **−6824, −6264**; dyer's door **−6835, 66, −6225**. Its two parallel spruce-shelf assemblies delimit a **1.375-block-wide** passage. The middle of this passage is on an integer block boundary, between the lanes sampled by a block-center-only path test. A continuous box **0.60 wide × 1.80 tall** can walk from the real street-side threshold along six straight, fully supported segments with the original spruce door swung open. No blocks removed, no jumps, no need to change a trapdoor. From adjacent stances, both original loom and smoker faces have a **1.061-block unobstructed ray** from eye height. The same proof passes on the original and fixed saves. This is a player route, not a claim that the dyer's NPC used that particular loom.

A **different** problem was real: the newly commissioned cloth works had household supplies because the licensed mixed-use structure lists residence first. Its original root model SHA-256 **d857136ce40cfac48e2896ac30e80f1bd8cd0668c8acedf877b3a45be6b30dc6** and MIT notices are unchanged. Only a **fresh** exact-ID commission as a weaver gets stock marker v2. Select one already-present reachable barrel in the original cupboard; add no furniture or villagers. It now has ordinary string, wool or dyes rather than generic provisions. Older v0 pieces keep generic chest handling; v1 pieces keep the original stock choice. A house which wasn't commissioned as a dye works cannot gain the special stock.

[Witness before](evidence/dyer-source-route.json) · [after](evidence/dyer-source-route-stockv2.json). New isolated JAR **b782186a…**, same exact source model and ordinary native seat, 42/42 FULL chunks, 8 resident identities and 51 pieces. The same existing barrel **−6834, 66, −6216** changes from life_house to life_weaver. Of 28 blueprint pieces only the dyer is newly marked v2. 60,690 sampled interior-envelope states vs the control: four spruce door open/closed state differences and one dirt to grass conversion, no static furniture/block differences. The isolated audit is not certification of every final-release world.

Reproduce from repository root with saved run directories and a vanilla 26.3 registry export from CollisionPalette.java:

    python tools/settlement_qa/occupied_trades.py COMBINED_CITY --xz 13784 21784 --repeat STOCK_CITY --control NO_STOCK_CITY --out report.json
    python tools/settlement_qa/trade_close_views.py NO_STOCK_CITY COMBINED_CITY report.json /path/to/26.3-client.jar rooms.jpg
    python tools/settlement_qa/dyer_source_route.py COASTAL_TOWN --xz -6824 -6264 --shapes shape26.3.json.gz --expect-stock weaver --out dyer-route.json

A saved-geometry witness and a sampled brain are not GPU gameplay, a claim of merchant trades being exercised, or a claim that all buildings meet the artistic bar.
